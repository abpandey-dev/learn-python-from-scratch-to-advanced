from lib import *
import math
import numpy as np
import matplotlib.pyplot as plt

LESSON("Basics", "Hyperplanes: the geometry of linear models", """
<p>A <b>hyperplane</b> is the set of points where w·x + b = 0: a line in 2-D, a plane in 3-D. The vector w is perpendicular to it, so w·x + b tells you which side a point is on (its sign) and, divided by ‖w‖, how far away it is.</p>
<p>Every linear classifier — logistic regression, a linear SVM, a perceptron, one neuron — is a hyperplane. The <b>margin</b> of a point is its signed distance times its label: positive when correctly classified. A half-space is one side of a hyperplane, and stacking several (a·x ≤ c) carves out a convex <b>feasible region</b>.</p>
""", practice=["Which Side of the Hyperplane?", "Distance to a Hyperplane", "Margin of a Linear Classifier", "Inside a Polygon of Half-Spaces", "Is the Point in the Convex Hull?"])


@LD
def margin_picture():
    pos = np.array([[3, 2], [4, 4], [3, 3.5]])
    neg = np.array([[1, 1], [0, 1], [1, 0]])
    xs = np.linspace(-0.5, 4.5, 50)
    fig, ax = plt.subplots(figsize=(4.5, 4))
    ax.scatter(*pos.T, label="y = +1"); ax.scatter(*neg.T, label="y = −1")
    ax.plot(xs, 3 - xs, "k", label="w·x + b = 0")
    ax.plot(xs, 3 - xs + 1, "k--", lw=0.8); ax.plot(xs, 3 - xs - 1, "k--", lw=0.8)
    ax.set_xlim(-0.5, 4.5); ax.set_ylim(-0.5, 4.5); ax.legend(fontsize=8)
    ax.set_title("A separating line and its margin")
    fig.tight_layout()


LESSON("Core", "Lagrange multipliers", """
<p>To optimise f(x) while staying on a constraint g(x) = 0, look for points where moving along the constraint can't improve f: there, ∇f is parallel to ∇g, so <b>∇f = λ∇g</b>. Solve that together with g(x) = 0. The multiplier λ is the <b>shadow price</b>: how much the best value would change if the constraint loosened by one unit (a bigger budget, a longer fence).</p>
<pre><code class="py">maximise  x·y   subject to  x + y = 10
∇f = (y, x),  ∇g = (1, 1)  →  y = λ, x = λ  →  x = y = 5, λ = 5</code></pre>
<p>Classic results fall out: the closest point on a plane (projection), the best spend under a budget, and the maximum of xᵀAx on the unit sphere — an eigenvector, which is why PCA is an eigen-problem.</p>
""", practice=["Lagrange Multipliers: Best Spend Under a Budget", "Closest Point on a Plane", "Check the Lagrange Condition", "Maximise a Linear Function on a Circle", "Eigenvectors as Constrained Optima"])


LESSON("Core", "Inequality constraints and KKT", """
<p>With inequalities g(x) ≤ 0 the <b>Karush–Kuhn–Tucker</b> conditions replace Lagrange: ∇f + μ∇g = 0, μ ≥ 0, g(x) ≤ 0, and <b>complementary slackness</b> μ·g(x) = 0 — a constraint either isn't touching the solution (μ = 0) or is active and pushes back (μ &gt; 0).</p>
<p>SVMs are the textbook case: only points exactly on the margin (the <b>support vectors</b>) get non-zero multipliers, which is why the solution depends on so few points. The soft-margin SVM adds slack variables so some points may violate the margin at a cost C.</p>
""", practice=["KKT With a Box Constraint", "Find the Support Vectors", "Soft-Margin Slack", "Ridge as a Norm Constraint"])


LESSON("Advanced", "Algorithms for constrained problems", """
<ul>
<li><b>Projected gradient descent</b>: take a normal step, then snap back to the nearest allowed point (clip to a box, project onto the simplex or a ball).</li>
<li><b>Penalty methods</b> add μ·(violation)² to the objective and increase μ; simple but badly conditioned for large μ.</li>
<li><b>Barrier / interior-point methods</b> add −μ·log(slack), staying strictly feasible, and shrink μ towards 0.</li>
<li><b>Linear programming</b>: a linear objective over a polygon is optimal at a vertex; the simplex method walks along vertices, interior-point methods go through the middle.</li>
<li><b>Duality</b>: every constrained problem has a dual giving a lower bound; for convex problems the bounds usually meet (strong duality), which is how SVMs are trained.</li>
</ul>
<pre><code class="py">from scipy.optimize import minimize, linprog
minimize(f, x0, constraints=[{"type": "eq", "fun": g}], bounds=[(0, None)] * n)
linprog(-c, A_ub=A, b_ub=b)          # maximise c·x subject to A·x ≤ b
</code></pre>
""", practice=["Projected Gradient Descent", "Project Onto the Probability Simplex", "Linear Programming in 2-D", "The Penalty Method", "The Log-Barrier Path", "Lagrangian Duality in One Dimension"])
