from lib import *
from math import gcd

TOPIC(
    id="math-matrix", title="Math & Matrix", glyph="∑",
    blurb="The 'math and geometry' category: walking matrices in spirals and diagonals, in-place tricks, rotation and shifting; primes with a sieve, GCD and Euclid, modular arithmetic and fast exponentiation, big-number arithmetic on strings, cycle detection, and geometry with slopes and rectangles.",
    demo_title="Fast exponentiation: square the base, halve the exponent",
    theory="""
<h3>What it is</h3>
<p>These problems need a mathematical observation more than a data structure: a formula, a number-theory fact, or a clean way to walk a grid. Once you know the trick, the code is short.</p>
<h3>Tools you'll use constantly</h3>
<table>
<tr><th>Tool</th><th>Cost</th><th>Idea</th></tr>
<tr><td>Euclid's GCD</td><td>O(log min(a, b))</td><td>gcd(a, b) = gcd(b, a mod b); lcm = a·b / gcd</td></tr>
<tr><td>Sieve of Eratosthenes</td><td>O(n log log n)</td><td>cross out multiples of each prime from p² upwards</td></tr>
<tr><td>Fast power</td><td>O(log n)</td><td>xⁿ = (x²)^(n/2), times x when n is odd; take the mod at every step</td></tr>
<tr><td>Modular arithmetic</td><td>O(1)</td><td>(a·b) mod m = ((a mod m)·(b mod m)) mod m; answers "mod 1e9+7" keep numbers small</td></tr>
<tr><td>Floyd's cycle detection</td><td>O(λ + μ)</td><td>slow and fast pointers on any repeated function</td></tr>
<tr><td>Matrix index maths</td><td>O(1)</td><td>diagonals share i − j, anti-diagonals share i + j; flat index k ↔ (k // n, k % n)</td></tr>
</table>
<h3>Spot the pattern</h3>
<ul>
<li>"Spiral" or "layer by layer" → four boundaries (top, bottom, left, right) that shrink.</li>
<li>"Rotate 90°" → transpose then reverse each row; check a rotation by index mapping instead of copying.</li>
<li>"In place" on a grid → encode the old and new state in the same cell (e.g. 2 = was alive, now dead).</li>
<li>"mod 1e9+7" with a huge exponent → fast power.</li>
<li>"Count primes below n" → sieve. "Trailing zeros of n!" → count factors of 5.</li>
<li>"Points on a line" → normalised slope (dy/g, dx/g) as a hash key — never floats.</li>
</ul>
<h3>Python gotchas</h3>
<ul>
<li>Python ints never overflow, so interviewers may ask how you'd handle 32-bit limits; <code>pow(a, b, m)</code> is built in, but be ready to write it.</li>
<li><code>-7 // 2 == -4</code> and <code>-7 % 3 == 2</code> in Python (floor division), unlike C or Java.</li>
<li><code>math.gcd</code>, <code>math.lcm</code>, <code>math.isqrt</code> and <code>math.comb</code> exist.</li>
</ul>
""")


@D
def fast_power_demo():
    base, exp, mod, result = 3, 13, 1000, 1
    T(f"Compute 3^13 mod 1000. 13 in binary is {bin(13)[2:]}", V(base=base, exp=exp, result=result))
    while exp:
        if exp & 1:
            result = result * base % mod
            T(f"Lowest bit is 1 → multiply result by {base}", V(base=base, exp=exp, result=result))
        base = base * base % mod
        exp >>= 1
        T("Square the base, shift the exponent right", V(base=base, exp=exp, result=result))
    T(f"Done in O(log n) steps: 3^13 mod 1000 = {result}", V(result=result))
    return result


# 1 ---------------------------------------------------------------
Q(59, "Spiral Matrix II", "Medium", "Shrinking boundaries",
  "Fill an n × n matrix with 1..n² in clockwise spiral order.",
  [((3,), [[1, 2, 3], [8, 9, 4], [7, 6, 5]]), ((1,), [[1]]), ((4,), [[1, 2, 3, 4], [12, 13, 14, 5], [11, 16, 15, 6], [10, 9, 8, 7]])],
  ("Walk with a direction vector and a visited grid; turn right when the next cell is outside or filled.", "O(n²)", "O(n²)"),
  ("Keep top, bottom, left and right boundaries: fill the top row, right column, bottom row and left column of the current layer, then shrink all four.", "O(n²)", "O(1) extra"),
  viz=(3,))


