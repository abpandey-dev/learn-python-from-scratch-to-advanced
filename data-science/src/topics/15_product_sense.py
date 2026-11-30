from lib import *
import math
import numpy as np
import pandas as pd

TOPIC(
    id="product-sense", title="Product Sense & Metric Cases", glyph="◎",
    blurb="The analytics case interview: 'revenue fell 8%, why?' Decompose a change into drivers, find the segment behind a drop, separate mix shift from rate change, tell global from local and real from broken logging, decide launches with guardrails, spot novelty and cannibalisation, reason about elasticity, payback and market size, define metrics carefully, prioritise with RICE, and avoid ratio and average traps.",
    theory="""
<h3>Cheat sheet: 'metric X dropped — why?'</h3>
<ol>
<li><b>Clarify</b> the metric's definition, how big the drop is, since when, and whether it's sudden or gradual.</li>
<li><b>Check the data</b>: logging bugs, app releases, pipeline delays, definition changes — a drop in exactly one platform or version is a red flag.</li>
<li><b>External vs internal</b>: seasonality, holidays, competitors, outages vs your own launches, pricing, marketing.</li>
<li><b>Decompose</b>: metric = product of drivers (users × conversion × order value) and segment it (platform, country, new vs returning, channel).</li>
<li><b>Hypothesise, test, recommend</b>: rank causes by size and likelihood, say which data would confirm each, and what you'd do next.</li>
</ol>
<p>Good metrics are <b>attributable</b>, <b>sensitive</b>, hard to game, and paired with <b>guardrails</b> (what must not get worse).</p>
""")


def r2(x):
    return [round(float(v), 2) for v in x]


# 1 ---------------------------------------------------------------
Q(None, "Decompose a Revenue Change", "Medium", "Which driver moved revenue?",
  "Revenue = visitors × conversion rate × average order value. Given each driver before and after, split the revenue change among the drivers with the log method: driver i gets ΔR · ln(after_i / before_i) / ln(R_after / R_before), so the parts add up exactly. Return the revenue before, after, and each driver's contribution, rounded to 2.",
  [(((100000, 0.030, 50.0), (110000, 0.025, 52.0)), (150000.0, 143000.0, [13960.28, -26705.03, 5744.74]))],
  ("Compute each log ratio separately.", "O(k)", "O(k)"),
  ("Vectorised logs with NumPy.", "O(k)", "O(k)"),
  viz=((100, 0.5, 10.0), (120, 0.5, 10.0)))


@B
def decompose_revenue(before, after):
    r0 = before[0] * before[1] * before[2]
    r1 = after[0] * after[1] * after[2]
    total = math.log(r1 / r0)
    parts = [round((r1 - r0) * math.log(a / b) / total, 2) for b, a in zip(before, after)]
    return (round(r0, 2), round(r1, 2), parts)


@O
def decompose_revenue(before, after):
    b, a = np.array(before, dtype=float), np.array(after, dtype=float)
    r0, r1 = b.prod(), a.prod()
    return (round(float(r0), 2), round(float(r1), 2), r2((r1 - r0) * np.log(a / b) / np.log(r1 / r0)))


# 2 ---------------------------------------------------------------
Q(None, "Find the Segment Behind a Drop", "Easy", "Contribution to the change",
  "Daily orders by segment are given before and after a drop as (segment, before, after). Return each segment's change, its share of the total change (%, rounded to 1), sorted by largest contribution to the drop first, and the overall % change (rounded to 1).",
  [(([("android", 52000, 41000), ("ios", 30000, 29400), ("web", 18000, 18300), ("desktop_app", 5000, 4800)],), ([('android', -11000, 95.7), ('ios', -600, 5.2), ('desktop_app', -200, 1.7), ('web', 300, -2.6)], -11.0))],
  ("Loop, then sort by contribution.", "O(s log s)", "O(s)"),
  ("A pandas DataFrame with computed columns and <code>sort_values</code>.", "O(s log s)", "O(s)"),
  viz=(([("a", 10, 5), ("b", 10, 9)],)))


@B
def segment_drop(rows):
    total0 = sum(b for _, b, _ in rows)
    total = sum(a - b for _, b, a in rows)
    out = [(s, a - b, round((a - b) / total * 100, 1)) for s, b, a in rows]
    out.sort(key=lambda r: -r[2])
    return (out, round(total / total0 * 100, 1))


