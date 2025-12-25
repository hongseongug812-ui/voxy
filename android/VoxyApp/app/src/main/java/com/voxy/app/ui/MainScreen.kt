package com.voxy.app.ui

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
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

// Theme colors
private val DarkBackground = Color(0xFF1a1a2e)
private val DarkSurface = Color(0xFF16213e)
private val AccentBlue = Color(0xFF0f3460)
private val AccentPink = Color(0xFFe94560)
private val TextPrimary = Color(0xFFffffff)
private val TextSecondary = Color(0xFFa0a0a0)

@Composable
fun MainScreen(
    state: TranslationState,
    onStartClick: () -> Unit,
    onStopClick: () -> Unit,
    onToggleRecording: () -> Unit,
    onSourceLanguageChange: (String) -> Unit,
    onTargetLanguageChange: (String) -> Unit,
    languages: List<Pair<String, String>>,
    modifier: Modifier = Modifier
) {
    Box(
        modifier = modifier
            .fillMaxSize()
            .background(
                Brush.verticalGradient(
                    colors = listOf(DarkBackground, DarkSurface)
                )
            )
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(16.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            // Header
            Text(
                text = "Voxy",
                fontSize = 32.sp,
                fontWeight = FontWeight.Bold,
                color = TextPrimary,
                modifier = Modifier.padding(top = 24.dp, bottom = 8.dp)
            )
            
            Text(
                text = "Real-time Voice Translation",
                fontSize = 14.sp,
                color = TextSecondary,
                modifier = Modifier.padding(bottom = 24.dp)
            )
            
            // Connection Status
            ConnectionStatusCard(state.connectionState)
            
            Spacer(modifier = Modifier.height(16.dp))
            
            // Language Selection
            LanguageSelector(
                sourceLang = state.sourceLang,
                targetLang = state.targetLang,
                languages = languages,
                onSourceChange = onSourceLanguageChange,
                onTargetChange = onTargetLanguageChange,
                enabled = state.connectionState != ConnectionState.CONNECTED
            )
            
            Spacer(modifier = Modifier.height(24.dp))
            
            // Subtitle Cards
            SubtitleCard(
                title = "Original",
                text = state.originalText,
                language = languages.find { it.first == state.sourceLang }?.second ?: state.sourceLang,
                color = AccentBlue
            )
            
            Spacer(modifier = Modifier.height(12.dp))
            
            SubtitleCard(
                title = "Translation",
                text = state.translatedText,
                language = languages.find { it.first == state.targetLang }?.second ?: state.targetLang,
                color = AccentPink
            )
            
            Spacer(modifier = Modifier.weight(1f))
            
            // Error Message
            AnimatedVisibility(
                visible = state.errorMessage != null,
                enter = fadeIn(),
                exit = fadeOut()
            ) {
                state.errorMessage?.let { error ->
                    Card(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(bottom = 16.dp),
                        colors = CardDefaults.cardColors(
                            containerColor = Color(0xFF4a0000)
                        )
                    ) {
                        Text(
                            text = error,
                            color = Color.White,
                            modifier = Modifier.padding(12.dp),
                            fontSize = 14.sp
                        )
                    }
                }
            }
            
            // Control Buttons
            ControlButtons(
                state = state,
                onStartClick = onStartClick,
                onStopClick = onStopClick,
                onToggleRecording = onToggleRecording
            )
            
            Spacer(modifier = Modifier.height(24.dp))
        }
    }
}

