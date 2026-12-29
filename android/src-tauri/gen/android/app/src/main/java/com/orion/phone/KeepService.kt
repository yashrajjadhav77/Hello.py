package com.orion.phone

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import java.util.Locale

/**
 * Keeps ORION alive in the background AND listens for "Hey ORION" there.
 *
 * A foreground service with a small notification. While the app is on screen the page's
 * own recognizer listens (appVisible), so this one stays quiet; once the app is closed or
 * in the background this service runs the phone's speech recognizer in a loop. On
 * "Hey ORION" it says "Yes Sir", records the wake time (KeepPlugin|woken) and brings the
 * app to the front so the command can be spoken.
 */
class KeepService : Service() {
    companion object {
        @Volatile var appVisible = false // the page's own ears listen while the app is on screen
        @Volatile var instance: KeepService? = null // the running service, so the activity can pause/resume it
        private val WAKE = Regex("\\b(orion|or ?ion|orian|orien|oreon|orionn|oryon)\\b", RegexOption.IGNORE_CASE)
        const val PREFS = "orion_keep"
        const val KEY_WAKE_AT = "wake_at"
    }

    private val channelId = "orion_keep"
    private val id = 4101
    private val handler = Handler(Looper.getMainLooper())
    private var recognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var ttsReady = false
    private var listening = false
    private var lastWake = 0L

    fun isListening() = listening

    /** What the background ears last did, so Settings can say why "Hey ORION" isn't heard. */
    private fun note(key: String, value: String) {
        try {
            getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString(key, value).apply()
        } catch (_: Exception) {
        }
    }

    override fun onCreate() {
        super.onCreate()
        instance = this
        if (Build.VERSION.SDK_INT >= 26) {
            val nm = getSystemService(NotificationManager::class.java)
            if (nm.getNotificationChannel(channelId) == null) {
                nm.createNotificationChannel(
                    NotificationChannel(channelId, "ORION is listening", NotificationManager.IMPORTANCE_LOW)
                )
            }
        }
        tts = TextToSpeech(this) { status -> ttsReady = status == TextToSpeech.SUCCESS }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val open = PendingIntent.getActivity(
            this, 0, Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        val builder = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, channelId) else Notification.Builder(this)
        val n: Notification = builder
            .setContentTitle("ORION is listening")
            .setContentText("Say “Hey ORION”")
            .setSmallIcon(R.mipmap.ic_launcher)
            .setOngoing(true)
            .setContentIntent(open)
            .build()
        if (Build.VERSION.SDK_INT >= 34) startForeground(id, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
        else startForeground(id, n)
        startListening()
        return START_STICKY
    }

    /** The app came on screen: the page's own ears take the mic, stop the background ones. */
    fun pause() {
        handler.removeCallbacksAndMessages(null)
        listening = false
        note("state", "paused (app on screen)")
        try {
            recognizer?.cancel()
        } catch (_: Exception) {
        }
    }

    /** The app went off screen: listen for "Hey ORION" again. */
    fun resume() {
        if (!listening) startListening()
    }

    /** Listen for the wake word; the page's recognizer has the mic while the app is visible. */
    private fun startListening() {
        if (listening) return
        if (appVisible) {
            handler.postDelayed({ startListening() }, 500)
            return
        }
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            note("error", "no microphone permission")
            return
        }
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            note("error", "no speech recognizer on this phone")
            return
        }
        if (recognizer == null) recognizer = SpeechRecognizer.createSpeechRecognizer(this)
        recognizer?.setRecognitionListener(object : RecognitionListener {
            override fun onResults(results: Bundle?) {
                val said = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                note("heard", said.take(120))
                note("error", "")
                if (WAKE.containsMatchIn(said)) wake()
                restart(300)
            }

            override fun onError(error: Int) {
                note("error", "recognizer error $error")
                val quick = error == SpeechRecognizer.ERROR_NO_MATCH ||
                    error == SpeechRecognizer.ERROR_SPEECH_TIMEOUT ||
                    error == SpeechRecognizer.ERROR_CLIENT ||
                    error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY
                restart(if (quick) 300 else 1500)
            }

            override fun onReadyForSpeech(params: Bundle?) {}
            override fun onBeginningOfSpeech() {}
            override fun onRmsChanged(rmsdB: Float) {}
            override fun onBufferReceived(buffer: ByteArray?) {}
            override fun onEndOfSpeech() {}
            override fun onPartialResults(partialResults: Bundle?) {}
            override fun onEvent(eventType: Int, params: Bundle?) {}
        })
        val i = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault().toLanguageTag())
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false)
            // bias the recognizer towards the wake word (and the look words)
            putStringArrayListExtra("android.speech.extra.BIASING_STRINGS", arrayListOf("ORION", "Hey ORION", "orb mode", "humanoid mode"))
        }
        try {
            recognizer?.startListening(i)
            listening = true
            note("state", "listening")
        } catch (e: Exception) {
            listening = false
            note("error", "start failed: ${e.message}")
            restart(1500)
        }
    }

    private fun restart(delay: Long) {
        listening = false
        handler.postDelayed({ startListening() }, delay)
    }

    /** "Hey ORION" was heard in the background: say Yes Sir, record it, and open the app. */
    private fun wake() {
        val now = System.currentTimeMillis()
        if (now - lastWake < 2500) return
        lastWake = now
        getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putLong(KEY_WAKE_AT, now).apply()
        note("state", "woke")
        speak("Yes Sir")
        try {
            val i = Intent(this, MainActivity::class.java).apply {
                addFlags(
                    Intent.FLAG_ACTIVITY_NEW_TASK or
                        Intent.FLAG_ACTIVITY_SINGLE_TOP or
                        Intent.FLAG_ACTIVITY_REORDER_TO_FRONT
                )
                putExtra("orion_wake", now)
            }
            startActivity(i)
        } catch (_: Exception) {
        }
    }

    private fun speak(text: String) {
        val t = tts ?: return
        if (!ttsReady) return
        t.setLanguage(Locale.UK)
        t.speak(text, TextToSpeech.QUEUE_FLUSH, null, "orion-wake")
    }

    override fun onTaskRemoved(rootIntent: Intent?) {
        // swiped from recents: keep the service and its ears alive
        super.onTaskRemoved(rootIntent)
        handler.postDelayed({ startListening() }, 800)
    }

    override fun onDestroy() {
        instance = null
        handler.removeCallbacksAndMessages(null)
        try {
            recognizer?.destroy()
        } catch (_: Exception) {
        }
        recognizer = null
        try {
            tts?.shutdown()
        } catch (_: Exception) {
        }
        super.onDestroy()
        if (Build.VERSION.SDK_INT >= 24) stopForeground(STOP_FOREGROUND_REMOVE)
    }

    override fun onBind(intent: Intent?): IBinder? = null
}