@O
def segment_drop(rows):
    df = pd.DataFrame(rows, columns=["seg", "before", "after"])
    df["change"] = df.after - df.before
    df["share"] = (df.change / df.change.sum() * 100).round(1)
    df = df.sort_values("share", ascending=False, kind="stable")
    return ([(s, int(c), float(p)) for s, c, p in zip(df.seg, df.change, df.share)], round(float(df.change.sum() / df.before.sum() * 100), 1))


# 3 ---------------------------------------------------------------
Q(None, "Mix Shift or Rate Change?", "Medium", "Simpson's paradox in a dashboard",
  "Overall conversion = Σ share_s × rate_s over segments. Given (share_before, rate_before, share_after, rate_after) per segment, split the change in overall conversion into a rate effect Σ share₀·Δrate, a mix effect Σ Δshare·rate₀ and an interaction Σ Δshare·Δrate. Return the overall before and after and the three effects, rounded to 4. Here every segment improved, yet the total fell — because traffic shifted to the low-converting segment.",
  [(([(0.6, 0.050, 0.3, 0.052), (0.4, 0.010, 0.7, 0.012)],), (0.034, 0.024, 0.002, -0.012, 0.0))],
  ("Sum the three terms in a loop.", "O(s)", "O(1)"),
  ("Vectorised dot products.", "O(s)", "O(s)"),
  viz=(([(0.5, 0.1, 0.5, 0.2), (0.5, 0.1, 0.5, 0.1)],)))


@B
def mix_vs_rate(segs):
    c0 = c1 = rate = mix = inter = 0.0
    for s0, r0, s1, r1 in segs:
        c0 += s0 * r0
        c1 += s1 * r1
        rate += s0 * (r1 - r0)
        mix += (s1 - s0) * r0
        inter += (s1 - s0) * (r1 - r0)
    return (round(c0, 4), round(c1, 4), round(rate, 4), round(mix, 4), round(inter, 4))


@O
def mix_vs_rate(segs):
    s0, r0, s1, r1 = np.array(segs).T
    vals = [s0 @ r0, s1 @ r1, s0 @ (r1 - r0), (s1 - s0) @ r0, (s1 - s0) @ (r1 - r0)]
    return tuple(round(float(v), 4) for v in vals)


# 4 ---------------------------------------------------------------
Q(None, "Is the Drop Global or Local?", "Easy", "Everywhere at once points outside",
  "Given (segment, before, after), compute the overall % change and each segment's % change. Compare each segment with the <i>median</i> segment change (not the overall one, which a single big segment can drag). If every segment is within <code>tol</code> points of the median, label it 'global' (think seasonality, an outage, or a logging change); otherwise 'local' and list the outlier segments. Round % to 1.",
  [(([("IN", 1000, 900), ("US", 800, 724), ("UK", 300, 268), ("BR", 400, 362)], 3.0), (-9.8, 'global', [])), (([("IN", 1000, 700), ("US", 800, 790), ("UK", 300, 296), ("BR", 400, 396)], 3.0), (-12.7, 'local', ['IN']))],
  ("Sort a copy for the median, then compare in a loop.", "O(s log s)", "O(s)"),
  ("Vectorised % changes, <code>np.median</code> and a boolean mask.", "O(s log s)", "O(s)"),
  viz=(([("a", 10, 9), ("b", 10, 9)], 1.0)))


@B
def global_or_local(rows, tol):
    total = (sum(a for _, _, a in rows) - sum(b for _, b, _ in rows)) / sum(b for _, b, _ in rows) * 100
    pcts = [(a - b) / b * 100 for _, b, a in rows]
    s = sorted(pcts)
    n = len(s)
    med = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
    outliers = [seg for (seg, _, _), p in zip(rows, pcts) if abs(p - med) > tol]
    return (round(total, 1), "global" if not outliers else "local", outliers)


@O
def global_or_local(rows, tol):
    df = pd.DataFrame(rows, columns=["seg", "b", "a"])
    total = (df.a.sum() - df.b.sum()) / df.b.sum() * 100
    pct = (df.a - df.b) / df.b * 100
    out = df.seg[(pct - np.median(pct)).abs() > tol].tolist()
    return (round(float(total), 1), "local" if out else "global", out)


