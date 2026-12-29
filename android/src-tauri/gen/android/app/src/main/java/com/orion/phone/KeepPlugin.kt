package com.orion.phone

import android.app.Activity
import android.content.Intent
import android.os.Build
import app.tauri.annotation.Command
import app.tauri.annotation.TauriPlugin
import app.tauri.plugin.Invoke
import app.tauri.plugin.JSObject
import app.tauri.plugin.Plugin

/**
 * Keeps ORION alive in the background: a foreground service with a small notification, so
 * "Hey ORION" keeps listening when the app is not on screen (frontend calls it while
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

    /** Whether Android lets ORION draw over other apps (needed to open itself from the background). */
    @Command
    fun canOverlay(invoke: Invoke) {
        val ok = Build.VERSION.SDK_INT < 23 || android.provider.Settings.canDrawOverlays(activity)
        invoke.resolve(JSObject().apply { put("ok", ok) })
    }

    /** Opens Android's "Display over other apps" page for ORION. */
    @Command
    fun overlay(invoke: Invoke) {
        if (Build.VERSION.SDK_INT >= 23) {
            activity.startActivity(
                Intent(
                    android.provider.Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    android.net.Uri.parse("package:${activity.packageName}")
                )
            )
        }
        invoke.resolve(JSObject())
    }

    /** What the background ears are doing (Settings → Voice shows this). */
    @Command
    fun status(invoke: Invoke) {
        val prefs = activity.getSharedPreferences(KeepService.PREFS, android.content.Context.MODE_PRIVATE)
        invoke.resolve(JSObject().apply {
            put("visible", KeepService.appVisible)
            put("listening", KeepService.instance?.isListening() ?: false)
            put("state", prefs.getString("state", "") ?: "")
            put("heard", prefs.getString("heard", "") ?: "")
            put("error", prefs.getString("error", "") ?: "")
        })
    }

    /** When the background ears last heard "Hey ORION" (0 = never). The page opens its mic when it is fresh. */
    @Command
    fun woken(invoke: Invoke) {
        val at = activity.getSharedPreferences(KeepService.PREFS, android.content.Context.MODE_PRIVATE)
            .getLong(KeepService.KEY_WAKE_AT, 0L)
        invoke.resolve(JSObject().apply { put("at", at) })
    }
}
