from lib import *
import math
import re
import numpy as np
import pandas as pd
from urllib.parse import urlsplit, parse_qs

TOPIC(
    id="dashboards-tracking", title="Dashboards & Event Tracking", glyph="▦",
    blurb="Build the numbers behind dashboards and the data that feeds them: KPI cards with deltas, RAG status, weekly resampling, stacked shares, drill-downs, filters, per-capita maps, indexed comparisons, sparklines, chart choice and waterfalls; then product event tracking — tracking-plan validation, naming conventions, de-duplication, identity stitching, UTM channels, attribution models, activation thresholds, viral loops and tracking-health alerts.",
    theory="""
<h3>Cheat sheet</h3>
<pre><code class="py">import plotly.express as px
px.line(df, x="day", y="revenue", color="region")           # interactive charts
px.choropleth(df, geojson=states, locations="state", color="per_100k")

import streamlit as st                                       # a dashboard app in one file
region = st.sidebar.selectbox("Region", regions)
st.metric("Revenue", f"₹{rev:,.0f}", f"{delta:+.1%}")
st.plotly_chart(fig)
@st.cache_data(ttl=600)                                      # don't re-query on every click
def load(q): ...</code></pre>
<p>Tableau, Power BI and Looker do the same jobs with drag-and-drop; the calculations underneath — deltas, filters, drill-downs, normalisation — are exactly what these questions build in pandas.</p>
""")


def r2(x):
    return [round(float(v), 2) for v in x]


# 1 ---------------------------------------------------------------
Q(None, "KPI Cards With Deltas", "Easy", "Value, change and whether it's good",
  "Each KPI is (name, current, previous, 'higher' or 'lower' is better). Return (name, current, change, % change rounded to 1, '▲' or '▼' or '–', 'good'/'bad'/'flat') — a falling cost is good, a falling revenue is bad.",
  [(([("Revenue", 1250000, 1180000, "higher"), ("Churn %", 3.1, 3.4, "lower"), ("Avg delivery min", 34, 31, "lower"), ("Orders", 5200, 5200, "higher")],), [('Revenue', 1250000.0, 70000.0, 5.9, '▲', 'good'), ('Churn %', 3.1, -0.3, -8.8, '▼', 'good'), ('Avg delivery min', 34.0, 3.0, 9.7, '▲', 'bad'), ('Orders', 5200.0, 0.0, 0.0, '–', 'flat')])],
  ("if/else per KPI.", "O(k)", "O(k)"),
  ("Vectorised deltas with <code>np.sign</code>.", "O(k)", "O(k)"),
  viz=(([("A", 2, 1, "higher")],)))


@B
def kpi_cards(kpis):
    out = []
    for name, cur, prev, better in kpis:
        ch = cur - prev
        arrow = "▲" if ch > 0 else ("▼" if ch < 0 else "–")
        if ch == 0:
            verdict = "flat"
        elif (ch > 0) == (better == "higher"):
            verdict = "good"
        else:
            verdict = "bad"
        out.append((name, cur, round(ch, 2), round(ch / prev * 100, 1), arrow, verdict))
    return out


@O
def kpi_cards(kpis):
    df = pd.DataFrame(kpis, columns=["n", "cur", "prev", "better"])
    ch = df.cur - df.prev
    s = np.sign(ch) * np.where(df.better == "higher", 1, -1)
    arrows = np.select([ch > 0, ch < 0], ["▲", "▼"], "–")
    verdict = np.select([s > 0, s < 0], ["good", "bad"], "flat")
    return [(n, c, round(float(d), 2), round(float(d / p * 100), 1), str(a), str(v)) for n, c, p, d, a, v in zip(df.n, df.cur, df.prev, ch, arrows, verdict)]


# 2 ---------------------------------------------------------------
Q(None, "Red, Amber, Green", "Easy", "Traffic-light status",
  "Each metric is (name, value, green threshold, amber threshold, direction). For 'higher' metrics value ≥ green is 'green', ≥ amber is 'amber', else 'red'; for 'lower' metrics the comparisons flip. Return (name, status) pairs.",
  [(([("Uptime %", 99.95, 99.9, 99.5, "higher"), ("p95 latency ms", 420, 300, 500, "lower"), ("NPS", 31, 40, 20, "higher"), ("Error rate %", 2.4, 1.0, 2.0, "lower")],), [('Uptime %', 'green'), ('p95 latency ms', 'amber'), ('NPS', 'amber'), ('Error rate %', 'red')])],
  ("Nested if/else.", "O(m)", "O(m)"),
  ("Flip 'lower' metrics by negating, then one rule.", "O(m)", "O(m)"),
  viz=(([("x", 5, 4, 2, "higher")],)))


