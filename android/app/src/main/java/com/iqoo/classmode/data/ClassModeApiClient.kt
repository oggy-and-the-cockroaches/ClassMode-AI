package com.iqoo.classmode.data

import com.google.gson.Gson
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.concurrent.TimeUnit

data class LectureCapturePayload(
    val mode: String,
    val subject: String,
    val transcript: String,
    val board_ocr: String = "",
    val language_hint: String = "Hinglish",
    val confusion_timestamps: List<String> = emptyList()
)

data class ConfusionPayload(
    val subject: String,
    val topic: String,
    val timestamp_label: String,
    val note: String = ""
)

data class CatchMeUpPayload(
    val subject: String,
    val recent_transcript: String,
    val slide_ocr: String = "",
    val platform: String = "Zoom / Meet / YouTube"
)

data class TutorPayload(
    val question: String,
    val subject: String? = null,
    val style: String = "hinglish",
    val include_drill: Boolean = true
)

class ClassModeApiClient(
    // Default emulator loopback; update to laptop LAN IP for physical iQOO device
    var baseUrl: String = "http://10.0.2.2:8000"
) {
    private val client = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(30, TimeUnit.SECONDS)
        .build()

    private val gson = Gson()
    private val jsonMedia = "application/json; charset=utf-8".toMediaType()

    suspend fun captureLecture(payload: LectureCapturePayload): String =
        postJson("/api/lectures/capture", gson.toJson(payload))

    suspend fun markConfusion(payload: ConfusionPayload): String =
        postJson("/api/confusion", gson.toJson(payload))

    suspend fun catchMeUp(payload: CatchMeUpPayload): String =
        postJson("/api/overlay/catch-me-up", gson.toJson(payload))

    suspend fun askTutor(payload: TutorPayload): String =
        postJson("/api/tutor/ask", gson.toJson(payload))

    suspend fun getLatestSchedule(): String = get("/api/schedule/latest")

    private suspend fun postJson(path: String, bodyJson: String): String = withContext(Dispatchers.IO) {
        val req = Request.Builder()
            .url("$baseUrl$path")
            .post(bodyJson.toRequestBody(jsonMedia))
            .build()
        client.newCall(req).execute().use { resp ->
            resp.body?.string() ?: "{}"
        }
    }

    private suspend fun get(path: String): String = withContext(Dispatchers.IO) {
        val req = Request.Builder()
            .url("$baseUrl$path")
            .get()
            .build()
        client.newCall(req).execute().use { resp ->
            resp.body?.string() ?: "{}"
        }
    }
}
