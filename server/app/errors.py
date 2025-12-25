"""
Error Codes and Constants
Standardized error codes for WebSocket communication.
"""
from enum import Enum
from dataclasses import dataclass


class ErrorCode(Enum):
    """Standardized error codes."""
    # WebSocket errors (WS_*)
    WS_BAD_MESSAGE = "WS_BAD_MESSAGE"           # Invalid JSON or malformed message
    WS_NO_CONFIG = "WS_NO_CONFIG"               # Session not configured
    WS_INVALID_SESSION = "WS_INVALID_SESSION"   # Invalid or missing session_id
    WS_SESSION_STOPPED = "WS_SESSION_STOPPED"   # Session already stopped
    WS_UNKNOWN_TYPE = "WS_UNKNOWN_TYPE"         # Unknown message type
    WS_SEQ_ERROR = "WS_SEQ_ERROR"               # Sequence number out of order
    
    # Audio errors (AUDIO_*)
    AUDIO_FORMAT_UNSUPPORTED = "AUDIO_FORMAT_UNSUPPORTED"  # Unsupported audio format
    AUDIO_DECODE_FAILED = "AUDIO_DECODE_FAILED"            # Failed to decode audio
    AUDIO_TOO_SHORT = "AUDIO_TOO_SHORT"                    # Audio chunk too short
    
    # Provider errors (PROVIDER_*)
    PROVIDER_STT_FAIL = "PROVIDER_STT_FAIL"           # STT provider failure
    PROVIDER_TRANSLATE_FAIL = "PROVIDER_TRANSLATE_FAIL"  # Translation failure
    PROVIDER_TTS_FAIL = "PROVIDER_TTS_FAIL"           # TTS provider failure
    PROVIDER_TIMEOUT = "PROVIDER_TIMEOUT"             # Provider timeout
    
    # Rate limiting
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"       # Too many requests
    
    # Internal errors
    INTERNAL_ERROR = "INTERNAL_ERROR"                 # Unknown internal error


class SessionState(Enum):
    """Session states for status events."""
    CONNECTING = "connecting"      # WebSocket connecting
    READY = "ready"               # Configured, ready to receive audio
    STREAMING = "streaming"       # Actively processing audio
    PAUSED = "paused"            # Paused by client
    RECONNECTING = "reconnecting" # Attempting to reconnect
    STOPPED = "stopped"           # Session ended


# Supported audio formats
SUPPORTED_AUDIO_FORMATS = {"pcm_s16le", "opus", "wav"}

# Supported languages (auto = auto-detect)
SUPPORTED_LANGUAGES = {"auto", "ko", "en", "ja", "zh", "es", "fr", "de"}


@dataclass
class ErrorResponse:
    """Error response structure."""
    code: str
    message: str
    
    def to_dict(self) -> dict:
        return {"type": "error", "code": self.code, "message": self.message}


def make_error(code: ErrorCode, message: str = "") -> ErrorResponse:
    """Create an error response."""
    default_messages = {
        ErrorCode.WS_BAD_MESSAGE: "Invalid or malformed message",
        ErrorCode.WS_NO_CONFIG: "Session not configured. Send config first.",
        ErrorCode.WS_INVALID_SESSION: "Invalid or missing session_id",
        ErrorCode.WS_SESSION_STOPPED: "Session has been stopped",
        ErrorCode.WS_UNKNOWN_TYPE: "Unknown message type",
        ErrorCode.WS_SEQ_ERROR: "Sequence number out of order",
        ErrorCode.AUDIO_FORMAT_UNSUPPORTED: "Unsupported audio format",
        ErrorCode.AUDIO_DECODE_FAILED: "Failed to decode audio data",
        ErrorCode.AUDIO_TOO_SHORT: "Audio chunk too short to process",
        ErrorCode.PROVIDER_STT_FAIL: "Speech recognition failed",
        ErrorCode.PROVIDER_TRANSLATE_FAIL: "Translation failed",
        ErrorCode.PROVIDER_TTS_FAIL: "Text-to-speech synthesis failed",
        ErrorCode.PROVIDER_TIMEOUT: "Provider timed out",
        ErrorCode.RATE_LIMIT_EXCEEDED: "Rate limit exceeded",
        ErrorCode.INTERNAL_ERROR: "Internal server error",
    }
    
    final_message = message if message else default_messages.get(code, "Unknown error")
    return ErrorResponse(code=code.value, message=final_message)