@B
def rag(metrics):
    out = []
    for n, v, g, a, d in metrics:
        if d == "higher":
            s = "green" if v >= g else ("amber" if v >= a else "red")
        else:
            s = "green" if v <= g else ("amber" if v <= a else "red")
        out.append((n, s))
    return out


@O
def rag(metrics):
    out = []
    for n, v, g, a, d in metrics:
        k = 1 if d == "higher" else -1
        out.append((n, "green" if k * v >= k * g else ("amber" if k * v >= k * a else "red")))
    return out


# 3 ---------------------------------------------------------------
Q(None, "Resample Daily Data to Weeks", "Easy", "Weeks starting Monday",
  "Dashboards often show weekly totals. Group (date, value) rows into weeks starting on Monday and return (week start date, total) sorted by week.",
  [(([("2026-11-02", 10), ("2026-11-03", 12), ("2026-11-08", 5), ("2026-11-09", 7), ("2026-11-15", 3), ("2026-11-16", 9), ("2026-11-30", 4)],), [('2026-11-02', 27), ('2026-11-09', 10), ('2026-11-16', 9), ('2026-11-30', 4)])],
  ("Compute each date's Monday with datetime and group in a dict.", "O(n)", "O(w)"),
  ("pandas <code>resample('W-MON', label='left', closed='left')</code>, dropping empty weeks.", "O(n)", "O(w)"),
  viz=(([("2026-01-05", 1), ("2026-01-06", 2)],)))


@B
def weekly(rows):
    import datetime as dt
    out = {}
    for d, v in rows:
        day = dt.date.fromisoformat(d)
        monday = (day - dt.timedelta(days=day.weekday())).isoformat()
        out[monday] = out.get(monday, 0) + v
    return [(k, out[k]) for k in sorted(out)]


@O
def weekly(rows):
    s = pd.Series([v for _, v in rows], index=pd.to_datetime([d for d, _ in rows]))
    w = s.resample("W-MON", label="left", closed="left").agg(["sum", "count"])
    w = w[w["count"] > 0]
    return [(i.strftime("%Y-%m-%d"), int(v)) for i, v in zip(w.index, w["sum"])]


# 4 ---------------------------------------------------------------
Q(None, "Data for a 100% Stacked Bar", "Easy", "Shares within each bar",
  "Rows are (category, segment, value). For a 100%-stacked bar chart, return each category's segment shares (%, rounded to 1) as a dict, categories and segments sorted.",
  [(([("Q1", "web", 120), ("Q1", "app", 280), ("Q2", "web", 150), ("Q2", "app", 350), ("Q2", "store", 100), ("Q3", "app", 300)],), {'Q1': {'app': 70.0, 'web': 30.0}, 'Q2': {'app': 58.3, 'store': 16.7, 'web': 25.0}, 'Q3': {'app': 100.0}})],
  ("Dictionaries of totals, then divide.", "O(n)", "O(c · s)"),
  ("A pivot table divided by its row sums.", "O(n)", "O(c · s)"),
  viz=(([("a", "x", 1), ("a", "y", 3)],)))


@B
def stacked_shares(rows):
    tot, val = {}, {}
    for c, s, v in rows:
        tot[c] = tot.get(c, 0) + v
        val.setdefault(c, {})[s] = val.get(c, {}).get(s, 0) + v
    return {c: {s: round(val[c][s] / tot[c] * 100, 1) for s in sorted(val[c])} for c in sorted(val)}


@O
def stacked_shares(rows):
    p = pd.DataFrame(rows, columns=["c", "s", "v"]).pivot_table(index="c", columns="s", values="v", aggfunc="sum")
    share = (p.div(p.sum(1), axis=0) * 100).round(1)
    return {c: {s: float(v) for s, v in row.dropna().items()} for c, row in share.iterrows()}


# 5 ---------------------------------------------------------------
Q(None, "Drill Down a Hierarchy", "Medium", "Region → city → store",
  "Sales rows are (region, city, store, amount). Given a drill path (possibly empty, e.g. ['West'] or ['West', 'Pune']), return the totals of the next level down within that path, largest first, and the path's total.",
  [(([("West", "Pune", "P1", 120), ("West", "Pune", "P2", 80), ("West", "Mumbai", "M1", 300), ("North", "Delhi", "D1", 250), ("North", "Delhi", "D2", 100), ("North", "Jaipur", "J1", 60)], []), ([('West', 500), ('North', 410)], 910)),
   (([("West", "Pune", "P1", 120), ("West", "Pune", "P2", 80), ("West", "Mumbai", "M1", 300), ("North", "Delhi", "D1", 250), ("North", "Delhi", "D2", 100), ("North", "Jaipur", "J1", 60)], ["West"]), ([('Mumbai', 300), ('Pune', 200)], 500)),
   (([("West", "Pune", "P1", 120), ("West", "Pune", "P2", 80), ("West", "Mumbai", "M1", 300), ("North", "Delhi", "D1", 250), ("North", "Delhi", "D2", 100), ("North", "Jaipur", "J1", 60)], ["North", "Delhi"]), ([('D1', 250), ('D2', 100)], 350))],
  ("Filter rows matching the path, then total by the next level in a dict.", "O(n)", "O(g)"),
  ("pandas filter plus <code>groupby</code> on the next column.", "O(n log n)", "O(n)"),
  viz=(([("a", "b", "c", 1)], [])))


