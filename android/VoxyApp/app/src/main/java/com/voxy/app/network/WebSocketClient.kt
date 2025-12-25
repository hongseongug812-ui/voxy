package com.voxy.app.network

import android.util.Base64
import android.util.Log
import com.voxy.app.BuildConfig
import com.voxy.app.data.ConnectionState
import com.voxy.app.data.TranslationState
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import org.json.JSONObject
import java.util.UUID
import java.util.concurrent.TimeUnit

/**
 * WebSocket client for real-time voice translation (v2.0 protocol).
 */
class WebSocketClient {
    
    companion object {
        private const val TAG = "WebSocketClient"
        private const val NORMAL_CLOSURE_STATUS = 1000
        private const val SAMPLE_RATE = 16000
    }
    
    private val client = OkHttpClient.Builder()
        .readTimeout(0, TimeUnit.MILLISECONDS)
        .pingInterval(30, TimeUnit.SECONDS)
        .build()
    
    private var webSocket: WebSocket? = null
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    
    // Session state
    private var sessionId: String = UUID.randomUUID().toString()
    private var sequenceNumber: Int = 0
    private var isConfigured = false
    
    // Language settings
    private var inputLang = "auto"
    private var outputLang = "en"
    
    // State flows
    private val _translationState = MutableStateFlow(TranslationState())
    val translationState: StateFlow<TranslationState> = _translationState.asStateFlow()
    
    // Callback for TTS audio
    var onTtsAudio: ((ByteArray, Int) -> Unit)? = null
    
    /**
     * Connect to the WebSocket server.
     */
    fun connect(serverUrl: String = BuildConfig.SERVER_URL) {
        Log.d(TAG, "Connecting to $serverUrl")
        
        // Reset session state
        sessionId = UUID.randomUUID().toString()
        sequenceNumber = 0
        isConfigured = false
        
        _translationState.value = _translationState.value.copy(
            connectionState = ConnectionState.CONNECTING
        )
        
        val request = Request.Builder()
            .url(serverUrl)
            .build()
        
        webSocket = client.newWebSocket(request, object : WebSocketListener() {
            override fun onOpen(webSocket: WebSocket, response: Response) {
                Log.d(TAG, "WebSocket connected, sending config...")
                sendConfig()
            }
            
            override fun onMessage(webSocket: WebSocket, text: String) {
                Log.d(TAG, "Received: $text")
                handleMessage(text)
            }
            
            override fun onClosing(webSocket: WebSocket, code: Int, reason: String) {
                Log.d(TAG, "WebSocket closing: $code - $reason")
                webSocket.close(NORMAL_CLOSURE_STATUS, null)
            }
            
            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                Log.d(TAG, "WebSocket closed: $code - $reason")
                updateConnectionState(ConnectionState.DISCONNECTED)
            }
            
            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                Log.e(TAG, "WebSocket error", t)
                updateConnectionState(ConnectionState.ERROR)
                _translationState.value = _translationState.value.copy(
                    statusMessage = t.message ?: "Connection failed"
                )
            }
        })
    }
    
    /**
     * Send config message to initialize session (v2.0 protocol).
     */
    private fun sendConfig() {
        val config = JSONObject().apply {
            put("type", "config")
            put("session_id", sessionId)
            put("input_lang", inputLang)
            put("output_lang", outputLang)
            put("mode", "realtime")
        }
        
        Log.d(TAG, "Sending config: $config")
        webSocket?.send(config.toString())
    }
    
    /**
     * Disconnect from the WebSocket server.
     */
    fun disconnect() {
        Log.d(TAG, "Disconnecting")
        
        // Send stop message
        if (isConfigured) {
            val stop = JSONObject().apply {
                put("type", "stop")
                put("session_id", sessionId)
            }
            webSocket?.send(stop.toString())
        }
        
        webSocket?.close(NORMAL_CLOSURE_STATUS, "User disconnected")
        webSocket = null
        isConfigured = false
        updateConnectionState(ConnectionState.DISCONNECTED)
    }
    
    /**
     * Set source and target languages.
     */
    fun setLanguages(source: String, target: String) {
        inputLang = source
        outputLang = target
        Log.d(TAG, "Languages set: $source -> $target")
    }
    
    /**
     * Send audio chunk to server (v2.0 protocol).
     */
    fun sendAudioChunk(audioData: ByteArray) {
        if (!isConfigured) {
            Log.w(TAG, "Not configured, cannot send audio")
            return
        }
        
        val base64Audio = Base64.encodeToString(audioData, Base64.NO_WRAP)
        val message = JSONObject().apply {
            put("type", "audio_chunk")
            put("session_id", sessionId)
            put("seq", sequenceNumber++)
            put("sample_rate", SAMPLE_RATE)
            put("channels", 1)
            put("format", "pcm_s16le")
            put("data_base64", base64Audio)
        }
        
        webSocket?.send(message.toString())
    }
    
    /**
     * Pause/resume streaming.
     */
    fun togglePause() {
        val currentState = _translationState.value
        val newPausedState = !currentState.isPaused
        
        _translationState.value = currentState.copy(
            isPaused = newPausedState,
            connectionState = if (newPausedState) ConnectionState.PAUSED else ConnectionState.STREAMING
        )
    }
    
    /**
     * Handle incoming message from server (v2.0 protocol).
     */
    private fun handleMessage(text: String) {
        try {
            val json = JSONObject(text)
            val type = json.getString("type")
            
            when (type) {
                "status" -> {
                    val state = json.getString("state")
                    Log.d(TAG, "Status: $state")
                    
                    when (state) {
                        "ready" -> {
                            isConfigured = true
                            updateConnectionState(ConnectionState.CONNECTED)
                        }
                        "streaming" -> updateConnectionState(ConnectionState.STREAMING)
                        "stopped" -> updateConnectionState(ConnectionState.DISCONNECTED)
                    }
                }
                
                "stt_partial", "stt_final" -> {
                    val originalText = json.getString("text")
                    _translationState.value = _translationState.value.copy(
                        originalText = originalText
                    )
                    Log.d(TAG, "STT ${if (type == "stt_final") "FINAL" else "partial"}: $originalText")
                }
                
                "trans_partial", "trans_final" -> {
                    val translatedText = json.getString("text")
                    _translationState.value = _translationState.value.copy(
                        translatedText = translatedText
                    )
                    Log.d(TAG, "Translation ${if (type == "trans_final") "FINAL" else "partial"}: $translatedText")
                }
                
                "tts_audio" -> {
                    val audioBase64 = json.getString("data_base64")
                    val sampleRate = json.optInt("sample_rate", 16000)
                    val audioData = Base64.decode(audioBase64, Base64.DEFAULT)
                    
                    Log.d(TAG, "Received TTS audio: ${audioData.size} bytes")
                    onTtsAudio?.invoke(audioData, sampleRate)
                }
                
                "error" -> {
                    val code = json.getString("code")
                    val message = json.getString("message")
                    Log.e(TAG, "Server error: [$code] $message")
                    
                    _translationState.value = _translationState.value.copy(
                        statusMessage = message,
                        connectionState = ConnectionState.ERROR
                    )
                }
            }
        } catch (e: Exception) {
            Log.e(TAG, "Error parsing message", e)
        }
    }
    
    private fun updateConnectionState(state: ConnectionState) {
        _translationState.value = _translationState.value.copy(
            connectionState = state,
            isRecording = state == ConnectionState.STREAMING
        )
    }
    
    /**
     * Check if connected and configured.
     */
    fun isReady(): Boolean = isConfigured
}