# 5 ---------------------------------------------------------------
Q(None, "Find the Broken App Version", "Medium", "When the data, not the users, changed",
  "Rows are (app_version, users, checkout_events) for last week and this week. A version whose events per user fell by more than <code>threshold</code> (fraction) while its users didn't fall is suspicious — probably broken tracking or a bug in that build. Return the suspicious versions, sorted.",
  [(([("5.1", 20000, 9000), ("5.2", 50000, 23000), ("5.3", 1000, 450)], [("5.1", 15000, 6700), ("5.2", 48000, 22100), ("5.3", 30000, 600)], 0.5), ['5.3'])],
  ("Match versions with nested loops.", "O(v²)", "O(v)"),
  ("Merge the two weeks on version with pandas.", "O(v log v)", "O(v)"),
  viz=(([("a", 10, 10)], [("a", 10, 1)], 0.5)))


@B
def broken_version(last, this, threshold):
    out = []
    for v, u0, e0 in last:
        for w, u1, e1 in this:
            if v == w and u1 >= u0 and (e1 / u1) < (e0 / u0) * (1 - threshold):
                out.append(v)
    return sorted(out)


@O
def broken_version(last, this, threshold):
    a = pd.DataFrame(last, columns=["v", "u0", "e0"]).merge(pd.DataFrame(this, columns=["v", "u1", "e1"]), on="v")
    bad = (a.u1 >= a.u0) & (a.e1 / a.u1 < a.e0 / a.u0 * (1 - threshold))
    return sorted(a.v[bad])


# 6 ---------------------------------------------------------------
Q(None, "Launch Decision With Guardrails", "Medium", "Ship, don't ship, or keep testing",
  "An experiment reports the primary metric's lift as a 95% interval (low, high) in %, and guardrails as (name, change %, worst allowed change %). If any guardrail is worse than allowed → \"don't ship\"; else if the whole interval is above 0 → 'ship'; if it's entirely below 0 → \"don't ship\"; otherwise 'inconclusive'. Return the decision and the violated guardrails.",
  [(((1.2, 3.8), [("latency_p95", 2.0, 5.0), ("crash_rate", 0.5, 1.0)]), ('ship', [])), (((2.0, 6.0), [("unsubscribe_rate", 4.5, 3.0)]), ("don't ship", ['unsubscribe_rate'])), (((-0.5, 2.5), []), ('inconclusive', []))],
  ("Nested if/else.", "O(g)", "O(g)"),
  ("Collect violations first, then one decision expression.", "O(g)", "O(g)"),
  viz=(((0.5, 1.5), [("x", 1.0, 2.0)])))


@B
def launch_decision(ci, guardrails):
    violated = []
    for name, change, limit in guardrails:
        if change > limit:
            violated.append(name)
    if violated:
        return ("don't ship", violated)
    if ci[0] > 0:
        return ("ship", [])
    if ci[1] < 0:
        return ("don't ship", [])
    return ("inconclusive", [])


@O
def launch_decision(ci, guardrails):
    bad = [n for n, c, lim in guardrails if c > lim]
    verdict = "don't ship" if bad or ci[1] < 0 else ("ship" if ci[0] > 0 else "inconclusive")
    return (verdict, bad)


# 7 ---------------------------------------------------------------
Q(None, "Novelty Effect Check", "Easy", "Does the lift fade?",
  "Given the daily treatment lift (%) since launch, compare the mean over the first <code>k</code> days with the mean of the rest. If the early mean exceeds the later one by more than <code>gap</code> points, call it a 'novelty effect' (users are excited, then it fades); otherwise 'stable'. Return both means (rounded to 2) and the verdict.",
  [(([6.1, 5.4, 4.8, 3.9, 3.0, 2.6, 2.4, 2.2, 2.3, 2.1, 2.2, 2.0, 2.1, 2.2], 4, 1.5), (5.05, 2.31, 'novelty effect')), (([2.0, 2.3, 1.9, 2.2, 2.1, 2.0, 2.4, 2.1], 3, 1.0), (2.07, 2.16, 'stable'))],
  ("Sum the two parts in loops.", "O(n)", "O(1)"),
  ("Slice and <code>np.mean</code>.", "O(n)", "O(n)"),
  viz=(([5.0, 4.0, 1.0, 1.0], 2, 1.0)))


@B
def novelty(lifts, k, gap):
    early = sum(lifts[:k]) / k
    late = sum(lifts[k:]) / (len(lifts) - k)
    return (round(early, 2), round(late, 2), "novelty effect" if early - late > gap else "stable")


@O
def novelty(lifts, k, gap):
    a = np.array(lifts)
    e, l = a[:k].mean(), a[k:].mean()
    return (round(float(e), 2), round(float(l), 2), "novelty effect" if e - l > gap else "stable")


