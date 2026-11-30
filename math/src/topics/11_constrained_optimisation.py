from lib import *
import math
import numpy as np
from itertools import combinations

TOPIC(
    id="constrained-optimisation", title="Constrained Optimisation & Geometry for ML", glyph="⊿",
    blurb="The geometry behind linear classifiers and the maths of optimising with rules attached: hyperplanes, distances and margins, half-spaces and convex hulls, Lagrange multipliers, KKT and active constraints, projections onto boxes and the simplex, linear programming, penalty and barrier methods, duality, and eigenvectors as constrained optima.",
    theory="""
<h3>Cheat sheet</h3>
<pre><code class="py">hyperplane  w·x + b = 0;   side = sign(w·x + b);   distance = |w·x + b| / ‖w‖
SVM margin width = 2 / ‖w‖  (support vectors satisfy y·(w·x + b) = 1)
Lagrange: optimise f(x) subject to g(x) = 0  →  ∇f = λ ∇g  and  g(x) = 0
KKT (g(x) ≤ 0): ∇f + μ∇g = 0,  μ ≥ 0,  μ·g(x) = 0  (complementary slackness)
max xᵀAx with ‖x‖ = 1  →  the largest eigenvalue (Rayleigh quotient)</code></pre>
<p>Constraints show up everywhere in ML: margins in SVMs, norm bounds in ridge and lasso, probabilities that must sum to 1, budgets in allocation problems, fairness limits.</p>
""")


def r3(x):
    return [round(float(v), 3) for v in x]


# 1 ---------------------------------------------------------------
Q(None, "Which Side of the Hyperplane?", "Easy", "The sign of w·x + b",
  "A linear classifier draws the hyperplane w·x + b = 0. Return +1, −1 or 0 (on the plane) for each point.",
  [(([2.0, -1.0], -1.0, [[1, 0], [0, 1], [3, 2], [0.5, 0], [2, 4]]), [1, -1, 1, 0, -1])],
  ("Dot products in a loop.", "O(n·d)", "O(n)"),
  ("<code>np.sign(X @ w + b)</code>.", "O(n·d)", "O(n)"),
  viz=(([1.0, 1.0], -1.0, [[1, 1], [0, 0]])))


@B
def hyperplane_side(w, b, points):
    out = []
    for p in points:
        s = sum(wi * xi for wi, xi in zip(w, p)) + b
        out.append(1 if s > 0 else (-1 if s < 0 else 0))
    return out


@O
def hyperplane_side(w, b, points):
    return np.sign(np.array(points, dtype=float) @ np.array(w) + b).astype(int).tolist()


# 2 ---------------------------------------------------------------
Q(None, "Distance to a Hyperplane", "Easy", "Normalise by ‖w‖",
  "The distance from point x to the hyperplane w·x + b = 0 is |w·x + b| / ‖w‖. Return the distance of each point, rounded to 3.",
  [(([3.0, 4.0], -10.0, [[0, 0], [2, 1], [4, 5], [-1, 2]]), [2.0, 0.0, 4.4, 1.0])],
  ("Compute the norm and dot products in loops.", "O(n·d)", "O(n)"),
  ("Vectorised with <code>np.linalg.norm</code>.", "O(n·d)", "O(n)"),
  viz=(([0.0, 1.0], 0.0, [[0, 2]])))


@B
def plane_distance(w, b, points):
    norm = math.sqrt(sum(x * x for x in w))
    return [round(abs(sum(wi * xi for wi, xi in zip(w, p)) + b) / norm, 3) for p in points]


@O
def plane_distance(w, b, points):
    w = np.array(w)
    return r3(np.abs(np.array(points, dtype=float) @ w + b) / np.linalg.norm(w))


# 3 ---------------------------------------------------------------
Q(None, "Margin of a Linear Classifier", "Medium", "How close is the nearest point?",
  "For labelled points (y = ±1), the signed geometric margin of each point is y·(w·x + b)/‖w‖ (negative = misclassified). Return the smallest margin, the index of the point that achieves it, and the SVM 'street width' 2/‖w‖, rounded to 3.",
  [(([1.0, 1.0], -3.0, [[3, 2], [4, 4], [1, 1], [0, 1], [2, 0.5]], [1, 1, -1, -1, -1]), (0.354, 4, 1.414))],
  ("Compute each margin in a loop and track the minimum.", "O(n·d)", "O(1)"),
  ("Vectorised, then <code>argmin</code>.", "O(n·d)", "O(n)"),
  viz=(([1.0, 0.0], 0.0, [[1, 0], [-2, 0]], [1, -1])))


