from lib import *
import math
import numpy as np
import pandas as pd
from scipy import stats, special

TOPIC(
    id="bayes-sampling", title="Bayesian Statistics & Sampling", glyph="β",
    blurb="Thinking in distributions: priors and posteriors, Beta-Binomial updates, MLE vs MAP vs posterior mean, credible intervals, Bayesian A/B tests, Normal and Gamma-Poisson updates, posterior predictions and empirical-Bayes shrinkage — then how data is collected: systematic, stratified, Neyman and cluster sampling, reservoir sampling, survey weights, post-stratification, sample size, survivorship bias and effective sample size.",
    theory="""
<h3>Cheat sheet</h3>
<pre><code class="py">posterior ∝ likelihood × prior
Beta(a, b) prior + k successes in n trials → Beta(a + k, b + n − k)
posterior mean = (a + k) / (a + b + n)        MAP = (a + k − 1) / (a + b + n − 2)
stats.beta.ppf([0.025, 0.975], a, b)          # 95% credible interval
Normal prior N(m0, s0²), data mean x̄ of n points with known σ:
    precision = 1/s0² + n/σ²,  mean = (m0/s0² + n·x̄/σ²) / precision
stratified mean = Σ (N_h / N) · ȳ_h           Kish n_eff = (Σw)² / Σw²</code></pre>
<p>Frequentist intervals talk about the procedure; a Bayesian 95% credible interval says "given the data and prior, there's a 95% chance the value is in here" — usually what stakeholders think a confidence interval means.</p>
""")


def r4(x):
    return [round(float(v), 4) for v in x]


# 1 ---------------------------------------------------------------
Q(None, "Update a Beta Prior", "Easy", "Conjugate updating",
  "Start from a Beta(a, b) prior on a conversion rate and observe a list of outcomes (1 = converted). Return the posterior parameters, the posterior mean and the posterior mode (MAP), rounded to 4.",
  [((2, 8, [1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0]), ((5, 17), 0.2273, 0.2)), ((1, 1, [1, 1, 1]), ((4, 1), 0.8, 1.0))],
  ("Add one to a or b for each observation.", "O(n)", "O(1)"),
  ("Count successes once with <code>sum</code>.", "O(n)", "O(1)"),
  viz=((1, 1, [1, 0])))


@B
def beta_update(a, b, outcomes):
    for o in outcomes:
        if o == 1:
            a += 1
        else:
            b += 1
    return ((a, b), round(a / (a + b), 4), round((a - 1) / (a + b - 2), 4))


@O
def beta_update(a, b, outcomes):
    k = sum(outcomes)
    a2, b2 = a + k, b + len(outcomes) - k
    return ((a2, b2), round(a2 / (a2 + b2), 4), round((a2 - 1) / (a2 + b2 - 2), 4))


# 2 ---------------------------------------------------------------
Q(None, "How Strong Is the Prior?", "Easy", "Pseudo-counts",
  "A Beta(a, b) prior acts like a + b earlier observations. With k conversions in n visits, return the posterior mean (rounded to 4) for each prior. A strong prior barely moves; a weak one follows the data.",
  [(([(1, 1), (5, 45), (50, 450), (500, 4500)], 30, 100), [0.3039, 0.2333, 0.1333, 0.1039])],
  ("Loop over priors.", "O(p)", "O(p)"),
  ("Vectorised arithmetic.", "O(p)", "O(p)"),
  viz=(([(1, 1), (10, 10)], 5, 10)))


@B
def prior_strength(priors, k, n):
    return [round((a + k) / (a + b + n), 4) for a, b in priors]


@O
def prior_strength(priors, k, n):
    p = np.array(priors, dtype=float)
    return r4((p[:, 0] + k) / (p.sum(1) + n))


# 3 ---------------------------------------------------------------
Q(None, "MLE vs MAP vs Posterior Mean", "Easy", "Three point estimates",
  "For k successes in n trials and a Beta(a, b) prior, return the MLE k/n, the MAP (posterior mode) and the posterior mean, rounded to 4. With little data the prior pulls the MAP and mean away from the raw rate (0/3 clicks doesn't mean a 0% click rate).",
  [((0, 3, 2, 20), (0.0, 0.0435, 0.08)), ((40, 100, 2, 20), (0.4, 0.3417, 0.3443)), ((3, 3, 1, 1), (1.0, 1.0, 0.8))],
  ("Three formulas, computed separately.", "O(1)", "O(1)"),
  ("The same formulas from the posterior parameters.", "O(1)", "O(1)"),
  viz=((1, 2, 1, 1)))


