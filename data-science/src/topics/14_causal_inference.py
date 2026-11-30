from lib import *
import math
import numpy as np
import pandas as pd

TOPIC(
    id="causal-inference", title="Causal Inference & Uplift", glyph="⇄",
    blurb="Move from 'these go together' to 'this caused that': Simpson's paradox, potential outcomes, selection bias, CUPED, adjustment for confounders, propensity scores, IPW, matching, balance and overlap, difference-in-differences, instrumental variables, regression discontinuity, and uplift models that decide whom to target.",
    theory="""
<h3>Cheat sheet</h3>
<pre><code class="py">ATE  = E[Y(1) − Y(0)]                      # average effect over everyone
ATT  = E[Y(1) − Y(0) | T = 1]              # effect on those who were treated
naive difference = ATT + selection bias
adjustment     P(y | do(t)) = Σ_z P(y | t, z) · P(z)
IPW            ATE = mean(T·Y/e − (1−T)·Y/(1−e)),   e = P(T=1 | X)
DiD            (treated after − before) − (control after − before)
IV (Wald)      (E[Y|Z=1] − E[Y|Z=0]) / (E[T|Z=1] − E[T|Z=0])
uplift         P(buy | treated, x) − P(buy | control, x)</code></pre>
<p>Libraries: <code>statsmodels</code> for regressions, <code>DoWhy</code> and <code>EconML</code> for causal graphs and effect estimators, <code>causalml</code> for uplift models.</p>
""")


def r4(x):
    return [round(float(v), 4) for v in x]


Q(None, "Simpson's Paradox", "Easy", "When the total lies",
  "Each stratum is (name, treated successes, treated total, control successes, control total). Return each stratum's (name, treated rate, control rate) and the pooled (treated rate, control rate), rounded to 4. In the kidney-stone data the treatment wins in every stratum but loses overall, because it was given mostly to the hard cases.",
  [(([("small stones", 81, 87, 234, 270), ("large stones", 192, 263, 55, 80)],), ([('small stones', 0.931, 0.8667), ('large stones', 0.73, 0.6875)], (0.78, 0.8257)))],
  ("Divide in a loop and add up the totals.", "O(s)", "O(s)"),
  ("NumPy columns, one division each.", "O(s)", "O(s)"),
  viz=(([("a", 1, 2, 1, 4)],)))


@B
def simpsons(strata):
    rows, ts, tn, cs, cn = [], 0, 0, 0, 0
    for name, a, b, c, d in strata:
        rows.append((name, round(a / b, 4), round(c / d, 4)))
        ts, tn, cs, cn = ts + a, tn + b, cs + c, cn + d
    return (rows, (round(ts / tn, 4), round(cs / cn, 4)))


@O
def simpsons(strata):
    m = np.array([s[1:] for s in strata], dtype=float)
    rt, rc = m[:, 0] / m[:, 1], m[:, 2] / m[:, 3]
    tot = m.sum(0)
    return ([(s[0], round(float(a), 4), round(float(b), 4)) for s, a, b in zip(strata, rt, rc)],
            (round(float(tot[0] / tot[1]), 4), round(float(tot[2] / tot[3]), 4)))


Q(None, "Potential Outcomes and Selection Bias", "Medium", "The fundamental problem",
  "Each row is (y0, y1, treated): the outcome without and with treatment. In real data you only see one of them. Return the true ATE, the ATT, the naive observed difference (treated's y1 minus untreated's y0), and the selection bias = naive − ATT, rounded to 4. Here healthier people chose the treatment, so the naive number overstates it.",
  [(([(5, 7, 1), (6, 8, 1), (7, 8, 1), (6, 9, 1), (3, 4, 0), (4, 6, 0), (2, 4, 0), (3, 3, 0)],), (1.625, 2.0, 5.0, 3.0))],
  ("Sums in loops.", "O(n)", "O(1)"),
  ("NumPy masks.", "O(n)", "O(n)"),
  viz=(([(1, 2, 1), (0, 1, 0)],)))


@B
def potential_outcomes(rows):
    ate = sum(y1 - y0 for y0, y1, t in rows) / len(rows)
    tr = [(y0, y1) for y0, y1, t in rows if t == 1]
    co = [(y0, y1) for y0, y1, t in rows if t == 0]
    att = sum(y1 - y0 for y0, y1 in tr) / len(tr)
    naive = sum(y1 for _, y1 in tr) / len(tr) - sum(y0 for y0, _ in co) / len(co)
    return (round(ate, 4), round(att, 4), round(naive, 4), round(naive - att, 4))


@O
def potential_outcomes(rows):
    y0, y1, t = np.array(rows, dtype=float).T
    m = t == 1
    att = (y1[m] - y0[m]).mean()
    naive = y1[m].mean() - y0[~m].mean()
    return (round(float((y1 - y0).mean()), 4), round(float(att), 4), round(float(naive), 4), round(float(naive - att), 4))