@B
def classifier_margin(w, b, X, y):
    norm = math.sqrt(sum(v * v for v in w))
    best, idx = None, -1
    for i, (p, lab) in enumerate(zip(X, y)):
        m = lab * (sum(a * c for a, c in zip(w, p)) + b) / norm
        if best is None or m < best:
            best, idx = m, i
    return (round(best, 3), idx, round(2 / norm, 3))


@O
def classifier_margin(w, b, X, y):
    w = np.array(w)
    m = np.array(y) * (np.array(X, dtype=float) @ w + b) / np.linalg.norm(w)
    return (round(float(m.min()), 3), int(m.argmin()), round(float(2 / np.linalg.norm(w)), 3))


# 4 ---------------------------------------------------------------
Q(None, "Inside a Polygon of Half-Spaces", "Easy", "All constraints at once",
  "A feasible region is the intersection of half-spaces a·x ≤ c, given as (a, c) pairs. Return, for each point, whether it satisfies every constraint, and the list of constraints each infeasible point violates.",
  [(([([1, 0], 4), ([0, 1], 3), ([-1, 0], 0), ([0, -1], 0), ([1, 1], 5)], [[1, 1], [4, 2], [3, 3], [-1, 1]]), [(True, []), (False, [4]), (False, [4]), (False, [2])])],
  ("Check every constraint for every point.", "O(n·m·d)", "O(m)"),
  ("Matrix form A·x ≤ c for all points at once.", "O(n·m·d)", "O(n·m)"),
  viz=(([([1, 0], 1)], [[0, 0], [2, 0]])))


@B
def feasible(constraints, points):
    out = []
    for p in points:
        bad = [k for k, (a, c) in enumerate(constraints) if sum(x * y for x, y in zip(a, p)) > c + 1e-12]
        out.append((not bad, bad))
    return out


@O
def feasible(constraints, points):
    A = np.array([a for a, _ in constraints], dtype=float)
    c = np.array([c for _, c in constraints], dtype=float)
    viol = np.array(points, dtype=float) @ A.T > c + 1e-12
    return [(not row.any(), np.flatnonzero(row).tolist()) for row in viol]


# 5 ---------------------------------------------------------------
Q(None, "Lagrange Multipliers: Best Spend Under a Budget", "Medium", "∇f = λ∇g",
  "Maximise utility x^α · y^(1−α) subject to the budget px·x + py·y = M. At the optimum ∇f = λ∇g, which gives x = αM/px and y = (1 − α)M/py. Return x, y and the utility, rounded to 3, for each case (α, px, py, M).",
  [(([(0.5, 2.0, 4.0, 100.0), (0.3, 10.0, 5.0, 300.0)],), [(25.0, 12.5, 17.678), (9.0, 42.0, 26.457)])],
  ("Search along the budget line: try many values of x and keep the best (the answer to 3 decimals needs a fine grid).", "O(grid)", "O(1)"),
  ("The Lagrange condition solved in closed form.", "O(1)", "O(1)"),
  viz=(([(0.5, 1.0, 1.0, 2.0)],)))


@B
def budget_optimum(cases):
    out = []
    for a, px, py, M in cases:
        xs = np.linspace(1e-9, M / px - 1e-9, 2000001)
        ys = (M - px * xs) / py
        u = xs ** a * ys ** (1 - a)
        i = int(u.argmax())
        out.append((round(float(xs[i]), 3), round(float(ys[i]), 3), round(float(u[i]), 3)))
    return out


@O
def budget_optimum(cases):
    out = []
    for a, px, py, M in cases:
        x, y = a * M / px, (1 - a) * M / py
        out.append((round(x, 3), round(y, 3), round(x ** a * y ** (1 - a), 3)))
    return out


