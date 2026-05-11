"""
audio.py — Microphone capture with Voice Activity Detection (VAD).

Records audio only while speech is detected, stops automatically
after a configurable period of silence. Returns raw PCM bytes
ready to be passed to STT.

Note: Since Jarvis is text-primary for you, this module is optional.
      You can skip it and use the text interface in main.py.
"""

import asyncio
import collections
import io
import logging
import wave
from dataclasses import dataclass, field

from config import settings

logger = logging.getLogger(__name__)

# VAD only works with these sample rates
VALID_SAMPLE_RATES = {8000, 16000, 32000, 48000}
SAMPLE_RATE = 16000
CHANNELS = 1
SAMPLE_WIDTH = 2  # 16-bit PCM
FRAME_DURATION_MS = 30  # webrtcvad supports 10, 20, or 30ms


@dataclass
class AudioConfig:
    sample_rate: int = SAMPLE_RATE
    channels: int = CHANNELS
    sample_width: int = SAMPLE_WIDTH
    frame_duration_ms: int = FRAME_DURATION_MS
    silence_duration: float = field(default_factory=lambda: settings.vad_silence_duration)
    max_duration: int = field(default_factory=lambda: settings.audio_max_duration)
    vad_aggressiveness: int = 2  # 0–3, higher = more aggressive filtering


class AudioRecorder:
    """
    Records speech from microphone using webrtcvad.

    Starts recording immediately, stops when silence is detected
    for longer than `silence_duration` seconds or `max_duration` is reached.

    Usage:
        recorder = AudioRecorder()
        wav_bytes = await recorder.record()
        # Pass wav_bytes to stt.py
    """

    def __init__(self, config: AudioConfig | None = None) -> None:
        self._cfg = config or AudioConfig()
        self._frame_size = int(self._cfg.sample_rate * self._cfg.frame_duration_ms / 1000) * self._cfg.sample_width
        logger.info("AudioRecorder ready — sample_rate=%d, frame=%dms", self._cfg.sample_rate, self._cfg.frame_duration_ms)

    async def record(self) -> bytes:
        """
        Record until silence. Returns WAV bytes.
        Runs PyAudio in a thread executor to avoid blocking the event loop.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._blocking_record)

    def _blocking_record(self) -> bytes:
        import pyaudio
        import webrtcvad

        vad = webrtcvad.Vad(self._cfg.vad_aggressiveness)
        pa = pyaudio.PyAudio()

        stream = pa.open(
            rate=self._cfg.sample_rate,
            channels=self._cfg.channels,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=self._frame_size // self._cfg.sample_width,
        )

        logger.info("🎙️  Listening...")
        frames: list[bytes] = []
        silence_frames = 0
        max_frames = int(self._cfg.max_duration * 1000 / self._cfg.frame_duration_ms)

        # Ring buffer to prepend audio captured just before speech started
        padding_ms = 300
        num_padding_frames = padding_ms // self._cfg.frame_duration_ms
        ring_buffer: collections.deque[bytes] = collections.deque(maxlen=num_padding_frames)
        triggered = False

        try:
            for _ in range(max_frames):
                frame = stream.read(self._frame_size // self._cfg.sample_width, exception_on_overflow=False)
                is_speech = vad.is_speech(frame, self._cfg.sample_rate)

                if not triggered:
                    ring_buffer.append(frame)
                    if is_speech:
                        triggered = True
                        frames.extend(ring_buffer)
                        ring_buffer.clear()
                        logger.debug("Speech detected, recording...")
                else:
                    frames.append(frame)
                    if not is_speech:
                        silence_frames += 1
                        silence_sec = silence_frames * self._cfg.frame_duration_ms / 1000
                        if silence_sec >= self._cfg.silence_duration:
                            logger.info("Silence detected — stopping recording")
                            break
                    else:
                        silence_frames = 0
        finally:
            stream.stop_stream()
            stream.close()
            pa.terminate()

        if not frames:
            logger.warning("No speech detected in recording window")
            return b""

        return self._to_wav(b"".join(frames))

    def _to_wav(self, pcm_data: bytes) -> bytes:
        """Wrap raw PCM in a WAV container."""
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(self._cfg.channels)
            wf.setsampwidth(self._cfg.sample_width)
            wf.setframerate(self._cfg.sample_rate)
            wf.writeframes(pcm_data)
        return buf.getvalue()
