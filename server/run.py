"""
Server Runner Script
"""
import uvicorn
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from app.config import get_settings


def main():
    """Run the server."""
    settings = get_settings()
    
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║           Voxy - Real-time Voice Translation Server          ║
╠══════════════════════════════════════════════════════════════╣
║  Providers:                                                  ║
║    STT:       {settings.stt_provider:<45} ║
║    Translate: {settings.translate_provider:<45} ║
║    TTS:       {settings.tts_provider:<45} ║
╠══════════════════════════════════════════════════════════════╣
║  Server: http://{settings.host}:{settings.port:<37} ║
║  WebSocket: ws://{settings.host}:{settings.port}/ws/translate{" ":<16} ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        log_level="info"
    )


if __name__ == "__main__":
    main()
