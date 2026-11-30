from lib import *

THEORY("Which causal method when?", """
<table>
<tr><th>Situation</th><th>Good choice</th></tr>
<tr><td>You can randomise</td><td>an A/B test (with CUPED for less variance)</td></tr>
<tr><td>Observational data, confounders measured</td><td>regression adjustment, IPW, matching, or doubly robust (AIPW)</td></tr>
<tr><td>A launch in some regions or at a known date</td><td>difference-in-differences, or synthetic control for one treated unit</td></tr>
<tr><td>A randomised nudge or other source of 'as good as random' variation</td><td>instrumental variables</td></tr>
<tr><td>Treatment decided by a score cutoff</td><td>regression discontinuity</td></tr>
<tr><td>Deciding whom to target</td><td>uplift models (T-, X-learners, causal forests) trained on an experiment</td></tr>
</table>
""")

FAQ("Why isn't a correlation enough?", "<p>Because a confounder can drive both variables. Ice-cream sales and drownings rise together because of hot weather; banning ice cream won't help. Causal claims need randomisation or explicit assumptions about confounders.</p>")
FAQ("What's a confounder, a mediator and a collider?", "<p>A confounder causes both treatment and outcome — adjust for it. A mediator lies on the path from treatment to outcome — adjusting for it removes part of the effect. A collider is caused by both — adjusting for it creates a spurious link.</p>")
FAQ("What does a propensity score do?", "<p>It's the probability of treatment given the covariates. Units with the same score have the same covariate distribution on average across groups, so weighting or matching on it removes measured confounding in one dimension.</p>")
FAQ("How do you check difference-in-differences is valid?", "<p>Plot both groups before treatment and test that their trends are parallel; run placebo tests with fake launch dates; check nothing else changed for only one group at the same time.</p>")
FAQ("What makes a good instrument?", "<p>It must strongly affect the treatment (check the first stage) and affect the outcome only through the treatment (the exclusion restriction, which you argue rather than test). Weak instruments give biased, very noisy estimates.</p>")
FAQ("Why not just predict who will buy and target them?", "<p>Those people may buy anyway. Uplift models target the difference the action makes, which saves money on sure things and avoids sleeping dogs who react badly.</p>")