# 6 ---------------------------------------------------------------
Q(None, "Closest Point on a Plane", "Medium", "Projection via Lagrange",
  "Minimise ‖x − p‖² subject to a·x = c. The Lagrange condition gives x* = p − ((a·p − c)/‖a‖²)·a. Return x* (rounded to 3) and the multiplier λ = 2(a·p − c)/‖a‖² (rounded to 3).",
  [(([1.0, 2.0, 2.0], 3.0, [4.0, 5.0, 1.0]), ([2.556, 2.111, -1.889], 2.889)), (([1.0, 1.0], 2.0, [1.0, 1.0]), ([1.0, 1.0], 0.0))],
  ("Gradient descent on the distance, staying on the plane by projecting each step.", "O(iters · d)", "O(d)"),
  ("The closed-form projection.", "O(d)", "O(d)"),
  viz=(([1.0, 0.0], 1.0, [3.0, 2.0])))


@B
def closest_on_plane(a, c, p):
    a2 = sum(v * v for v in a)
    x = list(p)
    s = (sum(ai * xi for ai, xi in zip(a, x)) - c) / a2
    x = [xi - s * ai for xi, ai in zip(x, a)]
    for _ in range(50):
        g = [2 * (xi - pi) for xi, pi in zip(x, p)]
        x = [xi - 0.1 * gi for xi, gi in zip(x, g)]
        s = (sum(ai * xi for ai, xi in zip(a, x)) - c) / a2
        x = [xi - s * ai for xi, ai in zip(x, a)]
    lam = 2 * (sum(ai * pi for ai, pi in zip(a, p)) - c) / a2
    return ([round(v, 3) for v in x], round(lam, 3))


@O
def closest_on_plane(a, c, p):
    a, p = np.array(a), np.array(p)
    s = (a @ p - c) / (a @ a)
    return (r3(p - s * a), round(float(2 * s), 3))


# 7 ---------------------------------------------------------------
Q(None, "Check the Lagrange Condition", "Medium", "Are the gradients parallel?",
  "At a candidate point, a constrained optimum needs ∇f parallel to ∇g. Given both gradients, return whether they are parallel (cross product within 1e-9 in 2-D) and λ = |∇f| / |∇g| with the sign of their dot product, rounded to 3 (None if not parallel).",
  [(([[[4.0, 6.0], [2.0, 3.0]], [[1.0, 2.0], [2.0, 1.0]], [[-3.0, 0.0], [1.5, 0.0]]],), [(True, 2.0), (False, None), (True, -2.0)])],
  ("Compare component ratios.", "O(1)", "O(1)"),
  ("2-D cross product and norms.", "O(1)", "O(1)"),
  viz=(([[[2.0, 2.0], [1.0, 1.0]]],)))


@B
def lagrange_check(pairs):
    out = []
    for gf, gg in pairs:
        cross = gf[0] * gg[1] - gf[1] * gg[0]
        if abs(cross) > 1e-9:
            out.append((False, None))
            continue
        nf = math.sqrt(gf[0] ** 2 + gf[1] ** 2)
        ng = math.sqrt(gg[0] ** 2 + gg[1] ** 2)
        sign = 1 if gf[0] * gg[0] + gf[1] * gg[1] >= 0 else -1
        out.append((True, round(sign * nf / ng, 3)))
    return out


@O
def lagrange_check(pairs):
    out = []
    for gf, gg in pairs:
        gf, gg = np.array(gf), np.array(gg)
        if abs(np.cross(np.append(gf, 0), np.append(gg, 0))[2]) > 1e-9:
            out.append((False, None))
        else:
            out.append((True, round(float(np.sign(gf @ gg or 1) * np.linalg.norm(gf) / np.linalg.norm(gg)), 3)))
    return out


# 8 ---------------------------------------------------------------
Q(None, "KKT With a Box Constraint", "Medium", "Active or inactive?",
  "Minimise (x − t)² subject to lo ≤ x ≤ hi. The answer is t clipped into the box; if a bound is active its KKT multiplier is μ = 2·|t − x*|, otherwise 0 (complementary slackness). Return (x*, active bound 'lo', 'hi' or None, μ) for each target t.",
  [((0.0, 5.0, [3.0, -2.0, 7.5, 5.0]), [(3.0, None, 0.0), (0.0, 'lo', 4.0), (5.0, 'hi', 5.0), (5.0, None, 0.0)])],
  ("Grid search over the box.", "O(grid)", "O(grid)"),
  ("Clip, then read off the multiplier.", "O(1)", "O(1)"),
  viz=((0.0, 1.0, [2.0])))