@B
def drill_down(rows, path):
    level = len(path)
    totals, all_total = {}, 0
    for r in rows:
        if list(r[:level]) == list(path):
            totals[r[level]] = totals.get(r[level], 0) + r[3]
            all_total += r[3]
    return (sorted(totals.items(), key=lambda kv: (-kv[1], kv[0])), all_total)


@O
def drill_down(rows, path):
    df = pd.DataFrame(rows, columns=["region", "city", "store", "amount"])
    cols = ["region", "city", "store"]
    for c, v in zip(cols, path):
        df = df[df[c] == v]
    g = df.groupby(cols[len(path)]).amount.sum().reset_index()
    g = g.sort_values(["amount", cols[len(path)]], ascending=[False, True])
    return ([(k, int(v)) for k, v in zip(g.iloc[:, 0], g.amount)], int(df.amount.sum()))


# 6 ---------------------------------------------------------------
Q(None, "Apply Dashboard Filters", "Medium", "Equals, one-of and date ranges",
  "Orders are dicts with day, city, channel and amount. Filters may contain 'city' (a list of allowed values), 'channel' (one value) and 'from'/'to' (inclusive dates). Missing filters mean 'all'. Return the number of orders and the revenue after filtering.",
  [(([{"day": "2026-11-01", "city": "Pune", "channel": "app", "amount": 300}, {"day": "2026-11-03", "city": "Delhi", "channel": "web", "amount": 500}, {"day": "2026-11-05", "city": "Pune", "channel": "web", "amount": 200}, {"day": "2026-11-09", "city": "Mumbai", "channel": "app", "amount": 700}], {"city": ["Pune", "Mumbai"], "from": "2026-11-02"}), (2, 900)),
   (([{"day": "2026-11-01", "city": "Pune", "channel": "app", "amount": 300}, {"day": "2026-11-03", "city": "Delhi", "channel": "web", "amount": 500}], {}), (2, 800))],
  ("Check each filter for each row.", "O(n · f)", "O(1)"),
  ("Build one boolean mask in pandas.", "O(n · f)", "O(n)"),
  viz=(([{"day": "2026-01-01", "city": "A", "channel": "x", "amount": 1}], {"channel": "x"})))


@B
def apply_filters(orders, f):
    n = rev = 0
    for o in orders:
        if "city" in f and o["city"] not in f["city"]:
            continue
        if "channel" in f and o["channel"] != f["channel"]:
            continue
        if "from" in f and o["day"] < f["from"]:
            continue
        if "to" in f and o["day"] > f["to"]:
            continue
        n += 1
        rev += o["amount"]
    return (n, rev)


@O
def apply_filters(orders, f):
    df = pd.DataFrame(orders)
    m = pd.Series(True, index=df.index)
    if "city" in f:
        m &= df.city.isin(f["city"])
    if "channel" in f:
        m &= df.channel == f["channel"]
    if "from" in f:
        m &= df.day >= f["from"]
    if "to" in f:
        m &= df.day <= f["to"]
    return (int(m.sum()), int(df.amount[m].sum()))


# 7 ---------------------------------------------------------------
Q(None, "Normalise a Map Per Capita", "Easy", "Big states aren't automatically 'worse'",
  "A map coloured by raw counts mostly shows where people live. Given (state, cases, population), return each state's rate per 100,000 (rounded to 1) and the states ranked by rate, highest first — often a different order from raw counts.",
  [(([("UP", 4200, 241000000), ("Kerala", 1900, 35800000), ("Goa", 210, 1600000), ("Maharashtra", 3800, 126000000)],), ([('UP', 1.7), ('Kerala', 5.3), ('Goa', 13.1), ('Maharashtra', 3.0)], ['Goa', 'Kerala', 'Maharashtra', 'UP']))],
  ("Divide in a loop and sort.", "O(n log n)", "O(n)"),
  ("Vectorised rate and <code>sort_values</code>.", "O(n log n)", "O(n)"),
  viz=(([("a", 10, 1000), ("b", 1, 10)],)))


@B
def per_capita(rows):
    rates = [(s, round(c / p * 100000, 1)) for s, c, p in rows]
    return (rates, [s for s, _ in sorted(rates, key=lambda r: -r[1])])


@O
def per_capita(rows):
    df = pd.DataFrame(rows, columns=["s", "c", "p"])
    df["r"] = (df.c / df.p * 100000).round(1)
    return ([(s, float(r)) for s, r in zip(df.s, df.r)], df.sort_values("r", ascending=False, kind="stable").s.tolist())


