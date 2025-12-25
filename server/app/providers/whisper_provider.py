"""
Whisper STT Provider
Uses faster-whisper for local speech-to-text.
"""
import asyncio
import io
import wave
import tempfile
import os
import logging
from typing import AsyncGenerator
from .base import STTProvider, STTResult

logger = logging.getLogger(__name__)

# Global model instance (lazy loaded)
_whisper_model = None


def get_whisper_model(model_size: str = "base"):
    """Get or create the Whisper model (singleton)."""
    global _whisper_model
    if _whisper_model is None:
        try:
            from faster_whisper import WhisperModel
            logger.info(f"Loading Whisper model: {model_size}")
            # Use CPU by default, change to "cuda" for GPU
            _whisper_model = WhisperModel(
                model_size, 
                device="cpu",  # or "cuda" for GPU
                compute_type="int8"  # Use int8 for faster CPU inference
            )
            logger.info("Whisper model loaded successfully!")
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            raise
    return _whisper_model


class WhisperSTTProvider(STTProvider):
    """
    Speech-to-Text provider using faster-whisper.
    Accumulates audio chunks and transcribes when silence is detected.
    """
    
    def __init__(self, model_size: str = "base"):
        self.model_size = model_size
        self._audio_buffer = bytearray()
        self._chunk_count = 0
        self._energy_threshold = 100
        self._silence_chunks = 0
        self._is_speaking = False
        self._sample_rate = 16000
    
    def _calculate_audio_energy(self, audio_data: bytes) -> float:
        """Calculate RMS energy of audio data."""
        import struct
        import math
        
        if len(audio_data) < 2:
            return 0
        
        try:
            num_samples = len(audio_data) // 2
            samples = struct.unpack(f'<{num_samples}h', audio_data[:num_samples * 2])
            sum_squares = sum(s * s for s in samples)
            rms = math.sqrt(sum_squares / num_samples) if num_samples > 0 else 0
            return rms
        except Exception:
            return 0
    
    def _convert_to_wav(self, pcm_data: bytes) -> bytes:
        """Convert raw PCM to WAV format."""
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(self._sample_rate)
            wav_file.writeframes(pcm_data)
        return buffer.getvalue()
    
    async def _transcribe_audio(self, audio_data: bytes, language: str) -> str:
        """Transcribe audio using Whisper."""
        try:
            model = get_whisper_model(self.model_size)
            
            # Save to temp file (faster-whisper needs a file)
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
                wav_data = self._convert_to_wav(audio_data)
                f.write(wav_data)
                temp_path = f.name
            
            try:
                # Transcribe
                segments, info = model.transcribe(
                    temp_path,
                    language=language if language != "auto" else None,
                    beam_size=5,
                    vad_filter=True  # Filter out silence
                )
                
                # Combine all segments
                text = " ".join([segment.text.strip() for segment in segments])
                return text.strip()
                
            finally:
                # Clean up temp file
                os.unlink(temp_path)
                
        except Exception as e:
            logger.error(f"Whisper transcription error: {e}")
            return ""
    
    async def transcribe(self, audio_data: bytes, language: str = "ko") -> STTResult:
        """Single transcription."""
        text = await self._transcribe_audio(audio_data, language)
        return STTResult(
            text=text,
            confidence=0.9,
            language=language,
            is_final=True
        )
    
    async def transcribe_stream(
        self, 
        audio_chunk: bytes, 
        language: str = "ko"
    ) -> AsyncGenerator[STTResult, None]:
        """
        Stream transcription with voice activity detection.
        Accumulates audio while speaking, transcribes when silence detected.
        """
        self._chunk_count += 1
        
        # Calculate audio energy
        energy = self._calculate_audio_energy(audio_chunk)
        has_speech = energy > self._energy_threshold
        
        # Log every 10 chunks
        if self._chunk_count % 10 == 0:
            print(f"[WHISPER] Chunk #{self._chunk_count}: energy={energy:.0f}, speaking={self._is_speaking}, buffer={len(self._audio_buffer)} bytes")
        
        if has_speech:
            self._silence_chunks = 0
            
            if not self._is_speaking:
                self._is_speaking = True
                self._audio_buffer = bytearray()
                logger.info("🎤 Speech started, recording...")
            
            # Add to buffer
            self._audio_buffer.extend(audio_chunk)
            
        else:
            self._silence_chunks += 1
            
            # End of speech after silence
            if self._is_speaking and self._silence_chunks >= 5:
                self._is_speaking = False
                
                # Only transcribe if we have enough audio (at least 0.5 seconds)
                if len(self._audio_buffer) > self._sample_rate:  # 0.5s of audio
                    logger.info(f"🔇 Speech ended, transcribing {len(self._audio_buffer)} bytes...")
                    
                    # Transcribe the accumulated audio
                    text = await self._transcribe_audio(bytes(self._audio_buffer), language)
                    
                    if text:
                        logger.info(f"📝 Transcribed: {text}")
                        yield STTResult(
                            text=text,
                            confidence=0.9,
                            language=language,
                            is_final=True
                        )
                    else:
                        logger.info("No speech detected in audio")
                
                self._audio_buffer = bytearray()
                self._silence_chunks = 0