@B
def generate_matrix(n):
    grid = [[0] * n for _ in range(n)]
    r = c = d = 0
    moves = [(0, 1), (1, 0), (0, -1), (-1, 0)]
    for v in range(1, n * n + 1):
        grid[r][c] = v
        nr, nc = r + moves[d][0], c + moves[d][1]
        if not (0 <= nr < n and 0 <= nc < n and grid[nr][nc] == 0):
            d = (d + 1) % 4
            nr, nc = r + moves[d][0], c + moves[d][1]
        r, c = nr, nc
    return grid


@O
def generate_matrix(n):
    grid = [[0] * n for _ in range(n)]
    top, bottom, left, right, v = 0, n - 1, 0, n - 1, 1
    while top <= bottom and left <= right:
        for c in range(left, right + 1):
            grid[top][c] = v; v += 1
        for r in range(top + 1, bottom + 1):
            grid[r][right] = v; v += 1
        if top < bottom:
            for c in range(right - 1, left - 1, -1):
                grid[bottom][c] = v; v += 1
        if left < right:
            for r in range(bottom - 1, top, -1):
                grid[r][left] = v; v += 1
        T(f"Layer done; shrink the boundaries", G("grid", grid, ok=[(r, c) for r in range(n) for c in range(n) if grid[r][c]]), V(top=top, bottom=bottom, left=left, right=right))
        top, bottom, left, right = top + 1, bottom - 1, left + 1, right - 1
    return grid


# 2 ---------------------------------------------------------------
Q(289, "Game of Life", "Medium", "Encode two states per cell",
  "Update the board in place to its next state: a live cell with 2 or 3 live neighbours survives, a dead cell with exactly 3 becomes alive, everything else dies or stays dead.",
  [(([[0, 1, 0], [0, 0, 1], [1, 1, 1], [0, 0, 0]],), [[0, 0, 0], [1, 0, 1], [0, 1, 1], [0, 1, 0]]), (([[1, 1], [1, 0]],), [[1, 1], [1, 1]])],
  ("Copy the board, count neighbours on the copy, write into the original.", "O(m·n)", "O(m·n)"),
  ("Mark changes in place with extra states: 2 = was alive, now dead; 3 = was dead, now alive. Neighbour counts treat 1 and 2 as 'was alive'. A second pass maps 2 → 0 and 3 → 1.", "O(m·n)", "O(1)"),
  inplace=0, viz=([[0, 1, 0], [0, 1, 0], [0, 1, 0]],))


@B
def game_of_life(board):
    old = [row[:] for row in board]
    m, n = len(old), len(old[0])
    for r in range(m):
        for c in range(n):
            live = sum(old[i][j] for i in range(r - 1, r + 2) for j in range(c - 1, c + 2)
                       if (i, j) != (r, c) and 0 <= i < m and 0 <= j < n)
            board[r][c] = 1 if live == 3 or (old[r][c] and live == 2) else 0


@O
def game_of_life(board):
    m, n = len(board), len(board[0])
    for r in range(m):
        for c in range(n):
            live = sum(board[i][j] in (1, 2) for i in range(r - 1, r + 2) for j in range(c - 1, c + 2)
                       if (i, j) != (r, c) and 0 <= i < m and 0 <= j < n)
            if board[r][c] == 1 and live not in (2, 3):
                board[r][c] = 2
            elif board[r][c] == 0 and live == 3:
                board[r][c] = 3
    T("First pass: 2 = dying, 3 = being born", G("board", board, bad=[(r, c) for r in range(m) for c in range(n) if board[r][c] == 2], ok=[(r, c) for r in range(m) for c in range(n) if board[r][c] == 3]))
    for r in range(m):
        for c in range(n):
            board[r][c] = 1 if board[r][c] in (1, 3) else 0
    T("Second pass: decode to 0/1", G("board", board))


