package com.jarvis.phone

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.util.Base64
import app.tauri.annotation.Command
import app.tauri.annotation.TauriPlugin
import app.tauri.plugin.Invoke
import app.tauri.plugin.JSObject
import app.tauri.plugin.Plugin

/**
 * "Share to Jarvis": text or an image sent from another app's share sheet lands here.
 * The page asks for it (plugin:jarvisshare|take) every few seconds; taking it clears the
 * intent so the same share is never asked twice.
 */
@TauriPlugin
class SharePlugin(private val activity: Activity) : Plugin(activity) {
    @Command
    fun take(invoke: Invoke) {
        val out = JSObject()
        val i = activity.intent
        if (i != null && i.action == Intent.ACTION_SEND) {
            val text = i.getStringExtra(Intent.EXTRA_TEXT) ?: i.getCharSequenceExtra(Intent.EXTRA_TEXT)?.toString()
            if (!text.isNullOrBlank()) out.put("text", text.take(4000))
            val uri: Uri? = if (Build.VERSION.SDK_INT >= 33)
                i.getParcelableExtra(Intent.EXTRA_STREAM, Uri::class.java)
            else @Suppress("DEPRECATION") (i.getParcelableExtra(Intent.EXTRA_STREAM) as? Uri)
            if (uri != null) {
                try {
                    val bytes = activity.contentResolver.openInputStream(uri)?.use { it.readBytes() }
                    if (bytes != null && bytes.size <= 4_000_000) {
                        val mime = activity.contentResolver.getType(uri) ?: "image/jpeg"
                        out.put("image", "data:$mime;base64," + Base64.encodeToString(bytes, Base64.NO_WRAP))
                    }
                } catch (_: Exception) {
                }
            }
            i.action = Intent.ACTION_MAIN // consumed
        }
        invoke.resolve(out)
    }
}
