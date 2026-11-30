from lib import *

THEORY("Definition", """
<p>"Math & geometry" interview problems are solved by a mathematical insight — a formula, an invariant or a number-theory fact — rather than a data structure. Matrix problems are about traversal order and in-place updates on a 2-D grid.</p>
<p>A <b>prime</b> has exactly two divisors. The <b>GCD</b> is the largest number dividing both; the <b>LCM</b> the smallest multiple of both, with gcd·lcm = a·b. <b>Modular arithmetic</b> works with remainders: addition, subtraction and multiplication commute with taking the mod; division needs a modular inverse.</p>
""")

THEORY("Complexities to remember", """
<table>
<tr><th>Operation</th><th>Cost</th></tr>
<tr><td>Trial division primality test</td><td>O(√n)</td></tr>
<tr><td>Sieve of Eratosthenes up to n</td><td>O(n log log n) time, O(n) space</td></tr>
<tr><td>Euclid's GCD</td><td>O(log min(a, b))</td></tr>
<tr><td>Fast exponentiation</td><td>O(log n) multiplications</td></tr>
<tr><td>Multiplying m- and n-digit strings (school method)</td><td>O(m·n)</td></tr>
<tr><td>Rotate / transpose / spiral an n × n matrix</td><td>O(n²)</td></tr>
</table>
""")

FAQ("Why does the sieve start crossing out at p²?", "<p>Every smaller multiple k·p with k &lt; p has a prime factor smaller than p, so it was already crossed out. Starting at p² avoids repeated work and gives the O(n log log n) bound.</p>")
FAQ("Why does Euclid's algorithm work?", "<p>Any number dividing a and b also divides a − q·b = a mod b, and vice versa, so gcd(a, b) = gcd(b, a mod b). The numbers shrink at least by half every two steps.</p>")
FAQ("How do you compute (a / b) mod p?", "<p>Multiply by the modular inverse of b. When p is prime, Fermat's little theorem gives b⁻¹ = b^(p−2) mod p, computed with fast power (<code>pow(b, -1, p)</code> in Python 3.8+).</p>")
FAQ("How do you rotate a matrix 90° in place?", "<p>Transpose it (swap matrix[i][j] with matrix[j][i] for j &gt; i), then reverse every row. Counter-clockwise: transpose and reverse every column.</p>")
FAQ("Why avoid floats for slopes?", "<p>Floating-point rounding makes equal slopes compare unequal and vertical lines divide by zero. Store the slope as a reduced integer pair (dy/g, dx/g) with a consistent sign.</p>")
FAQ("What does 'mod 1e9+7' mean and why that number?", "<p>Return the answer's remainder after dividing by 1,000,000,007. It's a large prime, so modular inverses exist, and products of two such remainders fit in 64 bits.</p>")
