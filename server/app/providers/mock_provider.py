"""
Mock Provider Implementation v2.2
Lower energy threshold and more logging for debugging.
"""
import asyncio
import math
import random
import struct
import time
import logging
from typing import AsyncGenerator
from .base import (
    STTProvider, TranslateProvider, TTSProvider,
    STTResult, TranslateResult, TTSResult
)

logger = logging.getLogger(__name__)


class MockSTTProvider(STTProvider):
    """
    Mock Speech-to-Text provider with audio energy detection.
    """
    
    def __init__(self):
        self._chunk_count = 0
        self._speech_chunks = 0
        self._silence_chunks = 0
        self._current_text = ""
        self._is_speaking = False
        self._phrases = [
            "안녕하세요",
            "오늘 날씨가 좋네요",
            "회의는 몇 시에 시작하나요",
            "감사합니다",
            "잘 부탁드립니다",
            "이것은 테스트입니다",
        ]
        # Lower threshold to be more sensitive
        self._energy_threshold = 100
    
    def _calculate_audio_energy(self, audio_data: bytes) -> float:
        """Calculate RMS energy of audio data."""
        if len(audio_data) < 2:
            return 0
        
        try:
            num_samples = len(audio_data) // 2
            samples = struct.unpack(f'<{num_samples}h', audio_data[:num_samples * 2])
            sum_squares = sum(s * s for s in samples)
            rms = math.sqrt(sum_squares / num_samples) if num_samples > 0 else 0
            return rms
        except Exception as e:
            logger.error(f"Error calculating audio energy: {e}")
            return 0
    
    async def transcribe(self, audio_data: bytes, language: str = "ko") -> STTResult:
        """Single transcription (batch mode)."""
        await asyncio.sleep(0.1)
        text = random.choice(self._phrases)
        return STTResult(
            text=text,
            confidence=random.uniform(0.85, 0.99),
            language=language,
            is_final=True
        )
    
    async def transcribe_stream(
        self, 
        audio_chunk: bytes, 
        language: str = "ko"
    ) -> AsyncGenerator[STTResult, None]:
        """Stream transcription with voice activity detection."""
        self._chunk_count += 1
        
        # Calculate audio energy
        energy = self._calculate_audio_energy(audio_chunk)
        has_speech = energy > self._energy_threshold
        
        # Log every 5th chunk to see activity
        if self._chunk_count % 5 == 0:
            print(f"[AUDIO] Chunk #{self._chunk_count}: energy={energy:.0f} (threshold={self._energy_threshold}), speech={has_speech}, speaking={self._is_speaking}")
        
        if has_speech:
            self._silence_chunks = 0
            self._speech_chunks += 1
            
            # Start of speech
            if not self._is_speaking:
                self._is_speaking = True
                self._current_text = random.choice(self._phrases)
                logger.info(f"🎤 Speech STARTED! Selected phrase: {self._current_text}")
            
            # Generate partial after a few speech chunks
            if self._speech_chunks >= 3 and self._speech_chunks % 4 == 0:
                partial_len = min(len(self._current_text), (self._speech_chunks // 3) * 3)
                partial_text = self._current_text[:partial_len]
                logger.info(f"📝 Sending partial: {partial_text}")
                yield STTResult(
                    text=f"(mock) {partial_text}",
                    confidence=0.7,
                    language=language,
                    is_final=False
                )
        else:
            self._silence_chunks += 1
            
            # End of speech after some silence (3 chunks = ~0.5 seconds)
            if self._is_speaking and self._silence_chunks >= 3:
                logger.info(f"🔇 Speech ENDED! Final phrase: {self._current_text}")
                self._is_speaking = False
                final_text = self._current_text
                self._current_text = ""
                self._speech_chunks = 0
                self._silence_chunks = 0
                
                yield STTResult(
                    text=f"(mock) {final_text}",
                    confidence=0.95,
                    language=language,
                    is_final=True
                )


class MockTranslateProvider(TranslateProvider):
    """Mock Translation provider."""
    
    _translations = {
        "(mock) 안녕하세요": "Hello",
        "(mock) 오늘 날씨가 좋네요": "The weather is nice today",
        "(mock) 회의는 몇 시에 시작하나요": "What time does the meeting start",
        "(mock) 감사합니다": "Thank you",
        "(mock) 잘 부탁드립니다": "Nice to meet you",
        "(mock) 이것은 테스트입니다": "This is a test",
    }
    
    async def translate(
        self, 
        text: str, 
        source_language: str, 
        target_language: str
    ) -> TranslateResult:
        await asyncio.sleep(0.05)
        translated = self._translations.get(text, f"[{source_language.upper()}->{target_language.upper()}] {text}")
        return TranslateResult(
            original_text=text,
            translated_text=translated,
            source_language=source_language,
            target_language=target_language,
            is_final=True
        )
    
    async def translate_stream(
        self, 
        text: str, 
        source_language: str, 
        target_language: str
    ) -> AsyncGenerator[TranslateResult, None]:
        translated = self._translations.get(text, f"[{source_language.upper()}->{target_language.upper()}] {text}")
        
        partial_len = len(translated) // 2
        if partial_len > 0:
            await asyncio.sleep(0.03)
            yield TranslateResult(
                original_text=text,
                translated_text=translated[:partial_len],
                source_language=source_language,
                target_language=target_language,
                is_final=False
            )
        
        await asyncio.sleep(0.03)
        yield TranslateResult(
            original_text=text,
            translated_text=translated,
            source_language=source_language,
            target_language=target_language,
            is_final=True
        )


class MockTTSProvider(TTSProvider):
    """Mock Text-to-Speech provider."""
    
    async def synthesize(
        self, 
        text: str, 
        language: str = "en",
        voice: str | None = None,
        speed: float = 1.0
    ) -> TTSResult:
        await asyncio.sleep(0.05)
        
        sample_rate = 16000
        duration = min(0.5 + len(text) * 0.05, 2.0)
        duration = duration / speed
        
        audio_data = self._generate_sine_wave(
            frequency=440,
            duration=duration,
            sample_rate=sample_rate
        )
        
        return TTSResult(
            audio_data=audio_data,
            audio_format="pcm_s16le",
            sample_rate=sample_rate
        )
    
    def _generate_sine_wave(
        self, 
        frequency: float, 
        duration: float, 
        sample_rate: int,
        amplitude: float = 0.3
    ) -> bytes:
        num_samples = int(sample_rate * duration)
        audio_data = bytearray()
        
        for i in range(num_samples):
            t = i / sample_rate
            fade = min(i / 1000, (num_samples - i) / 1000, 1.0)
            value = amplitude * fade * math.sin(2 * math.pi * frequency * t)
            sample = int(value * 32767)
            audio_data.extend(struct.pack('<h', sample))
        
        return bytes(audio_data)
