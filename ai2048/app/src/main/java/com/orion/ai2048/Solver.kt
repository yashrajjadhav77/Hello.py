package com.orion.ai2048

/**
 * The 2048 brain: an expectimax search with the classic 2048 AI heuristic
 * (empty cells, merges, monotonicity, tile sum — after the well-known 2048 AI).
 *
 * The board is 16 exponents: 0 = empty, 1 = 2, 2 = 4, 3 = 8 … (a tile 2^k is k).
 * No AI model, no network: pure search, instant, free.
 */
object Solver {
    const val UP = 0
    const val RIGHT = 1
    const val DOWN = 2
    const val LEFT = 3

    private const val LOST_PENALTY = 200000.0
    private const val MONO_POWER = 4.0
    private const val MONO_WEIGHT = 47.0
    private const val SUM_POWER = 3.5
    private const val SUM_WEIGHT = 11.0
    private const val MERGES_WEIGHT = 700.0
    private const val EMPTY_WEIGHT = 270.0

    private val powMono = DoubleArray(20) { Math.pow(it.toDouble(), MONO_POWER) }
    private val powSum = DoubleArray(20) { Math.pow(it.toDouble(), SUM_POWER) }

    /** How good a board is. Bigger is better. */
    fun evaluate(b: IntArray): Double {
        var sum = 0.0
        var empty = 0
        var merges = 0
        var prev = 0
        var counter = 0
        for (i in 0 until 16) {
            val rank = b[i]
            if (rank == 0) {
                empty++
            } else {
                sum += powSum[rank.coerceAtMost(19)]
                if (prev == rank) {
                    counter++
                } else if (counter > 0) {
                    merges += 1 + counter
                    counter = 0
                }
                prev = rank
            }
        }
        if (counter > 0) merges += 1 + counter

        var monoLeft = 0.0
        var monoRight = 0.0
        for (i in 1 until 16) {
            if (i % 4 == 0) continue
            val a = b[i - 1]
            val c = b[i]
            val pa = powMono[a.coerceAtMost(19)]
            val pc = powMono[c.coerceAtMost(19)]
            if (a > c) monoLeft += pa - pc else monoRight += pc - pa
        }
        return LOST_PENALTY + EMPTY_WEIGHT * empty + MERGES_WEIGHT * merges -
            MONO_WEIGHT * Math.min(monoLeft, monoRight) - SUM_WEIGHT * sum
    }

    /** Slide one row to the left: [2,2,4,0] -> [3,2,0,0]. */
    private fun slide(row: IntArray): IntArray {
        val out = IntArray(4)
        var n = 0
        var i = 0
        while (i < 4) {
            val v = row[i]
            if (v == 0) {
                i++
                continue
            }
            if (i + 1 < 4 && row[i + 1] == v) {
                out[n++] = v + 1
                i += 2
            } else {
                out[n++] = v
                i++
            }
        }
        return out
    }

    /** The board after a swipe, or null when nothing would move. */
    fun move(b: IntArray, dir: Int): IntArray? {
        val out = IntArray(16)
        val src = IntArray(4)
        for (line in 0 until 4) {
            for (k in 0 until 4) {
                src[k] = when (dir) {
                    LEFT -> b[line * 4 + k]
                    RIGHT -> b[line * 4 + (3 - k)]
                    UP -> b[k * 4 + line]
                    else -> b[(3 - k) * 4 + line]
                }
            }
            val sl = slide(src)
            for (k in 0 until 4) {
                val v = sl[k]
                when (dir) {
                    LEFT -> out[line * 4 + k] = v
                    RIGHT -> out[line * 4 + (3 - k)] = v
                    UP -> out[k * 4 + line] = v
                    else -> out[(3 - k) * 4 + line] = v
                }
            }
        }
        return if (out.contentEquals(b)) null else out
    }

    fun canMove(b: IntArray): Boolean = (0 until 4).any { move(b, it) != null }

