package com.jarvis.phone

import android.app.Activity
import android.content.Intent
import android.os.Build
import app.tauri.annotation.Command
import app.tauri.annotation.TauriPlugin
import app.tauri.plugin.Invoke
import app.tauri.plugin.JSObject
import app.tauri.plugin.Plugin

/**
 * Keeps Jarvis alive in the background: a foreground service with a small notification, so
 * "Hey Jarvis" keeps listening when the app is not on screen (frontend calls it while
 * Hands-free is on).
 */
@TauriPlugin
class KeepPlugin(private val activity: Activity) : Plugin(activity) {
    @Command
    fun start(invoke: Invoke) {
        val i = Intent(activity, KeepService::class.java)
        if (Build.VERSION.SDK_INT >= 26) activity.startForegroundService(i) else activity.startService(i)
        invoke.resolve(JSObject())
    }

    @Command
    fun stop(invoke: Invoke) {
        activity.stopService(Intent(activity, KeepService::class.java))
        invoke.resolve(JSObject())
    }

    /** When the background ears last heard "Hey Jarvis" (0 = never). The page opens its mic when it is fresh. */
    @Command
    fun woken(invoke: Invoke) {
        val at = activity.getSharedPreferences(KeepService.PREFS, android.content.Context.MODE_PRIVATE)
            .getLong(KeepService.KEY_WAKE_AT, 0L)
        invoke.resolve(JSObject().apply { put("at", at) })
    }
}