@B
def point_estimates(k, n, a, b):
    mle = k / n
    mode = (k + a - 1) / (n + a + b - 2)
    mean = (k + a) / (n + a + b)
    return (round(mle, 4), round(mode, 4), round(mean, 4))


@O
def point_estimates(k, n, a, b):
    A, B_ = a + k, b + n - k
    return (round(k / n, 4), round((A - 1) / (A + B_ - 2), 4), round(A / (A + B_), 4))


# 4 ---------------------------------------------------------------
Q(None, "A 95% Credible Interval", "Medium", "Quantiles of the posterior",
  "Return the equal-tailed 95% credible interval (2.5% and 97.5% quantiles) of a Beta(a, b) posterior, rounded to 3.",
  [((13, 89), (0.07, 0.198)), ((31, 71), (0.219, 0.396)), ((2, 2), (0.094, 0.906))],
  ("Integrate the density on a fine grid and find where the running total crosses 2.5% and 97.5%.", "O(grid)", "O(grid)"),
  ("<code>scipy.stats.beta.ppf</code>.", "O(1)", "O(1)"),
  viz=((3, 3)))


@B
def credible_interval(a, b):
    xs = np.linspace(0, 1, 200001)
    pdf = xs ** (a - 1) * (1 - xs) ** (b - 1)
    cdf = np.cumsum(pdf)
    cdf /= cdf[-1]
    lo = xs[np.searchsorted(cdf, 0.025)]
    hi = xs[np.searchsorted(cdf, 0.975)]
    return (round(float(lo), 3), round(float(hi), 3))


@O
def credible_interval(a, b):
    lo, hi = stats.beta.ppf([0.025, 0.975], a, b)
    return (round(float(lo), 3), round(float(hi), 3))


# 5 ---------------------------------------------------------------
Q(None, "Bayesian A/B Test", "Hard", "Probability that B beats A",
  "With uniform priors, A had kA conversions in nA visits and B had kB in nB. Return P(rate_B &gt; rate_A) under the two Beta posteriors, rounded to 3 — a number managers understand directly.",
  [((120, 1000, 140, 1000), 0.908), ((30, 200, 30, 200), 0.5), ((5, 50, 12, 50), 0.966)],
  ("Numerical integration: Σ over a grid of density_A(x) · P(B &gt; x).", "O(grid)", "O(grid)"),
  ("Evan Miller's closed form for integer parameters: a sum of Beta-function ratios.", "O(kB)", "O(1)"),
  viz=((1, 10, 3, 10)))


@B
def prob_b_beats_a(kA, nA, kB, nB):
    aA, bA, aB, bB = kA + 1, nA - kA + 1, kB + 1, nB - kB + 1
    xs = np.linspace(0, 1, 100001)
    dens_a = stats.beta.pdf(xs, aA, bA)
    tail_b = stats.beta.sf(xs, aB, bB)
    f = dens_a * tail_b
    return round(float(((f[1:] + f[:-1]) / 2 * np.diff(xs)).sum()), 3)


@O
def prob_b_beats_a(kA, nA, kB, nB):
    aA, bA, aB, bB = kA + 1, nA - kA + 1, kB + 1, nB - kB + 1
    total = 0.0
    for i in range(aB):
        total += math.exp(special.betaln(aA + i, bA + bB) - math.log(bB + i) - special.betaln(1 + i, bB) - special.betaln(aA, bA))
    return round(total, 3)


# 6 ---------------------------------------------------------------
Q(None, "Normal Prior, Normal Data", "Medium", "Precision-weighted averaging",
  "A prior belief about average delivery time is Normal(m0, s0²). You then measure n orders with mean x̄ and known spread σ. Return the posterior mean and standard deviation (rounded to 3): the posterior mean is the precision-weighted average of the prior mean and the data mean.",
  [((30, 5, 26.5, 8, 16), (26.983, 1.857)), ((30, 5, 26.5, 8, 400), (26.522, 0.399))],
  ("Combine precisions step by step.", "O(1)", "O(1)"),
  ("One weighted-average formula.", "O(1)", "O(1)"),
  viz=((10, 2, 12, 2, 4)))