@B
def kkt_box(lo, hi, targets):
    out = []
    xs = np.linspace(lo, hi, 50001)
    for t in targets:
        x = float(xs[np.argmin((xs - t) ** 2)])
        active = "lo" if abs(x - lo) < 1e-9 and t < lo else ("hi" if abs(x - hi) < 1e-9 and t > hi else None)
        out.append((round(x, 3), active, round(2 * abs(t - x), 3) if active else 0.0))
    return out


@O
def kkt_box(lo, hi, targets):
    out = []
    for t in targets:
        x = min(max(t, lo), hi)
        active = "lo" if t < lo else ("hi" if t > hi else None)
        out.append((round(x, 3), active, round(2 * abs(t - x), 3) if active else 0.0))
    return out


# 9 ---------------------------------------------------------------
Q(None, "Projected Gradient Descent", "Medium", "Step, then pull back into the box",
  "Minimise f(x, y) = (x − 4)² + (y + 1)² with 0 ≤ x, y ≤ 2. Each step: x ← clip(x − lr·∇f, 0, 2). Starting at the given point, return the point after each of <code>steps</code> steps, rounded to 3.",
  [(([0.5, 1.5], 0.1, 6), [[1.2, 1.0], [1.76, 0.6], [2.0, 0.28], [2.0, 0.024], [2.0, 0.0], [2.0, 0.0]])],
  ("Update each coordinate with if-statements for the bounds.", "O(steps · d)", "O(d)"),
  ("<code>np.clip</code> after a vector gradient step.", "O(steps · d)", "O(d)"),
  viz=(([0.0, 0.0], 0.5, 1)))


@B
def projected_gd(start, lr, steps):
    x, y = start
    out = []
    for _ in range(steps):
        x, y = x - lr * 2 * (x - 4), y - lr * 2 * (y + 1)
        x = 0.0 if x < 0 else (2.0 if x > 2 else x)
        y = 0.0 if y < 0 else (2.0 if y > 2 else y)
        out.append([round(x, 3), round(y, 3)])
    return out


@O
def projected_gd(start, lr, steps):
    p, target, out = np.array(start, dtype=float), np.array([4.0, -1.0]), []
    for _ in range(steps):
        p = np.clip(p - lr * 2 * (p - target), 0, 2)
        out.append(r3(p))
    return out


# 10 --------------------------------------------------------------
Q(None, "Project Onto the Probability Simplex", "Hard", "Make a vector a valid distribution",
  "Find the closest vector (in Euclidean distance) to v whose entries are ≥ 0 and sum to 1 — used for constrained weights and mixture proportions. The answer is max(v − θ, 0) for the θ that makes it sum to 1. Return it rounded to 4.",
  [(([0.5, 1.2, -0.3, 0.4],), [0.1333, 0.8333, 0.0, 0.0333]), (([0.2, 0.3, 0.5],), [0.2, 0.3, 0.5]), (([3.0, 0.0],), [1.0, 0.0])],
  ("Bisection on θ until the clipped sum is 1.", "O(n · iters)", "O(n)"),
  ("Sort descending and find θ from the largest valid prefix (Duchi et al.).", "O(n log n)", "O(n)"),
  viz=(([1.0, 1.0],)))


@B
def simplex_projection(v):
    lo, hi = min(v) - 1, max(v)
    for _ in range(200):
        mid = (lo + hi) / 2
        if sum(max(x - mid, 0) for x in v) > 1:
            lo = mid
        else:
            hi = mid
    return [round(max(x - hi, 0), 4) for x in v]


@O
def simplex_projection(v):
    v = np.array(v, dtype=float)
    u = np.sort(v)[::-1]
    css = np.cumsum(u)
    k = np.nonzero(u - (css - 1) / np.arange(1, len(v) + 1) > 0)[0][-1]
    theta = (css[k] - 1) / (k + 1)
    return [round(float(x), 4) + 0.0 for x in np.maximum(v - theta, 0)]


