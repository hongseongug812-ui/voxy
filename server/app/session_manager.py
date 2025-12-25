"""
Session Manager
Handles WebSocket session state and lifecycle.
"""
import asyncio
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class SessionState(Enum):
    """Session state enum."""
    READY = "ready"
    LISTENING = "listening"
    PROCESSING = "processing"
    PAUSED = "paused"
    STOPPED = "stopped"


@dataclass
class SessionConfig:
    """Session configuration from client."""
    session_id: str
    input_lang: str = "ko"
    output_lang: str = "en"
    tts_voice: Optional[str] = None
    tts_speed: float = 1.0
    mode: str = "realtime"


@dataclass
class Session:
    """Represents a WebSocket session."""
    session_id: str
    config: Optional[SessionConfig] = None
    state: SessionState = SessionState.READY
    last_seq: int = -1
    created_at: float = field(default_factory=time.time)
    last_activity: float = field(default_factory=time.time)
    
    def update_activity(self):
        """Update last activity timestamp."""
        self.last_activity = time.time()
    
    def validate_seq(self, seq: int) -> bool:
        """Validate sequence number (should be monotonically increasing)."""
        if seq <= self.last_seq:
            logger.warning(f"Out of order seq: got {seq}, expected > {self.last_seq}")
            return False
        self.last_seq = seq
        return True


class SessionManager:
    """Manages all active sessions."""
    
    def __init__(self):
        self._sessions: dict[str, Session] = {}
        self._lock = asyncio.Lock()
    
    async def create_session(self, session_id: str) -> Session:
        """Create a new session."""
        async with self._lock:
            if session_id in self._sessions:
                logger.warning(f"Session {session_id} already exists, reusing")
                return self._sessions[session_id]
            
            session = Session(session_id=session_id)
            self._sessions[session_id] = session
            logger.info(f"Created session: {session_id}")
            return session
    
    async def get_session(self, session_id: str) -> Optional[Session]:
        """Get session by ID."""
        return self._sessions.get(session_id)
    
    async def configure_session(self, session_id: str, config: SessionConfig) -> Optional[Session]:
        """Configure a session."""
        session = self._sessions.get(session_id)
        if session:
            session.config = config
            session.state = SessionState.READY
            session.update_activity()
            logger.info(f"Configured session {session_id}: {config.input_lang} -> {config.output_lang}")
        return session
    
    async def set_state(self, session_id: str, state: SessionState) -> Optional[Session]:
        """Set session state."""
        session = self._sessions.get(session_id)
        if session:
            old_state = session.state
            session.state = state
            session.update_activity()
            logger.info(f"Session {session_id} state: {old_state.value} -> {state.value}")
        return session
    
    async def remove_session(self, session_id: str):
        """Remove a session."""
        async with self._lock:
            if session_id in self._sessions:
                del self._sessions[session_id]
                logger.info(f"Removed session: {session_id}")
    
    async def cleanup_stale_sessions(self, max_age_seconds: int = 3600):
        """Remove sessions older than max_age_seconds."""
        current_time = time.time()
        stale_ids = [
            sid for sid, session in self._sessions.items()
            if current_time - session.last_activity > max_age_seconds
        ]
        for sid in stale_ids:
            await self.remove_session(sid)
        if stale_ids:
            logger.info(f"Cleaned up {len(stale_ids)} stale sessions")


# Global session manager instance
session_manager = SessionManager()