@B
def normal_update(m0, s0, xbar, sigma, n):
    prior_prec = 1 / s0 ** 2
    data_prec = n / sigma ** 2
    prec = prior_prec + data_prec
    mean = (prior_prec * m0 + data_prec * xbar) / prec
    return (round(mean, 3), round(math.sqrt(1 / prec), 3))


@O
def normal_update(m0, s0, xbar, sigma, n):
    w = (n / sigma ** 2) / (1 / s0 ** 2 + n / sigma ** 2)
    return (round(w * xbar + (1 - w) * m0, 3), round((1 / s0 ** 2 + n / sigma ** 2) ** -0.5, 3))


# 7 ---------------------------------------------------------------
Q(None, "Gamma-Poisson for Rates", "Medium", "Bayesian counts per day",
  "Daily support tickets are Poisson with an unknown rate λ; a Gamma(shape α, rate β) prior updates to Gamma(α + Σ counts, β + days). Return the posterior parameters, its mean (rounded to 3) and a 90% credible interval (rounded to 2).",
  [((10, 2, [7, 4, 6, 9, 5, 8, 3]), ((52, 9), 5.778, (4.53, 7.16)))],
  ("Add counts and days in a loop; integrate the Gamma density on a grid for the interval.", "O(n + grid)", "O(grid)"),
  ("Closed-form update and <code>stats.gamma.ppf</code>.", "O(n)", "O(1)"),
  viz=((2, 1, [1, 2])))


@B
def gamma_poisson(alpha, beta, counts):
    for c in counts:
        alpha += c
        beta += 1
    xs = np.linspace(0, 60, 600001)
    pdf = xs ** (alpha - 1) * np.exp(-beta * xs)
    cdf = np.cumsum(pdf)
    cdf /= cdf[-1]
    lo, hi = xs[np.searchsorted(cdf, 0.05)], xs[np.searchsorted(cdf, 0.95)]
    return ((alpha, beta), round(alpha / beta, 3), (round(float(lo), 2), round(float(hi), 2)))


@O
def gamma_poisson(alpha, beta, counts):
    a, b = alpha + sum(counts), beta + len(counts)
    lo, hi = stats.gamma.ppf([0.05, 0.95], a, scale=1 / b)
    return ((a, b), round(a / b, 3), (round(float(lo), 2), round(float(hi), 2)))


# 8 ---------------------------------------------------------------
Q(None, "Posterior Predictive", "Medium", "What will happen next?",
  "Given a Beta(a, b) posterior on a conversion rate, return the probability of exactly j conversions in the next m visits for j = 0..m (rounded to 4). This beta-binomial is wider than a binomial at the posterior mean, because it includes our uncertainty about the rate.",
  [((3, 7, 4), [0.2937, 0.3524, 0.235, 0.0979, 0.021])],
  ("Integrate C(m, j)·p^j·(1 − p)^(m−j) against the Beta density numerically.", "O(m · grid)", "O(grid)"),
  ("Closed form: C(m, j) · B(a + j, b + m − j) / B(a, b), or <code>stats.betabinom.pmf</code>.", "O(m)", "O(m)"),
  viz=((1, 1, 2)))


@B
def posterior_predictive(a, b, m):
    xs = np.linspace(0, 1, 100001)
    w = stats.beta.pdf(xs, a, b)
    out = []
    for j in range(m + 1):
        f = math.comb(m, j) * xs ** j * (1 - xs) ** (m - j)
        g = f * w
        out.append(round(float(((g[1:] + g[:-1]) / 2 * np.diff(xs)).sum()), 4))
    return out


@O
def posterior_predictive(a, b, m):
    return r4(stats.betabinom.pmf(np.arange(m + 1), m, a, b))


