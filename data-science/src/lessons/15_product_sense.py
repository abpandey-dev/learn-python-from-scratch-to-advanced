from lib import *
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

LESSON("Basics", "How a metric case interview works", """
<p>Product analytics interviews give you a vague business question — "revenue fell 8% last week, what happened?", "how would you measure the success of Reels?", "should we launch this?" — and watch how you think. There's no single right answer; a <b>structure</b> wins.</p>
<ol>
<li><b>Clarify</b>: the exact metric definition, the size and timing of the change, sudden or gradual.</li>
<li><b>Rule out data problems</b> first: tracking changes, a new app version, pipeline delays.</li>
<li><b>Internal vs external</b>: your launches, pricing, marketing vs seasonality, holidays, competitors, outages.</li>
<li><b>Decompose</b> the metric into drivers and <b>segment</b> it (platform, country, new vs returning, channel).</li>
<li><b>Prioritise</b> hypotheses, say what data would confirm each, and <b>recommend</b> an action.</li>
</ol>
""", practice=["Is the Drop Global or Local?", "Find the Broken App Version", "Adjust a Drop for Seasonality"])


LESSON("Core", "Decompose and segment", """
<p>Most business metrics are products: revenue = visitors × conversion × average order value; DAU = new users + returning users; GMV = orders × basket size. When the total moves, ask which factor moved.</p>
<ul>
<li><b>Driver decomposition</b>: the log method splits a change among multiplied factors so the parts add up exactly.</li>
<li><b>Segment contribution</b>: which slice explains most of the drop? A segment can be small but responsible for most of the change.</li>
<li><b>Mix shift</b>: the total can fall while every segment improves, if traffic moves towards a weaker segment (Simpson's paradox again). Separate rate effects from mix effects.</li>
</ul>
""", practice=["Decompose a Revenue Change", "Find the Segment Behind a Drop", "Mix Shift or Rate Change?"])


@LD
def mix_shift_picture():
    segs = ["desktop", "mobile"]
    share0, share1 = np.array([0.6, 0.4]), np.array([0.3, 0.7])
    rate0, rate1 = np.array([5.0, 1.0]), np.array([5.2, 1.2])
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.8))
    x = np.arange(2)
    axes[0].bar(x - 0.2, rate0, 0.4, label="before"); axes[0].bar(x + 0.2, rate1, 0.4, label="after")
    axes[0].set_xticks(x, segs); axes[0].set_title("Conversion % rose in every segment"); axes[0].legend(fontsize=8)
    axes[1].bar(["before", "after"], [share0 @ rate0, share1 @ rate1], color=["C0", "C1"])
    axes[1].set_title("…but the overall rate fell")
    fig.tight_layout()


LESSON("Core", "Choosing and guarding metrics", """
<p>A good success metric is tied to user value, moves when the product improves, and is hard to game. Pair it with:</p>
<ul>
<li><b>Guardrail metrics</b> that must not get worse (latency, crashes, unsubscribes, revenue).</li>
<li><b>Counter-metrics</b> against gaming: clicks with conversion, time spent with satisfaction.</li>
<li>Exact <b>definitions</b>: "active" as any event vs a meaningful action can tell opposite stories.</li>
<li>The right <b>aggregation</b>: overall ratio (sum/sum) vs per-user average; median or trimmed mean when a few heavy users dominate.</li>
</ul>
<p><b>Goodhart's law</b>: when a measure becomes a target, it stops being a good measure — clickbait wins CTR and loses revenue.</p>
""", practice=["How the Definition Changes the Metric", "Clicks vs Downstream Value", "Ratio of Averages vs Average of Ratios", "Heavy Users Skew the Average", "Which Metric Leads?"])


LESSON("Advanced", "Launch decisions", """
<p>Experiments rarely give a clean yes. Decide with a pre-agreed rule: ship if the primary metric's interval is above zero and no guardrail breaks; don't ship if a guardrail breaks or the effect is clearly negative; otherwise keep testing or ship behind a flag for learning.</p>
<ul>
<li><b>Novelty and primacy effects</b>: users react to change itself; check whether the lift fades over the test.</li>
<li><b>Cannibalisation</b>: a new surface may only move engagement around; measure the whole product, not just the feature.</li>
<li><b>Network effects</b> (marketplaces, social): users influence each other, so user-level randomisation can be biased — use cluster or switchback tests.</li>
</ul>
""", practice=["Launch Decision With Guardrails", "Novelty Effect Check", "Cannibalisation: Net Lift", "Marketplace Balance"])


LESSON("Advanced", "Business sense: pricing, payback, sizing and priorities", """
<ul>
<li><b>Price elasticity</b>: if |elasticity| &gt; 1, a price rise loses more volume than it gains per unit, so revenue falls.</li>
<li><b>Unit economics</b>: CAC payback = months of gross profit (with churn) to earn back acquisition cost; LTV ÷ CAC above ~3 is the usual bar.</li>
<li><b>Market sizing</b>: segments × adoption × frequency × price, with every assumption stated.</li>
<li><b>Prioritisation</b>: RICE (reach × impact × confidence ÷ effort) makes trade-offs explicit.</li>
<li><b>Goals</b>: weekly growth compounds; know the rate a target needs before promising it.</li>
</ul>
""", practice=["Price Elasticity", "CAC Payback Period", "Size the Market", "Prioritise With RICE", "Can We Hit the Target?"])
