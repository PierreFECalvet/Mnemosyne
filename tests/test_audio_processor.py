"""Tests for AudioProcessor. """

import numpy as np
import pytest

from notetool.services.audio_processor import AudioProcessor


class TestAudioProcessor:
    """Tests for AudioProcessor class."""

    def test_init(self):
        """Test AudioProcessor initialization."""
        processor = AudioProcessor()
        assert processor.sample_rate == 16000
        assert processor._buffer == []
        assert processor._buffer_samples == 0

    def test_add_chunk(self):
        """Test adding audio chunks."""
        processor = AudioProcessor()

        # Create 1 second of silence (2 bytes per sample)
        chunk = bytes(16000 * 2)
        processor.add_chunk(chunk)

        assert len(processor._buffer) == 1
        assert processor._buffer_samples == 16000

    def test_get_buffer_duration(self):
        """Test buffer duration calculation."""
        processor = AudioProcessor()

        # Add 0.5 seconds of audio
        chunk = bytes(8000 * 2)
        processor.add_chunk(chunk)

        duration = processor.get_buffer_duration_ms()
        assert duration == 500.0

    def test_clear_buffer(self):
        """Test clearing buffer."""
        processor = AudioProcessor()
        processor.add_chunk(bytes(1000))
        processor.clear_buffer()

        assert processor._buffer == []
        assert processor._buffer_samples == 0

    def test_bytes_to_numpy(self):
        """Test conversion from bytes to numpy array."""
        processor = AudioProcessor()

        # Create simple 16-bit PCM data
        audio_int16 = np.array([0, 16383, -16384, 32767, -32768], dtype=np.int16)
        audio_bytes = audio_int16.tobytes()

        result = processor.bytes_to_numpy(audio_bytes)

        assert result.dtype == np.float32
        assert len(result) == 5
        # Check normalization
        assert -1.0 <= result.min() <= 1.0
        assert -1.0 <= result.max() <= 1.0

    def test_numpy_to_bytes(self):
        """Test conversion from numpy array to bytes."""
        processor = AudioProcessor()

        audio_float = np.array([0.0, 0.5, -0.5, 1.0, -1.0], dtype=np.float32)
        result = processor.numpy_to_bytes(audio_float)

        assert isinstance(result, bytes)
        assert len(result) == len(audio_float) * 2  # 2 bytes per sample

    def test_calculate_rms(self, sample_audio):
        """Test RMS calculation."""
        rms = AudioProcessor.calculate_rms(sample_audio)

        assert isinstance(rms, float)
        assert 0.0 <= rms <= 1.0
        # Sine wave RMS should be around 0.707
        assert 0.6 < rms < 0.8

    def test_is_silence(self, silence_audio, sample_audio):
        """Test silence detection."""
        # Silence should be detected
        assert AudioProcessor.is_silence(silence_audio, threshold=0.01)

        # Non-silence should not be detected as silence
        assert not AudioProcessor.is_silence(sample_audio, threshold=0.01)

    def test_get_audio_data(self):
        """Test getting and clearing buffered audio."""
        processor = AudioProcessor()

        # Add some chunks
        audio = np.array([0.5, -0.5], dtype=np.float32)
        chunk = processor.numpy_to_bytes(audio)
        processor.add_chunk(chunk)
        processor.add_chunk(chunk)

        result = processor.get_audio_data()

        assert result is not None
        assert len(result) == 4  # 2 samples * 2 chunks
        assert processor._buffer == []  # Buffer should be cleared

    def test_get_audio_data_empty(self):
        """Test getting audio from empty buffer."""
        processor = AudioProcessor()
        result = processor.get_audio_data()
        assert result is None
