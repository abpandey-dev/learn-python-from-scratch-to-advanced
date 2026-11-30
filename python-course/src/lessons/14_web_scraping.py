from lib import *

LESSON("Basics", "How a web page reaches your code", """
<p>When you open a page, your browser sends an HTTP request and gets back <b>HTML</b>: text with tags like &lt;a href="…"&gt; for links, &lt;table&gt; for tables and &lt;span class="price"&gt; for styled pieces. Scraping means fetching that HTML from Python and pulling out the parts you need.</p>
<pre><code class="py">import requests
from bs4 import BeautifulSoup

r = requests.get("https://books.toscrape.com/", timeout=10)
soup = BeautifulSoup(r.text, "html.parser")
for book in soup.select("article.product_pod"):
    title = book.h3.a["title"]
    price = book.select_one("p.price_color").get_text(strip=True)
    print(title, price)
</code></pre>
<p>Never parse HTML with clever regular expressions in real code — use a parser. Regexes break on unusual quoting, nesting and attributes; the brute-force answers below show exactly why.</p>
""", practice=["Extract Every Link", "Text of Elements With a Class", "Scrape an HTML Table", "Read the Meta Tags"])


LESSON("Core", "URLs, structured data and cleaning", """
<ul>
<li>Links are often relative: resolve them with <code>urljoin(page_url, href)</code>.</li>
<li>The same page can have many URLs: canonicalise (lower-case host, drop #fragments and tracking parameters, sort the query) before storing or de-duplicating.</li>
<li>Look for structured data first: many shops embed <b>JSON-LD</b> (schema.org Product, Offer) for search engines, and many sites load data from a JSON API you can see in the browser's Network tab — far more reliable than scraping the visual HTML.</li>
<li>Clean text with <code>html.unescape</code>, strip leftover tags, collapse whitespace, and parse numbers carefully (currency symbols, thousands separators).</li>
</ul>
""", practice=["Make Links Absolute", "Canonicalise URLs", "Read JSON-LD Structured Data", "Clean Scraped Text", "Parse Prices From Text", "Read a Form's Fields"])


LESSON("Core", "Crawling responsibly", """
<p>A <b>crawler</b> follows links from page to page. Do it politely:</p>
<ol>
<li>Prefer an official API; read the site's terms of service.</li>
<li>Obey <b>robots.txt</b> (<code>urllib.robotparser</code>) and identify yourself with a User-Agent that includes contact details.</li>
<li>Rate-limit per domain, retry with backoff on 429/5xx, cache pages, and stay within a depth or page limit.</li>
<li>Use the sitemap.xml to find pages instead of crawling everything.</li>
<li>Don't collect personal data you don't need; respect copyright and privacy law.</li>
</ol>
<pre><code class="py">import time, requests
session = requests.Session()
session.headers["User-Agent"] = "price-research-bot/1.0 (me@example.com)"
for url in urls:
    r = session.get(url, timeout=10)
    if r.status_code == 429:
        time.sleep(int(r.headers.get("Retry-After", 30)))
    time.sleep(1.0)                  # at most one request per second
</code></pre>
<p>For JavaScript-rendered pages, use Playwright to drive a real browser; for large crawls, Scrapy handles queues, throttling and pipelines.</p>
""", practice=["May I Crawl This? (robots.txt)", "Crawl a Site Breadth-First", "Follow 'Next' Pagination", "A Polite Crawl Schedule", "Read a Sitemap", "Detect Page Changes"])


LESSON("Advanced", "Automating everyday tasks", """
<p>The same skills automate boring work: renaming hundreds of files, sorting a downloads folder, turning logs into a morning summary, exporting results as CSV or Excel, and running it all on a schedule (cron, Task Scheduler, GitHub Actions).</p>
<pre><code class="py">from pathlib import Path
import shutil, pandas as pd

for f in Path("~/Downloads").expanduser().iterdir():
    if f.suffix.lower() in {".jpg", ".png"}:
        shutil.move(f, Path("~/Pictures").expanduser() / f.name)

pd.DataFrame(rows).to_excel("report.xlsx", index=False)      # needs openpyxl
</code></pre>
<p>Make scripts safe: do a dry run that prints what would change, never overwrite on name collisions, and log what you did.</p>
""", practice=["Save Rows as CSV", "Rename Files in Bulk", "Organise Downloads by Type", "Summarise a Log File"])