# 11 --------------------------------------------------------------
Q(None, "Linear Programming in 2-D", "Medium", "The optimum is at a corner",
  "Maximise c·x subject to constraints a·x ≤ b (given as (a, b)). A linear objective is best at a vertex of the feasible polygon. Return the best point and value, rounded to 3.",
  [(([3.0, 2.0], [([1, 1], 4), ([1, 3], 6), ([1, 0], 3), ([-1, 0], 0), ([0, -1], 0)]), ([3.0, 1.0], 11.0))],
  ("Intersect every pair of constraint lines, keep the feasible intersections and pick the best.", "O(m³)", "O(m²)"),
  ("<code>scipy.optimize.linprog</code> (minimise −c·x).", "polynomial", "O(m)"),
  viz=(([1.0, 1.0], [([1, 0], 1), ([0, 1], 1), ([-1, 0], 0), ([0, -1], 0)])))


@B
def lp_2d(c, constraints):
    best = None
    for (a1, b1), (a2, b2) in combinations(constraints, 2):
        det = a1[0] * a2[1] - a1[1] * a2[0]
        if abs(det) < 1e-12:
            continue
        x = (b1 * a2[1] - b2 * a1[1]) / det
        y = (a1[0] * b2 - a2[0] * b1) / det
        if all(a[0] * x + a[1] * y <= b + 1e-9 for a, b in constraints):
            val = c[0] * x + c[1] * y
            if best is None or val > best[1] + 1e-12:
                best = ([x, y], val)
    return ([round(v, 3) + 0.0 for v in best[0]], round(best[1], 3))


@O
def lp_2d(c, constraints):
    from scipy.optimize import linprog
    A = [a for a, _ in constraints]
    b = [b for _, b in constraints]
    res = linprog(-np.array(c), A_ub=A, b_ub=b, bounds=[(None, None)] * 2, method="highs")
    return ([round(float(v), 3) + 0.0 for v in res.x], round(float(-res.fun), 3))


# 12 --------------------------------------------------------------
Q(None, "The Penalty Method", "Medium", "Turn a constraint into a cost",
  "Minimise (x − 3)² + (y − 1)² subject to x + y = 2 by instead minimising (x − 3)² + (y − 1)² + μ·(x + y − 2)² for growing μ. Return the minimiser for each μ (rounded to 4); it approaches the true constrained answer (2, 0) as μ grows.",
  [(([0.0, 1.0, 10.0, 100.0, 10000.0],), [[3.0, 1.0], [2.3333, 0.3333], [2.0476, 0.0476], [2.005, 0.005], [2.0, 0.0]])],
  ("Set the gradient to zero and solve the two equations by hand (Cramer's rule). Plain gradient descent would crawl for large μ: the penalty makes the problem badly conditioned.", "O(k)", "O(1)"),
  ("<code>np.linalg.solve</code> on the 2 × 2 system for each μ.", "O(k)", "O(1)"),
  viz=(([1.0],)))


@B
def penalty_path(mus):
    out = []
    for mu in mus:
        a, b, c = 2 + 2 * mu, 2 * mu, 2 + 2 * mu
        r1, r2 = 6 + 4 * mu, 2 + 4 * mu
        det = a * c - b * b
        out.append([round((r1 * c - b * r2) / det, 4), round((a * r2 - b * r1) / det, 4)])
    return out


@O
def penalty_path(mus):
    out = []
    for mu in mus:
        A = np.array([[2 + 2 * mu, 2 * mu], [2 * mu, 2 + 2 * mu]])
        rhs = np.array([6 + 4 * mu, 2 + 4 * mu])
        out.append([round(float(v), 4) for v in np.linalg.solve(A, rhs)])
    return out


