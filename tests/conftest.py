"""Pytest configuration and fixtures."""

import pytest
import numpy as np


@pytest.fixture
def sample_audio():
    """Generate sample audio data for testing."""
    # 1 second of audio at 16kHz
    sample_rate = 16000
    duration = 1.0
    t = np.linspace(0, duration, int(sample_rate * duration), dtype=np.float32)
    # Simple sine wave at 440Hz
    audio = np.sin(2 * np.pi * 440 * t).astype(np.float32)
    return audio


@pytest.fixture
def silence_audio():
    """Generate silence audio data for testing."""
    sample_rate = 16000
    duration = 1.0
    return np.zeros(int(sample_rate * duration), dtype=np.float32)


@pytest.fixture
def sample_text():
    """Sample text for testing."""
    return "Bonjour, ceci est un test de transcription."


@pytest.fixture
def sample_text_with_errors():
    """Sample text with errors for testing correction."""
    return "Bonjur, ceci est un tset de transcription."