# 8 ---------------------------------------------------------------
Q(None, "Cannibalisation: Net Lift", "Easy", "Did the new feature grow the pie?",
  "A new 'Reels' surface gains engagement, but other surfaces lose some. Given (surface, before, after) minutes per user per day, return the gain on growing surfaces, the loss on shrinking ones, the net change, and the cannibalisation rate (loss ÷ gain, %), rounded to 2.",
  [(([("reels", 0.0, 12.0), ("feed", 25.0, 20.5), ("stories", 10.0, 8.0), ("search", 3.0, 3.2)],), (12.2, 6.5, 5.7, 53.28))],
  ("Accumulate gains and losses in a loop.", "O(s)", "O(1)"),
  ("Vectorised positive and negative parts.", "O(s)", "O(s)"),
  viz=(([("new", 0.0, 2.0), ("old", 5.0, 4.0)],)))


@B
def cannibalisation(rows):
    gain = loss = 0.0
    for _, b, a in rows:
        if a > b:
            gain += a - b
        else:
            loss += b - a
    return (round(gain, 2), round(loss, 2), round(gain - loss, 2), round(loss / gain * 100, 2))


@O
def cannibalisation(rows):
    d = np.array([a - b for _, b, a in rows])
    g, l = d[d > 0].sum(), -d[d < 0].sum()
    return (round(float(g), 2), round(float(l), 2), round(float(g - l), 2), round(float(l / g * 100), 2))


# 9 ---------------------------------------------------------------
Q(None, "Price Elasticity", "Medium", "Will a price change raise revenue?",
  "For each test (price before, quantity before, price after, quantity after), compute the arc (midpoint) elasticity = (ΔQ / mean Q) ÷ (ΔP / mean P), the revenue change %, and label 'elastic' (|e| > 1: demand reacts strongly) or 'inelastic'. Round to 2.",
  [(([(100, 1000, 110, 950), (50, 400, 45, 520), (20, 3000, 25, 2100)],), [(-0.54, 4.5, 'inelastic'), (-2.48, 17.0, 'elastic'), (-1.59, -12.5, 'elastic')])],
  ("The formulas in a loop.", "O(n)", "O(n)"),
  ("Vectorised with NumPy.", "O(n)", "O(n)"),
  viz=(([(10, 100, 12, 90)],)))


@B
def elasticity(tests):
    out = []
    for p0, q0, p1, q1 in tests:
        e = ((q1 - q0) / ((q0 + q1) / 2)) / ((p1 - p0) / ((p0 + p1) / 2))
        rev = (p1 * q1 - p0 * q0) / (p0 * q0) * 100
        out.append((round(e, 2), round(rev, 2), "elastic" if abs(e) > 1 else "inelastic"))
    return out


@O
def elasticity(tests):
    p0, q0, p1, q1 = np.array(tests, dtype=float).T
    e = ((q1 - q0) / ((q0 + q1) / 2)) / ((p1 - p0) / ((p0 + p1) / 2))
    rev = (p1 * q1 - p0 * q0) / (p0 * q0) * 100
    return [(round(float(a), 2), round(float(b), 2), "elastic" if abs(a) > 1 else "inelastic") for a, b in zip(e, rev)]


# 10 --------------------------------------------------------------
Q(None, "CAC Payback Period", "Medium", "When does a customer pay back?",
  "A customer costs CAC to acquire, brings ARPU revenue per month at a gross margin, and the cohort churns at a monthly rate (survival after m months = (1 − churn)^m, month 1 counted at full survival). Return the first month in which cumulative expected gross profit reaches CAC (None within 60 months) for each case (cac, arpu, margin, churn).",
  [(([(300, 40, 0.7, 0.03), (300, 40, 0.7, 0.10), (120, 15, 0.8, 0.02), (500, 20, 0.6, 0.05)],), [13, None, 12, None])],
  ("Add month by month until the total reaches CAC.", "O(months)", "O(1)"),
  ("Geometric series: cumulative after m months = arpu·margin·(1 − (1−c)^m)/c; solve for m with a log.", "O(1)", "O(1)"),
  viz=(([(100, 50, 1.0, 0.0)],)))


@B
def cac_payback(cases):
    out = []
    for cac, arpu, margin, churn in cases:
        total, ans = 0.0, None
        for m in range(1, 61):
            total += arpu * margin * (1 - churn) ** (m - 1)
            if total >= cac - 1e-9:
                ans = m
                break
        out.append(ans)
    return out


