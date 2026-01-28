""" Speech-to-Text service using Whisper."""

import logging
from pathlib import Path
from typing import Optional

import numpy as np

from ..config import settings

logger = logging.getLogger(__name__)


class STTService:
    """Service for speech-to-text transcription using Whisper."""

    def __init__(self):
        self._model = None
        self._model_name = settings.whisper_model
        self._language = settings.whisper_language

    @property
    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._model is not None

    def load_model(self) -> None:
        """Load the Whisper model."""
        if self._model is not None:
            logger.info("Model already loaded")
            return

        logger.info(f"Loading Whisper model: {self._model_name}")
        try:
            from pywhispercpp.model import Model

            self._model = Model(self._model_name, print_progress=False)
            logger.info(f"Whisper model '{self._model_name}' loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            raise RuntimeError(f"Failed to load Whisper model: {e}") from e

    def unload_model(self) -> None:
        """Unload the model to free memory."""
        if self._model is not None:
            self._model = None
            logger.info("Whisper model unloaded")

    def transcribe(
        self,
        audio_data: np.ndarray,
        language: Optional[str] = None,
    ) -> str:
        """
        Transcribe audio data to text.

        Args:
            audio_data: Audio samples as float32 numpy array (mono, 16kHz)
            language: Language code (default: from settings)

        Returns:
            Transcribed text
        """
        if self._model is None:
            self.load_model()

        lang = language or self._language

        # Ensure audio is float32 and normalized
        if audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)

        # Normalize if needed
        max_val = np.abs(audio_data).max()
        if max_val > 1.0:
            audio_data = audio_data / max_val

        try:
            # Transcribe with pywhispercpp
            segments = self._model.transcribe(
                audio_data,
                language=lang,
            )

            # Combine all segments
            text = " ".join(segment.text.strip() for segment in segments)
            return text.strip()

        except Exception as e:
            logger.error(f"Transcription error: {e}")
            raise RuntimeError(f"Transcription failed: {e}") from e

    def transcribe_file(self, file_path: Path, language: Optional[str] = None) -> str:
        """
        Transcribe an audio file.

        Args:
            file_path: Path to audio file
            language: Language code (default: from settings)

        Returns:
            Transcribed text
        """
        if self._model is None:
            self.load_model()

        lang = language or self._language

        try:
            segments = self._model.transcribe(
                str(file_path),
                language=lang,
            )

            text = " ".join(segment.text.strip() for segment in segments)
            return text.strip()

        except Exception as e:
            logger.error(f"File transcription error: {e}")
            raise RuntimeError(f"File transcription failed: {e}") from e


# Singleton instance
stt_service = STTService()
