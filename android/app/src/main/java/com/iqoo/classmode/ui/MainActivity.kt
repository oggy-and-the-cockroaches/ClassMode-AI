package com.iqoo.classmode.ui

import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.iqoo.classmode.data.ClassModeApiClient
import com.iqoo.classmode.data.LectureCapturePayload
import com.iqoo.classmode.data.TutorPayload
import com.iqoo.classmode.os.FloatingPillService
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            ClassModeApp(
                onToggleOverlay = {
                    if (!Settings.canDrawOverlays(this)) {
                        startActivity(
                            Intent(
                                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                                Uri.parse("package:$packageName")
                            )
                        )
                    } else {
                        val svc = Intent(this, FloatingPillService::class.java)
                        if (FloatingPillService.isRunning) {
                            stopService(svc)
                        } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                            startForegroundService(svc)
                        } else {
                            startService(svc)
                        }
                    }
                }
            )
        }
    }
}

@Composable
fun ClassModeApp(onToggleOverlay: () -> Unit) {
    val bgDark = Color(0xFF0F172A)
    val cardBg = Color(0xFF1E293B)
    val amber = Color(0xFFF59E0B)
    val cyan = Color(0xFF38BDF8)

    var selectedTab by remember { mutableIntStateOf(0) }
    val tabs = listOf("Offline", "Overlay", "Planner", "Tutor")
    val api = remember { ClassModeApiClient() }
    val scope = rememberCoroutineScope()

    var subject by remember { mutableStateOf("DBMS") }
    var transcript by remember { mutableStateOf("B+ Tree mein leaf nodes linked hote hain for fast range queries.") }
    var tutorQuestion by remember { mutableStateOf("Explain B+ Tree in Hinglish") }
    var outputLog by remember { mutableStateOf("Ready. Tap an action to sync with ClassMode AI Backend.") }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(bgDark)
            .padding(16.dp)
            .verticalScroll(rememberScrollState())
    ) {
        Text("ClassMode AI", color = Color.White, fontSize = 26.sp, fontWeight = FontWeight.Bold)
        Text("OS-Level Classroom & Exam Co-Pilot", color = cyan, fontSize = 13.sp)
        Spacer(Modifier.height(12.dp))

        TabRow(selectedTabIndex = selectedTab, containerColor = cardBg, contentColor = amber) {
            tabs.forEachIndexed { idx, label ->
                Tab(
                    selected = selectedTab == idx,
                    onClick = { selectedTab = idx },
                    text = { Text(label, color = if (selectedTab == idx) amber else Color.LightGray) }
                )
            }
        }

        Spacer(Modifier.height(16.dp))

        when (selectedTab) {
            0 -> {
                OutlinedTextField(
                    value = subject,
                    onValueChange = { subject = it },
                    label = { Text("Subject") },
                    modifier = Modifier.fillMaxWidth()
                )
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(
                    value = transcript,
                    onValueChange = { transcript = it },
                    label = { Text("Lecture Audio / Board OCR") },
                    modifier = Modifier.fillMaxWidth()
                )
                Spacer(Modifier.height(12.dp))
                Button(
                    onClick = {
                        scope.launch {
                            outputLog = runCatching {
                                api.captureLecture(
                                    LectureCapturePayload(
                                        mode = "offline",
                                        subject = subject,
                                        transcript = transcript,
                                        confusion_timestamps = listOf("10:15")
                                    )
                                )
                            }.getOrElse { "Error: ${it.message}" }
                        }
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = amber)
                ) {
                    Text("Capture & Sync Notes", color = bgDark, fontWeight = FontWeight.Bold)
                }
            }
            1 -> {
                Text(
                    "Launch the Floating Smart Pill over Zoom, Google Meet, or YouTube for 1-tap 'Catch Me Up' & 'Mark Confusion'.",
                    color = Color.LightGray,
                    fontSize = 14.sp
                )
                Spacer(Modifier.height(12.dp))
                Button(
                    onClick = onToggleOverlay,
                    colors = ButtonDefaults.buttonColors(containerColor = cyan)
                ) {
                    Text("Toggle Floating Smart Pill", color = bgDark, fontWeight = FontWeight.Bold)
                }
            }
            2 -> {
                Button(
                    onClick = {
                        scope.launch {
                            outputLog = runCatching { api.getLatestSchedule() }.getOrElse { "Error: ${it.message}" }
                        }
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = amber)
                ) {
                    Text("Load Adaptive Exam Timetable", color = bgDark, fontWeight = FontWeight.Bold)
                }
            }
            3 -> {
                OutlinedTextField(
                    value = tutorQuestion,
                    onValueChange = { tutorQuestion = it },
                    label = { Text("Ask Grounded AI Tutor (Hinglish / ELI5)") },
                    modifier = Modifier.fillMaxWidth()
                )
                Spacer(Modifier.height(12.dp))
                Button(
                    onClick = {
                        scope.launch {
                            outputLog = runCatching {
                                api.askTutor(TutorPayload(question = tutorQuestion, subject = subject, style = "hinglish"))
                            }.getOrElse { "Error: ${it.message}" }
                        }
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = cyan)
                ) {
                    Text("Ask Exam Tutor", color = bgDark, fontWeight = FontWeight.Bold)
                }
            }
        }

        Spacer(Modifier.height(18.dp))
        Card(colors = CardDefaults.cardColors(containerColor = cardBg), modifier = Modifier.fillMaxWidth()) {
            Text(outputLog, color = Color(0xFFE2E8F0), fontSize = 12.sp, modifier = Modifier.padding(12.dp))
        }
    }
}