    /** A stable key for one board at one depth (4 bits per cell, 5 bits depth). */
    private fun key(b: IntArray, depth: Int): Long {
        var h = 0L
        for (i in 0 until 16) h = (h shl 4) or b[i].coerceAtMost(15).toLong()
        return (h shl 5) or (depth.coerceIn(0, 31).toLong())
    }

    private val cache = HashMap<Long, Double>()

    /** A branch this unlikely is cut off (the classic 2048 AI's pruning): lets the search go deeper. */
    private const val PROB_CUTOFF = 0.0001

    /**
     * The best direction for this board, or -1 when no move is possible (game over).
     * depth = plies looked ahead.
     */
    fun bestMove(board: IntArray, depth: Int = 4): Int {
        cache.clear()
        return bestAt(board, depth)
    }

    /**
     * Search as deep as the time budget allows: depth 2, 3, 4 … until a depth would take
     * longer than `budgetMs`. Returns the best move from the last depth that finished.
     * This is what the player uses: more time on a phone's fast chip, a safe answer on a slow one.
     */
    fun bestMoveTimed(board: IntArray, budgetMs: Long = 400): Int {
        cache.clear()
        val deadline = System.currentTimeMillis() + budgetMs
        var best = -1
        for (depth in 2..8) {
            val dir = bestAt(board, depth)
            if (dir >= 0) best = dir
            if (System.currentTimeMillis() >= deadline) break
        }
        return best
    }

    private fun bestAt(board: IntArray, depth: Int): Int {
        var bestDir = -1
        var bestVal = Double.NEGATIVE_INFINITY
        for (d in 0 until 4) {
            val nb = move(board, d) ?: continue
            val v = chance(nb, depth - 1, 1.0)
            if (v > bestVal) {
                bestVal = v
                bestDir = d
            }
        }
        return bestDir
    }

    /** After a move: a 2 (90%) or a 4 (10%) appears in one of the empty cells. */
    private fun chance(b: IntArray, depth: Int, cprob: Double): Double {
        if (depth <= 0 || cprob < PROB_CUTOFF) return evaluate(b)
        val empties = IntArray(16)
        var n = 0
        for (i in 0 until 16) if (b[i] == 0) empties[n++] = i
        if (n == 0) return evaluate(b)
        val cacheable = cprob >= 0.01
        val k = key(b, depth)
        if (cacheable) cache[k]?.let { return it }
        val p = cprob / n
        var total = 0.0
        for (i in 0 until n) {
            val cell = empties[i]
            b[cell] = 1
            total += 0.9 * maxNode(b, depth - 1, p * 0.9)
            b[cell] = 2
            total += 0.1 * maxNode(b, depth - 1, p * 0.1)
            b[cell] = 0
        }
        if (cacheable && cache.size < 600000) cache[k] = total
        return total
    }

    /** The player's turn: take the best of the four swipes. */
    private fun maxNode(b: IntArray, depth: Int, cprob: Double): Double {
        if (depth <= 0 || cprob < PROB_CUTOFF) return evaluate(b)
        val cacheable = cprob >= 0.01
        val k = key(b, depth)
        if (cacheable) cache[k]?.let { return it }
        var best = Double.NEGATIVE_INFINITY
        for (d in 0 until 4) {
            val nb = move(b, d) ?: continue
            val v = chance(nb, depth - 1, cprob)
            if (v > best) best = v
        }
        val v = if (best == Double.NEGATIVE_INFINITY) evaluate(b) else best
        if (cacheable && cache.size < 600000) cache[k] = v
        return v
    }

    /** The classic 2048 app's score for a board (the sum of merged tiles). */
    fun score(board: IntArray): Int {
        var s = 0
        for (v in board) if (v > 0) s += (1 shl v)
        return s
    }

    /** "2 4 …" text for logs and tests. */
    fun text(b: IntArray): String = (0 until 4).joinToString("\n") { r ->
        (0 until 4).joinToString(" ") { c -> if (b[r * 4 + c] == 0) "." else (1 shl b[r * 4 + c]).toString() }
    }
}
