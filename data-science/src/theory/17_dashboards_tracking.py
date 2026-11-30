from lib import *

THEORY("Dashboard and tracking tools", """
<table>
<tr><th>Need</th><th>Tools</th></tr>
<tr><td>Interactive charts in Python</td><td>Plotly, Altair, Bokeh</td></tr>
<tr><td>Dashboard apps in Python</td><td>Streamlit, Dash, Panel</td></tr>
<tr><td>Business intelligence</td><td>Tableau, Power BI, Looker, Metabase, Superset</td></tr>
<tr><td>Event collection</td><td>Segment, RudderStack, Snowplow, GA4</td></tr>
<tr><td>Product analytics</td><td>Amplitude, Mixpanel, PostHog</td></tr>
</table>
""")

FAQ("How do you design a dashboard for executives?", "<p>Ask what decisions it supports, show 3–6 KPIs with comparisons and targets at the top, then trends and the main breakdowns. Keep definitions consistent, show data freshness, and avoid clutter; detail goes in drill-downs.</p>")
FAQ("Why normalise data on maps?", "<p>Raw counts mostly reflect population, so big states always look worst. Rates per capita (or per user, per order) show where something is actually more common.</p>")
FAQ("What is a tracking plan?", "<p>A shared spec of every event: its name, when it fires, required properties and types, and owners. It keeps product data consistent across platforms and lets you validate events automatically.</p>")
FAQ("First-touch vs last-touch attribution?", "<p>First-touch credits the channel that introduced the customer (good for awareness); last-touch credits the final one (good for conversion). Both are simplifications; multi-touch and incrementality experiments give a fuller picture.</p>")
FAQ("What is identity stitching?", "<p>Linking events from anonymous devices or sessions to a known user once they sign in, so pre-login behaviour (ads clicked, pages viewed) counts towards the same person.</p>")
FAQ("How do you know a metric drop is a tracking bug?", "<p>It's sudden, often exactly at a release, limited to one platform, app version or event, while related metrics (revenue in the payment system, server logs) are unchanged.</p>")