# 9 ---------------------------------------------------------------
Q(None, "Empirical-Bayes Shrinkage", "Hard", "Don't trust 3/3 clicks",
  "Items have (clicks, impressions). Fit a Beta prior by the method of moments to the click rates of items with at least <code>min_n</code> impressions (small items are too noisy to fit on): with their mean μ and variance v, a + b = μ(1 − μ)/v − 1, then score each item by its posterior mean (clicks + a)/(impressions + a + b). Return a and b (rounded to 2), the scores (rounded to 4) and the item order by score. Items with little data shrink towards the average.",
  [(([(3, 3), (40, 100), (300, 1000), (1, 20), (50, 400)], 100), (3.97, 10.47, [0.3997, 0.3842, 0.2996, 0.1443, 0.1302], [0, 1, 2, 3, 4]))],
  ("Compute mean and variance with loops, then score each item.", "O(n log n)", "O(n)"),
  ("Vectorised with NumPy, <code>argsort</code> for the order.", "O(n log n)", "O(n)"),
  viz=(([(1, 2), (5, 10), (2, 10)], 5)))


@B
def eb_shrinkage(items, min_n):
    rates = [c / n for c, n in items if n >= min_n]
    mu = sum(rates) / len(rates)
    v = sum((r - mu) ** 2 for r in rates) / len(rates)
    s = mu * (1 - mu) / v - 1
    a, b = mu * s, (1 - mu) * s
    scores = [(c + a) / (n + a + b) for c, n in items]
    order = sorted(range(len(items)), key=lambda i: -scores[i])
    return (round(a, 2), round(b, 2), [round(x, 4) for x in scores], order)


@O
def eb_shrinkage(items, min_n):
    c, n = np.array(items, dtype=float).T
    r = (c / n)[n >= min_n]
    s = r.mean() * (1 - r.mean()) / r.var() - 1
    a, b = r.mean() * s, (1 - r.mean()) * s
    sc = (c + a) / (n + a + b)
    return (round(float(a), 2), round(float(b), 2), r4(sc), np.argsort(-sc, kind="stable").tolist())


# 10 --------------------------------------------------------------
Q(None, "Systematic Sampling", "Easy", "Every k-th item",
  "From a list of N records, take n by systematic sampling: interval k = N // n, start at index <code>start</code> (0 ≤ start &lt; k), then every k-th. Return k and the chosen indices. Beware: if the list has a periodic pattern with period k, the sample is badly biased.",
  [((1000, 8, 37), (125, [37, 162, 287, 412, 537, 662, 787, 912])), ((50, 7, 3), (7, [3, 10, 17, 24, 31, 38, 45]))],
  ("Loop, adding k each time.", "O(n)", "O(n)"),
  ("<code>range(start, start + n·k, k)</code>.", "O(n)", "O(n)"),
  viz=((10, 3, 1)))


@B
def systematic(N, n, start):
    k = N // n
    out, i = [], start
    while len(out) < n:
        out.append(i)
        i += k
    return (k, out)


@O
def systematic(N, n, start):
    k = N // n
    return (k, list(range(start, start + n * k, k)))


# 11 --------------------------------------------------------------
def largest_remainder(shares, n):
    raw = [s * n for s in shares]
    base = [int(x) for x in raw]
    left = n - sum(base)
    order = sorted(range(len(raw)), key=lambda i: (-(raw[i] - base[i]), i))
    for i in order[:left]:
        base[i] += 1
    return base


Q(None, "Stratified Sample Allocation", "Medium", "Proportional to stratum size",
  "Split a sample of n across strata in proportion to their population sizes. Fractions are resolved by the largest-remainder method (ties: earlier stratum), so the allocation sums to n exactly. Return the allocation.",
  [(([5200, 3100, 1200, 500], 400), [208, 124, 48, 20]), (([1, 1, 1], 10), [4, 3, 3])],
  ("Compute shares with a loop and hand out leftovers one by one.", "O(h log h)", "O(h)"),
  ("Vectorised shares, then the same largest-remainder rounding.", "O(h log h)", "O(h)"),
  viz=(([3, 1], 4)))


@B
def stratified_allocation(sizes, n):
    total = sum(sizes)
    return largest_remainder([s / total for s in sizes], n)


@O
def stratified_allocation(sizes, n):
    s = np.array(sizes, dtype=float)
    return largest_remainder((s / s.sum()).tolist(), n)


