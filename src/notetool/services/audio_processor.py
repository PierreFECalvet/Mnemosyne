""" Audio processing utilities."""

import io
import logging
import struct
import wave
from typing import Optional

import numpy as np

from ..config import settings

logger = logging.getLogger(__name__)


class AudioProcessor:
    """Process audio data for transcription."""

    def __init__(self, sample_rate: int = None):
        self.sample_rate = sample_rate or settings.sample_rate
        self._buffer = []
        self._buffer_samples = 0

    def clear_buffer(self) -> None:
        """Clear the audio buffer."""
        self._buffer = []
        self._buffer_samples = 0

    def add_chunk(self, chunk: bytes) -> None:
        """
        Add an audio chunk to the buffer.

        Args:
            chunk: Raw audio bytes (16-bit PCM)
        """
        self._buffer.append(chunk)
        # 2 bytes per sample for 16-bit audio
        self._buffer_samples += len(chunk) // 2

    def get_buffer_duration_ms(self) -> float:
        """Get the current buffer duration in milliseconds."""
        return (self._buffer_samples / self.sample_rate) * 1000

    def get_audio_data(self) -> Optional[np.ndarray]:
        """
        Get buffered audio as numpy array and clear buffer.

        Returns:
            Audio data as float32 numpy array, or None if buffer is empty
        """
        if not self._buffer:
            return None

        # Combine all chunks
        raw_data = b"".join(self._buffer)
        self.clear_buffer()

        # Convert to numpy array
        return self.bytes_to_numpy(raw_data)

    def bytes_to_numpy(self, audio_bytes: bytes) -> np.ndarray:
        """
        Convert raw audio bytes to numpy array.

        Args:
            audio_bytes: Raw audio bytes (16-bit PCM, mono)

        Returns:
            Audio data as float32 numpy array normalized to [-1, 1]
        """
        # Convert 16-bit PCM to int16
        audio_int16 = np.frombuffer(audio_bytes, dtype=np.int16)

        # Convert to float32 and normalize
        audio_float32 = audio_int16.astype(np.float32) / 32768.0

        return audio_float32

    def numpy_to_bytes(self, audio_data: np.ndarray) -> bytes:
        """
        Convert numpy array to raw audio bytes.

        Args:
            audio_data: Audio data as float32 numpy array

        Returns:
            Raw audio bytes (16-bit PCM)
        """
        # Clip to valid range
        audio_clipped = np.clip(audio_data, -1.0, 1.0)

        # Convert to int16
        audio_int16 = (audio_clipped * 32767).astype(np.int16)

        return audio_int16.tobytes()

    def create_wav_bytes(self, audio_data: np.ndarray) -> bytes:
        """
        Create WAV file bytes from numpy array.

        Args:
            audio_data: Audio data as float32 numpy array

        Returns:
            WAV file bytes
        """
        buffer = io.BytesIO()

        with wave.open(buffer, "wb") as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(self.sample_rate)
            wav_file.writeframes(self.numpy_to_bytes(audio_data))

        return buffer.getvalue()

    @staticmethod
    def calculate_rms(audio_data: np.ndarray) -> float:
        """
        Calculate RMS (Root Mean Square) level of audio.

        Args:
            audio_data: Audio data as numpy array

        Returns:
            RMS level (0.0 to 1.0)
        """
        return float(np.sqrt(np.mean(audio_data**2)))

    @staticmethod
    def is_silence(audio_data: np.ndarray, threshold: float = 0.01) -> bool:
        """
        Check if audio is silence based on RMS threshold.

        Args:
            audio_data: Audio data as numpy array
            threshold: RMS threshold for silence detection

        Returns:
            True if audio is below threshold
        """
        rms = AudioProcessor.calculate_rms(audio_data)
        return rms < threshold


# Singleton instance
audio_processor = AudioProcessor()
