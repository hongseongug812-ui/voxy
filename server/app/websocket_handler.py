"""
WebSocket Handler v2.1 - With latency logging and standardized error codes
"""
import json
import base64
import time
import logging
from fastapi import WebSocket, WebSocketDisconnect
from .session_manager import session_manager, SessionConfig, Session
from .errors import (
    ErrorCode, SessionState, make_error,
    SUPPORTED_AUDIO_FORMATS, SUPPORTED_LANGUAGES
)
from .logging_config import LatencyLogger, metrics
from .providers import get_stt_provider, get_translate_provider, get_tts_provider

logger = logging.getLogger("websocket")


class WebSocketHandler:
    """Handles WebSocket messages with latency tracking and standardized errors."""
    
    def __init__(self, websocket: WebSocket, client_id: str):
        self.websocket = websocket
        self.client_id = client_id
        self.session: Session | None = None
        self.stt = get_stt_provider()
        self.translate = get_translate_provider()
        self.tts = get_tts_provider()
        self.latency = LatencyLogger(logger)
    
    async def send_message(self, msg_type: str, **kwargs):
        """Send a message to the client."""
        message = {"type": msg_type, **kwargs}
        await self.websocket.send_json(message)
        logger.debug(f"[{self.client_id[:8]}] → {msg_type}")
    
    async def send_status(self, state: SessionState, message: str = ""):
        """Send status message."""
        await self.send_message("status", state=state.value, message=message)
        logger.info(f"[{self.client_id[:8]}] Status: {state.value} - {message}")
    
    async def send_error(self, code: ErrorCode, message: str = ""):
        """Send standardized error message."""
        error = make_error(code, message)
        await self.websocket.send_json(error.to_dict())
        logger.warning(f"[{self.client_id[:8]}] Error: {code.value} - {error.message}")
        metrics.increment(f"error.{code.value}")
    
    def get_timestamp(self) -> int:
        """Get current timestamp in milliseconds."""
        return int(time.time() * 1000)
    
    async def handle_config(self, data: dict):
        """Handle config message."""
        try:
            session_id = data.get("session_id")
            if not session_id:
                await self.send_error(ErrorCode.WS_INVALID_SESSION, "Missing session_id")
                return
            
            # Validate languages
            input_lang = data.get("input_lang", "ko")
            output_lang = data.get("output_lang", "en")
            
            if input_lang not in SUPPORTED_LANGUAGES:
                await self.send_error(ErrorCode.WS_BAD_MESSAGE, f"Unsupported input_lang: {input_lang}")
                return
            if output_lang not in SUPPORTED_LANGUAGES:
                await self.send_error(ErrorCode.WS_BAD_MESSAGE, f"Unsupported output_lang: {output_lang}")
                return
            
            # Create session
            self.session = await session_manager.create_session(session_id)
            self.latency.session_id = session_id
            
            # Configure session
            config = SessionConfig(
                session_id=session_id,
                input_lang=input_lang,
                output_lang=output_lang,
                tts_voice=data.get("tts_voice"),
                tts_speed=data.get("tts_speed", 1.0),
                mode=data.get("mode", "realtime")
            )
            await session_manager.configure_session(session_id, config)
            
            await self.send_status(SessionState.READY, "Session configured")
            metrics.increment("sessions.configured")
            
        except Exception as e:
            logger.exception(f"Config error: {e}")
            await self.send_error(ErrorCode.INTERNAL_ERROR, str(e))
    
    async def handle_audio_chunk(self, data: dict):
        """Handle audio_chunk message with latency tracking."""
        self.latency.start()
        
        # Validation
        if not self.session or not self.session.config:
            await self.send_error(ErrorCode.WS_NO_CONFIG)
            return
        
        session_id = data.get("session_id")
        if session_id != self.session.session_id:
            await self.send_error(ErrorCode.WS_INVALID_SESSION)
            return
        
        # Check state
        from .session_manager import SessionState as MgrState
        if self.session.state == MgrState.PAUSED:
            return
        if self.session.state == MgrState.STOPPED:
            await self.send_error(ErrorCode.WS_SESSION_STOPPED)
            return
        
        # Validate audio format
        audio_format = data.get("format", "pcm_s16le")
        if audio_format not in SUPPORTED_AUDIO_FORMATS:
            await self.send_error(ErrorCode.AUDIO_FORMAT_UNSUPPORTED, f"Unsupported format: {audio_format}")
            return
        
        self.latency.mark("validate")
        
        # Update state to streaming
        if self.session.state == MgrState.READY:
            await session_manager.set_state(self.session.session_id, MgrState.LISTENING)
            await self.send_status(SessionState.STREAMING, "Processing audio")
        
        try:
            # Decode audio
            audio_base64 = data.get("data_base64", "")
            try:
                audio_data = base64.b64decode(audio_base64) if audio_base64 else b""
            except Exception:
                await self.send_error(ErrorCode.AUDIO_DECODE_FAILED)
                return
            
            if len(audio_data) < 100:  # Minimum audio size
                return  # Silently ignore tiny chunks
            
            self.latency.mark("decode")
            
            # Process through STT
            input_lang = self.session.config.input_lang
            output_lang = self.session.config.output_lang
            
            async for stt_result in self.stt.transcribe_stream(audio_data, input_lang):
                self.latency.mark("stt")
                ts = self.get_timestamp()
                
                if stt_result.is_final:
                    await self.send_message("stt_final", text=stt_result.text, ts_ms=ts)
                    await self._process_translation(stt_result.text, input_lang, output_lang)
                else:
                    await self.send_message("stt_partial", text=stt_result.text, ts_ms=ts)
            
            self.latency.mark("total")
            self.latency.log_summary("audio_chunk")
            metrics.increment("audio_chunks.processed")
            
        except Exception as e:
            logger.exception(f"Audio processing error: {e}")
            await self.send_error(ErrorCode.PROVIDER_STT_FAIL, str(e))
    
    async def _process_translation(self, text: str, input_lang: str, output_lang: str):
        """Process translation and TTS."""
        try:
            async for trans_result in self.translate.translate_stream(text, input_lang, output_lang):
                self.latency.mark("translate")
                ts = self.get_timestamp()
                
                if trans_result.is_final:
                    await self.send_message("trans_final", text=trans_result.translated_text, ts_ms=ts)
                    await self._process_tts(trans_result.translated_text, output_lang)
                else:
                    await self.send_message("trans_partial", text=trans_result.translated_text, ts_ms=ts)
                    
        except Exception as e:
            logger.exception(f"Translation error: {e}")
            await self.send_error(ErrorCode.PROVIDER_TRANSLATE_FAIL, str(e))
    
    async def _process_tts(self, text: str, language: str):
        """Generate and send TTS audio."""
        try:
            tts_voice = self.session.config.tts_voice if self.session.config else None
            tts_speed = self.session.config.tts_speed if self.session.config else 1.0
            
            tts_result = await self.tts.synthesize(text, language, tts_voice, tts_speed)
            self.latency.mark("tts")
            
            audio_base64 = base64.b64encode(tts_result.audio_data).decode('utf-8')
            ts = self.get_timestamp()
            
            await self.send_message(
                "tts_audio",
                audio_format=tts_result.audio_format,
                sample_rate=tts_result.sample_rate,
                data_base64=audio_base64,
                ts_ms=ts
            )
            
        except Exception as e:
            logger.exception(f"TTS error: {e}")
            await self.send_error(ErrorCode.PROVIDER_TTS_FAIL, str(e))
    
    async def handle_pause(self, data: dict):
        """Handle pause message."""
        if not self.session:
            await self.send_error(ErrorCode.WS_NO_CONFIG)
            return
        
        from .session_manager import SessionState as MgrState
        await session_manager.set_state(self.session.session_id, MgrState.PAUSED)
        await self.send_status(SessionState.PAUSED, "Session paused")
    
    async def handle_resume(self, data: dict):
        """Handle resume message."""
        if not self.session:
            await self.send_error(ErrorCode.WS_NO_CONFIG)
            return
        
        from .session_manager import SessionState as MgrState
        await session_manager.set_state(self.session.session_id, MgrState.LISTENING)
        await self.send_status(SessionState.STREAMING, "Session resumed")
    
    async def handle_stop(self, data: dict):
        """Handle stop message."""
        if not self.session:
            await self.send_error(ErrorCode.WS_NO_CONFIG)
            return
        
        from .session_manager import SessionState as MgrState
        await session_manager.set_state(self.session.session_id, MgrState.STOPPED)
        await self.send_status(SessionState.STOPPED, "Session stopped")
        await session_manager.remove_session(self.session.session_id)
        self.session = None
    
    async def handle_message(self, message: str):
        """Route message to appropriate handler."""
        try:
            data = json.loads(message)
        except json.JSONDecodeError as e:
            await self.send_error(ErrorCode.WS_BAD_MESSAGE, f"Invalid JSON: {e}")
            return
        
        msg_type = data.get("type")
        if not msg_type:
            await self.send_error(ErrorCode.WS_BAD_MESSAGE, "Missing 'type' field")
            return
        
        handlers = {
            "config": self.handle_config,
            "audio_chunk": self.handle_audio_chunk,
            "pause": self.handle_pause,
            "resume": self.handle_resume,
            "stop": self.handle_stop,
        }
        
        handler = handlers.get(msg_type)
        if handler:
            await handler(data)
        else:
            await self.send_error(ErrorCode.WS_UNKNOWN_TYPE, f"Unknown type: {msg_type}")


async def handle_websocket_stream(websocket: WebSocket, client_id: str):
    """Handle WebSocket connection."""
    await websocket.accept()
    logger.info(f"[{client_id[:8]}] Connected")
    metrics.increment("connections.opened")
    
    handler = WebSocketHandler(websocket, client_id)
    
    # Send initial connecting status
    await handler.send_status(SessionState.CONNECTING, "WebSocket connected")
    
    try:
        while True:
            message = await websocket.receive_text()
            await handler.handle_message(message)
            
    except WebSocketDisconnect:
        logger.info(f"[{client_id[:8]}] Disconnected")
        metrics.increment("connections.closed")
        if handler.session:
            await session_manager.remove_session(handler.session.session_id)
    except Exception as e:
        logger.exception(f"[{client_id[:8]}] Error: {e}")
        metrics.increment("connections.error")
        if handler.session:
            await session_manager.remove_session(handler.session.session_id)
