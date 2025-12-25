package com.voxy.app

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import com.voxy.app.audio.AudioPlayer
import com.voxy.app.audio.AudioRecorder
import com.voxy.app.data.AppSettings
import com.voxy.app.data.ConnectionState
import com.voxy.app.data.TranslationState
import com.voxy.app.network.WebSocketClient
import com.voxy.app.ui.RealtimeScreen
import com.voxy.app.ui.SettingsScreen
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.launch

/**
 * Main activity with voice translation integration.
 */
class MainActivity : ComponentActivity() {
    
    // Screen state
    private enum class Screen { SETTINGS, REALTIME }
    
    // Components
    private val webSocketClient = WebSocketClient()
    private lateinit var audioRecorder: AudioRecorder
    private lateinit var audioPlayer: AudioPlayer
    
    // State
    private val _currentScreen = mutableStateOf(Screen.SETTINGS)
    private val _settings = mutableStateOf(AppSettings())
    
    // Permission launcher
    private val permissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { permissions ->
        val allGranted = permissions.values.all { it }
        if (allGranted) {
            startTranslation()
        } else {
            Toast.makeText(this, "마이크 권한이 필요합니다", Toast.LENGTH_SHORT).show()
        }
    }
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        
        // Initialize audio components
        audioRecorder = AudioRecorder(this)
        audioPlayer = AudioPlayer()
        
        // Set up TTS audio callback
        webSocketClient.onTtsAudio = { audioData, sampleRate ->
            audioPlayer.play(audioData, sampleRate)
        }
        
        // Observe translation state
        lifecycleScope.launch {
            webSocketClient.translationState.collectLatest { state ->
                // State is automatically observed by Compose
            }
        }
        
        setContent {
            VoxyTheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = MaterialTheme.colorScheme.background
                ) {
                    VoxyApp()
                }
            }
        }
    }
    
    @Composable
    private fun VoxyApp() {
        val currentScreen by _currentScreen
        val settings by _settings
        val translationState by webSocketClient.translationState.collectAsState()
        
        when (currentScreen) {
            Screen.SETTINGS -> {
                SettingsScreen(
                    settings = settings,
                    onSettingsChange = { _settings.value = it },
                    onStartClick = { checkAndRequestPermissions() }
                )
            }
            
            Screen.REALTIME -> {
                RealtimeScreen(
                    state = translationState,
                    inputLanguage = settings.inputLanguage,
                    outputLanguage = settings.outputLanguage,
                    onPauseResume = { togglePause() },
                    onStop = { stopTranslation() }
                )
            }
        }
    }
    
    private fun checkAndRequestPermissions() {
        val permissions = mutableListOf(Manifest.permission.RECORD_AUDIO)
        
        // Android 13+ requires notification permission
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            permissions.add(Manifest.permission.POST_NOTIFICATIONS)
        }
        
        val missingPermissions = permissions.filter {
            ContextCompat.checkSelfPermission(this, it) != PackageManager.PERMISSION_GRANTED
        }
        
        if (missingPermissions.isEmpty()) {
            startTranslation()
        } else {
            permissionLauncher.launch(missingPermissions.toTypedArray())
        }
    }
    
    private fun startTranslation() {
        val settings = _settings.value
        
        // Configure WebSocket
        webSocketClient.setLanguages(settings.inputLanguage, settings.outputLanguage)
        
        // Connect to server
        webSocketClient.connect()
        
        // Navigate to realtime screen
        _currentScreen.value = Screen.REALTIME
        
        // Wait for connection and start recording
        lifecycleScope.launch {
            webSocketClient.translationState.collectLatest { state ->
                if (state.connectionState == ConnectionState.CONNECTED && !audioRecorder.isRecording()) {
                    startRecording()
                }
            }
        }
    }
    
    private fun startRecording() {
        val success = audioRecorder.startRecording { audioChunk ->
            // Send audio chunk to server
            if (!webSocketClient.translationState.value.isPaused) {
                webSocketClient.sendAudioChunk(audioChunk)
            }
        }
        
        if (!success) {
            Toast.makeText(this, "마이크 시작 실패", Toast.LENGTH_SHORT).show()
            stopTranslation()
        }
    }
    
    private fun togglePause() {
        webSocketClient.togglePause()
    }
    
    private fun stopTranslation() {
        // Stop recording
        audioRecorder.stopRecording()
        
        // Disconnect WebSocket
        webSocketClient.disconnect()
        
        // Navigate back to settings
        _currentScreen.value = Screen.SETTINGS
    }
    
    override fun onDestroy() {
        super.onDestroy()
        audioRecorder.stopRecording()
        webSocketClient.disconnect()
        audioPlayer.release()
    }
}

/**
 * Dark theme for Voxy app.
 */
@Composable
fun VoxyTheme(content: @Composable () -> Unit) {
    val darkColors = darkColorScheme(
        primary = Color(0xFFe94560),
        secondary = Color(0xFF0f3460),
        background = Color(0xFF1a1a2e),
        surface = Color(0xFF16213e),
        onPrimary = Color.White,
        onSecondary = Color.White,
        onBackground = Color.White,
        onSurface = Color.White
    )
    
    MaterialTheme(
        colorScheme = darkColors,
        content = content
    )
}
