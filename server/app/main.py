"""
FastAPI Application Entry Point v2.1
With structured logging setup.
"""
import uuid
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from .websocket_handler import handle_websocket_stream
from .config import get_settings
from .logging_config import setup_logging
import logging

# Setup structured logging
setup_logging()
logger = logging.getLogger("main")

# Create FastAPI app
app = FastAPI(
    title="Voxy - Real-time Voice Translation",
    description="WebSocket-based real-time voice translation server (Protocol v2.1)",
    version="2.1.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Log startup info."""
    settings = get_settings()
    logger.info("=" * 60)
    logger.info("Voxy Server v2.1 Starting")
    logger.info(f"STT Provider: {settings.stt_provider}")
    logger.info(f"Translate Provider: {settings.translate_provider}")
    logger.info(f"TTS Provider: {settings.tts_provider}")
    logger.info("=" * 60)


@app.get("/")
async def root():
    """Health check endpoint."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": "Voxy Voice Translation",
        "version": "2.1.0",
        "providers": {
            "stt": settings.stt_provider,
            "translate": settings.translate_provider,
            "tts": settings.tts_provider
        }
    }


@app.get("/health")
async def health():
    """Health check for monitoring."""
    return {"status": "healthy"}


@app.websocket("/ws/stream")
async def websocket_stream(websocket: WebSocket):
    """WebSocket endpoint for real-time voice translation (Protocol v2.1)."""
    client_id = str(uuid.uuid4())
    await handle_websocket_stream(websocket, client_id)


@app.websocket("/ws/stream/{client_id}")
async def websocket_stream_with_id(websocket: WebSocket, client_id: str):
    """WebSocket endpoint with custom client ID for reconnection."""
    await handle_websocket_stream(websocket, client_id)


# Legacy endpoint
@app.websocket("/ws/translate")
async def websocket_translate(websocket: WebSocket):
    """Legacy WebSocket endpoint - redirects to v2 handler."""
    client_id = str(uuid.uuid4())
    await handle_websocket_stream(websocket, client_id)
