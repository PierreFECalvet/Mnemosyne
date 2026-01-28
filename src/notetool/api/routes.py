""" HTTP routes for the API."""

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from ..config import settings
from ..services.llm_service import llm_service
from ..services.stt_service import stt_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    llm_available = await llm_service.check_connection()

    return {
        "status": "healthy",
        "services": {
            "stt": {
                "model": settings.whisper_model,
                "loaded": stt_service.is_loaded,
            },
            "llm": {
                "url": settings.lm_studio_url,
                "available": llm_available,
            },
        },
    }


@router.post("/api/load-model")
async def load_model():
    """Load the Whisper model."""
    try:
        stt_service.load_model()
        return {"status": "success", "message": "Model loaded"}
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/unload-model")
async def unload_model():
    """Unload the Whisper model to free memory."""
    stt_service.unload_model()
    return {"status": "success", "message": "Model unloaded"}


@router.get("/api/settings")
async def get_settings():
    """Get current application settings."""
    return {
        "whisper_model": settings.whisper_model,
        "whisper_language": settings.whisper_language,
        "lm_studio_url": settings.lm_studio_url,
        "sample_rate": settings.sample_rate,
        "chunk_duration_ms": settings.chunk_duration_ms,
    }
