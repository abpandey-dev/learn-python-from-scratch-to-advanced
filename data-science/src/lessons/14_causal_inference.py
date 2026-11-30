from lib import *
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

LESSON("Basics", "Correlation is not causation", """
<p>Business questions are usually causal: <i>did the new onboarding raise retention?</i>, <i>will this coupon make people buy?</i>. Correlations can't answer them, because something else may drive both. That something is a <b>confounder</b>.</p>
<ul>
<li><b>Simpson's paradox</b>: a treatment can win in every subgroup yet lose overall, when it was given mostly to the harder cases.</li>
<li><b>Potential outcomes</b>: each person has Y(1) (with treatment) and Y(0) (without), but you only ever see one. The <b>ATE</b> is the average of Y(1) − Y(0); the <b>ATT</b> averages it over the people who were treated.</li>
<li>The naive comparison of treated vs untreated equals <b>ATT + selection bias</b>: the difference the two groups would have had anyway.</li>
</ul>
<p>A <b>randomised experiment</b> (A/B test) removes selection bias by design, which is why it's the gold standard. <b>CUPED</b> uses each user's pre-experiment value of the metric to cut the variance, so the same test needs fewer users.</p>
""", practice=["Simpson's Paradox", "Potential Outcomes and Selection Bias", "Effect and Confidence Interval From an Experiment", "Reduce Variance With CUPED"])


LESSON("Core", "Adjusting for confounders", """
<p>When you can't randomise, you can still estimate causal effects from observational data if you measure the confounders (<b>no unmeasured confounding</b>) and every kind of person has some chance of each treatment (<b>positivity</b>).</p>
<ul>
<li><b>Draw the causal graph</b> first (a DAG). Adjust for confounders (common causes); never adjust for <b>mediators</b> (on the path from treatment to outcome) or <b>colliders</b> (caused by both).</li>
<li><b>Stratify</b>: compare within groups that share the confounder, then average. This is the adjustment formula P(y | do(t)) = Σ<sub>z</sub> P(y | t, z)·P(z).</li>
<li><b>Regression adjustment</b>: put the confounders in the model; the treatment coefficient is the adjusted effect (if the model is right).</li>
</ul>
<pre><code class="py">import statsmodels.formula.api as smf
smf.ols("spend ~ offer + prior_spend + C(region)", data=df).fit().params["offer"]
</code></pre>
""", practice=["Adjust by Stratifying on a Confounder", "The Adjustment Formula (do-operator)", "Regression Adjustment"])


LESSON("Core", "Propensity scores: weighting and matching", """
<p>With many confounders, summarise them in one number: the <b>propensity score</b> e(x) = P(treated | x), usually from a logistic regression or gradient boosting model.</p>
<ul>
<li><b>Inverse propensity weighting</b> gives treated units weight 1/e and controls 1/(1 − e), creating a pseudo-population where treatment is unrelated to x.</li>
<li><b>Matching</b> pairs each treated unit with the control that has the closest score, estimating the ATT.</li>
<li>Always check <b>balance</b> (standardised mean differences below 0.1) and <b>overlap</b> (trim scores near 0 or 1 — they create huge weights).</li>
<li><b>Doubly robust</b> estimators (AIPW) combine an outcome model with IPW and stay consistent if either is right; <code>EconML</code> and <code>DoWhy</code> implement them.</li>
</ul>
<pre><code class="py">from sklearn.linear_model import LogisticRegression
e = LogisticRegression().fit(X, t).predict_proba(X)[:, 1]
w = np.where(t == 1, 1 / e, 1 / (1 - e))
ate = np.average(y[t == 1], weights=w[t == 1]) - np.average(y[t == 0], weights=w[t == 0])
</code></pre>
""", practice=["Estimate Propensity Scores", "Inverse Propensity Weighting", "Propensity Score Matching", "Check Covariate Balance", "Check Overlap (Positivity)"])


@LD
def did_picture():
    years = np.arange(2019, 2025)
    control = 40 + 2 * (years - 2019)
    treated = 50 + 2 * (years - 2019) + np.where(years >= 2022, 5, 0)
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(years, treated, "o-", label="treated city")
    ax.plot(years, control, "o-", label="control city")
    ax.plot(years[years >= 2021], 50 + 2 * (years[years >= 2021] - 2019), "--", color="gray", label="treated without launch")
    ax.axvline(2021.5, color="k", lw=0.8)
    ax.set_title("Difference-in-differences: the gap beyond the shared trend")
    ax.legend(fontsize=8)
    fig.tight_layout()


LESSON("Advanced", "Natural experiments: DiD, IV and RDD", """
<p>When confounders aren't all measured, look for a situation that acts like an experiment:</p>
<table>
<tr><th>Design</th><th>Idea</th><th>Key assumption</th></tr>
<tr><td>Difference-in-differences</td><td>compare the change in a treated group with the change in a control group</td><td>parallel trends without treatment (check the pre-period)</td></tr>
<tr><td>Instrumental variables</td><td>use something that shifts the treatment but affects the outcome only through it (a randomised nudge, distance, a lottery)</td><td>relevance, and the exclusion restriction</td></tr>
<tr><td>Regression discontinuity</td><td>compare people just either side of a cutoff (score ≥ 50 gets the scholarship)</td><td>nobody can precisely sort around the cutoff</td></tr>
<tr><td>Synthetic control</td><td>build a weighted mix of untreated regions that tracks the treated one before launch</td><td>a good pre-period fit</td></tr>
</table>
<p>IV estimates the <b>LATE</b>: the effect for people whose treatment the instrument actually changed (the compliers).</p>
""", practice=["Difference-in-Differences", "Test Parallel Pre-Trends", "DiD as a Regression", "Instrumental Variables: the Wald Estimator", "IV vs OLS With a Hidden Confounder", "Regression Discontinuity"])


LESSON("Advanced", "Uplift modelling: whom to target", """
<p>Marketing wants the <b>individual</b> effect: who will buy <i>because</i> of the coupon. Four kinds of customer:</p>
<ul>
<li><b>Persuadables</b>: buy only if contacted — target them.</li>
<li><b>Sure things</b>: buy anyway — the coupon is wasted money.</li>
<li><b>Lost causes</b>: never buy.</li>
<li><b>Sleeping dogs</b>: buy <i>less</i> when contacted (they get annoyed or cancel) — leave them alone.</li>
</ul>
<p>Train on a randomised test. A <b>T-learner</b> fits separate models for treated and control and subtracts; S-, X- and causal-forest learners are refinements. Evaluate with a <b>Qini</b> or uplift curve, never plain accuracy, because no one's individual effect is ever observed.</p>
<pre><code class="py">from causalml.inference.meta import BaseTRegressor
from sklearn.ensemble import GradientBoostingRegressor
uplift = BaseTRegressor(learner=GradientBoostingRegressor()).fit_predict(X, treatment, y)
</code></pre>
""", practice=["Uplift by Segment (T-Learner)", "Evaluate Uplift With a Qini Curve"])
