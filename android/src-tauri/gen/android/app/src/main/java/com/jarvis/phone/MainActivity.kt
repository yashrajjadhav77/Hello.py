package com.jarvis.phone

import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.view.View
import androidx.activity.SystemBarStyle
import androidx.activity.enableEdgeToEdge
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat

class MainActivity : TauriActivity() {
  // Shared text / the assistant button while Jarvis is already open: keep the new intent for SharePlugin.
  override fun onNewIntent(intent: Intent) {
    super.onNewIntent(intent)
    setIntent(intent)
  }

  // While the app is on screen the page's own ears listen; in the background KeepService does.
  override fun onResume() {
    super.onResume()
    KeepService.appVisible = true
    KeepService.instance?.pause() // the page's own recognizer has the mic while the app is on screen
  }

  override fun onPause() {
    KeepService.appVisible = false
    KeepService.instance?.resume() // off screen: the service listens for "Hey Jarvis"
    super.onPause()
  }

  override fun onCreate(savedInstanceState: Bundle?) {
    // Jarvis is always dark: light status and navigation icons, whatever the phone's theme.
    enableEdgeToEdge(SystemBarStyle.dark(Color.TRANSPARENT), SystemBarStyle.dark(Color.TRANSPARENT))
    super.onCreate(savedInstanceState)
    // Edge to edge, Android no longer makes room for the keyboard: lift Jarvis above it.
    ViewCompat.setOnApplyWindowInsetsListener(findViewById<View>(android.R.id.content)) { view, insets ->
      view.setPadding(0, 0, 0, insets.getInsets(WindowInsetsCompat.Type.ime()).bottom)
      insets
    }
  }
}
