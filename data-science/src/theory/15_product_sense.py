from lib import *

THEORY("Metric types", """
<table>
<tr><th>Type</th><th>Purpose</th><th>Examples</th></tr>
<tr><td>North star</td><td>the value users get, tied to long-term growth</td><td>nights booked, weekly active learners, orders delivered on time</td></tr>
<tr><td>Driver / input</td><td>levers teams can move</td><td>conversion rate, search success, time to first value</td></tr>
<tr><td>Guardrail</td><td>must not get worse</td><td>latency, crash rate, unsubscribes, support tickets</td></tr>
<tr><td>Diagnostic</td><td>explain why something moved</td><td>funnel steps, segment splits, cohort curves</td></tr>
</table>
""")

FAQ("Revenue dropped 10% yesterday. How do you investigate?", "<p>Confirm the number and definition, check for tracking or pipeline issues and recent releases, compare with seasonality (same day last week and last year), decompose revenue into traffic × conversion × order value, segment by platform, country, channel and new vs returning users, then rank hypotheses and say what data would confirm each.</p>")
FAQ("How would you measure the success of a new feature?", "<p>Define the user problem it solves, pick a primary metric tied to that value, add adoption and engagement metrics for the feature itself, guardrails for the rest of the product, and check for cannibalisation and novelty effects in an A/B test.</p>")
FAQ("What makes a good metric?", "<p>It reflects real user or business value, is sensitive enough to move with changes, is hard to game, is simple to explain, and is defined precisely (which users, which events, which time window).</p>")
FAQ("What's the difference between a north-star and a guardrail metric?", "<p>The north star is what you're trying to grow; guardrails are what you refuse to sacrifice while growing it, like latency or customer complaints.</p>")
FAQ("Why can overall conversion fall when every segment improves?", "<p>Mix shift: traffic moved towards segments that convert less. Always look at both segment rates and segment shares.</p>")
FAQ("When should you not trust an A/B test result?", "<p>Sample ratio mismatch, too-short tests (weekly cycles, novelty), peeking without correction, network effects between users, many metrics tested without correction, or a result that contradicts guardrails.</p>")
