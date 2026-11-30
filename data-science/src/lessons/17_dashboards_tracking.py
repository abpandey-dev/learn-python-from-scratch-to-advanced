from lib import *
import numpy as np
import matplotlib.pyplot as plt

LESSON("Basics", "What makes a good dashboard", """
<p>A dashboard answers a few recurring questions at a glance. Good ones:</p>
<ul>
<li>Start with <b>KPI cards</b>: the number, the change vs the comparison period, and whether that change is good (a falling cost is good).</li>
<li>Put the most important view top-left; group related charts; use consistent colours (one colour per series everywhere).</li>
<li>Add context: targets, last year, RAG thresholds, annotations for launches and incidents.</li>
<li>Let people <b>filter</b> and <b>drill down</b> (region → city → store) instead of building ten near-identical pages.</li>
<li>Show the data's freshness and definitions; a number people don't trust is worse than none.</li>
</ul>
""", practice=["KPI Cards With Deltas", "Red, Amber, Green", "Apply Dashboard Filters", "Drill Down a Hierarchy"])


@LD
def waterfall_picture():
    labels = ["Last month", "New", "Price", "Churn", "Refunds", "Total"]
    bottoms = [0, 1000, 1250, 1150, 1110, 0]
    heights = [1000, 250, 80, 180, 40, 1110]
    colors = ["C7", "C2", "C2", "C3", "C3", "C0"]
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.bar(labels, heights, bottom=bottoms, color=colors)
    ax.set_title("A waterfall explains how we got from 1000 to 1110")
    fig.tight_layout()


LESSON("Core", "Choosing and preparing charts", """
<table>
<tr><th>Question</th><th>Chart</th></tr>
<tr><td>How did it change over time?</td><td>line (resampled to a sensible grain: day, week, month)</td></tr>
<tr><td>Which is biggest?</td><td>sorted bar chart</td></tr>
<tr><td>What's the mix?</td><td>100% stacked bar (donut only for 2–3 parts)</td></tr>
<tr><td>How is it spread?</td><td>histogram or box plot</td></tr>
<tr><td>Do two things move together?</td><td>scatter</td></tr>
<tr><td>Where?</td><td>map — normalised per capita, not raw counts</td></tr>
<tr><td>Why did it change?</td><td>waterfall</td></tr>
</table>
<p>Compare series of different sizes by indexing each to 100; put tiny trend lines (sparklines) in tables.</p>
""", practice=["Choose the Right Chart", "Resample Daily Data to Weeks", "Data for a 100% Stacked Bar", "Normalise a Map Per Capita", "Index Series to 100", "Sparkline Highlights", "Waterfall Chart Steps"])


LESSON("Core", "Building dashboards in Python and BI tools", """
<p>In Python, <b>Plotly</b> makes interactive charts and <b>Streamlit</b> (or Dash) turns a script into a web app with filters; cache queries so each click doesn't hit the database. BI tools — <b>Tableau</b>, <b>Power BI</b>, Looker, Metabase — connect to a warehouse and let analysts build the same views by drag and drop, with calculated fields (Power BI's DAX, Tableau's LOD expressions) doing what pandas does here.</p>
<pre><code class="py">import streamlit as st, plotly.express as px, pandas as pd

@st.cache_data(ttl=600)
def load(): return pd.read_parquet("sales.parquet")

df = load()
cities = st.sidebar.multiselect("City", sorted(df.city.unique()))
if cities: df = df[df.city.isin(cities)]
st.metric("Revenue", f"₹{df.amount.sum():,.0f}")
st.plotly_chart(px.line(df.groupby("day").amount.sum().reset_index(), x="day", y="amount"))
# run with:  streamlit run app.py
</code></pre>
""", practice=["KPI Cards With Deltas", "Apply Dashboard Filters"])


LESSON("Advanced", "Product event tracking", """
<p>Product analytics runs on <b>events</b> — 'order_completed' with properties like order_id and revenue — sent by apps to tools such as Segment, Amplitude, Mixpanel or GA4, or straight to the warehouse. Most analytics bugs start here, so teams keep a <b>tracking plan</b>:</p>
<ul>
<li>Consistent names (object_action, past tense, snake_case) and typed, required properties.</li>
<li>Validation at ingestion; de-duplication on event_id because clients retry.</li>
<li><b>Identity stitching</b>: link a device's anonymous events to the user once they log in.</li>
<li>Monitoring: alert when an event's volume collapses — usually a broken release, not users.</li>
</ul>
""", practice=["Validate Events Against a Tracking Plan", "Event Naming Conventions", "De-duplicate Retried Events", "Stitch Anonymous and Logged-In Users", "Tracking-Health Alerts"])


LESSON("Advanced", "Acquisition, activation and growth loops", """
<ul>
<li><b>UTM parameters</b> (utm_source, utm_medium, utm_campaign) tag links so visits can be grouped into channels.</li>
<li><b>Attribution</b> decides which channels get credit for a conversion: first-touch, last-touch, linear, time-decay, or data-driven models. Each tells a different story; incrementality tests are the real answer.</li>
<li><b>Activation</b>: find the early behaviour that predicts retention (an 'aha moment' like 7 friends in 10 days), then design onboarding to reach it — and confirm with an experiment.</li>
<li><b>Growth loops</b>: users bring more users (referrals, sharing, content). The k-factor = invites × conversion; above 1 the loop grows on its own.</li>
</ul>
""", practice=["UTM Parameters and Channel Grouping", "Attribution Models", "Find the Activation 'Aha' Threshold", "A Viral Growth Loop"])
