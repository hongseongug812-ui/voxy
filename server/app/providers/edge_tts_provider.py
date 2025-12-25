"""
Edge TTS Provider
Uses Microsoft Edge TTS for free text-to-speech synthesis.
"""
import asyncio
import io
import logging
from typing import AsyncGenerator
from .base import TTSProvider, TTSResult

logger = logging.getLogger(__name__)

# Voice mapping for different languages
# Edge TTS voices: https://github.com/rany2/edge-tts
VOICE_MAP = {
    "ko": "ko-KR-SunHiNeural",      # Korean female
    "en": "en-US-JennyNeural",       # English US female
    "ja": "ja-JP-NanamiNeural",      # Japanese female
    "zh": "zh-CN-XiaoxiaoNeural",    # Chinese female
    "es": "es-ES-ElviraNeural",      # Spanish female
    "fr": "fr-FR-DeniseNeural",      # French female
    "de": "de-DE-KatjaNeural",       # German female
}

# Alternative male voices
VOICE_MAP_MALE = {
    "ko": "ko-KR-InJoonNeural",
    "en": "en-US-GuyNeural",
    "ja": "ja-JP-KeitaNeural",
    "zh": "zh-CN-YunxiNeural",
    "es": "es-ES-AlvaroNeural",
    "fr": "fr-FR-HenriNeural",
    "de": "de-DE-ConradNeural",
}


class EdgeTTSProvider(TTSProvider):
    """
    Text-to-Speech provider using Microsoft Edge TTS (free).
    """
    
    def __init__(self, use_male_voice: bool = False):
        self.voice_map = VOICE_MAP_MALE if use_male_voice else VOICE_MAP
        self._sample_rate = 16000  # Edge TTS outputs at various rates, we'll resample
    
    def _get_voice(self, language: str) -> str:
        """Get the voice for the given language."""
        return self.voice_map.get(language, self.voice_map.get("en", "en-US-JennyNeural"))
    
    async def synthesize(
        self, 
        text: str, 
        language: str = "en",
        voice: str = None,
        speed: float = 1.0
    ) -> TTSResult:
        """Synthesize speech from text."""
        if not text or not text.strip():
            return TTSResult(
                audio_data=b"",
                sample_rate=self._sample_rate,
                format="pcm_s16le"
            )
        
        try:
            import edge_tts
            
            # Use provided voice or get default for language
            selected_voice = voice if voice else self._get_voice(language)
            
            # Convert speed to Edge TTS rate format (+/-XX%)
            rate = f"{int((speed - 1.0) * 100):+d}%"
            
            logger.info(f"Synthesizing: '{text}' with voice={selected_voice}, rate={rate}")
            
            # Create communicate object
            communicate = edge_tts.Communicate(text, selected_voice, rate=rate)
            
            # Collect audio chunks
            audio_chunks = []
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_chunks.append(chunk["data"])
            
            # Combine all chunks (MP3 format)
            mp3_data = b"".join(audio_chunks)
            
            if not mp3_data:
                logger.warning("No audio data received from Edge TTS")
                return TTSResult(audio_data=b"", sample_rate=24000, audio_format="mp3")
            
            logger.info(f"TTS synthesis complete: {len(mp3_data)} bytes (MP3)")
            
            # Return MP3 directly - browser can decode it
            return TTSResult(
                audio_data=mp3_data,
                sample_rate=24000,  # Edge TTS MP3 sample rate
                audio_format="mp3"
            )
            
        except Exception as e:
            logger.error(f"Edge TTS synthesis error: {e}")
            return TTSResult(audio_data=b"", sample_rate=24000, audio_format="mp3")
    
    async def _convert_mp3_to_pcm(self, mp3_data: bytes) -> bytes:
        """Convert MP3 audio to PCM 16-bit format."""
        try:
            # Try using pydub if available
            from pydub import AudioSegment
            
            audio = AudioSegment.from_mp3(io.BytesIO(mp3_data))
            audio = audio.set_frame_rate(self._sample_rate)
            audio = audio.set_channels(1)
            audio = audio.set_sample_width(2)  # 16-bit
            
            return audio.raw_data
            
        except ImportError:
            # Fallback: return MP3 data and let client handle it
            logger.warning("pydub not installed, returning MP3 data directly")
            return mp3_data
        except Exception as e:
            logger.error(f"Audio conversion error: {e}")
            return b""
    
    async def synthesize_stream(
        self, 
        text: str, 
        language: str = "en",
        speed: float = 1.0
    ) -> AsyncGenerator[TTSResult, None]:
        """Stream TTS synthesis."""
        result = await self.synthesize(text, language, speed)
        yield result