# 3 ---------------------------------------------------------------
Q(498, "Diagonal Traverse", "Medium", "Anti-diagonals share i + j",
  "Return all elements of the matrix in zig-zag diagonal order: up-right along the first anti-diagonal, down-left along the next, and so on.",
  [(([[1, 2, 3], [4, 5, 6], [7, 8, 9]],), [1, 2, 4, 7, 5, 3, 6, 8, 9]), (([[1, 2], [3, 4]],), [1, 2, 3, 4]), (([[1, 2, 3, 4], [5, 6, 7, 8]],), [1, 2, 5, 6, 3, 4, 7, 8])],
  ("Group cells by i + j, then reverse every other group.", "O(m·n)", "O(m·n)"),
  ("Walk directly: on even diagonals go up-right, on odd ones down-left; when you hit an edge, step to the next diagonal's start.", "O(m·n)", "O(1) extra"),
  viz=([[1, 2, 3], [4, 5, 6], [7, 8, 9]],))


@B
def find_diagonal_order(mat):
    groups = {}
    for i, row in enumerate(mat):
        for j, v in enumerate(row):
            groups.setdefault(i + j, []).append(v)
    out = []
    for d in range(len(groups)):
        out += groups[d][::-1] if d % 2 == 0 else groups[d]
    return out


@O
def find_diagonal_order(mat):
    m, n = len(mat), len(mat[0])
    out = []
    for d in range(m + n - 1):
        if d % 2 == 0:
            r, c = min(d, m - 1), d - min(d, m - 1)
            while r >= 0 and c < n:
                out.append(mat[r][c]); r, c = r - 1, c + 1
        else:
            c, r = min(d, n - 1), d - min(d, n - 1)
            while c >= 0 and r < m:
                out.append(mat[r][c]); r, c = r + 1, c - 1
        T(f"Diagonal i + j = {d}", G("matrix", mat, hl=[(i, d - i) for i in range(m) if 0 <= d - i < n]), A("out", out))
    return out


# 4 ---------------------------------------------------------------
Q(766, "Toeplitz Matrix", "Easy", "Compare with the up-left neighbour",
  "A matrix is Toeplitz if every top-left to bottom-right diagonal has a single value. Return whether it is.",
  [(([[1, 2, 3, 4], [5, 1, 2, 3], [9, 5, 1, 2]],), True), (([[1, 2], [2, 2]],), False)],
  ("Collect the values of each diagonal (key i − j) in a set and check every set has one value.", "O(m·n)", "O(m + n)"),
  ("Every cell must equal its up-left neighbour — one pass, no extra memory, and it works when rows stream in one at a time.", "O(m·n)", "O(1)"),
  viz=([[1, 2, 3], [4, 1, 2]],))


@B
def is_toeplitz_matrix(matrix):
    diag = {}
    for i, row in enumerate(matrix):
        for j, v in enumerate(row):
            diag.setdefault(i - j, set()).add(v)
    return all(len(s) == 1 for s in diag.values())


@O
def is_toeplitz_matrix(matrix):
    for i in range(1, len(matrix)):
        for j in range(1, len(matrix[0])):
            if matrix[i][j] != matrix[i - 1][j - 1]:
                T(f"({i},{j}) differs from its up-left neighbour", G("matrix", matrix, bad=[(i, j), (i - 1, j - 1)]))
                return False
    T("Every cell matches its up-left neighbour", G("matrix", matrix, ok=[(i, j) for i in range(len(matrix)) for j in range(len(matrix[0]))]))
    return True


# 5 ---------------------------------------------------------------
Q(1572, "Matrix Diagonal Sum", "Easy", "Don't count the centre twice",
  "Return the sum of the primary and secondary diagonals of a square matrix, counting the centre once when n is odd.",
  [(([[1, 2, 3], [4, 5, 6], [7, 8, 9]],), 25), (([[1, 1, 1, 1], [1, 1, 1, 1], [1, 1, 1, 1], [1, 1, 1, 1]],), 8), (([[5]],), 5)],
  ("Visit every cell and add it if i == j or i + j == n − 1.", "O(n²)", "O(1)"),
  ("One loop over i, adding mat[i][i] and mat[i][n−1−i]; subtract the centre once if n is odd.", "O(n)", "O(1)"),
  viz=([[1, 2, 3], [4, 5, 6], [7, 8, 9]],))


@B
def diagonal_sum(mat):
    n = len(mat)
    return sum(mat[i][j] for i in range(n) for j in range(n) if i == j or i + j == n - 1)


