from lib import *

THEORY("Where constraints appear in ML", """
<table>
<tr><th>Model or task</th><th>Constraint</th></tr>
<tr><td>SVM</td><td>every point outside the margin: yᵢ(w·xᵢ + b) ≥ 1 (or with slack)</td></tr>
<tr><td>Ridge / lasso</td><td>‖w‖₂ ≤ t or ‖w‖₁ ≤ t (equivalent to the penalty form)</td></tr>
<tr><td>Mixture weights, attention, portfolios</td><td>weights ≥ 0 that sum to 1 (the simplex)</td></tr>
<tr><td>PCA</td><td>maximise variance with ‖w‖ = 1</td></tr>
<tr><td>Fair ML</td><td>accuracy subject to a fairness gap ≤ ε</td></tr>
<tr><td>Ad budgets, scheduling, routing</td><td>linear programs</td></tr>
</table>
""")

FAQ("What does a Lagrange multiplier mean?", "<p>It's the rate at which the optimal value changes as the constraint is relaxed — the shadow price of the constraint. At the optimum, the objective's gradient is a multiple λ of the constraint's gradient.</p>")
FAQ("What are the KKT conditions?", "<p>Stationarity (∇f + Σμᵢ∇gᵢ = 0), primal feasibility, dual feasibility (μᵢ ≥ 0) and complementary slackness (μᵢ·gᵢ(x) = 0). For convex problems they are necessary and sufficient for optimality.</p>")
FAQ("Why are only some points support vectors?", "<p>By complementary slackness, a point's multiplier is non-zero only if its margin constraint is active. Points comfortably outside the margin have zero multipliers and don't affect the solution.</p>")
FAQ("Why are ridge regression and a norm-ball constraint equivalent?", "<p>For every bound t on ‖w‖ there's a penalty λ giving the same solution: λ is the Lagrange multiplier of the constraint. The penalty form is easier to optimise.</p>")
FAQ("Why is a linear program's optimum at a vertex?", "<p>A linear objective has no interior maximum; moving in the gradient direction always helps until you hit the boundary, and along an edge it keeps helping until a corner.</p>")
FAQ("How do you handle constraints in gradient descent?", "<p>Project back onto the feasible set after each step, reparameterise (softmax for the simplex, exp for positivity), or add penalty or barrier terms.</p>")