# 8 ---------------------------------------------------------------
Q(None, "Index Series to 100", "Easy", "Compare growth, not size",
  "To compare series of very different sizes on one chart, rebase each so its first value = 100. Return the rebased series (rounded to 1) and the series with the biggest growth by the end.",
  [(({"Big Co": [5000, 5100, 5300, 5250], "Startup": [40, 55, 70, 96], "Mid Co": [800, 760, 820, 900]},), ({'Big Co': [100.0, 102.0, 106.0, 105.0], 'Startup': [100.0, 137.5, 175.0, 240.0], 'Mid Co': [100.0, 95.0, 102.5, 112.5]}, 'Startup'))],
  ("Divide each value by the first in loops.", "O(s · n)", "O(s · n)"),
  ("A DataFrame divided by its first row.", "O(s · n)", "O(s · n)"),
  viz=(({"a": [2, 4], "b": [10, 11]},)))


@B
def index_to_100(series):
    out = {k: [round(v / vals[0] * 100, 1) for v in vals] for k, vals in series.items()}
    best = max(out, key=lambda k: out[k][-1])
    return (out, best)


@O
def index_to_100(series):
    df = pd.DataFrame(series)
    idx = (df / df.iloc[0] * 100).round(1)
    return ({k: idx[k].tolist() for k in df.columns}, idx.iloc[-1].idxmax())


# 9 ---------------------------------------------------------------
Q(None, "Sparkline Highlights", "Easy", "Min, max, last and trend",
  "A sparkline is a tiny line chart in a table cell; it usually marks the minimum, maximum and last point and shows the trend. Return (index of min, index of max, last value, slope of the least-squares line rounded to 2, and '↑', '↓' or '→' with a dead band of ±0.1).",
  [(([12, 14, 11, 15, 18, 17, 21],), (2, 6, 21, 1.43, '↑')), (([5, 5.1, 4.9, 5.0, 5.05],), (2, 1, 5.05, 0.0, '→'))],
  ("Scan for min and max; slope by the formula.", "O(n)", "O(1)"),
  ("<code>np.argmin</code>, <code>np.argmax</code>, <code>np.polyfit</code>.", "O(n)", "O(n)"),
  viz=(([1, 3, 2],)))


@B
def sparkline(values):
    n = len(values)
    lo = min(range(n), key=lambda i: values[i])
    hi = max(range(n), key=lambda i: values[i])
    mx, my = (n - 1) / 2, sum(values) / n
    slope = sum((i - mx) * (v - my) for i, v in enumerate(values)) / sum((i - mx) ** 2 for i in range(n))
    arrow = "↑" if slope > 0.1 else ("↓" if slope < -0.1 else "→")
    return (lo, hi, values[-1], round(slope, 2), arrow)


@O
def sparkline(values):
    v = np.array(values, dtype=float)
    slope = np.polyfit(np.arange(len(v)), v, 1)[0]
    return (int(v.argmin()), int(v.argmax()), values[-1], round(float(slope), 2), "↑" if slope > 0.1 else ("↓" if slope < -0.1 else "→"))


# 10 --------------------------------------------------------------
Q(None, "Choose the Right Chart", "Easy", "Match the question to the visual",
  "Each request is (goal, number of categories). Pick: 'trend' → 'line'; 'compare' → 'bar' (or 'table' if over 15 categories); 'part-of-whole' → 'stacked bar' (or 'donut' if ≤ 3 categories); 'distribution' → 'histogram'; 'relationship' → 'scatter'; 'geography' → 'map'; 'single number' → 'KPI card'.",
  [(([("trend", 1), ("compare", 6), ("compare", 40), ("part-of-whole", 3), ("part-of-whole", 7), ("distribution", 1), ("relationship", 2), ("geography", 28), ("single number", 1)],), ['line', 'bar', 'table', 'donut', 'stacked bar', 'histogram', 'scatter', 'map', 'KPI card'])],
  ("An if/elif chain.", "O(r)", "O(r)"),
  ("A rule table of functions.", "O(r)", "O(r)"),
  viz=(([("trend", 1)],)))


@B
def choose_chart(requests):
    out = []
    for goal, k in requests:
        if goal == "trend":
            out.append("line")
        elif goal == "compare":
            out.append("table" if k > 15 else "bar")
        elif goal == "part-of-whole":
            out.append("donut" if k <= 3 else "stacked bar")
        elif goal == "distribution":
            out.append("histogram")
        elif goal == "relationship":
            out.append("scatter")
        elif goal == "geography":
            out.append("map")
        else:
            out.append("KPI card")
    return out


