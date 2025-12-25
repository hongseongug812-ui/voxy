package com.voxy.app.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.voxy.app.data.ConnectionState
import com.voxy.app.data.TranslationState
import com.voxy.app.service.TranslationForegroundService
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

/**
 * ViewModel for the main translation screen.
 */
class TranslationViewModel : ViewModel() {
    
    private var service: TranslationForegroundService? = null
    
    private val _uiState = MutableStateFlow(TranslationState())
    val uiState: StateFlow<TranslationState> = _uiState.asStateFlow()
    
    // Available languages
    val languages = listOf(
        "ko" to "한국어",
        "en" to "English",
        "ja" to "日本語",
        "zh" to "中文",
        "es" to "Español",
        "fr" to "Français",
        "de" to "Deutsch"
    )
    
    /**
     * Bind to the translation service.
     */
    fun bindService(translationService: TranslationForegroundService) {
        service = translationService
        
        // Observe service state
        viewModelScope.launch {
            translationService.state.collect { state ->
                _uiState.value = state
            }
        }
    }
    
    /**
     * Unbind from the translation service.
     */
    fun unbindService() {
        service = null
    }
    
    /**
     * Start translation.
     */
    fun startTranslation() {
        service?.startTranslation()
    }
    
    /**
     * Stop translation.
     */
    fun stopTranslation() {
        service?.stopTranslation()
    }
    
    /**
     * Toggle recording (pause/resume).
     */
    fun toggleRecording() {
        val currentState = _uiState.value
        if (currentState.isRecording) {
            service?.pauseTranslation()
        } else if (currentState.connectionState == ConnectionState.CONNECTED) {
            service?.resumeTranslation()
        }
    }
    
    /**
     * Set source language.
     */
    fun setSourceLanguage(langCode: String) {
        val currentState = _uiState.value
        service?.setLanguages(langCode, currentState.targetLang)
        _uiState.value = currentState.copy(sourceLang = langCode)
    }
    
    /**
     * Set target language.
     */
    fun setTargetLanguage(langCode: String) {
        val currentState = _uiState.value
        service?.setLanguages(currentState.sourceLang, langCode)
        _uiState.value = currentState.copy(targetLang = langCode)
    }
    
    /**
     * Clear error message.
     */
    fun clearError() {
        _uiState.value = _uiState.value.copy(errorMessage = null)
    }
}