# 13 --------------------------------------------------------------
Q(None, "Is the Point in the Convex Hull?", "Hard", "Convex combinations",
  "A point is in the convex hull of a set if it's a weighted average of the set's points with non-negative weights summing to 1. In 2-D, return whether each query point is inside (or on) the hull.",
  [(([[0, 0], [4, 0], [4, 3], [0, 3], [2, 1], [1, 2]], [[2, 2], [4, 3], [5, 1], [-0.1, 1]]), [True, True, False, False])],
  ("Check every triangle of three points for the query (barycentric signs).", "O(q · n³)", "O(1)"),
  ("Build the hull once (monotone chain), then check the query is on the left of every edge.", "O(n log n + q · h)", "O(n)"),
  viz=(([[0, 0], [2, 0], [0, 2]], [[0.5, 0.5]])))


@B
def in_hull(points, queries):
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    out = []
    for q in queries:
        inside = False
        for a, b, c in combinations(points, 3):
            d1, d2, d3 = cross(a, b, q), cross(b, c, q), cross(c, a, q)
            neg = d1 < -1e-12 or d2 < -1e-12 or d3 < -1e-12
            pos = d1 > 1e-12 or d2 > 1e-12 or d3 > 1e-12
            if not (neg and pos) and abs(cross(a, b, c)) > 1e-12:
                inside = True
                break
        out.append(inside)
    return out


@O
def in_hull(points, queries):
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    pts = sorted(map(tuple, points))
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    return [all(cross(hull[i], hull[(i + 1) % len(hull)], q) >= -1e-12 for i in range(len(hull))) for q in queries]


# 14 --------------------------------------------------------------
Q(None, "Find the Support Vectors", "Easy", "Points on the margin",
  "For a trained linear SVM with weights w and bias b, support vectors lie exactly on the margin: y·(w·x + b) = 1 (within 1e-6). Return their indices and the indices of points inside or on the wrong side of the margin (y·(w·x + b) &lt; 1).",
  [(([0.5, 0.5], -2.0, [[3, 3], [4, 2], [5, 5], [1, 1], [2, 0], [0, 0], [3, 0]], [1, 1, 1, -1, -1, -1, -1]), ([0, 1, 3, 4], [6]))],
  ("Check each point in a loop.", "O(n·d)", "O(n)"),
  ("Vectorised functional margins.", "O(n·d)", "O(n)"),
  viz=(([1.0, 0.0], 0.0, [[1, 0], [-1, 0]], [1, -1])))


@B
def support_vectors(w, b, X, y):
    sv, inside = [], []
    for i, (p, lab) in enumerate(zip(X, y)):
        m = lab * (sum(a * c for a, c in zip(w, p)) + b)
        if abs(m - 1) < 1e-6:
            sv.append(i)
        elif m < 1:
            inside.append(i)
    return (sv, inside)


@O
def support_vectors(w, b, X, y):
    m = np.array(y) * (np.array(X, dtype=float) @ np.array(w) + b)
    return (np.flatnonzero(np.abs(m - 1) < 1e-6).tolist(), np.flatnonzero(m < 1 - 1e-6).tolist())


# 15 --------------------------------------------------------------
Q(None, "Soft-Margin Slack", "Medium", "How much each point breaks the rules",
  "A soft-margin SVM lets points violate the margin at a cost: slack ξᵢ = max(0, 1 − yᵢ(w·xᵢ + b)), objective ½‖w‖² + C·Σξᵢ. Return the slacks (rounded to 3) and the objective for each C (rounded to 3).",
  [(([1.0, -1.0], 0.0, [[2, 0], [1, 0.5], [0, 1], [1, 1.5], [0.2, 0]], [1, 1, -1, -1, -1], [0.1, 1.0, 10.0]), ([0.0, 0.5, 0.0, 0.5, 1.2], [1.22, 3.2, 23.0]))],
  ("Loops for slacks and sums.", "O(n·d)", "O(n)"),
  ("<code>np.maximum(0, 1 − y·(X @ w + b))</code>.", "O(n·d)", "O(n)"),
  viz=(([1.0], 0.0, [[0.5], [-2]], [1, -1], [1.0])))


@B
def soft_margin(w, b, X, y, Cs):
    xi = []
    for p, lab in zip(X, y):
        xi.append(max(0.0, 1 - lab * (sum(a * c for a, c in zip(w, p)) + b)))
    reg = 0.5 * sum(v * v for v in w)
    return ([round(v, 3) for v in xi], [round(reg + C * sum(xi), 3) for C in Cs])


