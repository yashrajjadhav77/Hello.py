package com.orion.ai2048

import android.content.Context
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.provider.Settings
import android.view.Gravity
import android.view.WindowManager
import android.widget.TextView

/** The floating button over the game: shows the state, tap to start or stop the AI. */
object Bubble {
    private var view: TextView? = null
    private var wm: WindowManager? = null

    fun canDraw(c: Context): Boolean = Build.VERSION.SDK_INT < 23 || Settings.canDrawOverlays(c)

    fun show(context: Context) {
        if (view != null || !canDraw(context)) return
        val c = context.applicationContext
        val w = c.getSystemService(Context.WINDOW_SERVICE) as WindowManager
        val tv = TextView(c).apply {
            text = label()
            setTextColor(Color.parseColor("#FFE3BD"))
            textSize = 13f
            setPadding(28, 16, 28, 16)
            background = GradientDrawable().apply {
                setColor(Color.parseColor("#CC1A0A06"))
                setStroke(2, Color.parseColor("#FFB46A"))
                cornerRadius = 60f
            }
            setOnClickListener { toggle() }
        }
        val lp = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = 24
            y = 140
        }
        try {
            w.addView(tv, lp)
            view = tv
            wm = w
        } catch (_: Exception) {
        }
    }

    fun hide() {
        val v = view ?: return
        try {
            wm?.removeView(v)
        } catch (_: Exception) {
        }
        view = null
        wm = null
    }

    fun update() {
        view?.post { view?.text = label() }
    }

    private fun label(): String {
        val s = AutoService.instance
        return if (s != null && AutoService.running) "2048 AI · ${AutoService.moves} moves" else "2048 AI · off"
    }

    private fun toggle() {
        val s = AutoService.instance ?: return
        if (AutoService.running) s.stop() else s.start()
        view?.text = label()
    }
}
