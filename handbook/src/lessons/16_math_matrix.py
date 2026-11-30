from lib import *


LESSON("Basics", "Walking a matrix", """
<p>A matrix with m rows and n columns is a list of rows: <code>grid[r][c]</code>. Most matrix problems are about visiting cells in a particular order without going out of bounds.</p>
<div class="pic">diagonal (top-left → bottom-right): same  r − c
anti-diagonal (top-right → bottom-left): same r + c
flat index k  ↔  (k // n, k % n)
rotate 90° clockwise: (r, c) → (c, n − 1 − r)  =  transpose, then reverse each row</div>
<ul>
<li><b>Spiral</b>: keep four boundaries and shrink them after each lap, instead of tracking visited cells.</li>
<li><b>Neighbours</b>: loop over the 4 or 8 offsets and check bounds once.</li>
<li><b>Grid as a 1-D array</b>: shifting, binary search and rotation are often easier on the flat index.</li>
</ul>
""", practice=[59, 498, 766, 1572, 1260])


@LD
def spiral_lesson():
    n = 4
    grid = [[0] * n for _ in range(n)]
    top, bottom, left, right, v = 0, n - 1, 0, n - 1, 1
    while top <= bottom and left <= right:
        for c in range(left, right + 1):
            grid[top][c] = v; v += 1
        for r in range(top + 1, bottom + 1):
            grid[r][right] = v; v += 1
        for c in range(right - 1, left - 1, -1):
            grid[bottom][c] = v; v += 1
        for r in range(bottom - 1, top, -1):
            grid[r][left] = v; v += 1
        T(f"One lap around the layer between rows {top}–{bottom}", G("grid", grid, ok=[(r, c) for r in range(n) for c in range(n) if grid[r][c]]))
        top, bottom, left, right = top + 1, bottom - 1, left + 1, right - 1
    return grid


LESSON("Core", "In-place matrix tricks", """
<p>"Do it in place" means O(1) extra memory, so you can't copy the grid. Two standard tricks:</p>
<ul>
<li><b>Encode old and new state together</b>: Game of Life uses 2 for "was alive, now dead" and 3 for "was dead, now alive", so neighbour counts still see the old state. Set Matrix Zeroes (Arrays topic) uses the first row and column as markers.</li>
<li><b>Compare by index mapping</b> instead of building rotated copies: rotation k maps (i, j) to a known position, so you can test all four rotations in one pass.</li>
</ul>
""", practice=[289, 1886, 2133])


LESSON("Core", "Number theory: primes, GCD and factors", """
<ul>
<li><b>Sieve of Eratosthenes</b>: mark multiples of each prime starting at p² (smaller multiples were crossed out by smaller primes). All primes below n in O(n log log n).</li>
<li><b>Euclid's algorithm</b>: gcd(a, b) = gcd(b, a mod b). The same idea finds the "GCD" of strings: a common repeating unit exists only if s1 + s2 == s2 + s1.</li>
<li><b>Counting factors</b>: trailing zeros of n! = number of 5s in its prime factorisation = n//5 + n//25 + n//125 + …</li>
<li><b>Cycle detection</b>: any function applied repeatedly either reaches a fixed point or loops; Floyd's slow/fast pointers detect the loop in O(1) memory.</li>
</ul>
""", practice=[204, 1979, 1071, 172, 202])


LESSON("Core", "Modular arithmetic and fast power", """
<p>When answers explode, problems ask for them "mod 1e9+7". Take the mod after every addition and multiplication — the result is the same, and numbers stay small.</p>
<p><b>Fast power</b> computes xⁿ in O(log n) multiplications by reading n in binary: square the base each step and multiply it into the result when the current bit is 1. It's how <code>pow(x, n, m)</code> works, how RSA encrypts, and it turns "count strings of length 10¹⁵" into 50 steps. The topic demo shows it step by step.</p>
""", practice=[372, 1922])


LESSON("Advanced", "Arithmetic on strings and digit arrays", """
<p>Numbers that are too long for a 64-bit integer arrive as strings or digit lists. Do grade-school arithmetic by hand:</p>
<ul>
<li><b>Add one</b>: walk from the right, turn 9s into 0s while carrying.</li>
<li><b>Multiply</b>: digit i times digit j contributes to positions i + j and i + j + 1 of a result array of length m + n; carry as you go.</li>
<li><b>Change of base</b>: Excel columns are base 26 without a zero digit, so subtract 1 before each <code>divmod</code>.</li>
</ul>
""", practice=[66, 43, 168])


LESSON("Advanced", "Geometry without floating point", """
<p>Floats break equality tests (0.1 + 0.2 != 0.3), so geometry questions use integers wherever possible:</p>
<ul>
<li>Collinearity: points are on one line when the cross product (x2 − x1)(y3 − y1) − (y2 − y1)(x3 − x1) is 0.</li>
<li>Slopes as hash keys: reduce (dy, dx) by their gcd and fix the sign, so 2/4 and −1/−2 become the same key.</li>
<li>Rectangle overlap: project onto each axis; they overlap only if both projections overlap with positive length.</li>
</ul>
""", practice=[836, 149])