@O
def soft_margin(w, b, X, y, Cs):
    w = np.array(w)
    xi = np.maximum(0, 1 - np.array(y) * (np.array(X, dtype=float) @ w + b))
    return (r3(xi), r3(0.5 * w @ w + np.array(Cs) * xi.sum()))


# 16 --------------------------------------------------------------
Q(None, "Lagrangian Duality in One Dimension", "Hard", "The dual gives a lower bound",
  "Minimise x² subject to x ≥ a. The dual function is g(λ) = min_x [x² − λ(x − a)] = −λ²/4 + λa for λ ≥ 0. Return, for each a, the primal optimum p*, the best λ* and the dual optimum d* (rounded to 3). When a &gt; 0 the constraint is active and strong duality gives p* = d*; when a ≤ 0, λ* = 0.",
  [(([1.0, 3.0, -2.0, 0.5],), [(1.0, 2.0, 1.0), (9.0, 6.0, 9.0), (0.0, 0.0, 0.0), (0.25, 1.0, 0.25)])],
  ("Grid search over λ ≥ 0 for the dual.", "O(grid)", "O(grid)"),
  ("Maximise −λ²/4 + λa analytically: λ* = max(2a, 0).", "O(1)", "O(1)"),
  viz=(([1.0],)))


@B
def duality_1d(As):
    out = []
    lams = np.linspace(0, 20, 200001)
    for a in As:
        p = max(a, 0.0) ** 2
        g = -lams ** 2 / 4 + lams * a
        i = int(g.argmax())
        out.append((round(p, 3), round(float(lams[i]), 3), round(float(g[i]), 3)))
    return out


@O
def duality_1d(As):
    out = []
    for a in As:
        lam = max(2 * a, 0.0)
        out.append((round(max(a, 0.0) ** 2, 3), round(lam, 3), round(-lam ** 2 / 4 + lam * a, 3) + 0.0))
    return out


# 17 --------------------------------------------------------------
Q(None, "Ridge as a Norm Constraint", "Medium", "Penalty and budget are two views",
  "Constrained least squares 'minimise the error with |w| ≤ t' and the ridge penalty give the same family of solutions. For one feature with no intercept, the unconstrained fit is w_ols = Σxy/Σx²; the constrained answer is w_ols clipped to [−t, t]. Return w_ols and the constrained w for each t, and the ridge λ that gives the same w when the bound is active (λ = Σxy/w − Σx²), rounded to 3.",
  [(([1.0, 2.0, 3.0, 4.0], [2.1, 3.9, 6.2, 7.8], [10.0, 1.5, 1.0]), (1.99, [(1.99, 0.0), (1.5, 9.8), (1.0, 29.7)]))],
  ("Sums in loops, then clip.", "O(n + k)", "O(k)"),
  ("Vectorised sums and <code>np.clip</code>.", "O(n + k)", "O(k)"),
  viz=(([1.0, 2.0], [1.0, 2.0], [0.5])))


@B
def ridge_constraint(x, y, ts):
    sxy = sum(a * b for a, b in zip(x, y))
    sxx = sum(a * a for a in x)
    w = sxy / sxx
    out = []
    for t in ts:
        wc = max(-t, min(t, w))
        lam = sxy / wc - sxx if abs(wc) < abs(w) else 0.0
        out.append((round(wc, 3), round(lam, 3)))
    return (round(w, 3), out)


@O
def ridge_constraint(x, y, ts):
    x, y = np.array(x), np.array(y)
    sxy, sxx = x @ y, x @ x
    w = sxy / sxx
    wc = np.clip(w, -np.array(ts), np.array(ts))
    lam = np.where(np.abs(wc) < abs(w), sxy / wc - sxx, 0.0)
    return (round(float(w), 3), [(round(float(a), 3), round(float(b), 3)) for a, b in zip(wc, lam)])