Q(None, "Reduce Variance With CUPED", "Medium", "Use last month to sharpen this month",
  "CUPED adjusts each user's metric with a pre-experiment covariate x: y' = y − θ·(x − mean x), with θ = cov(x, y) / var(x) over all users (population formulas). The effect estimate stays unbiased but its variance drops. Return θ, the plain difference in means, the CUPED difference, and var(y') / var(y), rounded to 4.",
  [(([12.0, 15.0, 9.0, 14.0, 11.0], [10.0, 14.0, 7.0, 12.0, 10.0], [10.0, 13.0, 8.0, 12.0, 9.0], [9.0, 13.0, 8.0, 12.0, 9.0]), (0.944, 1.8, 1.4224, 0.1404))],
  ("Means, covariance and variance by hand.", "O(n)", "O(n)"),
  ("<code>np.cov(..., bias=True)</code> and vectorised adjustment.", "O(n)", "O(n)"),
  viz=(([2.0, 4.0], [1.0, 3.0], [1.0, 3.0], [1.0, 3.0])))


@B
def cuped(y_t, x_t, y_c, x_c):
    y, x = y_t + y_c, x_t + x_c
    n = len(y)
    my, mx = sum(y) / n, sum(x) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(x, y)) / n
    var_x = sum((a - mx) ** 2 for a in x) / n
    theta = cov / var_x
    adj = [b - theta * (a - mx) for a, b in zip(x, y)]
    nt = len(y_t)
    plain = sum(y_t) / nt - sum(y_c) / len(y_c)
    cup = sum(adj[:nt]) / nt - sum(adj[nt:]) / len(y_c)
    ma = sum(adj) / n
    ratio = (sum((v - ma) ** 2 for v in adj) / n) / (sum((v - my) ** 2 for v in y) / n)
    return (round(theta, 4), round(plain, 4), round(cup, 4), round(ratio, 4))


@O
def cuped(y_t, x_t, y_c, x_c):
    y, x = np.array(y_t + y_c), np.array(x_t + x_c)
    theta = np.cov(x, y, bias=True)[0, 1] / x.var()
    adj = y - theta * (x - x.mean())
    nt = len(y_t)
    return (round(float(theta), 4), round(float(y[:nt].mean() - y[nt:].mean()), 4),
            round(float(adj[:nt].mean() - adj[nt:].mean()), 4), round(float(adj.var() / y.var()), 4))


Q(None, "Effect and Confidence Interval From an Experiment", "Easy", "Randomisation makes the difference causal",
  "In a randomised experiment the difference in means estimates the ATE. Return the difference, its standard error √(s₁²/n₁ + s₀²/n₀) with sample variances, and the 95% interval (± 1.96·SE), rounded to 4.",
  [(([5.2, 6.1, 5.8, 6.4, 5.9, 6.6], [5.0, 5.3, 4.9, 5.6, 5.4, 5.1]), (0.7833, 0.2286, (0.3352, 1.2315)))],
  ("Means and variances in loops.", "O(n)", "O(1)"),
  ("<code>np.var(ddof=1)</code>.", "O(n)", "O(n)"),
  viz=(([1.0, 3.0], [0.0, 2.0])))


@B
def rct_ate(y_t, y_c):
    def mv(v):
        m = sum(v) / len(v)
        return m, sum((x - m) ** 2 for x in v) / (len(v) - 1)
    mt, vt = mv(y_t)
    mc, vc = mv(y_c)
    d = mt - mc
    se = math.sqrt(vt / len(y_t) + vc / len(y_c))
    return (round(d, 4), round(se, 4), (round(d - 1.96 * se, 4), round(d + 1.96 * se, 4)))


@O
def rct_ate(y_t, y_c):
    a, b = np.array(y_t), np.array(y_c)
    d = a.mean() - b.mean()
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return (round(float(d), 4), round(float(se), 4), (round(float(d - 1.96 * se), 4), round(float(d + 1.96 * se), 4)))


Q(None, "Adjust by Stratifying on a Confounder", "Medium", "Compare like with like",
  "Each stratum is (label, treated outcomes, control outcomes). Compare within each stratum, then average the differences weighted by stratum size. Return the per-stratum differences, the adjusted effect and the naive pooled difference, rounded to 4.",
  [(([("young", [8.0, 9.0], [7.0, 7.5, 8.0, 7.5]), ("old", [5.0, 5.5, 6.0, 5.5], [4.0, 4.5])],), ([1.0, 1.25], 1.125, 0.0833))],
  ("Loops for every mean.", "O(n)", "O(s)"),
  ("pandas groupby on a long table.", "O(n)", "O(n)"),
  viz=(([("a", [2.0], [1.0])],)))