# 12 --------------------------------------------------------------
Q(None, "Neyman Allocation", "Medium", "Sample more where it varies more",
  "For the most precise stratified estimate with a fixed total n, allocate n_h ∝ N_h · S_h (stratum size × standard deviation), rounded by largest remainder. Return the allocation and compare: proportional allocation for the same strata.",
  [(([5200, 3100, 1200, 500], [10.0, 20.0, 60.0, 150.0], 400), ([80, 95, 110, 115], [208, 124, 48, 20]))],
  ("Products and shares in loops.", "O(h log h)", "O(h)"),
  ("Vectorised products.", "O(h log h)", "O(h)"),
  viz=(([1, 1], [1.0, 3.0], 4)))


@B
def neyman(sizes, sds, n):
    w = [a * b for a, b in zip(sizes, sds)]
    return (largest_remainder([x / sum(w) for x in w], n), largest_remainder([s / sum(sizes) for s in sizes], n))


@O
def neyman(sizes, sds, n):
    w = np.array(sizes, dtype=float) * np.array(sds)
    s = np.array(sizes, dtype=float)
    return (largest_remainder((w / w.sum()).tolist(), n), largest_remainder((s / s.sum()).tolist(), n))


# 13 --------------------------------------------------------------
Q(None, "Estimate From a Stratified Sample", "Medium", "Weighted mean and its standard error",
  "Each stratum is (population size N_h, sampled values). The stratified mean is Σ (N_h/N)·ȳ_h and its standard error √Σ (N_h/N)²·(1 − n_h/N_h)·s_h²/n_h (sample variance s_h², finite-population correction). Return both, rounded to 3.",
  [(([(5000, [12, 15, 11, 14, 13]), (3000, [22, 25, 27, 20]), (2000, [40, 55, 48])],), (23.083, 1.045))],
  ("Means and variances by hand per stratum.", "O(n)", "O(h)"),
  ("NumPy per stratum (<code>var(ddof=1)</code>).", "O(n)", "O(h)"),
  viz=(([(10, [1, 3]), (10, [5, 7])],)))


@B
def stratified_estimate(strata):
    N = sum(Nh for Nh, _ in strata)
    mean = var = 0.0
    for Nh, ys in strata:
        n = len(ys)
        m = sum(ys) / n
        s2 = sum((y - m) ** 2 for y in ys) / (n - 1)
        W = Nh / N
        mean += W * m
        var += W ** 2 * (1 - n / Nh) * s2 / n
    return (round(mean, 3), round(math.sqrt(var), 3))


@O
def stratified_estimate(strata):
    N = sum(Nh for Nh, _ in strata)
    W = np.array([Nh / N for Nh, _ in strata])
    m = np.array([np.mean(y) for _, y in strata])
    v = np.array([(1 - len(y) / Nh) * np.var(y, ddof=1) / len(y) for Nh, y in strata])
    return (round(float(W @ m), 3), round(float(np.sqrt(W ** 2 @ v)), 3))


# 14 --------------------------------------------------------------
Q(None, "Cluster Sampling Total", "Easy", "Sample whole groups",
  "To estimate total monthly spend across M stores you visit only m randomly chosen stores and record every customer there. Estimate the total as (M/m)·Σ store totals and the mean per customer as Σ store totals ÷ Σ customers. Return both (rounded to 1). Cheap to collect, but less precise when stores differ a lot.",
  [((120, [[230, 410, 120], [500, 80], [90, 110, 300, 60], [250]]), (64500.0, 215.0))],
  ("Add store by store.", "O(n)", "O(1)"),
  ("<code>sum</code> of per-store sums.", "O(n)", "O(m)"),
  viz=((4, [[1, 2], [3]])))


@B
def cluster_total(M, clusters):
    total, people = 0, 0
    for c in clusters:
        for x in c:
            total += x
            people += 1
    return (round(M / len(clusters) * total, 1), round(total / people, 1))


@O
def cluster_total(M, clusters):
    t = sum(map(sum, clusters))
    return (round(M / len(clusters) * t, 1), round(t / sum(map(len, clusters)), 1))


