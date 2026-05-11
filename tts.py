"""
tts.py — Text-to-Speech output for Jarvis.

Primary engine: edge-tts (Microsoft neural voices, free, no API key).
Fallback engine: pyttsx3 (offline, lower quality).

Since you don't use voice input yourself, TTS is the main output channel.
"""

import asyncio
import io
import logging
import tempfile
import os
from abc import ABC, abstractmethod

from config import settings

logger = logging.getLogger(__name__)


# ─── Abstract base ────────────────────────────────────────────────

class BaseTTS(ABC):
    """Every TTS engine must implement speak()."""

    @abstractmethod
    async def speak(self, text: str) -> None:
        """Convert text to speech and play it."""
        ...


# ─── edge-tts ─────────────────────────────────────────────────────

class EdgeTTS(BaseTTS):
    """
    Microsoft Edge neural TTS — high quality, free, requires internet.
    Voices: en-US-GuyNeural, en-US-JennyNeural, ru-RU-DmitryNeural, etc.
    Run `edge-tts --list-voices` to see all available voices.
    """

    def __init__(self, voice: str | None = None) -> None:
        self._voice = voice or settings.tts_voice
        logger.info("EdgeTTS ready — voice: %s", self._voice)

    async def speak(self, text: str) -> None:
        import tempfile
        import os

        try:
            import edge_tts
            from playsound import playsound

            communicate = edge_tts.Communicate(text, self._voice)
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                temp_path = f.name
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        f.write(chunk["data"])

            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, playsound, temp_path)
            os.unlink(temp_path)

        except Exception as exc:
            logger.error("EdgeTTS failed: %s — falling back to pyttsx3", exc)
            fallback = Pyttsx3TTS()
            await fallback.speak(text)


# ─── pyttsx3 (offline fallback) ───────────────────────────────────

class Pyttsx3TTS(BaseTTS):
    """
    Offline TTS via pyttsx3. Works without internet.
    Quality is lower than edge-tts but always available.
    """

    def __init__(self) -> None:
        import pyttsx3
        self._engine = pyttsx3.init()
        self._engine.setProperty("rate", 175)   # Words per minute
        self._engine.setProperty("volume", 1.0)
        logger.info("Pyttsx3TTS ready (offline fallback)")

    async def speak(self, text: str) -> None:
        # pyttsx3 is synchronous — run in thread pool to avoid blocking event loop
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._blocking_speak, text)

    def _blocking_speak(self, text: str) -> None:
        self._engine.say(text)
        self._engine.runAndWait()


# ─── Factory ──────────────────────────────────────────────────────

def create_tts() -> BaseTTS:
    """Create TTS engine based on settings."""
    engine = settings.tts_fallback.lower()
    # Always try edge-tts first (better quality)
    if engine != "pyttsx3":
        return EdgeTTS()
    return Pyttsx3TTS()


# ─── Convenience wrapper ──────────────────────────────────────────

class TTSClient:
    """
    Simple wrapper used by main.py.

    Usage:
        tts = TTSClient()
        await tts.speak("Hello, I am Jarvis.")
    """

    def __init__(self) -> None:
        self._engine = create_tts()

    async def speak(self, text: str) -> None:
        """Speak the given text. Skips empty strings silently."""
        if not text.strip():
            return
        logger.debug("TTS: %s", text[:60])
        await self._engine.speak(text)
