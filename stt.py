"""
stt.py — Speech-to-Text transcription using faster-whisper.

Takes WAV bytes from audio.py and returns a transcribed string.
Model is loaded once at startup and reused for all transcriptions.
Runs in a thread executor to avoid blocking the async event loop.
"""

import asyncio
import io
import logging
import wave

from config import settings

logger = logging.getLogger(__name__)


class STTClient:
    """
    Whisper-based speech recognition.

    Model is downloaded on first use (~150MB for 'base', ~1.5GB for 'large-v3').
    Subsequent calls are fast as the model stays in memory.

    Usage:
        stt = STTClient()
        text = await stt.transcribe(wav_bytes)
    """

    def __init__(self) -> None:
        self._model_size = settings.whisper_model
        self._device = settings.whisper_device
        self._model = None  # Lazy load on first use
        logger.info("STTClient configured — model: %s, device: %s", self._model_size, self._device)

    def _load_model(self) -> None:
        """Load faster-whisper model (blocking, called once)."""
        if self._model is not None:
            return
        from faster_whisper import WhisperModel
        logger.info("Loading Whisper model '%s' on %s...", self._model_size, self._device)
        self._model = WhisperModel(
            self._model_size,
            device=self._device,
            compute_type="int8" if self._device == "cpu" else "float16",
        )
        logger.info("Whisper model loaded")

    async def transcribe(self, wav_bytes: bytes) -> str:
        """
        Transcribe WAV audio bytes to text.
        Returns empty string if audio is silent or transcription fails.
        """
        if not wav_bytes:
            return ""

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._blocking_transcribe, wav_bytes)

    def _blocking_transcribe(self, wav_bytes: bytes) -> str:
        """Synchronous transcription — runs in thread pool."""
        self._load_model()

        audio_file = io.BytesIO(wav_bytes)

        try:
            segments, info = self._model.transcribe(
                audio_file,
                beam_size=5,
                language=settings.jarvis_language if settings.jarvis_language != "en" else None,
                vad_filter=True,          # Built-in VAD to skip silence
                vad_parameters={"min_silence_duration_ms": 500},
            )
            text = " ".join(seg.text.strip() for seg in segments).strip()
            if text:
                logger.info("STT result: %s", text)
            return text

        except Exception as exc:
            logger.error("Transcription failed: %s", exc)
            return ""
