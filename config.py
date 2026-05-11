"""
config.py — Central configuration loader for Jarvis.

Reads all settings from .env file and provides typed, validated
access to every parameter. Import `settings` anywhere in the project.
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All Jarvis configuration, loaded from .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ─── LLM ──────────────────────────────────────────────────────
    llm_provider: str = Field(default="anthropic", description="'anthropic' or 'openai'")
    anthropic_api_key: str = Field(default="", description="Anthropic API key")
    openai_api_key: str = Field(default="", description="OpenAI API key")
    anthropic_model: str = Field(default="claude-sonnet-4-20250514")
    openai_model: str = Field(default="gpt-4o")

    # ─── STT ──────────────────────────────────────────────────────
    whisper_model: str = Field(default="base", description="tiny/base/small/medium/large-v3")
    whisper_device: str = Field(default="cpu", description="cpu or cuda")

    # ─── TTS ──────────────────────────────────────────────────────
    tts_voice: str = Field(default="en-US-GuyNeural")
    tts_fallback: str = Field(default="pyttsx3")

    # ─── Audio ────────────────────────────────────────────────────
    vad_silence_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    vad_silence_duration: float = Field(default=1.5, description="Seconds of silence to stop recording")
    audio_max_duration: int = Field(default=30, description="Max recording seconds")

    # ─── Memory ───────────────────────────────────────────────────
    memory_db_path: str = Field(default="jarvis_memory.db")
    memory_max_messages: int = Field(default=20, description="Max messages kept in context")

    # ─── Personality ──────────────────────────────────────────────
    jarvis_name: str = Field(default="Jarvis")
    jarvis_language: str = Field(default="en")

    @property
    def active_api_key(self) -> str:
        """Return the API key for the currently selected LLM provider."""
        if self.llm_provider == "anthropic":
            return self.anthropic_api_key
        return self.openai_api_key

    @property
    def active_model(self) -> str:
        """Return the model name for the currently selected LLM provider."""
        if self.llm_provider == "anthropic":
            return self.anthropic_model
        return self.openai_model


# Singleton — import this everywhere
settings = Settings()