# 15 --------------------------------------------------------------
Q(None, "Reservoir Sampling", "Medium", "A uniform sample from a stream",
  "Keep k items from a stream of unknown length. Fill the reservoir with the first k; for item i (0-based, i ≥ k) take j = floor(r_i · (i + 1)) from the given random number r_i and replace slot j if j &lt; k. Return the final reservoir. Every item ends up with probability k/n.",
  [(([10, 20, 30, 40, 50, 60, 70, 80], 3, [0.9, 0.2, 0.5, 0.1, 0.95]), [70, 50, 30])],
  ("Simulate with a list and an index into the random numbers.", "O(n)", "O(k)"),
  ("The same in one loop with <code>enumerate</code> (it is already optimal).", "O(n)", "O(k)"),
  viz=(([1, 2, 3, 4], 2, [0.1, 0.9])))


@B
def reservoir(stream, k, rand):
    res = []
    r_i = 0
    for i in range(len(stream)):
        if i < k:
            res.append(stream[i])
        else:
            j = int(rand[r_i] * (i + 1))
            r_i += 1
            if j < k:
                res[j] = stream[i]
    return res


@O
def reservoir(stream, k, rand):
    res = list(stream[:k])
    for (i, x), r in zip(enumerate(stream[k:], start=k), rand):
        j = int(r * (i + 1))
        if j < k:
            res[j] = x
    return res


# 16 --------------------------------------------------------------
Q(None, "Survey Weights", "Medium", "Horvitz–Thompson and Hájek",
  "Units were sampled with unequal inclusion probabilities π_i. Weight each by 1/π_i. Return the Horvitz–Thompson estimate of the population total Σ y_i/π_i, the Hájek mean Σ(y_i/π_i)/Σ(1/π_i) and the naive unweighted mean, rounded to 2. Oversampled groups must count less.",
  [(([(120, 0.10), (95, 0.10), (300, 0.50), (280, 0.50), (310, 0.50), (60, 0.02)],), (6930.0, 91.18, 194.17))],
  ("Accumulate weighted sums in a loop.", "O(n)", "O(1)"),
  ("Vectorised.", "O(n)", "O(n)"),
  viz=(([(1, 0.5), (3, 1.0)],)))


@B
def survey_weights(units):
    ht = wsum = plain = 0.0
    for y, p in units:
        ht += y / p
        wsum += 1 / p
        plain += y
    return (round(ht, 2), round(ht / wsum, 2), round(plain / len(units), 2))


@O
def survey_weights(units):
    y, p = np.array(units).T
    w = 1 / p
    return (round(float(y @ w), 2), round(float(y @ w / w.sum()), 2), round(float(y.mean()), 2))


# 17 --------------------------------------------------------------
Q(None, "Post-Stratification", "Medium", "Fix a skewed sample after the fact",
  "An online survey over-represents young people. Given respondents (group, answer) and the population share of each group, weight each respondent by population share ÷ sample share of their group. Return the weights per group (rounded to 3), the unweighted and the weighted mean answer (rounded to 3).",
  [(([("18-29", 1), ("18-29", 1), ("18-29", 0), ("18-29", 1), ("18-29", 1), ("30-49", 0), ("30-49", 1), ("50+", 0)], {"18-29": 0.25, "30-49": 0.35, "50+": 0.40}), ({'18-29': 0.4, '30-49': 1.4, '50+': 3.2}, 0.625, 0.375))],
  ("Count groups in a dictionary, then a weighted loop.", "O(n)", "O(g)"),
  ("pandas <code>value_counts</code> and <code>map</code>.", "O(n)", "O(n)"),
  viz=(([("a", 1), ("b", 0)], {"a": 0.5, "b": 0.5})))


@B
def post_stratify(rows, pop):
    counts = {}
    for g, _ in rows:
        counts[g] = counts.get(g, 0) + 1
    n = len(rows)
    w = {g: pop[g] / (counts[g] / n) for g in counts}
    wm = sum(w[g] * y for g, y in rows) / sum(w[g] for g, _ in rows)
    return ({g: round(w[g], 3) for g in sorted(w)}, round(sum(y for _, y in rows) / n, 3), round(wm, 3))


@O
def post_stratify(rows, pop):
    df = pd.DataFrame(rows, columns=["g", "y"])
    share = df.g.value_counts(normalize=True)
    w = pd.Series(pop)[share.index] / share
    df["w"] = df.g.map(w)
    return ({g: round(float(w[g]), 3) for g in sorted(w.index)}, round(float(df.y.mean()), 3), round(float((df.w * df.y).sum() / df.w.sum()), 3))


