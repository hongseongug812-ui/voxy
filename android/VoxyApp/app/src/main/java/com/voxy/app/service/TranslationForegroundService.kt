package com.voxy.app.service

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.os.Binder
import android.os.Build
import android.os.IBinder
import android.util.Log
import androidx.core.app.NotificationCompat
import com.voxy.app.BuildConfig
import com.voxy.app.MainActivity
import com.voxy.app.R
import com.voxy.app.audio.AudioPlayer
import com.voxy.app.audio.AudioRecorder
import com.voxy.app.data.ConnectionState
import com.voxy.app.data.TranslationResult
import com.voxy.app.data.TranslationState
import com.voxy.app.network.WebSocketClient
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

/**
 * Foreground service for background voice translation.
 * Handles audio recording, WebSocket communication, and audio playback.
 */
class TranslationForegroundService : Service() {
    
    companion object {
        private const val TAG = "TranslationService"
        private const val NOTIFICATION_ID = 1
        private const val CHANNEL_ID = "translation_channel"
        
        const val ACTION_START = "com.voxy.app.START"
        const val ACTION_STOP = "com.voxy.app.STOP"
        const val ACTION_PAUSE = "com.voxy.app.PAUSE"
        const val ACTION_RESUME = "com.voxy.app.RESUME"
    }
    
    private val binder = LocalBinder()
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    
    private lateinit var webSocketClient: WebSocketClient
    private lateinit var audioRecorder: AudioRecorder
    private lateinit var audioPlayer: AudioPlayer
    
    private val _state = MutableStateFlow(TranslationState())
    val state: StateFlow<TranslationState> = _state.asStateFlow()
    
    inner class LocalBinder : Binder() {
        fun getService(): TranslationForegroundService = this@TranslationForegroundService
    }
    
    override fun onCreate() {
        super.onCreate()
        Log.d(TAG, "Service created")
        
        createNotificationChannel()
        
        webSocketClient = WebSocketClient()
        audioRecorder = AudioRecorder(this)
        audioPlayer = AudioPlayer()
        
        // Observe WebSocket connection state
        scope.launch {
            webSocketClient.isConnected.collect { connected ->
                _state.value = _state.value.copy(
                    connectionState = if (connected) ConnectionState.CONNECTED else ConnectionState.DISCONNECTED
                )
            }
        }
        
        // Observe translation results
        scope.launch {
            for (result in webSocketClient.translationResults) {
                handleTranslationResult(result)
            }
        }
        
        // Observe errors
        scope.launch {
            for (error in webSocketClient.errors) {
                _state.value = _state.value.copy(
                    errorMessage = error,
                    connectionState = ConnectionState.ERROR
                )
            }
        }
    }
    
    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_START -> startTranslation()
            ACTION_STOP -> stopTranslation()
            ACTION_PAUSE -> pauseTranslation()
            ACTION_RESUME -> resumeTranslation()
        }
        return START_STICKY
    }
    
    override fun onBind(intent: Intent?): IBinder = binder
    
    override fun onDestroy() {
        super.onDestroy()
        Log.d(TAG, "Service destroyed")
        stopTranslation()
        audioPlayer.release()
        scope.cancel()
    }
    
    /**
     * Start translation service.
     */
    fun startTranslation() {
        Log.d(TAG, "Starting translation")
        
        startForeground(NOTIFICATION_ID, createNotification(true))
        
        _state.value = _state.value.copy(connectionState = ConnectionState.CONNECTING)
        
        // Connect to WebSocket
        webSocketClient.connect(BuildConfig.SERVER_URL)
        
        // Start recording after connection
        scope.launch {
            webSocketClient.isConnected.collect { connected ->
                if (connected && !audioRecorder.isRecording()) {
                    val started = audioRecorder.startRecording { audioChunk ->
                        webSocketClient.sendAudioChunk(audioChunk)
                    }
                    _state.value = _state.value.copy(isRecording = started)
                }
            }
        }
    }
    
    /**
     * Stop translation service.
     */
    fun stopTranslation() {
        Log.d(TAG, "Stopping translation")
        
        audioRecorder.stopRecording()
        webSocketClient.disconnect()
        audioPlayer.stop()
        
        _state.value = TranslationState()
        
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }
    
    /**
     * Pause translation (stop recording but keep connection).
     */
    fun pauseTranslation() {
        Log.d(TAG, "Pausing translation")
        audioRecorder.stopRecording()
        _state.value = _state.value.copy(isRecording = false)
        updateNotification(false)
    }
    
    /**
     * Resume translation.
     */
    fun resumeTranslation() {
        Log.d(TAG, "Resuming translation")
        val started = audioRecorder.startRecording { audioChunk ->
            webSocketClient.sendAudioChunk(audioChunk)
        }
        _state.value = _state.value.copy(isRecording = started)
        updateNotification(true)
    }
    
    /**
     * Set source and target languages.
     */
    fun setLanguages(source: String, target: String) {
        webSocketClient.setLanguages(source, target)
        _state.value = _state.value.copy(
            sourceLang = source,
            targetLang = target
        )
    }
    
    /**
     * Handle incoming translation result.
     */
    private fun handleTranslationResult(result: TranslationResult) {
        Log.d(TAG, "Translation: ${result.originalText} -> ${result.translatedText}")
        
        _state.value = _state.value.copy(
            originalText = result.originalText,
            translatedText = result.translatedText
        )
        
        // Play TTS audio if available
        result.audioData?.let { audioData ->
            audioPlayer.play(audioData)
        }
    }
    
    /**
     * Create notification channel (required for Android O+).
     */
    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                getString(R.string.notification_channel_name),
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = getString(R.string.notification_channel_description)
            }
            
            val notificationManager = getSystemService(NotificationManager::class.java)
            notificationManager.createNotificationChannel(channel)
        }
    }
    
    /**
     * Create the foreground notification.
     */
    private fun createNotification(isRecording: Boolean): Notification {
        // Intent to open the app
        val openIntent = PendingIntent.getActivity(
            this,
            0,
            Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_IMMUTABLE
        )
        
        // Stop action
        val stopIntent = PendingIntent.getService(
            this,
            1,
            Intent(this, TranslationForegroundService::class.java).apply { action = ACTION_STOP },
            PendingIntent.FLAG_IMMUTABLE
        )
        
        // Pause/Resume action
        val pauseResumeIntent = PendingIntent.getService(
            this,
            2,
            Intent(this, TranslationForegroundService::class.java).apply {
                action = if (isRecording) ACTION_PAUSE else ACTION_RESUME
            },
            PendingIntent.FLAG_IMMUTABLE
        )
        
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle(getString(R.string.notification_title))
            .setContentText(
                if (isRecording) getString(R.string.notification_text)
                else "Paused"
            )
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setContentIntent(openIntent)
            .addAction(
                android.R.drawable.ic_media_pause,
                if (isRecording) getString(R.string.action_pause) else getString(R.string.action_resume),
                pauseResumeIntent
            )
            .addAction(
                android.R.drawable.ic_delete,
                getString(R.string.action_stop),
                stopIntent
            )
            .setOngoing(true)
            .build()
    }
    
    /**
     * Update the notification.
     */
    private fun updateNotification(isRecording: Boolean) {
        val notificationManager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        notificationManager.notify(NOTIFICATION_ID, createNotification(isRecording))
    }
}
