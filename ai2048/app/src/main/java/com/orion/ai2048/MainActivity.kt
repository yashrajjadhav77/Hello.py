package com.orion.ai2048

import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

/** The setup screen: turn on the accessibility service, allow the floating button, start. */
class MainActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var start: Button
    private val ui = Handler(Looper.getMainLooper())
    private val tick = object : Runnable {
        override fun run() {
            refresh()
            ui.postDelayed(this, 500)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val d = resources.displayMetrics.density
        val pad = (18 * d).toInt()

        val col = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(pad, pad, pad, pad)
        }

        fun text(t: String, size: Float, color: Int): TextView = TextView(this).apply {
            text = t
            textSize = size
            setTextColor(color)
            setLineSpacing(0f, 1.15f)
        }

        col.addView(text("ORION 2048", 28f, Color.parseColor("#FFE3BD")))
        col.addView(text("An AI that plays any 2048 game on your phone — it reads the board and swipes the best move.", 15f, Color.parseColor("#B9A69C")))

        fun button(label: String, onClick: () -> Unit): Button = Button(this).apply {
            text = label
            textSize = 15f
            setOnClickListener { onClick() }
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply { topMargin = (12 * d).toInt() }
        }

        col.addView(button("1 · Turn on the accessibility service") {
            startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
        })
        col.addView(button("2 · Allow the floating button (display over other apps)") {
            startActivity(
                Intent(
                    Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:$packageName")
                )
            )
        })
        start = button("3 · Start the AI") { toggle() }
        col.addView(start)

        status = text("", 14f, Color.parseColor("#FFB46A"))
        col.addView(status)

        col.addView(text("How to play: open your 2048 game, make a few moves until every row and column has a tile, then tap the floating “2048 AI” button (or Start here). It keeps swiping while you leave it alone. Tap again to stop.", 14f, Color.parseColor("#B9A69C")))

        val scroll = ScrollView(this).apply {
            setBackgroundColor(Color.parseColor("#070203"))
            addView(col)
        }
        setContentView(scroll)
    }

    override fun onResume() {
        super.onResume()
        ui.post(tick)
        if (AutoService.enabled(this)) Bubble.show(this)
    }

    override fun onPause() {
        super.onPause()
        ui.removeCallbacks(tick)
    }

    private fun toggle() {
        val s = AutoService.instance
        if (s == null) {
            startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
            return
        }
        if (AutoService.running) s.stop() else s.start()
        refresh()
    }

    private fun refresh() {
        val acc = AutoService.enabled(this)
        val over = Bubble.canDraw(this)
        val s = AutoService.instance
        status.text = when {
            !acc -> "Step 1 is off: turn on “ORION 2048” in Accessibility."
            !over -> "Step 2 is off: allow display over other apps."
            s == null -> "Accessibility is on — go back to the game once, then return here."
            AutoService.running -> "Playing · ${AutoService.moves} moves · last: ${AutoService.lastMove}\n${AutoService.status}"
            else -> "Ready · ${AutoService.status}"
        }
        start.text = if (AutoService.running) "Stop the AI" else "Start the AI"
        start.visibility = if (s == null) View.GONE else View.VISIBLE
        if (acc && over) Bubble.show(this)
    }
}
