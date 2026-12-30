package com.orion.ai2048

import android.graphics.Bitmap
import android.graphics.Color
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import kotlinx.coroutines.tasks.await
import kotlin.math.abs
import kotlin.math.floor

/** One read of the game board: the 4×4 exponents and where the board is on the screen. */
data class Board(val cells: IntArray, val cx: Float, val cy: Float, val step: Float)

/**
 * Reads the board out of a screenshot with on-device text recognition (ML Kit, no internet).
 *
 * The tile numbers become words with boxes. The grid is found from the picture itself: the board
 * is the big square that is not the page background (scan the middle column and the middle row),
 * so a board with only the two starting tiles reads as well as a full one. When that fails
 * (an odd theme), the numbers are grouped into four columns and four rows instead.
 */
class BoardReader {
    private val recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)

    private data class Num(val value: Int, val cx: Float, val cy: Float, val h: Float, val w: Float)

    suspend fun read(bitmap: Bitmap): Board? {
        val image = InputImage.fromBitmap(bitmap, 0)
        val result = recognizer.process(image).await()

        val nums = ArrayList<Num>()
        for (block in result.textBlocks) for (line in block.lines) for (el in line.elements) {
            val v = pow2(el.text) ?: continue
            val box = el.boundingBox ?: continue
            nums.add(Num(v, box.exactCenterX(), box.exactCenterY(), box.height().toFloat(), box.width().toFloat()))
        }
        if (nums.size < 2) return null

        // The tiles share one text height; the score header is usually another size.
        val hs = nums.map { it.h }.sorted()
        val medianH = hs[hs.size / 2]
        val tiles = nums.filter { it.h >= medianH * 0.7f && it.h <= medianH * 1.4f }
        if (tiles.size < 2) return null

        // 1) the board as a square on the screen: works with two tiles, from the first move
        val rect = boardRect(bitmap, tiles)
        if (rect != null) {
            val (x0, y0, s) = Triple(rect[0], rect[1], rect[2])
            val cells = IntArray(16)
            var ok = true
            for (t in tiles) {
                val c = floor((t.cx - x0) / s).toInt()
                val r = floor((t.cy - y0) / s).toInt()
                if (c !in 0..3 || r !in 0..3) {
                    ok = false
                    break
                }
                val cell = r * 4 + c
                if (cells[cell] != 0) {
                    ok = false
                    break
                }
                cells[cell] = exponent(t.value)
            }
            if (ok) return Board(cells, x0 + 2 * s, y0 + 2 * s, s)
        }

        // 2) fallback: group the numbers into four columns and four rows
        val ws = tiles.map { it.w }.sorted()
        val medianW = ws[ws.size / 2]

        val colOf = assign(tiles.map { it.cx }, medianW * 0.55f) ?: return null
        val rowOf = assign(tiles.map { it.cy }, medianH * 0.55f) ?: return null
        val cols = (colOf.maxOrNull() ?: return null) + 1
        val rows = (rowOf.maxOrNull() ?: return null) + 1
        if (cols != 4 || rows != 4) return null

        val cells = IntArray(16)
        for (i in tiles.indices) {
            val cell = rowOf[i] * 4 + colOf[i]
            if (cells[cell] != 0) return null // two numbers in one cell: a misread
            cells[cell] = exponent(tiles[i].value)
        }

        val colCentres = centres(tiles.map { it.cx }, colOf, 4)
        val rowCentres = centres(tiles.map { it.cy }, rowOf, 4)
        val cx = colCentres.average().toFloat()
        val cy = rowCentres.average().toFloat()
        val step = ((colCentres[3] - colCentres[0]) / 3.0 + (rowCentres[3] - rowCentres[0]) / 3.0).toFloat() / 2f
        if (step <= 1f) return null
        return Board(cells, cx, cy, step)
    }

    /**
     * The board square: [left, top, cellSize], or null when it cannot be told apart.
     *
     * A row through the tiles gives the left and right edges (the first and last pixels on that
     * row that are not the page background). Just inside the left edge is the board's own colour
     * (its border strip — no tile there). Walking up and down the middle of the screen until
     * that colour meets the page background gives the top and bottom.
     */
    private fun boardRect(bmp: Bitmap, tiles: List<Num>): FloatArray? {
        val w = bmp.width
        val h = bmp.height
        if (w < 100 || h < 100) return null
        val bg = modeColor(bmp, 0, (h * 0.05).toInt(), w, (h * 0.14).toInt()) ?: return null

        // A row through the tiles: left and right edges of the board on that row.
        val ym = tiles.map { it.cy }.sorted()[tiles.size / 2].toInt().coerceIn(1, h - 2)
        var xl = 0
        while (xl < w && near(bmp.getPixel(xl, ym), bg)) xl++
        var xr = w - 1
        while (xr > 0 && near(bmp.getPixel(xr, ym), bg)) xr--
        val width = (xr - xl + 1).toFloat()
        if (width < w * 0.4f) return null
        val s = width / 4f

        // The board's own colour: just inside its left edge (the border strip, no tile there).
        val boardColour = bmp.getPixel((xl + 3).coerceAtMost(w - 1), ym)

        // Top and bottom: from the tile row, walk up / down the middle of the screen until the
        // board's colour meets the page background.
        val cx = w / 2
        var yt = ym
        while (yt > 0 && !(near(bmp.getPixel(cx, yt), boardColour) && near(bmp.getPixel(cx, yt - 1), bg))) yt--
        var yb = ym
        while (yb < h - 1 && !(near(bmp.getPixel(cx, yb), boardColour) && near(bmp.getPixel(cx, yb + 1), bg))) yb++
        val side = (yb - yt + 1).toFloat()
        if (abs(side - width) > width * 0.15f) return null
        return floatArrayOf(xl.toFloat(), yt.toFloat(), s)
    }

    /** The most common colour of a region (colours bucketed so noise does not split them). */
    private fun modeColor(bmp: Bitmap, x0: Int, y0: Int, x1: Int, y1: Int): Int? {
        if (x1 <= x0 || y1 <= y0) return null
        val counts = HashMap<Int, Int>()
        var best = 0
        var bestC: Int? = null
        val stepX = maxOf(1, (x1 - x0) / 60)
        val stepY = maxOf(1, (y1 - y0) / 30)
        var y = y0
        while (y < y1) {
            var xx = x0
            while (xx < x1) {
                val c = bmp.getPixel(xx, y)
                val key = (Color.red(c) shr 4 shl 8) or (Color.green(c) shr 4 shl 4) or (Color.blue(c) shr 4)
                val n = (counts[key] ?: 0) + 1
                counts[key] = n
                if (n > best) {
                    best = n
                    bestC = c
                }
                xx += stepX
            }
            y += stepY
        }
        return bestC
    }

    private fun near(a: Int, b: Int): Boolean =
        abs(Color.red(a) - Color.red(b)) <= 40 &&
            abs(Color.green(a) - Color.green(b)) <= 40 &&
            abs(Color.blue(a) - Color.blue(b)) <= 40

    /** Group positions into clusters (4 expected): a new cluster when the gap is bigger than `gap`. */
    private fun assign(vals: List<Float>, gap: Float): IntArray? {
        if (vals.isEmpty()) return null
        val idx = vals.indices.sortedBy { vals[it] }
        val out = IntArray(vals.size)
        var cluster = 0
        out[idx[0]] = 0
        var prev = vals[idx[0]]
        for (i in 1 until idx.size) {
            val v = vals[idx[i]]
            if (v - prev > gap) cluster++
            out[idx[i]] = cluster
            prev = v
        }
        if (cluster + 1 > 4) return null
        return out
    }

    private fun centres(vals: List<Float>, ids: IntArray, n: Int): DoubleArray {
        val out = DoubleArray(n)
        val cnt = IntArray(n)
        for (i in vals.indices) {
            out[ids[i]] += vals[i].toDouble()
            cnt[ids[i]]++
        }
        for (i in 0 until n) out[i] = if (cnt[i] > 0) out[i] / cnt[i] else out[i]
        return out
    }

    /** "2" -> 2, "1024" -> 1024; only powers of two up to 2^17. */
    private fun pow2(raw: String): Int? {
        val t = raw.trim().replace(",", "").replace(" ", "")
        if (t.isEmpty() || t.length > 6 || !t.all { it.isDigit() }) return null
        val v = t.toIntOrNull() ?: return null
        if (v < 2 || v > 131072) return null
        if (v and (v - 1) != 0) return null
        return v
    }

    private fun exponent(v: Int): Int = Integer.numberOfTrailingZeros(v)

    fun close() {
        try {
            recognizer.close()
        } catch (_: Exception) {
        }
    }
}