@O
def cac_payback(cases):
    out = []
    for cac, arpu, margin, churn in cases:
        g = arpu * margin
        if churn == 0:
            m = math.ceil(cac / g - 1e-9)
        else:
            frac = 1 - cac * churn / g
            m = math.ceil(math.log(frac) / math.log(1 - churn) - 1e-9) if frac > 0 else None
        out.append(m if m is not None and m <= 60 else None)
    return out


# 11 --------------------------------------------------------------
Q(None, "Size the Market", "Easy", "A Fermi estimate you can defend",
  "Estimate a yearly market from segments (name, people, share who'd buy, purchases per year, price). Return each segment's yearly value and the total, in millions rounded to 1, largest segment first. State assumptions out loud; the structure matters more than the exact number.",
  [(([("students", 40000000, 0.05, 2, 499), ("working professionals", 120000000, 0.03, 1, 999), ("small businesses", 6000000, 0.10, 4, 1999)],), ([('small businesses', 4797.6), ('working professionals', 3596.4), ('students', 1996.0)], 10390.0))],
  ("Multiply in a loop and sort.", "O(s log s)", "O(s)"),
  ("A DataFrame product across columns.", "O(s log s)", "O(s)"),
  viz=(([("a", 1000000, 0.1, 1, 10)],)))


@B
def market_size(segs):
    rows = [(n, round(p * s * f * price / 1e6, 1)) for n, p, s, f, price in segs]
    rows.sort(key=lambda r: -r[1])
    return (rows, round(sum(p * s * f * price for _, p, s, f, price in segs) / 1e6, 1))


@O
def market_size(segs):
    df = pd.DataFrame(segs, columns=["n", "p", "s", "f", "price"])
    df["v"] = df.p * df.s * df.f * df.price / 1e6
    df = df.sort_values("v", ascending=False, kind="stable")
    return ([(n, round(float(v), 1)) for n, v in zip(df.n, df.v)], round(float(df.v.sum()), 1))


# 12 --------------------------------------------------------------
Q(None, "How the Definition Changes the Metric", "Medium", "What counts as 'active'?",
  "Events are (user, day, kind). Count daily active users under two definitions: any event, and any event other than 'app_open' (a 'meaningful' action). Return both series by day, sorted by day. A change in a push-notification campaign can lift the first and leave the second flat.",
  [(([("u1", 1, "app_open"), ("u1", 1, "search"), ("u2", 1, "app_open"), ("u3", 1, "purchase"), ("u1", 2, "app_open"), ("u2", 2, "app_open"), ("u3", 2, "app_open"), ("u4", 2, "app_open"), ("u3", 2, "search")],), ([3, 4], [2, 1]))],
  ("Build a set per day and definition in loops.", "O(e)", "O(u · d)"),
  ("pandas <code>groupby('day').user.nunique()</code> on the full and filtered events.", "O(e log e)", "O(e)"),
  viz=(([("a", 1, "app_open"), ("b", 1, "buy")],)))


@B
def dau_definitions(events):
    any_ev, real = {}, {}
    for u, d, k in events:
        any_ev.setdefault(d, set()).add(u)
        real.setdefault(d, set())
        if k != "app_open":
            real[d].add(u)
    days = sorted(any_ev)
    return ([len(any_ev[d]) for d in days], [len(real[d]) for d in days])


@O
def dau_definitions(events):
    df = pd.DataFrame(events, columns=["user", "day", "kind"])
    days = sorted(df.day.unique())
    a = df.groupby("day").user.nunique().reindex(days, fill_value=0)
    b = df[df.kind != "app_open"].groupby("day").user.nunique().reindex(days, fill_value=0)
    return (a.astype(int).tolist(), b.astype(int).tolist())


# 13 --------------------------------------------------------------
Q(None, "Prioritise With RICE", "Easy", "Reach × Impact × Confidence ÷ Effort",
  "Score each idea (name, reach per quarter, impact 0.25–3, confidence 0–1, effort in person-months) as reach·impact·confidence / effort and return (name, score rounded to 1) from highest to lowest (ties: name).",
  [(([("one-tap reorder", 20000, 2, 0.8, 2), ("dark mode", 50000, 0.5, 1.0, 1), ("AI search", 30000, 3, 0.5, 6), ("referral bonus", 8000, 3, 0.8, 1)],), [('dark mode', 25000.0), ('referral bonus', 19200.0), ('one-tap reorder', 16000.0), ('AI search', 7500.0)])],
  ("Compute and sort.", "O(n log n)", "O(n)"),
  ("A DataFrame column and <code>sort_values</code>.", "O(n log n)", "O(n)"),
  viz=(([("a", 10, 1, 1.0, 1), ("b", 5, 1, 1.0, 1)],)))


