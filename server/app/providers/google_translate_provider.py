"""
Google Translate Provider
Uses deep-translator library for free translation.
"""
import asyncio
import logging
from typing import AsyncGenerator
from .base import TranslateProvider, TranslateResult

logger = logging.getLogger(__name__)

# Language code mapping 
LANG_MAP = {
    "auto": "auto",  # Auto-detect
    "ko": "korean",
    "en": "english", 
    "ja": "japanese",
    "zh": "chinese (simplified)",
    "es": "spanish",
    "fr": "french",
    "de": "german",
}


class GoogleTranslateProvider(TranslateProvider):
    """
    Translation provider using deep-translator (free Google Translate).
    """
    
    def _map_lang(self, lang: str) -> str:
        """Map language code to deep-translator format."""
        return LANG_MAP.get(lang, lang)
    
    async def translate(
        self, 
        text: str, 
        source_language: str, 
        target_language: str
    ) -> TranslateResult:
        """Translate text."""
        if not text or not text.strip():
            return TranslateResult(
                original_text=text,
                translated_text=text,
                source_language=source_language,
                target_language=target_language,
                is_final=True
            )
        
        try:
            from deep_translator import GoogleTranslator
            
            src = self._map_lang(source_language)
            dest = self._map_lang(target_language)
            
            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            translator = GoogleTranslator(source=src, target=dest)
            translated_text = await loop.run_in_executor(
                None,
                lambda: translator.translate(text)
            )
            
            logger.info(f"Translated: '{text}' -> '{translated_text}'")
            
            return TranslateResult(
                original_text=text,
                translated_text=translated_text,
                source_language=source_language,
                target_language=target_language,
                is_final=True
            )
            
        except Exception as e:
            logger.error(f"Translation error: {e}")
            # Return original text on error
            return TranslateResult(
                original_text=text,
                translated_text=f"[Error: {text}]",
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
        """Stream translation."""
        result = await self.translate(text, source_language, target_language)
        yield result
