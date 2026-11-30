from lib import *
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats

LESSON("Basics", "Priors, likelihoods and posteriors", """
<p>Bayesian statistics treats an unknown quantity (a conversion rate, an average) as a <b>distribution</b> of plausible values. You start with a <b>prior</b>, see data through the <b>likelihood</b>, and get a <b>posterior</b>: posterior ∝ likelihood × prior.</p>
<p>For a rate, the <b>Beta</b> distribution is the natural prior: Beta(a, b) behaves like a earlier successes and b earlier failures. After k successes in n trials the posterior is simply Beta(a + k, b + n − k) — no integrals needed. Such matching pairs are called <b>conjugate</b>: Beta–Binomial for rates, Gamma–Poisson for counts, Normal–Normal for means.</p>
""", practice=["Update a Beta Prior", "How Strong Is the Prior?", "Gamma-Poisson for Rates", "Normal Prior, Normal Data"])


@LD
def posterior_picture():
    xs = np.linspace(0, 1, 400)
    fig, ax = plt.subplots(figsize=(6, 3))
    for a, b, label in [(2, 8, "prior Beta(2, 8)"), (5, 17, "after 3 of 12"), (32, 98, "after 30 of 120")]:
        ax.plot(xs, stats.beta.pdf(xs, a, b), label=label)
    ax.set_xlabel("conversion rate"); ax.legend(fontsize=8)
    ax.set_title("More data → a narrower posterior")
    fig.tight_layout()


LESSON("Core", "Point estimates, intervals and predictions", """
<ul>
<li><b>MLE</b> = k/n uses only the data; the <b>MAP</b> is the posterior's peak; the <b>posterior mean</b> averages over it. With tiny samples they differ a lot.</li>
<li>A <b>credible interval</b> holds the parameter with the stated probability, given data and prior.</li>
<li>The <b>posterior predictive</b> answers "how many conversions in the next 100 visits?", including uncertainty about the rate itself.</li>
<li><b>Empirical Bayes</b> estimates the prior from many similar items (all products' click rates) and shrinks each noisy item toward it — how ranking systems avoid crowning a 1-for-1 item.</li>
</ul>
<pre><code class="py">from scipy import stats
post = stats.beta(a + k, b + n - k)
post.mean(), post.interval(0.95), stats.betabinom.pmf(j, m, a + k, b + n - k)
</code></pre>
""", practice=["MLE vs MAP vs Posterior Mean", "A 95% Credible Interval", "Posterior Predictive", "Empirical-Bayes Shrinkage"])


LESSON("Advanced", "Bayesian A/B testing", """
<p>Instead of a p-value, report <b>P(B is better than A)</b> and the expected loss of picking the wrong one. With Beta posteriors for both rates, P(B &gt; A) has a closed form (or use Monte Carlo: draw from both posteriors and count). You can monitor results continuously, but the prior and the decision rule (e.g. ship when P &gt; 95% and expected loss &lt; 0.1%) must be fixed in advance.</p>
<pre><code class="py">rng = np.random.default_rng(0)
pa = rng.beta(1 + kA, 1 + nA - kA, 100_000)
pb = rng.beta(1 + kB, 1 + nB - kB, 100_000)
(pb &gt; pa).mean(), np.maximum(pa - pb, 0).mean()   # P(B better), expected loss of choosing B
</code></pre>
""", practice=["Bayesian A/B Test"])


LESSON("Core", "How samples are drawn", """
<table>
<tr><th>Design</th><th>How</th><th>When</th></tr>
<tr><td>Simple random</td><td>every unit equally likely</td><td>the baseline</td></tr>
<tr><td>Systematic</td><td>every k-th unit from a random start</td><td>easy on lists; dangerous if the list is periodic</td></tr>
<tr><td>Stratified</td><td>sample separately within groups</td><td>groups differ; guarantees each is represented; more precise</td></tr>
<tr><td>Cluster</td><td>sample whole groups (stores, schools)</td><td>cheap fieldwork; less precise</td></tr>
<tr><td>Reservoir</td><td>uniform k from a stream of unknown length</td><td>logs, event streams</td></tr>
</table>
<p>Neyman allocation puts more of a stratified sample where values vary most.</p>
""", practice=["Systematic Sampling", "Stratified Sample Allocation", "Neyman Allocation", "Estimate From a Stratified Sample", "Cluster Sampling Total", "Reservoir Sampling"])


LESSON("Advanced", "Bias and weighting", """
<ul>
<li><b>Selection bias</b>: who ends up in the data differs from the population (online surveys, users who opted in, survivorship — only successful funds or startups are visible).</li>
<li><b>Non-response bias</b>: people who answer differ from those who don't.</li>
<li><b>Weights</b> fix known imbalances: inverse inclusion probability (Horvitz–Thompson), post-stratification to known population shares, raking on several variables.</li>
<li>Weighting costs precision: the <b>effective sample size</b> shrinks as weights get uneven. Report it.</li>
<li>Plan size up front: n ≈ 1.96²·p(1−p)/e² for a ±e margin, with a finite-population correction for small populations.</li>
</ul>
""", practice=["Survey Weights", "Post-Stratification", "Effective Sample Size of Weights", "Sample Size for a Survey", "Survivorship Bias"])
