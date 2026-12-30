package com.orion.ai2048

import android.graphics.Bitmap
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import kotlinx.coroutines.tasks.await
import kotlin.math.ln

/** One read of the game board: the 4×4 exponents and where the board is on the screen. */
data class Board(val cells: IntArray, val cx: Float, val cy: Float, val step: Float)

/**
 * Reads the board out of a screenshot with on-device text recognition (ML Kit, no internet).
 * Every tile number (2, 4, 8 … 131072) becomes a word with a box; the boxes are grouped into
 * four columns and four rows. A board with a tile in every row and column reads exactly;
 * until then the reader says "not yet" and the player waits a moment.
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

        // The board's centre and one cell's size, from the cluster centres.
        val colCentres = centres(tiles.map { it.cx }, colOf, 4)
        val rowCentres = centres(tiles.map { it.cy }, rowOf, 4)
        val cx = colCentres.average().toFloat()
        val cy = rowCentres.average().toFloat()
        val step = ((colCentres[3] - colCentres[0]) / 3.0 + (rowCentres[3] - rowCentres[0]) / 3.0).toFloat() / 2f
        if (step <= 1f) return null
        return Board(cells, cx, cy, step)
    }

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
