"""
Base Provider Interfaces (Abstract Classes) v2
Supports streaming with partial/final results.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncGenerator, Optional


@dataclass
class STTResult:
    """Speech-to-Text result."""
    text: str
    confidence: float = 1.0
    language: str = ""
    is_final: bool = False


@dataclass
class TranslateResult:
    """Translation result."""
    original_text: str
    translated_text: str
    source_language: str
    target_language: str
    is_final: bool = False


@dataclass
class TTSResult:
    """Text-to-Speech result."""
    audio_data: bytes
    audio_format: str = "pcm_s16le"
    sample_rate: int = 16000


class STTProvider(ABC):
    """Abstract base class for Speech-to-Text providers."""
    
    @abstractmethod
    async def transcribe(self, audio_data: bytes, language: str = "ko") -> STTResult:
        """Batch transcription."""
        pass
    
    @abstractmethod
    async def transcribe_stream(
        self, 
        audio_chunk: bytes, 
        language: str = "ko"
    ) -> AsyncGenerator[STTResult, None]:
        """
        Stream transcription - yields partial and final results.
        """
        pass


class TranslateProvider(ABC):
    """Abstract base class for Translation providers."""
    
    @abstractmethod
    async def translate(
        self, 
        text: str, 
        source_language: str, 
        target_language: str
    ) -> TranslateResult:
        """Batch translation."""
        pass
    
    @abstractmethod
    async def translate_stream(
        self, 
        text: str, 
        source_language: str, 
        target_language: str
    ) -> AsyncGenerator[TranslateResult, None]:
        """Stream translation - yields partial and final results."""
        pass


class TTSProvider(ABC):
    """Abstract base class for Text-to-Speech providers."""
    
    @abstractmethod
    async def synthesize(
        self, 
        text: str, 
        language: str = "en",
        voice: Optional[str] = None,
        speed: float = 1.0
    ) -> TTSResult:
        """Synthesize text to speech audio."""
        pass
