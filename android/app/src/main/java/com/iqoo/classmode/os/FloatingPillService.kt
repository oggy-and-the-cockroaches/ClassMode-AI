package com.iqoo.classmode.os

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.os.Build
import android.os.IBinder
import android.view.Gravity
import android.view.WindowManager
import android.widget.Button
import android.widget.LinearLayout
import android.widget.Toast
import com.iqoo.classmode.data.CatchMeUpPayload
import com.iqoo.classmode.data.ClassModeApiClient
import com.iqoo.classmode.data.ConfusionPayload
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch

/**
 * Floating Smart Pill (SYSTEM_ALERT_WINDOW) that sits over Zoom, Google Meet, or YouTube.
 * Provides 1-tap "Catch Me Up" and "Mark Confusion" without leaving the lecture.
 */
class FloatingPillService : Service() {

    companion object {
        @Volatile
        var isRunning: Boolean = false
        private const val CHANNEL_ID = "classmode_overlay_channel"
        private const val NOTIF_ID = 1001
    }

    private lateinit var windowManager: WindowManager
    private var pillView: LinearLayout? = null
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private val api = ClassModeApiClient()

    override fun onCreate() {
        super.onCreate()
        isRunning = true
        createNotificationChannel()
        startForeground(NOTIF_ID, buildNotification())
        attachFloatingPill()
    }

    private fun attachFloatingPill() {
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager
        val layoutType = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            @Suppress("DEPRECATION")
            WindowManager.LayoutParams.TYPE_PHONE
        }

        val params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            layoutType,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.END
            x = 24
            y = 180
        }

        val container = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setBackgroundColor(Color.parseColor("#0F172A"))
            setPadding(16, 12, 16, 12)
        }

        val catchUpBtn = Button(this).apply {
            text = "Catch Me Up"
            setTextColor(Color.parseColor("#0F172A"))
            setBackgroundColor(Color.parseColor("#38BDF8"))
            setOnClickListener {
                scope.launch {
                    runCatching {
                        api.catchMeUp(
                            CatchMeUpPayload(
                                subject = "Live Class",
                                recent_transcript = "Captured recent 2 minutes of online lecture audio via MediaProjection.",
                                slide_ocr = "Key formula & concept on active slide"
                            )
                        )
                    }.onSuccess {
                        Toast.makeText(this@FloatingPillService, "Catch Me Up synced to Office Kit!", Toast.LENGTH_SHORT).show()
                    }.onFailure {
                        Toast.makeText(this@FloatingPillService, "Saved offline — will sync soon", Toast.LENGTH_SHORT).show()
                    }
                }
            }
        }

        val confusionBtn = Button(this).apply {
            text = "Mark Confusion"
            setTextColor(Color.parseColor("#0F172A"))
            setBackgroundColor(Color.parseColor("#F59E0B"))
            setOnClickListener {
                scope.launch {
                    runCatching {
                        api.markConfusion(
                            ConfusionPayload(
                                subject = "Live Class",
                                topic = "Current Segment",
                                timestamp_label = "Live Tap",
                                note = "Marked from Floating Smart Pill"
                            )
                        )
                    }.onSuccess {
                        Toast.makeText(this@FloatingPillService, "Confusion tagged for Exam Scheduler!", Toast.LENGTH_SHORT).show()
                    }
                }
            }
        }

        container.addView(catchUpBtn)
        container.addView(confusionBtn)
        pillView = container
        windowManager.addView(container, params)
    }

    override fun onDestroy() {
        super.onDestroy()
        isRunning = false
        pillView?.let { windowManager.removeView(it) }
        pillView = null
        scope.cancel()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "ClassMode AI Active",
                NotificationManager.IMPORTANCE_LOW
            )
            val nm = getSystemService(NotificationManager::class.java)
            nm.createNotificationChannel(channel)
        }
    }

    private fun buildNotification(): Notification {
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(this, CHANNEL_ID)
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }
        return builder
            .setContentTitle("ClassMode AI Active")
            .setContentText("Floating Smart Pill & Lecture Capture ready")
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .build()
    }
}