@B
def rice(ideas):
    scored = [(n, round(r * i * c / e, 1)) for n, r, i, c, e in ideas]
    return sorted(scored, key=lambda x: (-x[1], x[0]))


@O
def rice(ideas):
    df = pd.DataFrame(ideas, columns=["n", "r", "i", "c", "e"])
    df["s"] = (df.r * df.i * df.c / df.e).round(1)
    df = df.sort_values(["s", "n"], ascending=[False, True])
    return [(n, float(s)) for n, s in zip(df.n, df.s)]


# 14 --------------------------------------------------------------
Q(None, "Clicks vs Downstream Value", "Medium", "Don't optimise the wrong number",
  "Each variant is (name, impressions, clicks, purchases, revenue). Return each variant's CTR (%), conversion per click (%) and revenue per 1000 impressions (rounded to 2), the winner by CTR, and the winner by revenue per impression. Clickbait can win clicks and lose money (Goodhart's law).",
  [(([("control", 100000, 2000, 120, 6000.0), ("bold_thumbnail", 100000, 3100, 110, 5300.0), ("price_in_title", 100000, 1800, 150, 7900.0)],), ([('control', 2.0, 6.0, 60.0), ('bold_thumbnail', 3.1, 3.55, 53.0), ('price_in_title', 1.8, 8.33, 79.0)], 'bold_thumbnail', 'price_in_title'))],
  ("Compute each ratio in a loop and track maxima.", "O(n)", "O(n)"),
  ("Vectorised ratios and <code>argmax</code>.", "O(n)", "O(n)"),
  viz=(([("a", 100, 10, 1, 10.0), ("b", 100, 5, 2, 30.0)],)))


@B
def clicks_vs_value(variants):
    rows, best_ctr, best_rpm = [], None, None
    for n, imp, clk, buy, rev in variants:
        ctr, cvr, rpm = clk / imp * 100, buy / clk * 100, rev / imp * 1000
        rows.append((n, round(ctr, 2), round(cvr, 2), round(rpm, 2)))
        if best_ctr is None or ctr > best_ctr[1]:
            best_ctr = (n, ctr)
        if best_rpm is None or rpm > best_rpm[1]:
            best_rpm = (n, rpm)
    return (rows, best_ctr[0], best_rpm[0])


@O
def clicks_vs_value(variants):
    df = pd.DataFrame(variants, columns=["n", "imp", "clk", "buy", "rev"])
    ctr, cvr, rpm = df.clk / df.imp * 100, df.buy / df.clk * 100, df.rev / df.imp * 1000
    rows = [(n, round(float(a), 2), round(float(b), 2), round(float(c), 2)) for n, a, b, c in zip(df.n, ctr, cvr, rpm)]
    return (rows, df.n[ctr.idxmax()], df.n[rpm.idxmax()])


# 15 --------------------------------------------------------------
Q(None, "Ratio of Averages vs Average of Ratios", "Medium", "Which CTR do you report?",
  "Per-user (clicks, impressions). The overall CTR is total clicks ÷ total impressions; the per-user average CTR averages each user's own CTR. Return both (%, rounded to 2) and which one the heaviest user (most impressions) pulls towards their own CTR more. They answer different questions; A/B tests on ratio metrics need the delta method for their variance.",
  [(([(1, 10), (2, 10), (0, 5), (50, 1999)],), (2.62, 8.13, 'overall'))],
  ("Two loops.", "O(n)", "O(1)"),
  ("Vectorised sums and means.", "O(n)", "O(n)"),
  viz=(([(1, 2), (1, 10)],)))


@B
def ratio_metrics(users):
    overall = sum(c for c, _ in users) / sum(i for _, i in users) * 100
    per_user = sum(c / i for c, i in users) / len(users) * 100
    c, i = max(users, key=lambda u: u[1])
    heavy = c / i * 100
    closer = "overall" if abs(overall - heavy) < abs(per_user - heavy) else "per-user"
    return (round(overall, 2), round(per_user, 2), closer)