@B
def stratified(strata):
    diffs, total, adj, at, ac = [], 0, 0.0, [], []
    for label, yt, yc in strata:
        d = sum(yt) / len(yt) - sum(yc) / len(yc)
        diffs.append(round(d, 4))
        n = len(yt) + len(yc)
        total += n
        adj += n * d
        at += yt
        ac += yc
    return (diffs, round(adj / total, 4), round(sum(at) / len(at) - sum(ac) / len(ac), 4))


@O
def stratified(strata):
    df = pd.DataFrame([(lab, 1, v) for lab, yt, yc in strata for v in yt] + [(lab, 0, v) for lab, yt, yc in strata for v in yc],
                      columns=["z", "t", "y"])
    m = df.groupby(["z", "t"], sort=False)["y"].mean().unstack()
    d = (m[1] - m[0]).reindex([s[0] for s in strata])
    w = df.groupby("z", sort=False).size().reindex(d.index)
    naive = df[df.t == 1].y.mean() - df[df.t == 0].y.mean()
    return (r4(d), round(float((d * w).sum() / w.sum()), 4), round(float(naive), 4))


Q(None, "The Adjustment Formula (do-operator)", "Medium", "P(y | do(t)) is not P(y | t)",
  "Records are (z, t, y, count) for a binary confounder z (e.g. 'already sick'), treatment t and outcome y. Return P(y=1 | do(t=1)) = Σ_z P(y=1 | t=1, z)·P(z), the same for t=0, their difference, and the naive difference P(y=1 | t=1) − P(y=1 | t=0), rounded to 4.",
  [(([(0, 0, 1, 40), (0, 0, 0, 10), (0, 1, 1, 9), (0, 1, 0, 1), (1, 0, 1, 4), (1, 0, 0, 16), (1, 1, 1, 28), (1, 1, 0, 42)],), (0.6, 0.44, 0.16, -0.1661))],
  ("Count with dictionaries.", "O(r)", "O(1)"),
  ("A pandas pivot of counts.", "O(r)", "O(r)"),
  viz=(([(0, 0, 1, 1), (0, 1, 1, 1), (1, 0, 0, 1), (1, 1, 1, 1)],)))


@B
def do_formula(records):
    n = {}
    for z, t, y, c in records:
        n[(z, t, y)] = n.get((z, t, y), 0) + c
    total = sum(n.values())
    def rate(t, z=None):
        keep = [k for k in n if k[1] == t and (z is None or k[0] == z)]
        return sum(n[k] for k in keep if k[2] == 1) / sum(n[k] for k in keep)
    pz = {z: sum(v for k, v in n.items() if k[0] == z) / total for z in sorted({k[0] for k in n})}
    do1 = sum(rate(1, z) * p for z, p in pz.items())
    do0 = sum(rate(0, z) * p for z, p in pz.items())
    return (round(do1, 4), round(do0, 4), round(do1 - do0, 4), round(rate(1) - rate(0), 4))


@O
def do_formula(records):
    df = pd.DataFrame(records, columns=["z", "t", "y", "n"])
    g = df.groupby(["z", "t"]).apply(lambda d: (d.n * d.y).sum() / d.n.sum(), include_groups=False).unstack()
    pz = df.groupby("z").n.sum() / df.n.sum()
    do = (g.mul(pz, axis=0)).sum()
    tt = df.groupby("t").apply(lambda d: (d.n * d.y).sum() / d.n.sum(), include_groups=False)
    return (round(float(do[1]), 4), round(float(do[0]), 4), round(float(do[1] - do[0]), 4), round(float(tt[1] - tt[0]), 4))


Q(None, "Regression Adjustment", "Medium", "Control for the confounder in a model",
  "Customers who got the offer (t = 1) already spent more (x). Fit y = b₀ + b₁·t + b₂·x by least squares and return the naive difference in means and b₁, the effect after controlling for x, rounded to 4.",
  [(([1, 1, 1, 1, 0, 0, 0, 0, 1, 0], [9.0, 8.0, 10.0, 7.0, 3.0, 4.0, 2.0, 5.0, 6.0, 6.0], [10.9, 9.8, 11.5, 9.4, 4.2, 5.3, 3.6, 5.7, 8.4, 6.9]), (4.86, 1.7))],
  ("Build the normal equations and solve them by Gaussian elimination.", "O(n)", "O(1)"),
  ("<code>np.linalg.lstsq</code> on the design matrix.", "O(n)", "O(n)"),
  viz=(([1, 0, 1, 0], [1.0, 1.0, 2.0, 3.0], [3.0, 1.0, 4.0, 3.0])))