@O
def choose_chart(requests):
    rules = {"trend": lambda k: "line", "compare": lambda k: "table" if k > 15 else "bar",
             "part-of-whole": lambda k: "donut" if k <= 3 else "stacked bar", "distribution": lambda k: "histogram",
             "relationship": lambda k: "scatter", "geography": lambda k: "map", "single number": lambda k: "KPI card"}
    return [rules[g](k) for g, k in requests]


# 11 --------------------------------------------------------------
Q(None, "Waterfall Chart Steps", "Medium", "How we got from A to B",
  "A waterfall explains a change as steps: start value, then positive and negative contributions, then the end total. Return each bar as (label, bottom, top) where every step floats from the running total, and the final total.",
  [((("Last month", 1000), [("New customers", 250), ("Price rise", 80), ("Churn", -180), ("Refunds", -40)]), ([('Last month', 0, 1000), ('New customers', 1000, 1250), ('Price rise', 1250, 1330), ('Churn', 1150, 1330), ('Refunds', 1110, 1150), ('Total', 0, 1110)], 1110))],
  ("Track the running total in a loop.", "O(n)", "O(n)"),
  ("<code>np.cumsum</code> gives every bar's end at once.", "O(n)", "O(n)"),
  viz=((("start", 10), [("up", 5), ("down", -3)])))


@B
def waterfall(start, steps):
    label, total = start
    bars = [(label, 0, total)]
    for name, delta in steps:
        new = total + delta
        bars.append((name, min(total, new), max(total, new)))
        total = new
    bars.append(("Total", 0, total))
    return (bars, total)


@O
def waterfall(start, steps):
    deltas = np.array([d for _, d in steps])
    ends = start[1] + np.cumsum(deltas)
    begins = np.concatenate([[start[1]], ends[:-1]])
    bars = [(start[0], 0, start[1])] + [(n, int(min(b, e)), int(max(b, e))) for (n, _), b, e in zip(steps, begins, ends)]
    return (bars + [("Total", 0, int(ends[-1]))], int(ends[-1]))


# 12 --------------------------------------------------------------
PLAN = {"order_completed": {"order_id": "str", "revenue": "float", "currency": "str"},
        "product_viewed": {"product_id": "str", "price": "float"}}


Q(None, "Validate Events Against a Tracking Plan", "Medium", "Catch bad data at the source",
  "A tracking plan lists each event's required properties and types. For each incoming event (name, properties), return 'ok' or a list of problems: 'unknown event', 'missing <prop>', '<prop> should be <type>' (ints count as floats).",
  [((PLAN, [["order_completed", {"order_id": "o1", "revenue": 499.0, "currency": "INR"}], ["order_completed", {"order_id": "o2", "revenue": "499"}], ["product_viewed", {"product_id": "p9", "price": 299}], ["cart_viewed", {}]]), ['ok', ['revenue should be float', 'missing currency'], 'ok', ['unknown event']])],
  ("Nested ifs per property.", "O(e · p)", "O(p)"),
  ("A type map and comprehensions.", "O(e · p)", "O(p)"),
  viz=(({"x": {"a": "str"}}, [["x", {}]])))


@B
def validate_events(plan, events):
    out = []
    for name, props in events:
        if name not in plan:
            out.append(["unknown event"])
            continue
        problems = []
        for p, t in plan[name].items():
            if p not in props:
                problems.append("missing " + p)
            else:
                v = props[p]
                ok = isinstance(v, str) if t == "str" else (isinstance(v, (int, float)) and not isinstance(v, bool))
                if not ok:
                    problems.append(p + " should be " + t)
        out.append(problems or "ok")
    return out


@O
def validate_events(plan, events):
    check = {"str": lambda v: isinstance(v, str), "float": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)}
    out = []
    for name, props in events:
        if name not in plan:
            out.append(["unknown event"])
            continue
        probs = [f"missing {p}" if p not in props else f"{p} should be {t}" for p, t in plan[name].items() if p not in props or not check[t](props[p])]
        out.append(probs or "ok")
    return out


# 13 --------------------------------------------------------------
Q(None, "Event Naming Conventions", "Easy", "object_action in snake_case",
  "Event names should be 'object_action' in lower snake_case with the action from an approved past-tense list. Return the names that break the rule, each with a suggested fix (lower-case, spaces/dashes/camelCase split into underscores), or None if no fix is possible.",
  [((["order_completed", "Checkout Started", "productViewed", "click", "signup-completed", "cart_view"], ["completed", "started", "viewed", "added", "removed"]), [['Checkout Started', 'checkout_started'], ['productViewed', 'product_viewed'], ['click', None], ['signup-completed', 'signup_completed'], ['cart_view', None]])],
  ("Character-by-character checks and conversion.", "O(n · L)", "O(L)"),
  ("Regular expressions for camelCase splitting and validation.", "O(n · L)", "O(L)"),
  viz=((["A B"], ["b"])))