# 18 --------------------------------------------------------------
Q(None, "Sample Size for a Survey", "Easy", "Margin of error and finite populations",
  "To estimate a proportion within ±e at 95% confidence (z = 1.96), you need n₀ = z²·p(1 − p)/e² (use p = 0.5 when unsure); for a population of N, the finite-population correction gives n = n₀ / (1 + (n₀ − 1)/N). Return n₀ and n, both rounded up, for each (e, p, N).",
  [(([(0.05, 0.5, 1000000), (0.05, 0.5, 2000), (0.03, 0.5, 10000), (0.02, 0.1, 500000)],), [(385, 385), (385, 323), (1068, 965), (865, 863)])],
  ("Formulas in a loop.", "O(c)", "O(c)"),
  ("Vectorised with <code>np.ceil</code>.", "O(c)", "O(c)"),
  viz=(([(0.1, 0.5, 100)],)))


@B
def survey_size(cases):
    out = []
    for e, p, N in cases:
        n0 = 1.96 ** 2 * p * (1 - p) / e ** 2
        n = n0 / (1 + (n0 - 1) / N)
        out.append((math.ceil(n0 - 1e-9), math.ceil(n - 1e-9)))
    return out


@O
def survey_size(cases):
    e, p, N = np.array(cases, dtype=float).T
    n0 = 1.96 ** 2 * p * (1 - p) / e ** 2
    n = n0 / (1 + (n0 - 1) / N)
    return [(int(a), int(b)) for a, b in zip(np.ceil(n0 - 1e-9), np.ceil(n - 1e-9))]


# 19 --------------------------------------------------------------
Q(None, "Survivorship Bias", "Easy", "The funds you no longer see",
  "Funds are (annual return %, still open). A report looking only at open funds overstates performance, because poor funds were closed. Return the average return of open funds, of all funds, and the bias (open − all), rounded to 2.",
  [(([(12.0, True), (9.5, True), (-8.0, False), (11.0, True), (-15.0, False), (7.0, True), (-3.0, False), (10.5, True)],), (10.0, 3.0, 7.0))],
  ("Two loops with running sums.", "O(n)", "O(1)"),
  ("Boolean masks.", "O(n)", "O(n)"),
  viz=(([(5.0, True), (-5.0, False)],)))


@B
def survivorship(funds):
    open_r = [r for r, o in funds if o]
    a = sum(open_r) / len(open_r)
    b = sum(r for r, _ in funds) / len(funds)
    return (round(a, 2), round(b, 2), round(a - b, 2))


@O
def survivorship(funds):
    r = np.array([f[0] for f in funds])
    o = np.array([f[1] for f in funds])
    return (round(float(r[o].mean()), 2), round(float(r.mean()), 2), round(float(r[o].mean() - r.mean()), 2))


# 20 --------------------------------------------------------------
Q(None, "Effective Sample Size of Weights", "Medium", "Weighting costs precision",
  "Heavy weighting makes a sample behave like a smaller one. Kish's effective sample size is (Σw)² / Σw², and the design effect is n / n_eff. Return both (rounded to 2) for each set of weights.",
  [(([[1, 1, 1, 1, 1, 1], [1, 1, 1, 1, 1, 6], [0.5, 2.0, 0.5, 2.0, 0.5, 2.0]],), [(6.0, 1.0), (2.95, 2.03), (4.41, 1.36)])],
  ("Sums in loops.", "O(n)", "O(1)"),
  ("Vectorised.", "O(n)", "O(n)"),
  viz=(([[1, 3]],)))


@B
def effective_n(weight_sets):
    out = []
    for w in weight_sets:
        s, s2 = 0.0, 0.0
        for x in w:
            s += x
            s2 += x * x
        neff = s * s / s2
        out.append((round(neff, 2), round(len(w) / neff, 2)))
    return out


@O
def effective_n(weight_sets):
    out = []
    for w in weight_sets:
        w = np.array(w, dtype=float)
        neff = w.sum() ** 2 / (w ** 2).sum()
        out.append((round(float(neff), 2), round(float(len(w) / neff), 2)))
    return out
