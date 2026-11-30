from lib import *

THEORY("The scraping toolbox", """
<table>
<tr><th>Tool</th><th>Use it for</th></tr>
<tr><td><code>requests</code> / <code>httpx</code></td><td>fetching pages and JSON APIs</td></tr>
<tr><td>BeautifulSoup, lxml</td><td>parsing HTML with CSS selectors or XPath</td></tr>
<tr><td><code>pd.read_html</code></td><td>tables straight into DataFrames</td></tr>
<tr><td>Playwright / Selenium</td><td>pages that need JavaScript, clicks or logins</td></tr>
<tr><td>Scrapy</td><td>large crawls with queues, throttling and pipelines</td></tr>
<tr><td><code>urllib.robotparser</code></td><td>checking robots.txt</td></tr>
</table>
""")

FAQ("Is web scraping legal?", "<p>It depends on the site's terms, the country, and what you collect. Public, non-personal data collected politely is usually lower risk; logging in, bypassing protections, ignoring robots.txt or collecting personal data raises legal and ethical issues. Prefer official APIs.</p>")
FAQ("Why not parse HTML with regular expressions?", "<p>HTML is nested and irregular (attribute order, quoting, optional closing tags), so regexes break easily. A parser builds the document tree and handles those cases.</p>")
FAQ("How do you scrape a page that loads data with JavaScript?", "<p>First check the browser's Network tab for the JSON request the page makes and call it directly. Otherwise render the page with Playwright and read the DOM after it loads.</p>")
FAQ("How do you avoid being blocked?", "<p>Behave like a good citizen: obey robots.txt, rate-limit, cache, back off on 429s, and identify yourself. Don't try to evade blocks — ask for API access instead.</p>")
FAQ("How do you keep a scraper reliable over time?", "<p>Prefer stable hooks (JSON-LD, APIs, data attributes) over visual classes, validate the data you extract, monitor for missing fields, and alert when a page's structure changes.</p>")