@O
def ratio_metrics(users):
    a = np.array(users, dtype=float)
    overall = a[:, 0].sum() / a[:, 1].sum() * 100
    per_user = (a[:, 0] / a[:, 1]).mean() * 100
    heavy = a[a[:, 1].argmax()]
    h = heavy[0] / heavy[1] * 100
    return (round(float(overall), 2), round(float(per_user), 2), "overall" if abs(overall - h) < abs(per_user - h) else "per-user")


# 16 --------------------------------------------------------------
Q(None, "Can We Hit the Target?", "Easy", "Compound growth",
  "A metric is at <code>current</code> and the goal is <code>target</code> in <code>weeks</code> weeks. Return the weekly growth rate needed (%, rounded to 2) and, at the growth rate you're actually seeing (<code>actual</code> %), how many weeks it would take (rounded up).",
  [((50000, 80000, 12, 2.5), (3.99, 20)), ((1200, 2000, 26, 1.0), (1.98, 52))],
  ("Grow week by week until the target is reached.", "O(weeks)", "O(1)"),
  ("Solve with logs: (target/current)^(1/weeks) − 1 and log(target/current) / log(1 + g).", "O(1)", "O(1)"),
  viz=((100, 200, 10, 10.0)))


@B
def growth_target(current, target, weeks, actual):
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if current * (1 + mid) ** weeks < target:
            lo = mid
        else:
            hi = mid
    v, w = current, 0
    while v < target:
        v *= 1 + actual / 100
        w += 1
    return (round(hi * 100, 2), w)


@O
def growth_target(current, target, weeks, actual):
    need = (target / current) ** (1 / weeks) - 1
    return (round(need * 100, 2), math.ceil(math.log(target / current) / math.log(1 + actual / 100) - 1e-12))


# 17 --------------------------------------------------------------
Q(None, "Which Metric Leads?", "Medium", "Find a leading indicator",
  "Given two daily series a and b, find the lag k (0..max_lag) that maximises the correlation between a[t] and b[t + k] — if it's > 0, a moves first and can warn you early (e.g. support tickets before churn). Return the best lag and its correlation rounded to 4.",
  [(([5, 7, 6, 9, 12, 10, 8, 11, 15, 13, 9, 10], [20, 21, 22, 21, 24, 26, 25, 23, 25, 28, 27, 24], 4), (1, 0.9913))],
  ("Pearson correlation by hand for each lag.", "O(k · n)", "O(n)"),
  ("<code>np.corrcoef</code> for each lag.", "O(k · n)", "O(n)"),
  viz=(([1, 2, 3, 2], [0, 1, 2, 3], 1)))


@B
def leading_lag(a, b, max_lag):
    def corr(x, y):
        mx, my = sum(x) / len(x), sum(y) / len(y)
        cov = sum((p - mx) * (q - my) for p, q in zip(x, y))
        vx = sum((p - mx) ** 2 for p in x) ** 0.5
        vy = sum((q - my) ** 2 for q in y) ** 0.5
        return cov / (vx * vy)
    best = None
    for k in range(max_lag + 1):
        c = corr(a[:len(a) - k], b[k:])
        if best is None or c > best[1] + 1e-12:
            best = (k, c)
    return (best[0], round(best[1], 4))


@O
def leading_lag(a, b, max_lag):
    a, b = np.array(a, dtype=float), np.array(b, dtype=float)
    cs = [np.corrcoef(a[:len(a) - k], b[k:])[0, 1] for k in range(max_lag + 1)]
    k = int(np.argmax(np.round(cs, 12)))
    return (k, round(float(cs[k]), 4))


# 18 --------------------------------------------------------------
Q(None, "Marketplace Balance", "Easy", "Supply, demand and fill rate",
  "For each region (name, ride requests, available drivers, completed rides) return the fill rate (completed ÷ requests, %), the supply ratio (drivers ÷ requests) rounded to 2, and a label: 'undersupplied' if fill &lt; 80% and supply ratio &lt; 1, 'oversupplied' if the supply ratio &gt; 1.5, else 'healthy'.",
  [(([("north", 1200, 900, 850), ("south", 800, 1500, 790), ("east", 1000, 1100, 960), ("west", 600, 400, 520)],), [('north', 70.83, 0.75, 'undersupplied'), ('south', 98.75, 1.88, 'oversupplied'), ('east', 96.0, 1.1, 'healthy'), ('west', 86.67, 0.67, 'healthy')])],
  ("Ratios and if/elif in a loop.", "O(n)", "O(n)"),
  ("Vectorised ratios and <code>np.select</code>.", "O(n)", "O(n)"),
  viz=(([("a", 10, 5, 6)],)))