@Composable
private fun ConnectionStatusCard(connectionState: ConnectionState) {
    val (color, text) = when (connectionState) {
        ConnectionState.DISCONNECTED -> Color.Gray to "Disconnected"
        ConnectionState.CONNECTING -> Color.Yellow to "Connecting..."
        ConnectionState.CONNECTED -> Color.Green to "Connected"
        ConnectionState.ERROR -> Color.Red to "Error"
    }
    
    Row(
        modifier = Modifier
            .clip(RoundedCornerShape(20.dp))
            .background(DarkSurface.copy(alpha = 0.7f))
            .padding(horizontal = 16.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(
            modifier = Modifier
                .size(8.dp)
                .clip(CircleShape)
                .background(color)
        )
        Spacer(modifier = Modifier.width(8.dp))
        Text(
            text = text,
            color = TextSecondary,
            fontSize = 12.sp
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun LanguageSelector(
    sourceLang: String,
    targetLang: String,
    languages: List<Pair<String, String>>,
    onSourceChange: (String) -> Unit,
    onTargetChange: (String) -> Unit,
    enabled: Boolean
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceEvenly,
        verticalAlignment = Alignment.CenterVertically
    ) {
        LanguageDropdown(
            selectedLang = sourceLang,
            languages = languages,
            onSelect = onSourceChange,
            enabled = enabled,
            label = "From"
        )
        
        Icon(
            imageVector = Icons.Default.ArrowForward,
            contentDescription = "to",
            tint = TextSecondary
        )
        
        LanguageDropdown(
            selectedLang = targetLang,
            languages = languages,
            onSelect = onTargetChange,
            enabled = enabled,
            label = "To"
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun LanguageDropdown(
    selectedLang: String,
    languages: List<Pair<String, String>>,
    onSelect: (String) -> Unit,
    enabled: Boolean,
    label: String
) {
    var expanded by remember { mutableStateOf(false) }
    val selectedName = languages.find { it.first == selectedLang }?.second ?: selectedLang
    
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Text(
            text = label,
            fontSize = 12.sp,
            color = TextSecondary
        )
        Spacer(modifier = Modifier.height(4.dp))
        ExposedDropdownMenuBox(
            expanded = expanded,
            onExpandedChange = { if (enabled) expanded = it }
        ) {
            OutlinedTextField(
                value = selectedName,
                onValueChange = {},
                readOnly = true,
                enabled = enabled,
                modifier = Modifier
                    .width(140.dp)
                    .menuAnchor(),
                trailingIcon = {
                    ExposedDropdownMenuDefaults.TrailingIcon(expanded = expanded)
                },
                colors = OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = AccentPink,
                    unfocusedBorderColor = TextSecondary,
                    focusedTextColor = TextPrimary,
                    unfocusedTextColor = TextPrimary
                ),
                textStyle = LocalTextStyle.current.copy(fontSize = 14.sp)
            )
            ExposedDropdownMenu(
                expanded = expanded,
                onDismissRequest = { expanded = false }
            ) {
                languages.forEach { (code, name) ->
                    DropdownMenuItem(
                        text = { Text(name) },
                        onClick = {
                            onSelect(code)
                            expanded = false
                        }
                    )
                }
            }
        }
    }
}

@Composable
private fun SubtitleCard(
    title: String,
    text: String,
    language: String,
    color: Color
) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .height(120.dp),
        colors = CardDefaults.cardColors(
            containerColor = DarkSurface
        ),
        shape = RoundedCornerShape(16.dp)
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
                    fontSize = 12.sp,
                    color = color,
                    fontWeight = FontWeight.Bold
                )
                Text(
                    text = language,
                    fontSize = 12.sp,
                    color = TextSecondary
                )
            }
            Spacer(modifier = Modifier.height(8.dp))
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .weight(1f),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    text = text.ifEmpty { "..." },
                    fontSize = if (text.isEmpty()) 16.sp else 18.sp,
                    color = if (text.isEmpty()) TextSecondary else TextPrimary,
                    textAlign = TextAlign.Center,
                    fontWeight = if (text.isEmpty()) FontWeight.Normal else FontWeight.Medium
                )
            }
        }
    }
}

@Composable
private fun ControlButtons(
    state: TranslationState,
    onStartClick: () -> Unit,
    onStopClick: () -> Unit,
    onToggleRecording: () -> Unit
) {
    val isConnected = state.connectionState == ConnectionState.CONNECTED
    val isConnecting = state.connectionState == ConnectionState.CONNECTING
    val isDisconnected = state.connectionState == ConnectionState.DISCONNECTED || 
                         state.connectionState == ConnectionState.ERROR
    
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically
    ) {
        // Stop Button (shown when connected)
        AnimatedVisibility(visible = isConnected) {
            IconButton(
                onClick = onStopClick,
                modifier = Modifier
                    .size(56.dp)
                    .clip(CircleShape)
                    .background(Color.Red.copy(alpha = 0.2f))
            ) {
                Icon(
                    imageVector = Icons.Default.Stop,
                    contentDescription = "Stop",
                    tint = Color.Red,
                    modifier = Modifier.size(28.dp)
                )
            }
        }
        
        Spacer(modifier = Modifier.width(24.dp))
        
        // Main Button (Start / Recording indicator)
        if (isDisconnected) {
            // Start Button
            Button(
                onClick = onStartClick,
                modifier = Modifier
                    .size(80.dp)
                    .clip(CircleShape),
                colors = ButtonDefaults.buttonColors(
                    containerColor = AccentPink
                ),
                contentPadding = PaddingValues(0.dp)
            ) {
                Icon(
                    imageVector = Icons.Default.Mic,
                    contentDescription = "Start",
                    modifier = Modifier.size(36.dp)
                )
            }
        } else if (isConnecting) {
            // Connecting indicator
            CircularProgressIndicator(
                modifier = Modifier.size(80.dp),
                color = AccentPink,
                strokeWidth = 4.dp
            )
        } else {
            // Recording toggle button
            Button(
                onClick = onToggleRecording,
                modifier = Modifier
                    .size(80.dp)
                    .clip(CircleShape),
                colors = ButtonDefaults.buttonColors(
                    containerColor = if (state.isRecording) AccentPink else AccentBlue
                ),
                contentPadding = PaddingValues(0.dp)
            ) {
                Icon(
                    imageVector = if (state.isRecording) Icons.Default.Pause else Icons.Default.Mic,
                    contentDescription = if (state.isRecording) "Pause" else "Resume",
                    modifier = Modifier.size(36.dp)
                )
            }
        }
        
        Spacer(modifier = Modifier.width(24.dp))
        
        // Placeholder for symmetry
        AnimatedVisibility(visible = isConnected) {
            Spacer(modifier = Modifier.size(56.dp))
        }
    }
}
