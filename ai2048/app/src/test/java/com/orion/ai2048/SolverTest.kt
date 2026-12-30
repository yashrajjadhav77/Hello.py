package com.orion.ai2048

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.random.Random

class SolverTest {

    private fun board(vararg rows: IntArray): IntArray {
        val b = IntArray(16)
        for (r in 0 until 4) for (c in 0 until 4) b[r * 4 + c] = rows[r][c]
        return b
    }

    @Test
    fun mergeTwoEqualTiles() {
        val b = board(intArrayOf(1, 1, 0, 0), intArrayOf(0, 0, 0, 0), intArrayOf(0, 0, 0, 0), intArrayOf(0, 0, 0, 0))
        val left = Solver.move(b, Solver.LEFT)
        assertNotNull(left)
        assertEquals(2, left!![0])
        assertEquals(0, left[1])
        val right = Solver.move(b, Solver.RIGHT)!!
        assertEquals(2, right[3])
        assertEquals(0, right[2])
    }

    @Test
    fun mergesOncePerMove() {
        // 2 2 2 2 -> 4 4 0 0 (not 8)
        val b = board(intArrayOf(1, 1, 1, 1), intArrayOf(0, 0, 0, 0), intArrayOf(0, 0, 0, 0), intArrayOf(0, 0, 0, 0))
        val left = Solver.move(b, Solver.LEFT)!!
        assertEquals(2, left[0])
        assertEquals(2, left[1])
        assertEquals(0, left[2])
    }

    @Test
    fun noChangeIsNull() {
        val b = board(intArrayOf(1, 0, 0, 0), intArrayOf(0, 0, 0, 0), intArrayOf(0, 0, 0, 0), intArrayOf(0, 0, 0, 0))
        assertNull(Solver.move(b, Solver.LEFT))
        assertNull(Solver.move(b, Solver.UP))
        assertNotNull(Solver.move(b, Solver.RIGHT))
    }

    @Test
    fun verticalMoves() {
        val b = board(intArrayOf(1, 0, 0, 0), intArrayOf(1, 0, 0, 0), intArrayOf(0, 0, 0, 0), intArrayOf(0, 0, 0, 0))
        val up = Solver.move(b, Solver.UP)!!
        assertEquals(2, up[0])
        val down = Solver.move(b, Solver.DOWN)!!
        assertEquals(2, down[12])
    }

    @Test
    fun noMovesMeansGameOver() {
        // a full board with no equal neighbours
        val b = board(
            intArrayOf(1, 2, 3, 4),
            intArrayOf(5, 6, 7, 8),
            intArrayOf(9, 10, 11, 12),
            intArrayOf(13, 14, 15, 16)
        )
        assertEquals(-1, Solver.bestMove(b, 2))
        assertTrue(!Solver.canMove(b))
    }

    @Test
    fun bestMoveIsALegalMove() {
        val b = board(intArrayOf(1, 2, 0, 0), intArrayOf(0, 3, 0, 0), intArrayOf(0, 0, 0, 0), intArrayOf(0, 0, 0, 0))
        val d = Solver.bestMove(b, 3)
        assertTrue(d in 0..3)
        assertNotNull(Solver.move(b, d))
    }

    /** Play a whole game against random spawns: the AI must reach a 256 tile quickly. */
    @Test
    fun theAiPlaysWell() {
        val rnd = Random(42)
        val b = IntArray(16)
        fun spawn() {
            val empty = (0 until 16).filter { b[it] == 0 }
            if (empty.isEmpty()) return
            b[empty[rnd.nextInt(empty.size)]] = if (rnd.nextInt(10) == 0) 2 else 1
        }
        spawn(); spawn()
        var moves = 0
        var best = 0
        while (moves < 1500) {
            val d = Solver.bestMove(b, 3)
            if (d < 0) break
            val nb = Solver.move(b, d)!!
            for (i in 0 until 16) b[i] = nb[i]
            spawn()
            moves++
            for (v in b) if (v > best) best = v
        }
        assertTrue("max tile exponent $best after $moves moves", best >= 8) // at least 256
    }
}
