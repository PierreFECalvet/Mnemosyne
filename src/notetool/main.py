""" Main application entry point."""

import logging
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .api.routes import router
from .api.websocket import websocket_endpoint
from .config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="NoteTool",
    description="Outil de prise de notes Speech-to-Text avec assistance LLM",
    version="0.1.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router)

# WebSocket endpoint
app.websocket("/ws")(websocket_endpoint)

# Determine static files path
# Try multiple locations for static files
possible_static_paths = [
    Path(__file__).parent.parent.parent.parent / "static",  # Development
    Path(__file__).parent.parent / "static",  # Alternative
    Path.cwd() / "static",  # Current directory
]

static_path = None
for path in possible_static_paths:
    if path.exists():
        static_path = path
        break

if static_path:
    # Mount static files
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

    @app.get("/")
    async def serve_index():
        """Serve the main HTML page."""
        index_path = static_path / "index.html"
        if index_path.exists():
            return FileResponse(str(index_path))
        return {"error": "index.html not found"}

else:
    logger.warning("Static files directory not found")

    @app.get("/")
    async def no_static():
        return {"error": "Static files not configured", "message": "Please ensure the 'static' directory exists"}


def main():
    """Run the application."""
    logger.info(f"Starting NoteTool server on {settings.host}:{settings.port}")
    logger.info(f"LM Studio URL: {settings.lm_studio_url}")
    logger.info(f"Whisper model: {settings.whisper_model}")

    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
    )


if __name__ == "__main__":
    main()
