package com.voxy.app.ui

import androidx.compose.animation.animateColorAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.voxy.app.data.ConnectionState
import com.voxy.app.data.TranslationState

/**
 * Realtime translation screen showing live transcription and translation.
 */
@Composable
fun RealtimeScreen(
    state: TranslationState,
    inputLanguage: String,
    outputLanguage: String,
    onPauseResume: () -> Unit,
    onStop: () -> Unit,
    modifier: Modifier = Modifier
) {
    val gradientColors = listOf(
        Color(0xFF1a1a2e),
        Color(0xFF16213e)
    )
    
    Box(
        modifier = modifier
            .fillMaxSize()
            .background(brush = Brush.verticalGradient(gradientColors))
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(20.dp),
            verticalArrangement = Arrangement.SpaceBetween
        ) {
            // Header with status
            Column(
                modifier = Modifier.fillMaxWidth(),
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Text(
                    text = "🎙️ Voxy",
                    fontSize = 28.sp,
                    fontWeight = FontWeight.Bold,
                    color = Color(0xFFe94560)
                )
                Spacer(modifier = Modifier.height(8.dp))
                StatusIndicator(state = state.connectionState)
            }
            
            // Translation cards
            Column(
                modifier = Modifier
                    .weight(1f)
                    .padding(vertical = 16.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                // Original text card
                TranslationCard(
                    title = "🎤 Original",
                    languageCode = inputLanguage,
                    text = state.originalText.ifEmpty { "Listening..." },
                    isEmpty = state.originalText.isEmpty(),
                    color = Color(0xFF4caf50),
                    modifier = Modifier.weight(1f)
                )
                
                // Translated text card
                TranslationCard(
                    title = "🌐 Translation",
                    languageCode = outputLanguage,
                    text = state.translatedText.ifEmpty { "..." },
                    isEmpty = state.translatedText.isEmpty(),
                    color = Color(0xFFe94560),
                    modifier = Modifier.weight(1f)
                )
            }
            
            // Control buttons
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(bottom = 24.dp),
                horizontalArrangement = Arrangement.SpaceEvenly,
                verticalAlignment = Alignment.CenterVertically
            ) {
                // Pause/Resume button
                FloatingActionButton(
                    onClick = onPauseResume,
                    containerColor = if (state.isPaused) Color(0xFF4caf50) else Color(0xFFffc107),
                    modifier = Modifier.size(64.dp)
                ) {
                    Icon(
                        imageVector = if (state.isPaused) Icons.Default.PlayArrow else Icons.Default.Pause,
                        contentDescription = if (state.isPaused) "Resume" else "Pause",
                        tint = Color.White,
                        modifier = Modifier.size(32.dp)
                    )
                }
                
                // Stop button
                FloatingActionButton(
                    onClick = onStop,
                    containerColor = Color(0xFFf44336),
                    modifier = Modifier.size(64.dp)
                ) {
                    Icon(
                        imageVector = Icons.Default.Stop,
                        contentDescription = "Stop",
                        tint = Color.White,
                        modifier = Modifier.size(32.dp)
                    )
                }
            }
        }
    }
}

@Composable
private fun StatusIndicator(state: ConnectionState) {
    val (text, color) = when (state) {
        ConnectionState.DISCONNECTED -> "Disconnected" to Color.Gray
        ConnectionState.CONNECTING -> "Connecting..." to Color(0xFFffc107)
        ConnectionState.CONNECTED -> "Connected" to Color(0xFF4caf50)
        ConnectionState.STREAMING -> "🔴 Streaming" to Color(0xFFf44336)
        ConnectionState.PAUSED -> "⏸️ Paused" to Color(0xFFffc107)
        ConnectionState.ERROR -> "Error" to Color(0xFFf44336)
    }
    
    val animatedColor by animateColorAsState(targetValue = color, label = "statusColor")
    
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.Center,
        modifier = Modifier
            .background(
                color = animatedColor.copy(alpha = 0.2f),
                shape = RoundedCornerShape(20.dp)
            )
            .padding(horizontal = 16.dp, vertical = 8.dp)
    ) {
        Box(
            modifier = Modifier
                .size(10.dp)
                .clip(CircleShape)
                .background(animatedColor)
        )
        Spacer(modifier = Modifier.width(8.dp))
        Text(
            text = text,
            color = animatedColor,
            fontSize = 14.sp,
            fontWeight = FontWeight.Medium
        )
    }
}

@Composable
private fun TranslationCard(
    title: String,
    languageCode: String,
    text: String,
    isEmpty: Boolean,
    color: Color,
    modifier: Modifier = Modifier
) {
    Card(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(
            containerColor = Color(0xFF16213e).copy(alpha = 0.8f)
        )
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(16.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text(
                    text = title,
                    color = color,
                    fontSize = 14.sp,
                    fontWeight = FontWeight.Bold
                )
                Text(
                    text = languageCode.uppercase(),
                    color = Color.Gray,
                    fontSize = 12.sp
                )
            }
            
            Spacer(modifier = Modifier.height(12.dp))
            
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .weight(1f),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    text = text,
                    color = if (isEmpty) Color.Gray else Color.White,
                    fontSize = if (isEmpty) 16.sp else 20.sp,
                    textAlign = TextAlign.Center,
                    lineHeight = 28.sp
                )
            }
        }
    }
}