@B
def naming_check(names, actions):
    out = []
    for n in names:
        parts = n.split("_")
        if n == n.lower() and len(parts) >= 2 and parts[-1] in actions and all(p.isalnum() for p in parts):
            continue
        s = ""
        for ch in n:
            if ch.isupper() and s and s[-1] != "_":
                s += "_"
            s += "_" if ch in " -" else ch.lower()
        while "__" in s:
            s = s.replace("__", "_")
        p = s.split("_")
        out.append([n, s if len(p) >= 2 and p[-1] in actions else None])
    return out


@O
def naming_check(names, actions):
    ok = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*_(" + "|".join(actions) + r")$")
    out = []
    for n in names:
        if ok.match(n):
            continue
        s = re.sub(r"[\s\-_]+", "_", re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", n)).lower()
        out.append([n, s if ok.match(s) else None])
    return out


# 14 --------------------------------------------------------------
Q(None, "De-duplicate Retried Events", "Easy", "Same event_id, count once",
  "Mobile SDKs retry when the network drops, so the same event can arrive twice. Keep the first occurrence of each event_id and return the cleaned list of ids, the number of duplicates removed, and revenue before and after (from 'revenue' on order events).",
  [(([{"event_id": "e1", "name": "order_completed", "revenue": 500}, {"event_id": "e2", "name": "app_opened"}, {"event_id": "e1", "name": "order_completed", "revenue": 500}, {"event_id": "e3", "name": "order_completed", "revenue": 250}, {"event_id": "e3", "name": "order_completed", "revenue": 250}, {"event_id": "e3", "name": "order_completed", "revenue": 250}],), (['e1', 'e2', 'e3'], 3, 1750, 750))],
  ("Check each id against a list of kept ids.", "O(n²)", "O(n)"),
  ("A set of seen ids (or pandas <code>drop_duplicates</code>).", "O(n)", "O(n)"),
  viz=(([{"event_id": "a", "name": "order_completed", "revenue": 10}, {"event_id": "a", "name": "order_completed", "revenue": 10}],)))


@B
def dedupe_events(events):
    kept = []
    for e in events:
        if not any(k["event_id"] == e["event_id"] for k in kept):
            kept.append(e)
    rev = lambda es: sum(e.get("revenue", 0) for e in es)
    return ([e["event_id"] for e in kept], len(events) - len(kept), rev(events), rev(kept))


@O
def dedupe_events(events):
    df = pd.DataFrame(events)
    clean = df.drop_duplicates("event_id")
    return (clean.event_id.tolist(), len(df) - len(clean), int(df.revenue.fillna(0).sum()), int(clean.revenue.fillna(0).sum()))


# 15 --------------------------------------------------------------
Q(None, "Stitch Anonymous and Logged-In Users", "Medium", "Identity resolution",
  "Events carry an anonymous_id (device) and, after login, a user_id. Map every anonymous_id that was ever seen with a user_id to that user, then attribute all its events — including pre-login ones — to the user. Return event counts per resolved identity (users, or the anonymous id if never identified), sorted.",
  [(([["a1", None, "page_viewed"], ["a1", None, "product_viewed"], ["a1", "u7", "logged_in"], ["a2", None, "page_viewed"], ["a3", "u7", "order_completed"], ["a3", None, "page_viewed"], ["a4", None, "page_viewed"]],), [('a2', 1), ('a4', 1), ('u7', 5)])],
  ("For each event, search all events for a user_id on the same device.", "O(n²)", "O(n)"),
  ("Build a device → user map in one pass, then count.", "O(n)", "O(n)"),
  viz=(([["d", None, "x"], ["d", "u", "y"]],)))


@B
def stitch(events):
    counts = {}
    for anon, user, _ in events:
        who = user
        if who is None:
            for a2, u2, _ in events:
                if a2 == anon and u2 is not None:
                    who = u2
                    break
        who = who or anon
        counts[who] = counts.get(who, 0) + 1
    return sorted(counts.items())


@O
def stitch(events):
    from collections import Counter
    dev = {a: u for a, u, _ in events if u is not None}
    return sorted(Counter(u or dev.get(a, a) for a, u, _ in events).items())


# 16 --------------------------------------------------------------
Q(None, "UTM Parameters and Channel Grouping", "Medium", "Where did the visit come from?",
  "From each landing URL's utm_source/utm_medium (and the referrer when there are none), assign a channel: medium 'cpc' or 'ppc' → 'Paid Search'; medium 'email' → 'Email'; medium 'social' or source in {facebook, instagram, linkedin, x} → 'Social'; no UTMs and no referrer → 'Direct'; no UTMs with a search-engine referrer → 'Organic Search'; otherwise 'Referral'. Return (source, medium, channel) per visit.",
  [(([["https://shop.in/?utm_source=google&utm_medium=cpc&utm_campaign=diwali", ""], ["https://shop.in/sale?utm_source=newsletter&utm_medium=email", ""], ["https://shop.in/?utm_source=instagram&utm_medium=story", ""], ["https://shop.in/", ""], ["https://shop.in/shoes", "https://www.google.com/"], ["https://shop.in/blog", "https://news.example.org/post"]],), [('google', 'cpc', 'Paid Search'), ('newsletter', 'email', 'Email'), ('instagram', 'story', 'Social'), ('', '', 'Direct'), ('', '', 'Organic Search'), ('', '', 'Referral')])],
  ("String searching for each parameter.", "O(n · L)", "O(n)"),
  ("<code>urlsplit</code> + <code>parse_qs</code> and a rule list.", "O(n · L)", "O(n)"),
  viz=(([["https://a.b/?utm_source=x&utm_medium=email", ""]],)))


@B
def channels(visits):
    out = []
    for url, ref in visits:
        src = med = ""
        if "?" in url:
            for kv in url.split("?", 1)[1].split("&"):
                k, _, v = kv.partition("=")
                if k == "utm_source":
                    src = v
                elif k == "utm_medium":
                    med = v
        if med in ("cpc", "ppc"):
            ch = "Paid Search"
        elif med == "email":
            ch = "Email"
        elif med == "social" or src in ("facebook", "instagram", "linkedin", "x"):
            ch = "Social"
        elif not src and not med and not ref:
            ch = "Direct"
        elif not src and not med and ("google." in ref or "bing." in ref or "duckduckgo." in ref):
            ch = "Organic Search"
        else:
            ch = "Referral"
        out.append((src, med, ch))
    return out


@O
def channels(visits):
    out = []
    for url, ref in visits:
        q = parse_qs(urlsplit(url).query)
        src, med = q.get("utm_source", [""])[0], q.get("utm_medium", [""])[0]
        host = urlsplit(ref).netloc
        rules = [(med in ("cpc", "ppc"), "Paid Search"), (med == "email", "Email"),
                 (med == "social" or src in {"facebook", "instagram", "linkedin", "x"}, "Social"),
                 (not (src or med or ref), "Direct"),
                 (not (src or med) and any(s in host for s in ("google.", "bing.", "duckduckgo.")), "Organic Search")]
        out.append((src, med, next((c for cond, c in rules if cond), "Referral")))
    return out


# 17 --------------------------------------------------------------
Q(None, "Attribution Models", "Medium", "Who gets credit for a sale?",
  "Each conversion has an ordered path of channels and a value. First-touch gives all credit to the first channel, last-touch to the last, linear splits it equally. Return each model's credit per channel (rounded to 2, channels sorted).",
  [(([[["Social", "Email", "Paid Search"], 900], [["Paid Search"], 400], [["Organic Search", "Email"], 600], [["Social", "Social", "Direct"], 300]],), {'first': {'Organic Search': 600, 'Paid Search': 400, 'Social': 1200}, 'last': {'Direct': 300, 'Email': 600, 'Paid Search': 1300}, 'linear': {'Direct': 100.0, 'Email': 600.0, 'Organic Search': 300.0, 'Paid Search': 700.0, 'Social': 500.0}})],
  ("Three loops with dictionaries.", "O(total touches)", "O(channels)"),
  ("One pass filling three Counters.", "O(total touches)", "O(channels)"),
  viz=(([[["a", "b"], 10]],)))


@B
def attribution(conversions):
    first, last, linear = {}, {}, {}
    for path, value in conversions:
        first[path[0]] = first.get(path[0], 0) + value
        last[path[-1]] = last.get(path[-1], 0) + value
        for ch in path:
            linear[ch] = linear.get(ch, 0) + value / len(path)
    fmt = lambda d: {k: round(d[k], 2) for k in sorted(d)}
    return {"first": fmt(first), "last": fmt(last), "linear": fmt(linear)}


@O
def attribution(conversions):
    from collections import Counter
    f, l, lin = Counter(), Counter(), Counter()
    for path, v in conversions:
        f[path[0]] += v
        l[path[-1]] += v
        for ch in path:
            lin[ch] += v / len(path)
    return {name: {k: round(c[k], 2) for k in sorted(c)} for name, c in (("first", f), ("last", l), ("linear", lin))}


# 18 --------------------------------------------------------------
Q(None, "Find the Activation 'Aha' Threshold", "Medium", "X actions in week one → retained",
  "Users are (actions in their first week, retained after 30 days). For each threshold k, compare retention of users with ≥ k actions vs &lt; k. Return, per k, (k, retention above %, retention below %, users above), and the k with the biggest gap among thresholds where both groups have at least <code>min_group</code> users. (Correlation, not proof — test it with an experiment.)",
  [(([(0, False), (1, False), (1, False), (2, False), (2, True), (3, False), (3, True), (4, True), (5, True), (5, False), (6, True), (7, True), (8, True), (9, True), (2, False), (1, True)], [2, 3, 4, 5, 6], 4), ([(2, 66.7, 25.0, 12), (3, 77.8, 28.6, 9), (4, 85.7, 33.3, 7), (5, 83.3, 40.0, 6), (6, 100.0, 41.7, 4)], 6))],
  ("Loop over thresholds and users.", "O(k · n)", "O(1)"),
  ("Vectorised masks per threshold.", "O(k · n)", "O(n)"),
  viz=(([(0, False), (3, True)], [1], 1)))


@B
def aha_threshold(users, ks, min_group):
    rows, best = [], None
    for k in ks:
        above = [r for a, r in users if a >= k]
        below = [r for a, r in users if a < k]
        ra = sum(above) / len(above) * 100 if above else 0.0
        rb = sum(below) / len(below) * 100 if below else 0.0
        rows.append((k, round(ra, 1), round(rb, 1), len(above)))
        if len(above) >= min_group and len(below) >= min_group and (best is None or ra - rb > best[1]):
            best = (k, ra - rb)
    return (rows, best[0] if best else None)


@O
def aha_threshold(users, ks, min_group):
    a = np.array([u[0] for u in users])
    r = np.array([u[1] for u in users], dtype=float)
    rows, best = [], None
    for k in ks:
        m = a >= k
        ra = r[m].mean() * 100 if m.any() else 0.0
        rb = r[~m].mean() * 100 if (~m).any() else 0.0
        rows.append((k, round(float(ra), 1), round(float(rb), 1), int(m.sum())))
        if m.sum() >= min_group and (~m).sum() >= min_group and (best is None or ra - rb > best[1]):
            best = (k, ra - rb)
    return (rows, best[0] if best else None)


# 19 --------------------------------------------------------------
Q(None, "A Viral Growth Loop", "Easy", "The k-factor",
  "Each new user sends i invites and each invite converts with probability c, so every user brings k = i·c more users. Starting with <code>seed</code> users, return new users per cycle (rounded to 1) for <code>cycles</code> cycles, the cumulative total, and whether the loop is viral (k &gt; 1).",
  [((1000, 4, 0.2, 6), ([800.0, 640.0, 512.0, 409.6, 327.7, 262.1], 3951.4, False)), ((1000, 3, 0.4, 6), ([1200.0, 1440.0, 1728.0, 2073.6, 2488.3, 2986.0], 12915.9, True))],
  ("Multiply cycle by cycle.", "O(cycles)", "O(cycles)"),
  ("A geometric sequence: seed · k^t.", "O(cycles)", "O(cycles)"),
  viz=((10, 2, 0.5, 2)))


@B
def viral_loop(seed, invites, conv, cycles):
    k = invites * conv
    new, out, total = seed, [], seed
    for _ in range(cycles):
        new = new * k
        out.append(round(new, 1))
        total += new
    return (out, round(total, 1), k > 1)


@O
def viral_loop(seed, invites, conv, cycles):
    k = invites * conv
    new = seed * k ** np.arange(1, cycles + 1)
    return ([round(float(v), 1) for v in new], round(float(seed + new.sum()), 1), bool(k > 1))


# 20 --------------------------------------------------------------
Q(None, "Tracking-Health Alerts", "Medium", "Spot broken instrumentation",
  "Given daily counts per event name (oldest first, last value = today), flag events whose count today is below <code>ratio</code> × their trailing mean (excluding today) or that dropped to zero — usually a tracking bug, not user behaviour. Return (event, today, trailing mean rounded to 1) for flagged events, sorted by event.",
  [(({"app_opened": [9800, 10100, 9900, 10200, 9950], "order_completed": [510, 495, 530, 505, 120], "search_performed": [3000, 3100, 2950, 3050, 0], "product_viewed": [22000, 21500, 23000, 22500, 19800]}, 0.5), [('order_completed', 120, 510.0), ('search_performed', 0, 3025.0)])],
  ("Means and checks in loops.", "O(e · d)", "O(e)"),
  ("A DataFrame with one column per event.", "O(e · d)", "O(e · d)"),
  viz=(({"x": [10, 10, 1]}, 0.5)))


@B
def tracking_alerts(counts, ratio):
    out = []
    for name in sorted(counts):
        vals = counts[name]
        mean = sum(vals[:-1]) / (len(vals) - 1)
        if vals[-1] == 0 or vals[-1] < ratio * mean:
            out.append((name, vals[-1], round(mean, 1)))
    return out


@O
def tracking_alerts(counts, ratio):
    df = pd.DataFrame(counts)
    mean, today = df.iloc[:-1].mean(), df.iloc[-1]
    bad = sorted(df.columns[(today == 0) | (today < ratio * mean)])
    return [(n, int(today[n]), round(float(mean[n]), 1)) for n in bad]
