from lib import *

THEORY("Bayesian vs frequentist", """
<table>
<tr><th></th><th>Frequentist</th><th>Bayesian</th></tr>
<tr><td>Parameter</td><td>fixed, unknown</td><td>a probability distribution</td></tr>
<tr><td>Uses a prior</td><td>no</td><td>yes</td></tr>
<tr><td>Interval meaning</td><td>95% of such intervals contain the truth</td><td>95% probability the value is inside, given data and prior</td></tr>
<tr><td>A/B output</td><td>p-value, confidence interval</td><td>P(B better), expected loss</td></tr>
<tr><td>Small data</td><td>unstable estimates</td><td>prior stabilises them</td></tr>
</table>
""")

FAQ("What is a conjugate prior?", "<p>A prior that, combined with a likelihood, gives a posterior of the same family, so updating is just arithmetic: Beta–Binomial, Gamma–Poisson, Normal–Normal, Dirichlet–Multinomial.</p>")
FAQ("MLE vs MAP?", "<p>MLE maximises the likelihood alone; MAP maximises likelihood × prior. MAP equals MLE with a flat prior, and is equivalent to regularisation: a Gaussian prior on weights gives L2 (ridge), a Laplace prior gives L1 (lasso).</p>")
FAQ("Credible interval vs confidence interval?", "<p>A 95% credible interval contains the parameter with 95% probability given the data and prior. A 95% confidence interval comes from a procedure that captures the true value in 95% of repeated samples; any single interval either contains it or not.</p>")
FAQ("When would you use stratified sampling?", "<p>When the population has groups that differ on the outcome, or small groups you must represent. It reduces variance compared with simple random sampling of the same size.</p>")
FAQ("What is survivorship bias?", "<p>Drawing conclusions only from cases that survived a selection process (open funds, successful startups, planes that returned), which hides the failures and overstates success.</p>")
FAQ("How does weighting affect precision?", "<p>Unequal weights reduce the effective sample size, (Σw)²/Σw², so estimates are noisier than the raw n suggests. Trim extreme weights if needed and report the design effect.</p>")
