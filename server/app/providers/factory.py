"""
Provider Factory
Creates provider instances based on configuration.
"""
from ..config import get_settings
from .base import STTProvider, TranslateProvider, TTSProvider
from .mock_provider import MockSTTProvider, MockTranslateProvider, MockTTSProvider


def get_stt_provider() -> STTProvider:
    """Get STT provider based on configuration."""
    settings = get_settings()
    provider_type = settings.stt_provider.lower()
    
    if provider_type == "mock":
        return MockSTTProvider()
    elif provider_type == "whisper":
        from .whisper_provider import WhisperSTTProvider
        return WhisperSTTProvider(model_size="base")
    elif provider_type == "google":
        # TODO: Import and return GoogleSTTProvider
        raise NotImplementedError("Google STT provider not yet implemented")
    elif provider_type == "aws":
        # TODO: Import and return AWSSTTProvider
        raise NotImplementedError("AWS STT provider not yet implemented")
    elif provider_type == "azure":
        # TODO: Import and return AzureSTTProvider
        raise NotImplementedError("Azure STT provider not yet implemented")
    else:
        raise ValueError(f"Unknown STT provider: {provider_type}")


def get_translate_provider() -> TranslateProvider:
    """Get Translation provider based on configuration."""
    settings = get_settings()
    provider_type = settings.translate_provider.lower()
    
    if provider_type == "mock":
        return MockTranslateProvider()
    elif provider_type == "googletrans":
        from .google_translate_provider import GoogleTranslateProvider
        return GoogleTranslateProvider()
    elif provider_type == "google":
        raise NotImplementedError("Google Translate provider not yet implemented")
    elif provider_type == "aws":
        raise NotImplementedError("AWS Translate provider not yet implemented")
    elif provider_type == "azure":
        raise NotImplementedError("Azure Translate provider not yet implemented")
    else:
        raise ValueError(f"Unknown Translate provider: {provider_type}")


def get_tts_provider() -> TTSProvider:
    """Get TTS provider based on configuration."""
    settings = get_settings()
    provider_type = settings.tts_provider.lower()
    
    if provider_type == "mock":
        return MockTTSProvider()
    elif provider_type == "edge_tts":
        from .edge_tts_provider import EdgeTTSProvider
        return EdgeTTSProvider()
    elif provider_type == "google":
        raise NotImplementedError("Google TTS provider not yet implemented")
    elif provider_type == "aws":
        raise NotImplementedError("AWS TTS provider not yet implemented")
    elif provider_type == "azure":
        raise NotImplementedError("Azure TTS provider not yet implemented")
    else:
        raise ValueError(f"Unknown TTS provider: {provider_type}")