# 18 --------------------------------------------------------------
Q(None, "Maximise a Linear Function on a Circle", "Easy", "Cauchy–Schwarz",
  "Maximise a·x subject to ‖x‖ = r. By Cauchy–Schwarz the best value is r·‖a‖, reached at x = r·a/‖a‖ — 'go in the direction of the gradient as far as allowed'. Return the maximiser and the value, rounded to 3.",
  [(([3.0, 4.0], 2.0), ([1.2, 1.6], 10.0)), (([1.0, -1.0], 1.0), ([0.707, -0.707], 1.414))],
  ("Try many angles around the circle and keep the best.", "O(grid)", "O(1)"),
  ("The Cauchy–Schwarz formula.", "O(d)", "O(d)"),
  viz=(([1.0, 0.0], 1.0)))


@B
def max_on_circle(a, r):
    best = None
    for k in range(360000):
        t = 2 * math.pi * k / 360000
        x, y = r * math.cos(t), r * math.sin(t)
        v = a[0] * x + a[1] * y
        if best is None or v > best[2]:
            best = (x, y, v)
    return ([round(best[0], 3) + 0.0, round(best[1], 3) + 0.0], round(best[2], 3))


@O
def max_on_circle(a, r):
    a = np.array(a)
    n = np.linalg.norm(a)
    return ([round(float(v), 3) + 0.0 for v in r * a / n], round(float(r * n), 3))


# 19 --------------------------------------------------------------
Q(None, "Eigenvectors as Constrained Optima", "Medium", "The Rayleigh quotient",
  "Maximising xᵀAx over unit vectors x gives the largest eigenvalue of the symmetric matrix A, at its eigenvector — this is exactly what PCA does with the covariance matrix. For a 2 × 2 A, return the maximum and the maximising direction (first component made non-negative), rounded to 3.",
  [(([[3.0, 1.0], [1.0, 3.0]],), (4.0, [0.707, 0.707])), (([[2.0, 0.0], [0.0, 5.0]],), (5.0, [0.0, 1.0]))],
  ("Sweep the angle of a unit vector and keep the best value.", "O(grid)", "O(1)"),
  ("<code>np.linalg.eigh</code>: the last eigenvalue and eigenvector.", "O(d³)", "O(d²)"),
  viz=(([[1.0, 0.0], [0.0, 2.0]],)))


@B
def rayleigh_max(A):
    best = None
    for k in range(180000):
        t = math.pi * k / 180000
        x = [math.cos(t), math.sin(t)]
        v = sum(x[i] * A[i][j] * x[j] for i in range(2) for j in range(2))
        if best is None or v > best[0] + 1e-15:
            best = (v, x)
    return (round(best[0], 3), [round(c, 3) + 0.0 for c in best[1]])


@O
def rayleigh_max(A):
    vals, vecs = np.linalg.eigh(np.array(A))
    v = vecs[:, -1]
    if v[0] < 0 or (v[0] == 0 and v[1] < 0):
        v = -v
    return (round(float(vals[-1]), 3), [round(float(c), 3) + 0.0 for c in v])


# 20 --------------------------------------------------------------
Q(None, "The Log-Barrier Path", "Medium", "Interior-point methods in miniature",
  "Minimise x subject to x ≥ 1 by instead minimising x − μ·log(x − 1), which keeps x strictly inside. The barrier minimiser is x = 1 + μ; as μ → 0 it approaches the constrained optimum 1. Return x for each μ, rounded to 4.",
  [(([1.0, 0.5, 0.1, 0.01, 0.001],), [2.0, 1.5, 1.1, 1.01, 1.001])],
  ("Ternary search on the barrier objective for each μ.", "O(k · iters)", "O(1)"),
  ("Set the derivative 1 − μ/(x − 1) to zero.", "O(k)", "O(1)"),
  viz=(([0.5],)))


@B
def barrier_path(mus):
    out = []
    for mu in mus:
        lo, hi = 1 + 1e-12, 10.0
        for _ in range(300):
            m1, m2 = lo + (hi - lo) / 3, hi - (hi - lo) / 3
            if m1 - mu * math.log(m1 - 1) < m2 - mu * math.log(m2 - 1):
                hi = m2
            else:
                lo = m1
        out.append(round((lo + hi) / 2, 4))
    return out


@O
def barrier_path(mus):
    return [round(1 + mu, 4) for mu in mus]