@B
def marketplace(regions):
    out = []
    for n, req, drv, done in regions:
        fill, ratio = done / req * 100, drv / req
        if fill < 80 and ratio < 1:
            label = "undersupplied"
        elif ratio > 1.5:
            label = "oversupplied"
        else:
            label = "healthy"
        out.append((n, round(fill, 2), round(ratio, 2), label))
    return out


@O
def marketplace(regions):
    df = pd.DataFrame(regions, columns=["n", "req", "drv", "done"])
    fill, ratio = df.done / df.req * 100, df.drv / df.req
    label = np.select([(fill < 80) & (ratio < 1), ratio > 1.5], ["undersupplied", "oversupplied"], "healthy")
    return [(n, round(float(f), 2), round(float(r), 2), str(l)) for n, f, r, l in zip(df.n, fill, ratio, label)]


# 19 --------------------------------------------------------------
Q(None, "Heavy Users Skew the Average", "Easy", "Mean, median or trimmed mean?",
  "For each segment's values (e.g. minutes watched per user), return the mean, the median and the 10% trimmed mean (drop the lowest and highest 10% of values, rounded down in count), rounded to 2, and recommend 'median' if mean ÷ median &gt; 1.5, else 'mean'.",
  [(([("free", [1, 2, 2, 3, 3, 4, 5, 6, 8, 240]), ("paid", [20, 25, 30, 32, 35, 38, 40, 45, 50, 55])],), [('free', 27.4, 3.5, 4.12, 'median'), ('paid', 37.0, 36.5, 36.88, 'mean')])],
  ("Sort and compute each statistic by hand.", "O(n log n)", "O(n)"),
  ("<code>np.mean</code>, <code>np.median</code> and <code>scipy.stats.trim_mean</code>.", "O(n log n)", "O(n)"),
  viz=(([("a", [1, 2, 30])],)))


@B
def skewed_average(segments):
    out = []
    for name, vals in segments:
        s = sorted(vals)
        n = len(s)
        mean = sum(s) / n
        med = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
        cut = int(n * 0.1)
        core = s[cut:n - cut]
        trim = sum(core) / len(core)
        out.append((name, round(mean, 2), round(med, 2), round(trim, 2), "median" if mean / med > 1.5 else "mean"))
    return out


@O
def skewed_average(segments):
    from scipy.stats import trim_mean
    out = []
    for name, vals in segments:
        a = np.array(vals, dtype=float)
        mean, med = a.mean(), np.median(a)
        out.append((name, round(float(mean), 2), round(float(med), 2), round(float(trim_mean(a, 0.1)), 2), "median" if mean / med > 1.5 else "mean"))
    return out


# 20 --------------------------------------------------------------
Q(None, "Adjust a Drop for Seasonality", "Medium", "Compare with the same week last year",
  "Given this week, last week, the same week last year and the week before it last year, return the week-over-week change %, last year's week-over-week change %, the seasonally adjusted change (this year's WoW minus last year's WoW), and a verdict: 'seasonal' if the adjusted change is within ±2 points, otherwise 'real drop' or 'real rise'. Round to 2.",
  [((92000, 100000, 88000, 95000), (-8.0, -7.37, -0.63, 'seasonal')), ((80000, 100000, 98000, 100000), (-20.0, -2.0, -18.0, 'real drop'))],
  ("Compute each percentage step by step.", "O(1)", "O(1)"),
  ("The same arithmetic in one expression per value.", "O(1)", "O(1)"),
  viz=((90, 100, 90, 100)))


@B
def seasonal_adjust(this_week, last_week, ly_week, ly_prev):
    wow = (this_week - last_week) / last_week * 100
    ly_wow = (ly_week - ly_prev) / ly_prev * 100
    adj = wow - ly_wow
    if abs(adj) <= 2:
        verdict = "seasonal"
    elif adj < 0:
        verdict = "real drop"
    else:
        verdict = "real rise"
    return (round(wow, 2), round(ly_wow, 2), round(adj, 2), verdict)


@O
def seasonal_adjust(this_week, last_week, ly_week, ly_prev):
    wow, ly = this_week / last_week - 1, ly_week / ly_prev - 1
    adj = (wow - ly) * 100
    verdict = "seasonal" if abs(adj) <= 2 else ("real drop" if adj < 0 else "real rise")
    return (round(wow * 100, 2), round(ly * 100, 2), round(adj, 2), verdict)