@B
def regression_adjust(t, x, y):
    rows = [[1.0, a, b] for a, b in zip(t, x)]
    A = [[sum(r[i] * r[j] for r in rows) for j in range(3)] for i in range(3)]
    v = [sum(r[i] * yy for r, yy in zip(rows, y)) for i in range(3)]
    for i in range(3):
        p = max(range(i, 3), key=lambda k: abs(A[k][i]))
        A[i], A[p], v[i], v[p] = A[p], A[i], v[p], v[i]
        for k in range(i + 1, 3):
            f = A[k][i] / A[i][i]
            A[k] = [a - f * b for a, b in zip(A[k], A[i])]
            v[k] -= f * v[i]
    b = [0.0] * 3
    for i in (2, 1, 0):
        b[i] = (v[i] - sum(A[i][j] * b[j] for j in range(i + 1, 3))) / A[i][i]
    yt = [yy for tt, yy in zip(t, y) if tt == 1]
    yc = [yy for tt, yy in zip(t, y) if tt == 0]
    return (round(sum(yt) / len(yt) - sum(yc) / len(yc), 4), round(b[1], 4))


@O
def regression_adjust(t, x, y):
    t, x, y = np.array(t, dtype=float), np.array(x), np.array(y)
    X = np.column_stack([np.ones_like(t), t, x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    return (round(float(y[t == 1].mean() - y[t == 0].mean()), 4), round(float(b[1]), 4))


Q(None, "Estimate Propensity Scores", "Easy", "How likely was each kind of person to be treated?",
  "The propensity score e(x) = P(T = 1 | x). With a categorical x, it is just the treated share in each group. Return (group, score) pairs sorted by group, rounded to 4. With many features you'd fit a logistic regression instead.",
  [(([("A", 1), ("A", 1), ("A", 0), ("B", 0), ("B", 0), ("B", 1), ("B", 0), ("C", 1), ("C", 1), ("C", 1), ("C", 0)],), [('A', 0.6667), ('B', 0.25), ('C', 0.75)])],
  ("Count with a dictionary.", "O(n)", "O(g)"),
  ("<code>groupby().mean()</code>.", "O(n log n)", "O(n)"),
  viz=(([("a", 1), ("a", 0)],)))


@B
def propensity(records):
    n, k = {}, {}
    for g, t in records:
        n[g] = n.get(g, 0) + 1
        k[g] = k.get(g, 0) + t
    return [(g, round(k[g] / n[g], 4)) for g in sorted(n)]


@O
def propensity(records):
    s = pd.DataFrame(records, columns=["g", "t"]).groupby("g").t.mean()
    return [(g, round(float(v), 4)) for g, v in s.items()]


Q(None, "Inverse Propensity Weighting", "Medium", "Re-weight to a fair comparison",
  "Weight treated units by 1/e and control units by 1/(1 − e), so each group stands in for everyone. Return the Horvitz–Thompson ATE mean(T·Y/e − (1−T)·Y/(1−e)), the normalised (Hájek) ATE that divides by the sum of weights instead, and the weights, rounded to 4.",
  [(([1, 1, 1, 0, 0, 0, 1, 0], [9.0, 8.0, 7.0, 6.0, 5.0, 4.0, 6.0, 3.0], [0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.4, 0.2]), (2.4435, 2.5126, [1.25, 1.4286, 1.6667, 2.0, 1.6667, 1.4286, 2.5, 1.25]))],
  ("Accumulate sums in a loop.", "O(n)", "O(n)"),
  ("Vectorised with <code>np.where</code>.", "O(n)", "O(n)"),
  viz=(([1, 0], [2.0, 1.0], [0.5, 0.5])))


@B
def ipw(t, y, e):
    n = len(t)
    ht, wts = 0.0, []
    st = sw_t = sc = sw_c = 0.0
    for ti, yi, ei in zip(t, y, e):
        w = 1 / ei if ti == 1 else 1 / (1 - ei)
        wts.append(round(w, 4))
        if ti == 1:
            ht += yi / ei
            st, sw_t = st + w * yi, sw_t + w
        else:
            ht -= yi / (1 - ei)
            sc, sw_c = sc + w * yi, sw_c + w
    return (round(ht / n, 4), round(st / sw_t - sc / sw_c, 4), wts)


@O
def ipw(t, y, e):
    t, y, e = np.array(t), np.array(y), np.array(e)
    w = np.where(t == 1, 1 / e, 1 / (1 - e))
    ht = np.mean(t * y / e - (1 - t) * y / (1 - e))
    m = t == 1
    hajek = (w[m] * y[m]).sum() / w[m].sum() - (w[~m] * y[~m]).sum() / w[~m].sum()
    return (round(float(ht), 4), round(float(hajek), 4), r4(w))


Q(None, "Propensity Score Matching", "Medium", "Find each treated unit a twin",
  "For each treated unit, pick the control with the closest propensity score (with replacement; ties go to the lower index). Return the matched control indices and the ATT = mean(treated y − matched control y), rounded to 4.",
  [(([0.81, 0.65, 0.42, 0.30], [12.0, 10.0, 9.0, 7.0], [0.20, 0.35, 0.45, 0.60, 0.78], [5.0, 6.5, 7.5, 8.5, 10.0]), ([4, 3, 2, 1], 1.375))],
  ("A nested loop over treated and controls.", "O(n_t · n_c)", "O(n_t)"),
  ("<code>np.abs(np.subtract.outer(...)).argmin(1)</code>.", "O(n_t · n_c)", "O(n_t · n_c)"),
  viz=(([0.6], [3.0], [0.5, 0.9], [1.0, 2.0])))


@B
def psm_att(ps_t, y_t, ps_c, y_c):
    match = []
    for p in ps_t:
        best = 0
        for j in range(len(ps_c)):
            if abs(ps_c[j] - p) < abs(ps_c[best] - p):
                best = j
        match.append(best)
    att = sum(y - y_c[j] for y, j in zip(y_t, match)) / len(y_t)
    return (match, round(att, 4))


@O
def psm_att(ps_t, y_t, ps_c, y_c):
    idx = np.abs(np.subtract.outer(np.array(ps_t), np.array(ps_c))).argmin(1)
    return ([int(i) for i in idx], round(float((np.array(y_t) - np.array(y_c)[idx]).mean()), 4))


Q(None, "Check Covariate Balance", "Easy", "Standardised mean difference",
  "After weighting or matching, treated and control should look alike. The standardised mean difference is (mean₁ − mean₀) / √((var₁ + var₀)/2), using weighted means and weighted population variances. Return the SMD before weighting (all weights 1) and after, rounded to 4. |SMD| < 0.1 is the usual target. Here two units carry huge weights to achieve balance — a warning sign worth checking too.",
  [(([60.0, 55.0, 50.0, 45.0, 40.0, 35.0, 30.0, 25.0], [1, 1, 1, 0, 1, 0, 0, 0], [1.0, 1.0, 1.0, 12.0, 19.5, 1.0, 1.0, 1.0]), (2.3664, 0.0))],
  ("Weighted sums by hand.", "O(n)", "O(1)"),
  ("<code>np.average</code> with weights.", "O(n)", "O(n)"),
  viz=(([1.0, 2.0, 1.0, 3.0], [1, 1, 0, 0], [1.0, 1.0, 1.0, 1.0])))


@B
def balance(x, t, w):
    def smd(ws):
        out = []
        for g in (1, 0):
            pts = [(xi, wi) for xi, ti, wi in zip(x, t, ws) if ti == g]
            sw = sum(wi for _, wi in pts)
            m = sum(xi * wi for xi, wi in pts) / sw
            v = sum(wi * (xi - m) ** 2 for xi, wi in pts) / sw
            out.append((m, v))
        (m1, v1), (m0, v0) = out
        return (m1 - m0) / math.sqrt((v1 + v0) / 2)
    return (round(smd([1.0] * len(x)), 4), round(smd(w), 4))


@O
def balance(x, t, w):
    x, t, w = np.array(x), np.array(t), np.array(w)
    def smd(ws):
        m = [np.average(x[t == g], weights=ws[t == g]) for g in (1, 0)]
        v = [np.average((x[t == g] - m[i]) ** 2, weights=ws[t == g]) for i, g in enumerate((1, 0))]
        return (m[0] - m[1]) / np.sqrt((v[0] + v[1]) / 2)
    return (round(float(smd(np.ones_like(x))), 4), round(float(smd(w)), 4))


Q(None, "Check Overlap (Positivity)", "Easy", "No comparison without similar people",
  "Causal estimates need treated and control units with similar propensity scores. Trim units whose score lies outside [lo, hi]. Return the kept indices and how many treated and control units remain.",
  [(([0.02, 0.15, 0.40, 0.55, 0.70, 0.93, 0.97, 0.35, 0.60, 0.08], [0, 0, 1, 0, 1, 1, 1, 0, 1, 0], 0.1, 0.9), ([1, 2, 3, 4, 7, 8], 3, 3))],
  ("A loop with a condition.", "O(n)", "O(n)"),
  ("Boolean masks with <code>np.flatnonzero</code>.", "O(n)", "O(n)"),
  viz=(([0.05, 0.5], [0, 1], 0.1, 0.9)))


@B
def overlap(e, t, lo, hi):
    kept = [i for i in range(len(e)) if lo <= e[i] <= hi]
    return (kept, sum(1 for i in kept if t[i] == 1), sum(1 for i in kept if t[i] == 0))


@O
def overlap(e, t, lo, hi):
    e, t = np.array(e), np.array(t)
    m = (e >= lo) & (e <= hi)
    return (np.flatnonzero(m).tolist(), int((m & (t == 1)).sum()), int((m & (t == 0)).sum()))


Q(None, "Difference-in-Differences", "Easy", "Subtract the trend everyone shared",
  "A city launched a feature; a similar city didn't. Return the treated change, the control change and the DiD estimate (treated change − control change), each from mean outcomes, rounded to 4.",
  [(([20.0, 22.0, 21.0, 23.0], [27.0, 29.0, 28.0, 30.0], [18.0, 19.0, 17.0, 18.0], [20.0, 21.0, 19.0, 20.0]), (7.0, 2.0, 5.0))],
  ("Four means by hand.", "O(n)", "O(1)"),
  ("NumPy means.", "O(n)", "O(1)"),
  viz=(([1.0], [3.0], [1.0], [2.0])))


@B
def did(pre_t, post_t, pre_c, post_c):
    m = lambda v: sum(v) / len(v)
    ct, cc = m(post_t) - m(pre_t), m(post_c) - m(pre_c)
    return (round(ct, 4), round(cc, 4), round(ct - cc, 4))


@O
def did(pre_t, post_t, pre_c, post_c):
    a = [np.mean(v) for v in (pre_t, post_t, pre_c, post_c)]
    return (round(float(a[1] - a[0]), 4), round(float(a[3] - a[2]), 4), round(float((a[1] - a[0]) - (a[3] - a[2])), 4))


Q(None, "Test Parallel Pre-Trends", "Medium", "DiD's key assumption",
  "DiD assumes both groups would have moved in parallel without treatment. Fit a straight line to each group's pre-period means and return both slopes and their difference, rounded to 4. A clear difference warns that DiD will be biased.",
  [(([2019, 2020, 2021, 2022], [50.0, 52.1, 53.9, 56.0], [40.0, 42.0, 44.1, 45.9]), (1.98, 1.98, 0.0)), (([2019, 2020, 2021, 2022], [50.0, 53.0, 56.0, 59.0], [40.0, 41.0, 42.0, 43.0]), (3.0, 1.0, 2.0))],
  ("The least-squares slope formula.", "O(n)", "O(1)"),
  ("<code>np.polyfit(x, y, 1)</code>.", "O(n)", "O(1)"),
  viz=(([1, 2], [1.0, 2.0], [1.0, 3.0])))


@B
def pre_trends(years, treated, control):
    def slope(y):
        mx, my = sum(years) / len(years), sum(y) / len(y)
        return sum((a - mx) * (b - my) for a, b in zip(years, y)) / sum((a - mx) ** 2 for a in years)
    s1, s0 = slope(treated), slope(control)
    return (round(s1, 4), round(s0, 4), round(s1 - s0, 4))


@O
def pre_trends(years, treated, control):
    s1, s0 = (np.polyfit(years, y, 1)[0] for y in (treated, control))
    return (round(float(s1), 4), round(float(s0), 4), round(float(s1 - s0), 4))


Q(None, "DiD as a Regression", "Medium", "The interaction term is the effect",
  "Rows are (treated, post, y). Fit y = b₀ + b₁·treated + b₂·post + b₃·treated·post. Because the model has one coefficient per cell, b₀ is the control 'before' mean, b₁ the gap before, b₂ the control trend and b₃ the DiD. Return [b₀, b₁, b₂, b₃] rounded to 4. The regression form lets you add controls and cluster standard errors.",
  [(([(1, 0, 20.0), (1, 0, 22.0), (1, 1, 27.0), (1, 1, 29.0), (0, 0, 18.0), (0, 0, 19.0), (0, 1, 20.0), (0, 1, 21.0)],), [18.5, 2.5, 2.0, 5.0])],
  ("Read the coefficients off the four cell means.", "O(n)", "O(1)"),
  ("<code>np.linalg.lstsq</code> with an interaction column.", "O(n)", "O(n)"),
  viz=(([(1, 0, 1.0), (1, 1, 3.0), (0, 0, 1.0), (0, 1, 2.0)],)))


@B
def did_regression(rows):
    def m(tr, po):
        v = [y for a, b, y in rows if a == tr and b == po]
        return sum(v) / len(v)
    b0 = m(0, 0)
    b1 = m(1, 0) - b0
    b2 = m(0, 1) - b0
    b3 = (m(1, 1) - m(1, 0)) - (m(0, 1) - b0)
    return [round(b, 4) for b in (b0, b1, b2, b3)]


@O
def did_regression(rows):
    a = np.array(rows, dtype=float)
    X = np.column_stack([np.ones(len(a)), a[:, 0], a[:, 1], a[:, 0] * a[:, 1]])
    return r4(np.linalg.lstsq(X, a[:, 2], rcond=None)[0])


Q(None, "Instrumental Variables: the Wald Estimator", "Medium", "Use a nudge that only works through the treatment",
  "An email reminder z was randomised; whether people then used the feature (t) was their choice. The Wald estimator divides the effect of z on y by the effect of z on t. Return the first stage, the reduced form and the IV estimate (LATE), rounded to 4.",
  [(([1, 1, 1, 1, 1, 0, 0, 0, 0, 0], [1, 1, 1, 0, 1, 0, 1, 0, 0, 0], [9.0, 8.5, 9.5, 6.0, 8.0, 6.0, 8.5, 5.5, 6.5, 6.0]), (0.6, 1.7, 2.8333))],
  ("Group means in loops.", "O(n)", "O(1)"),
  ("NumPy masks.", "O(n)", "O(n)"),
  viz=(([1, 1, 0, 0], [1, 1, 0, 1], [3.0, 3.0, 1.0, 2.0])))


@B
def wald_iv(z, t, y):
    def m(v, g):
        s = [a for a, b in zip(v, z) if b == g]
        return sum(s) / len(s)
    fs = m(t, 1) - m(t, 0)
    rf = m(y, 1) - m(y, 0)
    return (round(fs, 4), round(rf, 4), round(rf / fs, 4))


@O
def wald_iv(z, t, y):
    z, t, y = np.array(z), np.array(t), np.array(y)
    fs = t[z == 1].mean() - t[z == 0].mean()
    rf = y[z == 1].mean() - y[z == 0].mean()
    return (round(float(fs), 4), round(float(rf), 4), round(float(rf / fs), 4))


Q(None, "IV vs OLS With a Hidden Confounder", "Hard", "Two-stage least squares in one line",
  "An unobserved trait raises both t and y, so the OLS slope cov(t, y)/var(t) is biased. A valid instrument z moves t but is unrelated to the trait, and the IV slope cov(z, y)/cov(z, t) recovers the true effect (2 here). Return both slopes rounded to 4.",
  [(([0, 1, 2, 3, 4, 0, 1, 2, 3, 4], [1.0, -0.5, 1.0, 1.0, 2.5, -1.0, 1.5, 1.0, 2.0, 1.5], [5.0, -4.0, 2.0, 0.5, 6.5, -5.0, 6.0, 2.0, 5.5, 1.5]), (3.5, 2.0))],
  ("Covariances by hand.", "O(n)", "O(1)"),
  ("2SLS: regress t on z, then y on the fitted t.", "O(n)", "O(n)"),
  viz=(([0, 1, 2], [0.0, 1.0, 2.0], [0.0, 2.0, 4.0])))


@B
def iv_vs_ols(z, t, y):
    n = len(z)
    mz, mt, my = sum(z) / n, sum(t) / n, sum(y) / n
    cov = lambda a, ma, b, mb: sum((p - ma) * (q - mb) for p, q in zip(a, b)) / n
    ols = cov(t, mt, y, my) / cov(t, mt, t, mt)
    iv = cov(z, mz, y, my) / cov(z, mz, t, mt)
    return (round(ols, 4), round(iv, 4))


@O
def iv_vs_ols(z, t, y):
    z, t, y = np.array(z, dtype=float), np.array(t), np.array(y)
    ols = np.polyfit(t, y, 1)[0]
    t_hat = np.polyval(np.polyfit(z, t, 1), z)
    iv = np.polyfit(t_hat, y, 1)[0]
    return (round(float(ols), 4), round(float(iv), 4))


Q(None, "Regression Discontinuity", "Hard", "A jump at the cutoff",
  "Students scoring 50 or more got a scholarship. Within a bandwidth of the cutoff, fit a line on each side and return the jump in predicted y at the cutoff (right − left), rounded to 4, for each bandwidth. People just either side of a cutoff are nearly identical, so the jump is causal.",
  [(([40, 42, 44, 46, 48, 50, 52, 54, 56, 58, 60], [22.2, 22.3, 23.3, 23.8, 24.3, 30.2, 30.4, 31.3, 31.8, 32.7, 32.9], 50, [10, 6]), [5.1671, 5.27])],
  ("Least-squares lines by hand on each side.", "O(b · n)", "O(n)"),
  ("<code>np.polyfit</code> on masked data.", "O(b · n)", "O(n)"),
  viz=(([0, 1, 2, 3], [0.0, 1.0, 5.0, 6.0], 2, [2])))


@B
def rdd(x, y, cutoff, bandwidths):
    def line_at(px, py, at):
        mx, my = sum(px) / len(px), sum(py) / len(py)
        s = sum((a - mx) * (b - my) for a, b in zip(px, py)) / sum((a - mx) ** 2 for a in px)
        return my + s * (at - mx)
    out = []
    for h in bandwidths:
        left = [(a, b) for a, b in zip(x, y) if cutoff - h <= a < cutoff]
        right = [(a, b) for a, b in zip(x, y) if cutoff <= a <= cutoff + h]
        l = line_at([a for a, _ in left], [b for _, b in left], cutoff)
        r = line_at([a for a, _ in right], [b for _, b in right], cutoff)
        out.append(round(r - l, 4))
    return out


@O
def rdd(x, y, cutoff, bandwidths):
    x, y = np.array(x, dtype=float), np.array(y)
    out = []
    for h in bandwidths:
        L = (x >= cutoff - h) & (x < cutoff)
        R = (x >= cutoff) & (x <= cutoff + h)
        out.append(round(float(np.polyval(np.polyfit(x[R], y[R], 1), cutoff) - np.polyval(np.polyfit(x[L], y[L], 1), cutoff)), 4))
    return out


Q(None, "Uplift by Segment (T-Learner)", "Medium", "Target the persuadable, not the sure things",
  "Records are (segment, treated, bought, count) from a randomised coupon test. Uplift = P(buy | coupon) − P(buy | no coupon) in each segment. Return (segment, uplift) sorted by uplift, highest first, rounded to 4. 'Sure things' buy anyway; 'sleeping dogs' buy less when contacted.",
  [(([("loyal", 1, 1, 90), ("loyal", 1, 0, 10), ("loyal", 0, 1, 88), ("loyal", 0, 0, 12),
      ("new", 1, 1, 30), ("new", 1, 0, 70), ("new", 0, 1, 12), ("new", 0, 0, 88),
      ("lapsed", 1, 1, 20), ("lapsed", 1, 0, 80), ("lapsed", 0, 1, 25), ("lapsed", 0, 0, 75),
      ("bargain", 1, 1, 45), ("bargain", 1, 0, 55), ("bargain", 0, 1, 20), ("bargain", 0, 0, 80)],), [('bargain', 0.25), ('new', 0.18), ('loyal', 0.02), ('lapsed', -0.05)])],
  ("Dictionaries of counts.", "O(r + s log s)", "O(s)"),
  ("A pandas pivot table.", "O(r + s log s)", "O(r)"),
  viz=(([("a", 1, 1, 1), ("a", 0, 0, 1)],)))


@B
def uplift_segments(records):
    buys, n = {}, {}
    for s, t, y, c in records:
        n[(s, t)] = n.get((s, t), 0) + c
        buys[(s, t)] = buys.get((s, t), 0) + c * y
    segs = []
    for s in dict.fromkeys(r[0] for r in records):
        segs.append((s, round(buys[(s, 1)] / n[(s, 1)] - buys[(s, 0)] / n[(s, 0)], 4)))
    return sorted(segs, key=lambda p: -p[1])


@O
def uplift_segments(records):
    df = pd.DataFrame(records, columns=["s", "t", "y", "n"])
    df["b"] = df.y * df.n
    g = df.groupby(["s", "t"], sort=False)[["b", "n"]].sum()
    rate = (g.b / g.n).unstack()
    up = (rate[1] - rate[0]).sort_values(ascending=False, kind="stable")
    return [(s, round(float(v), 4)) for s, v in up.items()]


Q(None, "Evaluate Uplift With a Qini Curve", "Hard", "Did the model rank people well?",
  "Sort people by predicted uplift (highest first; stable). After the top k, the Qini value is Y_t(k) − Y_c(k)·N_t(k)/N_c(k): treated buyers minus control buyers scaled to the same group size (just Y_t(k) while there are no controls yet). Return the Qini values for k = 1..n, rounded to 4. A good model rises fast.",
  [(([0.9, 0.1, 0.7, 0.4, 0.8, 0.2, 0.6, 0.3], [1, 0, 1, 1, 0, 0, 0, 1], [1, 0, 1, 0, 0, 1, 0, 0]), [1.0, 1.0, 2.0, 2.0, 2.0, 2.0, 0.6667, 1.0])],
  ("Re-count the top k from scratch for every k.", "O(n²)", "O(n)"),
  ("Sort once and use cumulative sums.", "O(n log n)", "O(n)"),
  viz=(([0.9, 0.1], [1, 0], [1, 0])))


@B
def qini(scores, t, y):
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    out = []
    for k in range(1, len(order) + 1):
        top = order[:k]
        nt = sum(t[i] for i in top)
        nc = k - nt
        yt = sum(y[i] for i in top if t[i] == 1)
        yc = sum(y[i] for i in top if t[i] == 0)
        out.append(round(yt - (yc * nt / nc if nc else 0), 4))
    return out


@O
def qini(scores, t, y):
    o = np.argsort(-np.array(scores), kind="stable")
    t, y = np.array(t)[o], np.array(y)[o]
    nt, nc = np.cumsum(t), np.cumsum(1 - t)
    yt, yc = np.cumsum(y * t), np.cumsum(y * (1 - t))
    with np.errstate(divide="ignore", invalid="ignore"):
        q = yt - np.where(nc > 0, yc * nt / np.maximum(nc, 1), 0)
    return r4(q)