@O
def diagonal_sum(mat):
    n, total = len(mat), 0
    for i in range(n):
        total += mat[i][i] + mat[i][n - 1 - i]
    if n % 2:
        total -= mat[n // 2][n // 2]
    T(f"Both diagonals, centre counted once: {total}", G("mat", mat, ok=[(i, i) for i in range(n)] + [(i, n - 1 - i) for i in range(n)]))
    return total


# 6 ---------------------------------------------------------------
Q(1886, "Determine Whether Matrix Can Be Obtained By Rotation", "Easy", "Index maps for each rotation",
  "Return whether rotating <code>mat</code> by 0, 90, 180 or 270 degrees can make it equal to <code>target</code>.",
  [(([[0, 1], [1, 0]], [[1, 0], [0, 1]]), True), (([[0, 1], [1, 1]], [[1, 0], [0, 1]]), False), (([[0, 0, 0], [0, 1, 0], [1, 1, 1]], [[1, 1, 1], [0, 1, 0], [0, 0, 0]]), True)],
  ("Build each rotated copy (transpose + reverse rows) and compare.", "O(n²) per rotation", "O(n²)"),
  ("Compare in place: a 90° rotation sends (i, j) to (j, n−1−i). Track four flags in one pass and stop as soon as all fail.", "O(n²)", "O(1)"),
  viz=([[0, 1], [1, 0]], [[1, 0], [0, 1]]))


@B
def find_rotation(mat, target):
    cur = [row[:] for row in mat]
    for _ in range(4):
        if cur == target:
            return True
        cur = [list(row)[::-1] for row in zip(*cur)]
    return False


@O
def find_rotation(mat, target):
    n = len(mat)
    ok = [True] * 4
    for i in range(n):
        for j in range(n):
            v = mat[i][j]
            ok[0] &= v == target[i][j]
            ok[1] &= v == target[j][n - 1 - i]
            ok[2] &= v == target[n - 1 - i][n - 1 - j]
            ok[3] &= v == target[n - 1 - j][i]
    T(f"Rotations 0°, 90°, 180°, 270° match: {ok}", G("mat", mat), G("target", target))
    return any(ok)


# 7 ---------------------------------------------------------------
Q(1260, "Shift 2D Grid", "Easy", "Treat the grid as one flat array",
  "Shift the grid k times: each element moves one place right, the last of a row moves to the next row's start, and the very last moves to the top-left. Return the result.",
  [(([[1, 2, 3], [4, 5, 6], [7, 8, 9]], 1), [[9, 1, 2], [3, 4, 5], [6, 7, 8]]), (([[3, 8, 1, 9], [19, 7, 2, 5], [4, 6, 11, 10], [12, 0, 21, 13]], 4), [[12, 0, 21, 13], [3, 8, 1, 9], [19, 7, 2, 5], [4, 6, 11, 10]]), (([[1, 2, 3], [4, 5, 6], [7, 8, 9]], 9), [[1, 2, 3], [4, 5, 6], [7, 8, 9]])],
  ("Simulate one shift k times.", "O(k·m·n)", "O(m·n)"),
  ("Flat index p = i·n + j moves to (p + k) mod (m·n); place every element once.", "O(m·n)", "O(m·n)"),
  viz=([[1, 2], [3, 4]], 1))


@B
def shift_grid(grid, k):
    flat = [v for row in grid for v in row]
    for _ in range(k):
        flat = [flat[-1]] + flat[:-1]
    n = len(grid[0])
    return [flat[i:i + n] for i in range(0, len(flat), n)]


@O
def shift_grid(grid, k):
    m, n = len(grid), len(grid[0])
    total = m * n
    out = [[0] * n for _ in range(m)]
    for p in range(total):
        q = (p + k) % total
        out[q // n][q % n] = grid[p // n][p % n]
    T(f"Each flat index p moved to (p + {k}) mod {total}", G("before", grid), G("after", out))
    return out


# 8 ---------------------------------------------------------------
Q(2133, "Check if Every Row and Column Contains All Numbers", "Easy", "Sets per row and column",
  "An n × n matrix is valid if every row and every column contains all the numbers 1..n. Return whether it is.",
  [(([[1, 2, 3], [3, 1, 2], [2, 3, 1]],), True), (([[1, 1, 1], [1, 2, 3], [1, 2, 3]],), False)],
  ("Sort every row and column and compare with [1..n].", "O(n² log n)", "O(n)"),
  ("Build a set per row and per column in one pass; each must have size n (values are in 1..n).", "O(n²)", "O(n)"),
  viz=([[1, 2], [2, 1]],))


@B
def check_valid(matrix):
    n = len(matrix)
    want = list(range(1, n + 1))
    return all(sorted(row) == want for row in matrix) and all(sorted(col) == want for col in zip(*matrix))


@O
def check_valid(matrix):
    n = len(matrix)
    for i in range(n):
        row, col = set(matrix[i]), {matrix[r][i] for r in range(n)}
        if len(row) != n or len(col) != n:
            T(f"Row or column {i} repeats a number", G("matrix", matrix, bad=[(i, c) for c in range(n)] + [(r, i) for r in range(n)]))
            return False
    T("Every row and column has all of 1..n", G("matrix", matrix, ok=[(r, c) for r in range(n) for c in range(n)]))
    return True


# 9 ---------------------------------------------------------------
Q(204, "Count Primes", "Medium", "Sieve of Eratosthenes",
  "Count the primes strictly less than n.",
  [((10,), 4), ((0,), 0), ((1,), 0), ((100,), 25), ((5000,), 669)],
  ("Test each number by trial division up to its square root.", "O(n √n)", "O(1)"),
  ("Sieve: start with everything marked prime; for each prime p ≤ √n, cross out p², p² + p, …", "O(n log log n)", "O(n)"),
  viz=(30,))


@B
def count_primes(n):
    count = 0
    for x in range(2, n):
        if all(x % d for d in range(2, int(x ** 0.5) + 1)):
            count += 1
    return count


@O
def count_primes(n):
    if n < 3:
        return 0
    is_prime = [True] * n
    is_prime[0] = is_prime[1] = False
    p = 2
    while p * p < n:
        if is_prime[p]:
            for m in range(p * p, n, p):
                is_prime[m] = False
            T(f"{p} is prime: cross out {p * p}, {p * p + p}, …", A("number", list(range(min(n, 30))), ok=[i for i in range(min(n, 30)) if is_prime[i]], hl=[p]))
        p += 1
    return sum(is_prime)


# 10 --------------------------------------------------------------
Q(1979, "Find Greatest Common Divisor of Array", "Easy", "Euclid's algorithm",
  "Return the GCD of the smallest and largest numbers in <code>nums</code>.",
  [(([2, 5, 6, 9, 10],), 2), (([7, 5, 6, 8, 3],), 1), (([3, 3],), 3), (([48, 180, 75],), 12)],
  ("Try every divisor from the smaller number downwards.", "O(min)", "O(1)"),
  ("Euclid: gcd(a, b) = gcd(b, a mod b) until b is 0. Each two steps at least halve the numbers.", "O(log min)", "O(1)"),
  viz=([48, 180],))


@B
def find_gcd(nums):
    a, b = min(nums), max(nums)
    for d in range(a, 0, -1):
        if a % d == 0 and b % d == 0:
            return d


@O
def find_gcd(nums):
    a, b = max(nums), min(nums)
    while b:
        T(f"gcd({a}, {b}) = gcd({b}, {a} mod {b} = {a % b})", V(a=a, b=b))
        a, b = b, a % b
    return a


# 11 --------------------------------------------------------------
Q(1071, "Greatest Common Divisor of Strings", "Easy", "GCD of lengths",
  "Return the longest string x such that both str1 and str2 are x repeated some number of times, or '' if none exists.",
  [(("ABCABC", "ABC"), 'ABC'), (("ABABAB", "ABAB"), 'AB'), (("LEET", "CODE"), ''), (("AAAAAA", "AAA"), 'AAA')],
  ("Try every prefix of the shorter string from longest to shortest.", "O(min · (m + n))", "O(m + n)"),
  ("A common divisor exists only if str1 + str2 == str2 + str1; then it's the prefix of length gcd(len1, len2).", "O(m + n)", "O(m + n)"),
  viz=("ABAB", "AB"))


@B
def gcd_of_strings(str1, str2):
    for k in range(min(len(str1), len(str2)), 0, -1):
        x = str1[:k]
        if len(str1) % k == 0 and len(str2) % k == 0 and x * (len(str1) // k) == str1 and x * (len(str2) // k) == str2:
            return x
    return ""


@O
def gcd_of_strings(str1, str2):
    if str1 + str2 != str2 + str1:
        T("The two concatenations differ → no common divisor", V(a=str1 + str2, b=str2 + str1))
        return ""
    k = gcd(len(str1), len(str2))
    T(f"Same both ways, so the answer is the first gcd({len(str1)}, {len(str2)}) = {k} characters", A("str1", list(str1), ok=range(k)))
    return str1[:k]


# 12 --------------------------------------------------------------
Q(172, "Factorial Trailing Zeroes", "Medium", "Count factors of 5",
  "Return the number of trailing zeros in n!.",
  [((3,), 0), ((5,), 1), ((0,), 0), ((30,), 7), ((1000,), 249)],
  ("Compute n! and count the zeros at the end.", "O(n · digits)", "O(digits)"),
  ("Each zero needs a factor 10 = 2 × 5, and 2s are plentiful. Count multiples of 5, then of 25, 125, … : n//5 + n//25 + …", "O(log n)", "O(1)"),
  viz=(130,))


@B
def trailing_zeroes(n):
    f = 1
    for i in range(2, n + 1):
        f *= i
    s = str(f)
    return len(s) - len(s.rstrip("0"))


@O
def trailing_zeroes(n):
    count, p = 0, 5
    while p <= n:
        count += n // p
        T(f"{n} // {p} = {n // p} numbers contribute a 5 here", V(power=p, count=count))
        p *= 5
    return count


# 13 --------------------------------------------------------------
Q(43, "Multiply Strings", "Medium", "Positions of digit products",
  "Multiply two non-negative integers given as strings, without converting them to integers, and return the product as a string.",
  [(("2", "3"), '6'), (("123", "456"), '56088'), (("0", "52"), '0'), (("999", "999"), '998001')],
  ("School method: multiply num1 by each digit of num2 to make shifted partial products, then add them as strings.", "O(m · n)", "O(m · n)"),
  ("Digit i of num1 times digit j of num2 lands in positions i + j and i + j + 1 of an array of m + n digits; add with carries in one pass.", "O(m · n)", "O(m + n)"),
  viz=("12", "34"))


@B
def multiply(num1, num2):
    def add(a, b):
        out, carry, i, j = [], 0, len(a) - 1, len(b) - 1
        while i >= 0 or j >= 0 or carry:
            s = carry + (ord(a[i]) - 48 if i >= 0 else 0) + (ord(b[j]) - 48 if j >= 0 else 0)
            out.append(chr(48 + s % 10)); carry = s // 10
            i, j = i - 1, j - 1
        return "".join(reversed(out))
    total = "0"
    for k, d in enumerate(reversed(num2)):
        part, carry = [], 0
        for c in reversed(num1):
            s = (ord(c) - 48) * (ord(d) - 48) + carry
            part.append(chr(48 + s % 10)); carry = s // 10
        if carry:
            part.append(chr(48 + carry))
        total = add(total, "".join(reversed(part)) + "0" * k)
    return total.lstrip("0") or "0"


@O
def multiply(num1, num2):
    m, n = len(num1), len(num2)
    pos = [0] * (m + n)
    for i in range(m - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            s = (ord(num1[i]) - 48) * (ord(num2[j]) - 48) + pos[i + j + 1]
            pos[i + j + 1] = s % 10
            pos[i + j] += s // 10
        T(f"After digit {num1[i]} of num1", A("positions", pos))
    return "".join(map(str, pos)).lstrip("0") or "0"


# 14 --------------------------------------------------------------
Q(202, "Happy Number", "Easy", "Cycle detection",
  "Repeatedly replace n by the sum of the squares of its digits. Return whether this reaches 1 (otherwise it loops forever).",
  [((19,), True), ((2,), False), ((7,), True), ((1,), True)],
  ("Remember every number seen in a set; a repeat means a loop.", "O(log n) per step", "O(steps)"),
  ("Floyd's tortoise and hare on the sequence: slow takes one step, fast takes two; they meet at 1 or inside the loop.", "O(log n) per step", "O(1)"),
  viz=(19,))


@B
def is_happy(n):
    seen = set()
    while n != 1 and n not in seen:
        seen.add(n)
        n = sum(int(d) ** 2 for d in str(n))
    return n == 1


@O
def is_happy(n):
    def step(x):
        s = 0
        while x:
            x, d = divmod(x, 10)
            s += d * d
        return s
    slow, fast = n, step(n)
    while fast != 1 and slow != fast:
        T(f"slow = {slow}, fast = {fast}", V(slow=slow, fast=fast))
        slow, fast = step(slow), step(step(fast))
    return fast == 1


# 15 --------------------------------------------------------------
Q(66, "Plus One", "Easy", "Carry from the right",
  "The digits of a number are given most significant first. Add one and return the new digits.",
  [(([1, 2, 3],), [1, 2, 4]), (([4, 3, 2, 1],), [4, 3, 2, 2]), (([9],), [1, 0]), (([9, 9, 9],), [1, 0, 0, 0])],
  ("Join into an int, add 1, split back (works only because Python ints are unbounded).", "O(n)", "O(n)"),
  ("From the right: a digit below 9 just increments and we're done; a 9 becomes 0 and carries. All 9s → a leading 1.", "O(n)", "O(1) extra"),
  viz=([1, 9, 9],))


@B
def plus_one(digits):
    return [int(c) for c in str(int("".join(map(str, digits))) + 1)]


@O
def plus_one(digits):
    d = digits[:]
    for i in range(len(d) - 1, -1, -1):
        if d[i] < 9:
            d[i] += 1
            T(f"{d[i] - 1} + 1 = {d[i]}, no carry", A("digits", d, ok=[i]))
            return d
        d[i] = 0
        T("9 → 0, carry 1", A("digits", d, hl=[i]))
    return [1] + d


# 16 --------------------------------------------------------------
Q(372, "Super Pow", "Medium", "Modular power digit by digit",
  "Compute a^b mod 1337, where b is a huge number given as a list of digits.",
  [((2, [3]), 8), ((2, [1, 0]), 1024), ((1, [4, 3, 3, 8, 5, 2]), 1), ((2147483647, [2, 0, 0]), 1198)],
  ("Turn the digits into one integer and use pow with a modulus.", "O(len(b) + log b)", "O(len(b))"),
  ("Process digits left to right: result = result¹⁰ · a^digit (mod 1337), each power by fast exponentiation — b is never built.", "O(len(b))", "O(1)"),
  viz=(2, [1, 0]))


@B
def super_pow(a, b):
    return pow(a, int("".join(map(str, b))), 1337)


@O
def super_pow(a, b):
    def power(x, e):
        r, x = 1, x % 1337
        while e:
            if e & 1:
                r = r * x % 1337
            x = x * x % 1337
            e >>= 1
        return r
    result = 1
    for d in b:
        result = power(result, 10) * power(a, d) % 1337
        T(f"Next digit {d}: result = result^10 · a^{d} mod 1337 = {result}", V(digit=d, result=result))
    return result


# 17 --------------------------------------------------------------
Q(1922, "Count Good Numbers", "Medium", "Fast power mod 1e9+7",
  "A digit string is good if even indices hold even digits (5 choices) and odd indices hold primes 2, 3, 5, 7 (4 choices). Return how many good strings of length n exist, mod 1e9+7.",
  [((1,), 5), ((4,), 400), ((50,), 564908303), ((100000,), 86331955)],
  ("Multiply 5 or 4 once per position — fine for n = 100,000, hopeless for LeetCode's n ≈ 10¹⁵.", "O(n)", "O(1)"),
  ("The answer is 5^ceil(n/2) · 4^floor(n/2) mod 1e9+7; compute each power by repeated squaring.", "O(log n)", "O(1)"),
  viz=(4,))


@B
def count_good_numbers(n):
    MOD = 10 ** 9 + 7
    r = 1
    for i in range(n):
        r = r * (5 if i % 2 == 0 else 4) % MOD
    return r


@O
def count_good_numbers(n):
    MOD = 10 ** 9 + 7

    def power(x, e):
        r = 1
        while e:
            if e & 1:
                r = r * x % MOD
            x = x * x % MOD
            e >>= 1
        return r
    evens, odds = (n + 1) // 2, n // 2
    T(f"{evens} even positions (5 choices) and {odds} odd positions (4 choices)", V(evens=evens, odds=odds))
    return power(5, evens) * power(4, odds) % MOD


# 18 --------------------------------------------------------------
Q(836, "Rectangle Overlap", "Easy", "Intersect the projections",
  "Rectangles are [x1, y1, x2, y2] (bottom-left, top-right). Return whether they overlap with positive area (touching edges don't count).",
  [(([0, 0, 2, 2], [1, 1, 3, 3]), True), (([0, 0, 1, 1], [1, 0, 2, 1]), False), (([0, 0, 1, 1], [2, 2, 3, 3]), False), (([-5, -5, 5, 5], [-1, -1, 1, 1]), True)],
  ("List the four ways they can be apart (left of, right of, above, below) and check none holds.", "O(1)", "O(1)"),
  ("They overlap iff the x-intervals and the y-intervals both overlap: min(right edges) > max(left edges), same for y.", "O(1)", "O(1)"),
  viz=([0, 0, 2, 2], [1, 1, 3, 3]))


@B
def is_rectangle_overlap(rec1, rec2):
    left = rec1[2] <= rec2[0]
    right = rec1[0] >= rec2[2]
    below = rec1[3] <= rec2[1]
    above = rec1[1] >= rec2[3]
    return not (left or right or below or above)


@O
def is_rectangle_overlap(rec1, rec2):
    w = min(rec1[2], rec2[2]) - max(rec1[0], rec2[0])
    h = min(rec1[3], rec2[3]) - max(rec1[1], rec2[1])
    T(f"Intersection is {w} wide and {h} tall", V(width=w, height=h))
    return w > 0 and h > 0


# 19 --------------------------------------------------------------
Q(149, "Max Points on a Line", "Hard", "Hash the reduced slope",
  "Given points on a plane, return the largest number of them on one straight line.",
  [(([[1, 1], [2, 2], [3, 3]],), 3), (([[1, 1], [3, 2], [5, 3], [4, 1], [2, 3], [1, 4]],), 4), (([[0, 0]],), 1), (([[0, 0], [0, 5], [0, -3], [2, 1]],), 3)],
  ("For every pair, count how many points lie on their line (cross product = 0).", "O(n³)", "O(1)"),
  ("For each anchor point, key every other point by its slope reduced with gcd and a fixed sign — exact, no floats — and take the biggest group.", "O(n² log C)", "O(n)"),
  viz=([[1, 1], [2, 2], [3, 3], [1, 2]],))


@B
def max_points(points):
    n = len(points)
    if n <= 2:
        return n
    best = 2
    for i in range(n):
        for j in range(i + 1, n):
            (x1, y1), (x2, y2) = points[i], points[j]
            cnt = sum(1 for x, y in points if (x2 - x1) * (y - y1) == (y2 - y1) * (x - x1))
            best = max(best, cnt)
    return best


@O
def max_points(points):
    n = len(points)
    if n <= 2:
        return n
    best = 0
    for i, (x1, y1) in enumerate(points):
        slopes = {}
        for x2, y2 in points[i + 1:]:
            dx, dy = x2 - x1, y2 - y1
            g = gcd(dx, dy)
            dx, dy = dx // g, dy // g
            if dx < 0 or (dx == 0 and dy < 0):
                dx, dy = -dx, -dy
            slopes[(dx, dy)] = slopes.get((dx, dy), 0) + 1
        if slopes:
            best = max(best, max(slopes.values()) + 1)
            T(f"Anchor ({x1},{y1}): slope counts", M("slopes", {f"{a}/{b}": c for (a, b), c in slopes.items()}), V(best=best))
    return best


# 20 --------------------------------------------------------------
Q(168, "Excel Sheet Column Title", "Easy", "Base 26 with no zero",
  "Return the Excel column title for a column number: 1 → A, 26 → Z, 27 → AA, 28 → AB, 701 → ZY.",
  [((1,), 'A'), ((28,), 'AB'), ((701,), 'ZY'), ((2002,), 'BXZ')],
  ("Count up from 'A', incrementing the title like an odometer.", "O(n)", "O(log n)"),
  ("Bijective base 26: subtract 1 before each digit, so 26 maps to 'Z' instead of carrying: letter = (n − 1) % 26, n = (n − 1) // 26.", "O(log n)", "O(log n)"),
  viz=(731,))


@B
def convert_to_title(columnNumber):
    title = ["A"]
    for _ in range(columnNumber - 1):
        i = len(title) - 1
        while i >= 0 and title[i] == "Z":
            title[i] = "A"
            i -= 1
        if i < 0:
            title.insert(0, "A")
        else:
            title[i] = chr(ord(title[i]) + 1)
    return "".join(title)


@O
def convert_to_title(columnNumber):
    out, n = [], columnNumber
    while n:
        n, r = divmod(n - 1, 26)
        out.append(chr(65 + r))
        T(f"Letter {chr(65 + r)}, {n} left", A("title (reversed)", out), V(n=n))
    return "".join(reversed(out))
