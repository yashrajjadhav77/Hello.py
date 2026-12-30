package com.orion.ai2048

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.content.Context
import android.graphics.Bitmap
import android.graphics.Path
import android.view.Display
import android.view.accessibility.AccessibilityEvent
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlin.coroutines.resume

/**
 * The player. An AccessibilityService that, while it runs:
 *   screenshot → read the 4×4 board → expectimax best move → swipe, over and over.
 * Works on any 2048 game on screen: nothing about the game is hard-coded but the board shape.
 */
class AutoService : AccessibilityService() {

    companion object {
        @Volatile var instance: AutoService? = null
        @Volatile var running = false
        @Volatile var status = "idle"
        @Volatile var moves = 0
        @Volatile var lastMove = ""

        /** Is the user's accessibility service on (Settings → Accessibility → ORION 2048)? */
        fun enabled(c: Context): Boolean {
            val list = android.provider.Settings.Secure.getString(
                c.contentResolver,
                android.provider.Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES
            ) ?: return false
            return list.contains(c.packageName + "/" + AutoService::class.java.name) ||
                list.contains(c.packageName + "/.AutoService")
        }
    }

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private var job: Job? = null
    private val reader = BoardReader()

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
        if (running) start()
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {}
    override fun onInterrupt() {}

    override fun onDestroy() {
        instance = null
        running = false
        job?.cancel()
        super.onDestroy()
    }

    fun start() {
        if (job?.isActive == true) return
        running = true
        status = "starting"
        moves = 0
        lastMove = ""
        Bubble.update(this)
        job = scope.launch {
            while (running) {
                val shot = grab()
                if (shot == null) {
                    status = "screen capture failed"
                    Bubble.update(this@AutoService)
                    delay(700)
                    continue
                }
                val board = try {
                    reader.read(shot)
                } catch (e: Exception) {
                    status = "read failed: ${e.message}"
                    null
                }
                if (board == null) {
                    status = "waiting for the board (a tile in every row and column)"
                    Bubble.update(this@AutoService)
                    delay(500)
                    continue
                }
                val dir = Solver.bestMove(board.cells, 4)
                if (dir < 0) {
                    status = "game over — no move left"
                    running = false
                    Bubble.update(this@AutoService)
                    break
                }
                if (!swipe(dir, board)) {
                    status = "swipe failed"
                    Bubble.update(this@AutoService)
                    delay(300)
                    continue
                }
                moves++
                lastMove = name(dir)
                status = "playing"
                Bubble.update(this@AutoService)
                delay(300)
            }
        }
    }

    fun stop() {
        running = false
        job?.cancel()
        job = null
        status = "stopped"
        Bubble.update(this)
    }

    private fun name(dir: Int): String = when (dir) {
        Solver.UP -> "up"
        Solver.RIGHT -> "right"
        Solver.DOWN -> "down"
        else -> "left"
    }

    /** The screen, as a software bitmap. AccessibilityService.takeScreenshot needs Android 11+. */
    private suspend fun grab(): Bitmap? = suspendCancellableCoroutine { cont ->
        try {
            takeScreenshot(Display.DEFAULT_DISPLAY, mainExecutor, object : TakeScreenshotCallback {
                override fun onSuccess(result: ScreenshotResult) {
                    var bmp: Bitmap? = null
                    try {
                        val hb = result.hardwareBuffer
                        bmp = Bitmap.wrapHardwareBuffer(hb, result.colorSpace)
                            ?.copy(Bitmap.Config.ARGB_8888, false)
                        hb.close()
                    } catch (_: Exception) {
                    }
                    cont.resume(bmp)
                }

                override fun onFailure(errorCode: Int) {
                    cont.resume(null)
                }
            })
        } catch (e: Exception) {
            cont.resume(null)
        }
    }

    /** Swipe across the board's centre in that direction. */
    private fun swipe(dir: Int, b: Board): Boolean {
        val dist = b.step * 1.2f
        val dx = when (dir) {
            Solver.LEFT -> -1f
            Solver.RIGHT -> 1f
            else -> 0f
        }
        val dy = when (dir) {
            Solver.UP -> -1f
            Solver.DOWN -> 1f
            else -> 0f
        }
        val path = Path()
        path.moveTo(b.cx - dx * dist / 2f, b.cy - dy * dist / 2f)
        path.lineTo(b.cx + dx * dist / 2f, b.cy + dy * dist / 2f)
        val gesture = GestureDescription.Builder()
            .addStroke(GestureDescription.StrokeDescription(path, 0, 120))
            .build()
        return dispatchGesture(gesture, null, null)
    }
}
