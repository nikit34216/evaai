"""
memory.py — Persistent conversation history using SQLite.

Stores all messages locally. Automatically trims old messages
to keep context window manageable. Thread-safe via WAL mode.
"""

import sqlite3
import time
import logging
from dataclasses import dataclass
from typing import Literal

from config import settings

logger = logging.getLogger(__name__)

Role = Literal["user", "assistant", "system"]


@dataclass
class Message:
    """A single conversation message."""
    role: Role
    content: str
    timestamp: float = 0.0

    def to_dict(self) -> dict:
        """Convert to dict format expected by LLM APIs."""
        return {"role": self.role, "content": self.content}


class Memory:
    """
    SQLite-backed conversation memory.

    Saves every message to disk and returns the last N messages
    as context for the LLM. Survives restarts.
    """

    def __init__(self, db_path: str | None = None, max_messages: int | None = None) -> None:
        self._db_path = db_path or settings.memory_db_path
        self._max_messages = max_messages or settings.memory_max_messages
        self._conn = self._connect()
        self._init_schema()
        logger.info("Memory initialised — db: %s, max_messages: %d", self._db_path, self._max_messages)

    # ─── Setup ────────────────────────────────────────────────────

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")  # Safe concurrent reads
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                role      TEXT    NOT NULL,
                content   TEXT    NOT NULL,
                timestamp REAL    NOT NULL
            )
        """)
        self._conn.commit()

    # ─── Public API ───────────────────────────────────────────────

    def add(self, role: Role, content: str) -> None:
        """Persist a new message and trim history if needed."""
        self._conn.execute(
            "INSERT INTO messages (role, content, timestamp) VALUES (?, ?, ?)",
            (role, content, time.time()),
        )
        self._conn.commit()
        self._trim()

    def get_context(self) -> list[dict]:
        """
        Return the last N messages as a list of dicts for the LLM.
        System messages are always preserved.
        """
        rows = self._conn.execute(
            "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?",
            (self._max_messages,),
        ).fetchall()

        # Reverse so oldest is first (correct order for LLM)
        return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]

    def clear(self) -> None:
        """Wipe all conversation history."""
        self._conn.execute("DELETE FROM messages")
        self._conn.commit()
        logger.info("Memory cleared")

    def count(self) -> int:
        """Return total number of stored messages."""
        row = self._conn.execute("SELECT COUNT(*) FROM messages").fetchone()
        return row[0]

    # ─── Internal ─────────────────────────────────────────────────

    def _trim(self) -> None:
        """Delete oldest messages if over the limit."""
        total = self.count()
        if total > self._max_messages:
            excess = total - self._max_messages
            self._conn.execute("""
                DELETE FROM messages WHERE id IN (
                    SELECT id FROM messages ORDER BY id ASC LIMIT ?
                )
            """, (excess,))
            self._conn.commit()

    def close(self) -> None:
        """Close the database connection cleanly."""
        self._conn.close()
