"""
Translation Pipeline
Orchestrates the STT → Translate → TTS flow.
"""
import base64
from dataclasses import dataclass
from .providers import (
    get_stt_provider, 
    get_translate_provider, 
    get_tts_provider,
    STTProvider,
    TranslateProvider,
    TTSProvider
)


@dataclass
class PipelineResult:
    """Result from the translation pipeline."""
    original_text: str
    translated_text: str
    audio_base64: str
    source_language: str
    target_language: str


class TranslationPipeline:
    """
    Orchestrates the STT → Translate → TTS pipeline.
    Stateless per-request processing.
    """
    
    def __init__(
        self,
        stt_provider: STTProvider | None = None,
        translate_provider: TranslateProvider | None = None,
        tts_provider: TTSProvider | None = None
    ):
        self.stt = stt_provider or get_stt_provider()
        self.translate = translate_provider or get_translate_provider()
        self.tts = tts_provider or get_tts_provider()
    
    async def process_audio(
        self,
        audio_data: bytes,
        source_lang: str = "ko",
        target_lang: str = "en"
    ) -> PipelineResult | None:
        """
        Process complete audio data through the pipeline.
        
        Args:
            audio_data: Raw audio bytes
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            PipelineResult or None if no speech detected
        """
        # Step 1: Speech to Text
        stt_result = await self.stt.transcribe(audio_data, source_lang)
        if not stt_result.text:
            return None
        
        # Step 2: Translate
        translate_result = await self.translate.translate(
            stt_result.text,
            source_lang,
            target_lang
        )
        
        # Step 3: Text to Speech
        tts_result = await self.tts.synthesize(
            translate_result.translated_text,
            target_lang
        )
        
        # Encode audio as base64 for transmission
        audio_base64 = base64.b64encode(tts_result.audio_data).decode('utf-8')
        
        return PipelineResult(
            original_text=stt_result.text,
            translated_text=translate_result.translated_text,
            audio_base64=audio_base64,
            source_language=source_lang,
            target_language=target_lang
        )
    
    async def process_audio_stream(
        self,
        audio_chunk: bytes,
        source_lang: str = "ko",
        target_lang: str = "en"
    ) -> PipelineResult | None:
        """
        Process streaming audio chunk.
        Returns result only when a complete speech segment is detected.
        
        Args:
            audio_chunk: Audio chunk bytes
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            PipelineResult when speech segment complete, None otherwise
        """
        # Step 1: Stream to STT
        stt_result = await self.stt.transcribe_stream(audio_chunk, source_lang)
        if stt_result is None or not stt_result.text:
            return None
        
        # Step 2: Translate the detected speech
        translate_result = await self.translate.translate(
            stt_result.text,
            source_lang,
            target_lang
        )
        
        # Step 3: TTS for translated text
        tts_result = await self.tts.synthesize(
            translate_result.translated_text,
            target_lang
        )
        
        audio_base64 = base64.b64encode(tts_result.audio_data).decode('utf-8')
        
        return PipelineResult(
            original_text=stt_result.text,
            translated_text=translate_result.translated_text,
            audio_base64=audio_base64,
            source_language=source_lang,
            target_language=target_lang
        )
