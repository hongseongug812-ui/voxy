package com.voxy.app.data

/**
 * App settings state for language and TTS configuration.
 */
data class AppSettings(
    val inputLanguage: String = "auto",
    val outputLanguage: String = "en",
    val ttsSpeed: Float = 1.0f
)

/**
 * Supported languages for translation.
 */
object Languages {
    val supportedLanguages = listOf(
        "auto" to "🔍 자동 감지",
        "ko" to "🇰🇷 한국어",
        "en" to "🇺🇸 English",
        "ja" to "🇯🇵 日本語",
        "zh" to "🇨🇳 中文",
        "es" to "🇪🇸 Español",
        "fr" to "🇫🇷 Français",
        "de" to "🇩🇪 Deutsch"
    )
    
    val outputLanguages = supportedLanguages.filter { it.first != "auto" }
    
    fun getDisplayName(code: String): String {
        return supportedLanguages.find { it.first == code }?.second ?: code
    }
}

/**
 * Connection state for WebSocket.
 */
enum class ConnectionState {
    DISCONNECTED,
    CONNECTING,
    CONNECTED,
    STREAMING,
    PAUSED,
    ERROR
}

/**
 * Translation result from server.
 */
data class TranslationResult(
    val originalText: String = "",
    val translatedText: String = "",
    val isFinal: Boolean = false
)

/**
 * Overall app state for the realtime screen.
 */
data class TranslationState(
    val connectionState: ConnectionState = ConnectionState.DISCONNECTED,
    val originalText: String = "",
    val translatedText: String = "",
    val statusMessage: String = "",
    val isRecording: Boolean = false,
    val isPaused: Boolean = false
)
