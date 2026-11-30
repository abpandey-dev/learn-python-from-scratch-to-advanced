from lib import *
import re
import csv
import io
import json
import html
import hashlib
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode
from urllib import robotparser
import xml.etree.ElementTree as ET
from collections import deque

TOPIC(
    id="web-scraping", title="Web Scraping & Automation", glyph="🕷",
    blurb="Collect data from web pages and automate the boring parts: extract links, text, tables, meta tags and JSON-LD from HTML; make URLs absolute and canonical; clean text and prices; respect robots.txt; crawl politely with depth limits and pagination; read sitemaps; detect changes; then write CSVs, rename and organise files, and summarise logs.",
    theory="""
<h3>Cheat sheet</h3>
<pre><code class="py">import requests
from bs4 import BeautifulSoup

r = requests.get(url, headers={"User-Agent": "my-research-bot/1.0 (contact@example.com)"}, timeout=10)
r.raise_for_status()
soup = BeautifulSoup(r.text, "html.parser")
soup.title.string
[a["href"] for a in soup.select("a[href]")]
soup.select_one("span.price").get_text(strip=True)
pd.read_html(r.text)[0]                      # every &lt;table&gt; as a DataFrame</code></pre>
<p><b>Scrape responsibly</b>: prefer an official API, read the site's terms, obey robots.txt, identify yourself, rate-limit, cache, and never collect personal data you don't need. JavaScript-heavy sites may need Playwright; many expose the data as JSON you can call directly.</p>
<p>The questions use Python's standard library (<code>html.parser</code>, <code>urllib</code>, <code>csv</code>, <code>xml</code>) on HTML given as text, so they run anywhere — the same ideas map directly onto BeautifulSoup and requests.</p>
""")


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for k, v in attrs:
                if k == "href" and v:
                    self.links.append(v)


class ClassText(HTMLParser):
    def __init__(self, cls):
        super().__init__()
        self.cls, self.depth, self.buf, self.out = cls, 0, [], []

    def handle_starttag(self, tag, attrs):
        if self.depth:
            self.depth += 1
        elif self.cls in (dict(attrs).get("class") or "").split():
            self.depth, self.buf = 1, []

    def handle_endtag(self, tag):
        if self.depth:
            self.depth -= 1
            if self.depth == 0:
                self.out.append(" ".join("".join(self.buf).split()))

    def handle_data(self, data):
        if self.depth:
            self.buf.append(data)


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.row, self.cell = [], None, None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th"):
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


# 1 ---------------------------------------------------------------
Q(None, "Extract Every Link", "Easy", "The href of each <a> tag",
  "Given a page's HTML as text, return the href of every &lt;a&gt; tag in order (skip tags without an href).",
  [(('<html><body><a href="/home">Home</a> <p>See <a class="x" href="https://example.com/docs">docs</a></p><a name="top">Top</a><a href=\'/contact\'>Contact</a></body></html>',), ['/home', 'https://example.com/docs', '/contact'])],
  ("A regular expression over the text — fragile: breaks on unusual quoting or attributes.", "O(n)", "O(links)"),
  ("A real HTML parser (<code>html.parser.HTMLParser</code>; BeautifulSoup in practice).", "O(n)", "O(links)"),
  viz=(('<a href="/a">A</a><a href="/b">B</a>',)))


@B
def extract_links(page):
    out = []
    for tag in re.findall(r"<a\b[^>]*>", page):
        m = re.search(r"""href\s*=\s*["']([^"']+)["']""", tag)
        if m:
            out.append(m.group(1))
    return out


@O
def extract_links(page):
    p = LinkParser()
    p.feed(page)
    return p.links


# 2 ---------------------------------------------------------------
Q(None, "Make Links Absolute", "Easy", "Resolve relative URLs",
  "Links on a page are often relative ('/about', 'page2.html', '../img.png'). Resolve each against the page's URL and return the absolute URLs without duplicates, in first-seen order.",
  [(("https://shop.example.com/catalog/shoes/index.html", ["/about", "page2.html", "../bags/", "https://other.org/x", "page2.html", "#reviews", "?sort=price"]), ['https://shop.example.com/about', 'https://shop.example.com/catalog/shoes/page2.html', 'https://shop.example.com/catalog/bags/', 'https://other.org/x', 'https://shop.example.com/catalog/shoes/index.html#reviews', 'https://shop.example.com/catalog/shoes/index.html?sort=price'])],
  ("Handle the cases by hand: absolute, root-relative, relative with ../.", "O(n · L)", "O(n)"),
  ("<code>urllib.parse.urljoin</code> handles every case by the standard.", "O(n · L)", "O(n)"),
  viz=(("https://a.com/x/y.html", ["z.html", "/w"])))


@B
def absolute_links(base, links):
    scheme_host = base.split("/", 3)
    root = scheme_host[0] + "//" + scheme_host[2]
    path = "/" + (scheme_host[3] if len(scheme_host) > 3 else "")
    folder = path.rsplit("/", 1)[0] + "/"
    out = []
    for l in links:
        if l.startswith("http://") or l.startswith("https://"):
            u = l
        elif l.startswith("/"):
            u = root + l
        elif l.startswith("#") or l.startswith("?"):
            u = root + path.split("?")[0].split("#")[0] + l
        else:
            parts = (folder + l).split("/")
            stack = []
            for p in parts:
                if p == "..":
                    if len(stack) > 1:
                        stack.pop()
                elif p != ".":
                    stack.append(p)
            u = root + "/".join(stack)
        if u not in out:
            out.append(u)
    return out


@O
def absolute_links(base, links):
    return list(dict.fromkeys(urljoin(base, l) for l in links))


# 3 ---------------------------------------------------------------
Q(None, "Canonicalise URLs", "Medium", "One page, one URL",
  "Different URLs can mean the same page. Canonicalise: lower-case the scheme and host, drop default ports (:80, :443), drop the #fragment, remove utm_* tracking parameters, sort the remaining query parameters, and strip a trailing slash from non-root paths. Return the unique canonical URLs in first-seen order.",
  [((["HTTPS://Shop.Example.com:443/Shoes/?utm_source=mail&size=9&color=red#top", "https://shop.example.com/Shoes?color=red&size=9", "http://shop.example.com:80/", "https://shop.example.com/Shoes?size=10"],), ['https://shop.example.com/Shoes?color=red&size=9', 'http://shop.example.com/', 'https://shop.example.com/Shoes?size=10'])],
  ("String splitting by hand at :// / ? and #.", "O(n · L log L)", "O(n)"),
  ("<code>urlsplit</code>, <code>parse_qsl</code>, <code>urlencode</code>, <code>urlunsplit</code>.", "O(n · L log L)", "O(n)"),
  viz=((["HTTP://A.com/x/#y", "http://a.com/x"],)))


@B
def canonical_urls(urls):
    out = []
    for u in urls:
        u = u.split("#", 1)[0]
        scheme, rest = u.split("://", 1)
        scheme = scheme.lower()
        host, _, path = rest.partition("/")
        path = "/" + path
        path, _, query = path.partition("?")
        host = host.lower()
        if (scheme == "http" and host.endswith(":80")) or (scheme == "https" and host.endswith(":443")):
            host = host.rsplit(":", 1)[0]
        params = sorted(p for p in query.split("&") if p and not p.startswith("utm_"))
        if len(path) > 1 and path.endswith("/"):
            path = path[:-1]
        c = f"{scheme}://{host}{path}" + ("?" + "&".join(params) if params else "")
        if c not in out:
            out.append(c)
    return out


@O
def canonical_urls(urls):
    seen = {}
    for u in urls:
        s = urlsplit(u)
        host = (s.hostname or "") + (f":{s.port}" if s.port and s.port not in (80, 443) else "")
        path = s.path.rstrip("/") if len(s.path) > 1 else (s.path or "/")
        q = urlencode(sorted((k, v) for k, v in parse_qsl(s.query) if not k.startswith("utm_")))
        seen.setdefault(urlunsplit((s.scheme.lower(), host, path, q, "")), None)
    return list(seen)


# 4 ---------------------------------------------------------------
Q(None, "Text of Elements With a Class", "Medium", "Like soup.select('.price')",
  "Return the text inside every element whose class list contains <code>cls</code> (including text in nested tags), with whitespace collapsed.",
  [(('<div class="card"><h2 class="title">Trail Runner</h2><span class="price sale">₹ <b>2,499</b></span></div><div class="card"><h2 class="title">City  Walker</h2><span class="price">₹1,999</span></div>', "price"), ['₹ 2,499', '₹1,999']),
   (('<div class="card"><h2 class="title">Trail Runner</h2><span class="price sale">₹ <b>2,499</b></span></div><div class="card"><h2 class="title">City  Walker</h2><span class="price">₹1,999</span></div>', "title"), ['Trail Runner', 'City Walker'])],
  ("Regex for the opening tag, then count nested tags to find its end.", "O(n)", "O(n)"),
  ("An <code>HTMLParser</code> that tracks nesting depth inside matching elements.", "O(n)", "O(n)"),
  viz=(('<p class="a">x <i>y</i></p>', "a")))


@B
def class_text(page, cls):
    out = []
    for m in re.finditer(r"<(\w+)([^>]*)>", page):
        cm = re.search(r'class\s*=\s*["\']([^"\']*)["\']', m.group(2))
        if not cm or cls not in cm.group(1).split():
            continue
        depth, i = 1, m.end()
        for t in re.finditer(r"<(/?)(\w+)[^>]*>", page[m.end():]):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                inner = page[m.end():m.end() + t.start()]
                out.append(" ".join(re.sub(r"<[^>]+>", "", inner).split()))
                break
    return out


@O
def class_text(page, cls):
    p = ClassText(cls)
    p.feed(page)
    return p.out


# 5 ---------------------------------------------------------------
Q(None, "Scrape an HTML Table", "Medium", "Rows and cells",
  "Turn the first HTML table into a list of rows, each a list of cell texts (from th or td), whitespace collapsed. In pandas, <code>pd.read_html</code> does this in one line.",
  [(("<table><tr><th>City</th><th>Temp</th></tr><tr><td>Pune</td><td> 31 </td></tr><tr><td>Delhi <small>(IGI)</small></td><td>38</td></tr></table>",), [['City', 'Temp'], ['Pune', '31'], ['Delhi (IGI)', '38']])],
  ("Regex for &lt;tr&gt; blocks, then for cells inside each.", "O(n)", "O(n)"),
  ("An <code>HTMLParser</code> that opens a row on &lt;tr&gt; and a cell on &lt;td&gt;/&lt;th&gt;.", "O(n)", "O(n)"),
  viz=(("<table><tr><td>a</td><td>b</td></tr></table>",)))


@B
def scrape_table(page):
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        cells = re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S)
        rows.append([" ".join(re.sub(r"<[^>]+>", "", c).split()) for c in cells])
    return rows


@O
def scrape_table(page):
    p = TableParser()
    p.feed(page)
    return p.rows


# 6 ---------------------------------------------------------------
Q(None, "Read the Meta Tags", "Easy", "Title, description and Open Graph",
  "Return a dict with the page title and every &lt;meta&gt; tag's content keyed by its name or property (e.g. 'description', 'og:title').",
  [(('<head><title>Trail Runner – Shoes</title><meta name="description" content="Light trail shoe."><meta property="og:title" content="Trail Runner"><meta property="og:price:amount" content="2499"><meta charset="utf-8"></head>',), {'title': 'Trail Runner – Shoes', 'description': 'Light trail shoe.', 'og:title': 'Trail Runner', 'og:price:amount': '2499'})],
  ("Regex for &lt;title&gt; and each &lt;meta&gt;.", "O(n)", "O(m)"),
  ("An <code>HTMLParser</code> collecting meta attributes and the title text.", "O(n)", "O(m)"),
  viz=(('<title>T</title><meta name="a" content="b">',)))


@B
def meta_tags(page):
    out = {}
    t = re.search(r"<title>(.*?)</title>", page, re.S)
    if t:
        out["title"] = t.group(1).strip()
    for m in re.findall(r"<meta\b[^>]*>", page):
        key = re.search(r'(?:name|property)\s*=\s*"([^"]+)"', m)
        val = re.search(r'content\s*=\s*"([^"]*)"', m)
        if key and val:
            out[key.group(1)] = val.group(1)
    return out


@O
def meta_tags(page):
    class Meta(HTMLParser):
        def __init__(self):
            super().__init__()
            self.out, self.in_title = {}, False

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            self.in_title = tag == "title"
            key = a.get("name") or a.get("property")
            if tag == "meta" and key and "content" in a:
                self.out[key] = a["content"]

        def handle_endtag(self, tag):
            self.in_title = False

        def handle_data(self, data):
            if self.in_title:
                self.out["title"] = data.strip()
    p = Meta()
    p.feed(page)
    return p.out


# 7 ---------------------------------------------------------------
Q(None, "Read JSON-LD Structured Data", "Medium", "The data shops publish for search engines",
  "Many product pages embed &lt;script type=\"application/ld+json\"&gt; with clean data. Find the Product block and return its name, price (as a float), currency and availability (the last part of the URL).",
  [(('<html><script type="application/ld+json">{"@type": "BreadcrumbList", "itemListElement": []}</script><script type="application/ld+json">{"@context": "https://schema.org", "@type": "Product", "name": "Trail Runner", "offers": {"@type": "Offer", "price": "2499.00", "priceCurrency": "INR", "availability": "https://schema.org/InStock"}}</script></html>',), ['Trail Runner', 2499.0, 'INR', 'InStock'])],
  ("Find each script block with string searches and parse it.", "O(n)", "O(n)"),
  ("A regex for the blocks, <code>json.loads</code>, and a filter on @type.", "O(n)", "O(n)"),
  viz=(('<script type="application/ld+json">{"@type": "Product", "name": "X", "offers": {"price": "1", "priceCurrency": "USD", "availability": "a/B"}}</script>',)))


@B
def json_ld_product(page):
    start = 0
    marker = '<script type="application/ld+json">'
    while True:
        i = page.find(marker, start)
        if i < 0:
            return None
        j = page.find("</script>", i)
        data = json.loads(page[i + len(marker):j])
        if data.get("@type") == "Product":
            o = data["offers"]
            return [data["name"], float(o["price"]), o["priceCurrency"], o["availability"].rsplit("/", 1)[-1]]
        start = j


@O
def json_ld_product(page):
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        d = json.loads(block)
        if d.get("@type") == "Product":
            o = d["offers"]
            return [d["name"], float(o["price"]), o["priceCurrency"], o["availability"].rsplit("/", 1)[-1]]
    return None


# 8 ---------------------------------------------------------------
Q(None, "Clean Scraped Text", "Easy", "Entities, tags and whitespace",
  "Scraped text is messy: HTML entities (&amp;amp;, &amp;nbsp;, &amp;#8377;), leftover tags, line breaks and runs of spaces. Return each string unescaped, with tags removed and whitespace collapsed to single spaces.",
  [((["  Trail&nbsp;Runner&nbsp;&amp; More\n\t", "<b>Price:</b>&#8377;2,499", "Caf&eacute;   au   lait"],), ['Trail Runner & More', 'Price:₹2,499', 'Café au lait'])],
  ("Replace a few known entities by hand — misses most of them.", "O(n)", "O(n)"),
  ("<code>html.unescape</code>, a tag regex and <code>split()</code>.", "O(n)", "O(n)"),
  viz=((["a&amp;b  c"],)))


@B
def clean_text(items):
    table = {"&nbsp;": " ", "&amp;": "&", "&#8377;": "₹", "&eacute;": "é", "&lt;": "<", "&gt;": ">", "&quot;": '"'}
    out = []
    for s in items:
        for k, v in table.items():
            s = s.replace(k, v)
        s = re.sub(r"<[^>]+>", "", s)
        out.append(" ".join(s.split()))
    return out


@O
def clean_text(items):
    return [" ".join(re.sub(r"<[^>]+>", "", html.unescape(s)).split()) for s in items]


# 9 ---------------------------------------------------------------
Q(None, "Parse Prices From Text", "Easy", "Symbols, commas and words",
  "Prices arrive as '₹2,499.00', 'Rs. 450', '$12', 'USD 1,299.99', 'Free' or 'from €9.5'. Return each as a float (0.0 for 'Free', None if no number).",
  [((["₹2,499.00", "Rs. 450", "$12", "USD 1,299.99", "Free", "from €9.5", "Call for price"],), [2499.0, 450.0, 12.0, 1299.99, 0.0, 9.5, None])],
  ("Keep only digits and dots character by character.", "O(n)", "O(n)"),
  ("One regex for the first number, then remove commas.", "O(n)", "O(n)"),
  viz=((["$3.50", "Free"],)))


@B
def parse_prices(items):
    out = []
    for s in items:
        if s.strip().lower() == "free":
            out.append(0.0)
            continue
        num, started = "", False
        for ch in s:
            if ch.isdigit() or (started and ch in ".,"):
                num += ch
                started = True
            elif started:
                break
        num = num.replace(",", "").rstrip(".")
        out.append(float(num) if num else None)
    return out


@O
def parse_prices(items):
    out = []
    for s in items:
        if s.strip().lower() == "free":
            out.append(0.0)
            continue
        m = re.search(r"\d[\d,]*(?:\.\d+)?", s)
        out.append(float(m.group().replace(",", "")) if m else None)
    return out


# 10 --------------------------------------------------------------
ROBOTS = """User-agent: *
Disallow: /cart
Disallow: /search
Allow: /search/help

User-agent: BadBot
Disallow: /
"""


Q(None, "May I Crawl This? (robots.txt)", "Medium", "Respect the site's rules",
  "Given a robots.txt and a user agent, return whether each path may be fetched: use the group for that agent (or '*'), and the longest matching Allow/Disallow rule wins (Allow wins a tie). Real crawlers must check this first.",
  [((ROBOTS, "my-research-bot", ["/shoes", "/cart/123", "/search?q=x", "/search/help", "/"]), [True, False, False, True, True]), ((ROBOTS, "BadBot", ["/shoes"]), [False])],
  ("Parse the groups by hand and compare prefix lengths.", "O(r · p)", "O(r)"),
  ("Python's <code>urllib.robotparser</code> for the group, plus the longest-match rule.", "O(r · p)", "O(r)"),
  viz=(("User-agent: *\nDisallow: /a\n", "x", ["/a", "/b"])))


@B
def robots_allowed(robots, agent, paths):
    groups, current, agents = {}, None, []
    for line in robots.splitlines():
        line = line.split("#")[0].strip()
        if not line:
            agents = []
            continue
        key, _, val = line.partition(":")
        key, val = key.strip().lower(), val.strip()
        if key == "user-agent":
            agents.append(val)
            for a in agents:
                groups.setdefault(a, [])
        elif key in ("allow", "disallow"):
            for a in agents:
                groups[a].append((key, val))
    rules = groups.get(agent, groups.get("*", []))
    out = []
    for p in paths:
        best = ("allow", "")
        for kind, prefix in rules:
            if prefix and p.startswith(prefix):
                if len(prefix) > len(best[1]) or (len(prefix) == len(best[1]) and kind == "allow"):
                    best = (kind, prefix)
        out.append(best[0] == "allow")
    return out


@O
def robots_allowed(robots, agent, paths):
    rp = robotparser.RobotFileParser()
    rp.parse(robots.splitlines())
    entry = next((e for e in rp.entries if e.applies_to(agent)), rp.default_entry)
    rules = [(r.allowance, r.path) for r in entry.rulelines] if entry else []
    out = []
    for p in paths:
        hits = [(len(path), allow) for allow, path in rules if path and p.startswith(path)]
        out.append(max(hits)[1] if hits else True)
    return out


# 11 --------------------------------------------------------------
Q(None, "Crawl a Site Breadth-First", "Medium", "Depth limits and staying on-site",
  "The 'site' is a dict from URL to the links on that page. Starting at <code>start</code>, crawl breadth-first up to <code>max_depth</code> link hops, only following links on the same host, visiting each URL once. Return the URLs in visit order with their depth.",
  [(({"https://a.com/": ["https://a.com/shoes", "https://a.com/bags", "https://b.com/"], "https://a.com/shoes": ["https://a.com/shoes/trail", "https://a.com/"], "https://a.com/bags": ["https://a.com/bags/tote", "https://a.com/shoes"], "https://a.com/shoes/trail": ["https://a.com/shoes/trail/reviews"], "https://a.com/bags/tote": []}, "https://a.com/", 2), [['https://a.com/', 0], ['https://a.com/shoes', 1], ['https://a.com/bags', 1], ['https://a.com/shoes/trail', 2], ['https://a.com/bags/tote', 2]])],
  ("Re-scan a visited list for every link (slow membership checks).", "O(V² + E)", "O(V)"),
  ("A deque for the frontier and a set for visited URLs.", "O(V + E)", "O(V)"),
  viz=(({"https://x.io/": ["https://x.io/a"], "https://x.io/a": []}, "https://x.io/", 1)))


@B
def crawl(site, start, max_depth):
    host = start.split("/")[2]
    order, queue = [], [[start, 0]]
    while queue:
        url, d = queue.pop(0)
        if any(u == url for u, _ in order):
            continue
        order.append([url, d])
        if d == max_depth:
            continue
        for link in site.get(url, []):
            if link.split("/")[2] == host and not any(u == link for u, _ in order):
                queue.append([link, d + 1])
    return order


@O
def crawl(site, start, max_depth):
    host = urlsplit(start).netloc
    seen, order, q = {start}, [], deque([(start, 0)])
    while q:
        url, d = q.popleft()
        order.append([url, d])
        if d < max_depth:
            for link in site.get(url, []):
                if urlsplit(link).netloc == host and link not in seen:
                    seen.add(link)
                    q.append((link, d + 1))
    return order


# 12 --------------------------------------------------------------
Q(None, "Follow 'Next' Pagination", "Easy", "Until there is no next page",
  "Each page lists items and may have a link with rel=\"next\". Pages are given as a dict from URL to HTML. Starting at the first page, collect the text of every &lt;li class=\"item\"&gt; across pages, stopping when there's no next link (or a page repeats).",
  [(({"/p1": '<ul><li class="item">Tee</li><li class="item">Cap</li></ul><a rel="next" href="/p2">Next</a>', "/p2": '<ul><li class="item">Socks</li></ul><a rel="next" href="/p3">Next</a>', "/p3": '<ul><li class="item">Scarf</li></ul>'}, "/p1"), ['Tee', 'Cap', 'Socks', 'Scarf'])],
  ("Regex the items and the next link page by page.", "O(total HTML)", "O(items)"),
  ("The same loop with a visited set to guard against cycles.", "O(total HTML)", "O(items)"),
  viz=(({"/1": '<li class="item">a</li>'}, "/1")))


@B
def paginate(pages, start):
    items, url, seen = [], start, []
    while url and url in pages and url not in seen:
        seen.append(url)
        page = pages[url]
        items += re.findall(r'<li class="item">(.*?)</li>', page)
        m = re.search(r'<a rel="next" href="([^"]+)"', page)
        url = m.group(1) if m else None
    return items


@O
def paginate(pages, start):
    items, url, seen = [], start, set()
    while url in pages and url not in seen:
        seen.add(url)
        items.extend(re.findall(r'<li class="item">(.*?)</li>', pages[url]))
        m = re.search(r'rel="next" href="([^"]+)"', pages[url])
        url = m.group(1) if m else None
    return items


# 13 --------------------------------------------------------------
Q(None, "A Polite Crawl Schedule", "Medium", "At most one request per domain every d seconds",
  "URLs are queued in order. Requests to the same domain must be at least <code>delay</code> seconds apart; different domains can go at once. Each URL is fetched as early as its domain allows (in queue order per domain). Return the start time of each request and when the crawl finishes (each request takes no time).",
  [((["https://a.com/1", "https://a.com/2", "https://b.com/1", "https://a.com/3", "https://b.com/2", "https://c.com/1"], 2.0), [[0.0, 2.0, 0.0, 4.0, 2.0, 0.0], 4.0])],
  ("Scan earlier requests to the same domain for each URL.", "O(n²)", "O(n)"),
  ("A dictionary of each domain's next allowed time.", "O(n)", "O(domains)"),
  viz=((["https://x.io/a", "https://x.io/b"], 1.0)))


@B
def polite_schedule(urls, delay):
    times = []
    for i, u in enumerate(urls):
        dom = u.split("/")[2]
        prev = [times[j] for j in range(i) if urls[j].split("/")[2] == dom]
        times.append(max(prev) + delay if prev else 0.0)
    return [times, max(times)]


@O
def polite_schedule(urls, delay):
    nxt, times = {}, []
    for u in urls:
        d = urlsplit(u).netloc
        t = nxt.get(d, 0.0)
        times.append(t)
        nxt[d] = t + delay
    return [times, max(times)]


# 14 --------------------------------------------------------------
SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://a.com/shoes</loc><lastmod>2026-11-20</lastmod></url>
  <url><loc>https://a.com/bags</loc><lastmod>2026-10-02</lastmod></url>
  <url><loc>https://a.com/sale</loc><lastmod>2026-11-28</lastmod></url>
  <url><loc>https://a.com/about</loc></url>
</urlset>"""


Q(None, "Read a Sitemap", "Easy", "Find pages changed since a date",
  "A sitemap.xml lists a site's URLs with optional &lt;lastmod&gt; dates. Return the URLs modified on or after <code>since</code> (YYYY-MM-DD), sorted newest first, and the URLs with no date.",
  [((SITEMAP, "2026-11-01"), [['https://a.com/sale', 'https://a.com/shoes'], ['https://a.com/about']])],
  ("Regex the &lt;url&gt; blocks.", "O(n)", "O(u)"),
  ("<code>xml.etree.ElementTree</code> with the sitemap namespace.", "O(n + u log u)", "O(u)"),
  viz=(("<urlset><url><loc>x</loc><lastmod>2026-01-01</lastmod></url></urlset>", "2025-01-01")))


@B
def sitemap_since(xml_text, since):
    recent, undated = [], []
    for block in re.findall(r"<url>(.*?)</url>", xml_text, re.S):
        loc = re.search(r"<loc>(.*?)</loc>", block).group(1)
        lm = re.search(r"<lastmod>(.*?)</lastmod>", block)
        if not lm:
            undated.append(loc)
        elif lm.group(1) >= since:
            recent.append([lm.group(1), loc])
    recent.sort(reverse=True)
    return [[loc for _, loc in recent], undated]


@O
def sitemap_since(xml_text, since):
    root = ET.fromstring(xml_text)
    ns = {"s": root.tag[1:].split("}")[0]} if root.tag.startswith("{") else {}
    find = (lambda e, t: e.find(f"s:{t}", ns)) if ns else (lambda e, t: e.find(t))
    urls = root.findall("s:url", ns) if ns else root.findall("url")
    dated = [(find(u, "lastmod").text, find(u, "loc").text) for u in urls if find(u, "lastmod") is not None]
    undated = [find(u, "loc").text for u in urls if find(u, "lastmod") is None]
    return [[loc for d, loc in sorted(dated, reverse=True) if d >= since], undated]


# 15 --------------------------------------------------------------
Q(None, "Detect Page Changes", "Easy", "Hash yesterday and today",
  "To monitor pages cheaply, store a hash of each page's content. Given yesterday's and today's snapshots (URL → text), return the changed, new and removed URLs, each sorted. Use SHA-256 of the whitespace-normalised text so formatting-only changes don't count.",
  [(({"/a": "Price 100", "/b": "In stock", "/c": "Old page"}, {"/a": "Price  100", "/b": "Out of stock", "/d": "New page"}), [['/b'], ['/d'], ['/c']])],
  ("Compare full texts directly.", "O(total text)", "O(pages)"),
  ("Hashes (what you'd store) and set operations on the keys.", "O(total text)", "O(pages)"),
  viz=(({"/x": "a"}, {"/x": "b"})))


@B
def page_changes(old, new):
    norm = lambda t: " ".join(t.split())
    changed = [u for u in old if u in new and norm(old[u]) != norm(new[u])]
    return [sorted(changed), sorted(u for u in new if u not in old), sorted(u for u in old if u not in new)]


@O
def page_changes(old, new):
    h = lambda t: hashlib.sha256(" ".join(t.split()).encode()).hexdigest()
    ho, hn = {u: h(t) for u, t in old.items()}, {u: h(t) for u, t in new.items()}
    return [sorted(u for u in ho.keys() & hn.keys() if ho[u] != hn[u]), sorted(hn.keys() - ho.keys()), sorted(ho.keys() - hn.keys())]


# 16 --------------------------------------------------------------
Q(None, "Read a Form's Fields", "Medium", "Hidden tokens included",
  "To submit a form programmatically you need every field it sends, including hidden ones like CSRF tokens. Return the form's action, method (default 'get') and a dict of input name → value (empty string if none), plus each &lt;select&gt;'s selected option.",
  [(('<form action="/login" method="POST"><input type="hidden" name="csrf" value="a1b2"><input name="email" type="email"><input type="password" name="password"><select name="lang"><option value="en">English</option><option value="hi" selected>Hindi</option></select><button>Go</button></form>',), ['/login', 'post', {'csrf': 'a1b2', 'email': '', 'password': '', 'lang': 'hi'}])],
  ("Regex the form, inputs and selected option.", "O(n)", "O(fields)"),
  ("An <code>HTMLParser</code> that records attributes as tags open.", "O(n)", "O(fields)"),
  viz=(('<form action="/x"><input name="a" value="1"></form>',)))


@B
def form_fields(page):
    f = re.search(r"<form\b([^>]*)>", page).group(1)
    action = re.search(r'action="([^"]*)"', f).group(1)
    m = re.search(r'method="([^"]*)"', f)
    fields = {}
    for tag in re.findall(r"<input\b[^>]*>", page):
        n = re.search(r'name="([^"]*)"', tag)
        if n:
            v = re.search(r'value="([^"]*)"', tag)
            fields[n.group(1)] = v.group(1) if v else ""
    for name, body in re.findall(r'<select name="([^"]*)">(.*?)</select>', page, re.S):
        sel = re.search(r'<option value="([^"]*)" selected', body) or re.search(r'<option value="([^"]*)"', body)
        fields[name] = sel.group(1)
    return [action, (m.group(1) if m else "get").lower(), fields]


@O
def form_fields(page):
    class Form(HTMLParser):
        def __init__(self):
            super().__init__()
            self.action, self.method, self.fields, self.select, self.first = None, "get", {}, None, {}

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "form":
                self.action, self.method = a.get("action"), (a.get("method") or "get").lower()
            elif tag == "input" and a.get("name"):
                self.fields[a["name"]] = a.get("value") or ""
            elif tag == "select":
                self.select = a.get("name")
            elif tag == "option" and self.select:
                self.first.setdefault(self.select, a.get("value"))
                if "selected" in a:
                    self.fields[self.select] = a.get("value")

        def handle_endtag(self, tag):
            if tag == "select":
                self.fields.setdefault(self.select, self.first.get(self.select))
                self.select = None
    p = Form()
    p.feed(page)
    return [p.action, p.method, p.fields]


# 17 --------------------------------------------------------------
Q(None, "Save Rows as CSV", "Easy", "Quoting done right",
  "Write scraped rows (with a header) as CSV text with Unix line endings. Fields containing commas, quotes or newlines must be quoted, with inner quotes doubled.",
  [((["name", "price", "note"], [["Trail Runner", 2499, "Light, fast"], ['Walker "Pro"', 1999, ""], ["Tote", 899, "line1\nline2"]]), 'name,price,note\nTrail Runner,2499,"Light, fast"\n"Walker ""Pro""",1999,\nTote,899,"line1\nline2"\n')],
  ("Quote fields by hand.", "O(cells)", "O(cells)"),
  ("<code>csv.writer</code> into a <code>StringIO</code>.", "O(cells)", "O(cells)"),
  viz=((["a"], [["x,y"]])))


@B
def to_csv(header, rows):
    def q(v):
        s = str(v)
        if any(c in s for c in ',"\n'):
            s = '"' + s.replace('"', '""') + '"'
        return s
    return "".join(",".join(q(v) for v in r) + "\n" for r in [header] + rows)


@O
def to_csv(header, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


# 18 --------------------------------------------------------------
Q(None, "Rename Files in Bulk", "Medium", "Clean names, no collisions",
  "Make messy file names consistent: lower-case, spaces and dashes become underscores, repeated underscores collapse, keep the extension (lower-cased), and prefix the given date as YYYYMMDD_. If two files end up with the same name, add _2, _3 … before the extension. Return the old → new mapping in input order.",
  [((["Invoice March.PDF", "invoice-march.pdf", "Team  Photo 01.JPG", "notes.txt"], "2026-11-30"), [['Invoice March.PDF', '20261130_invoice_march.pdf'], ['invoice-march.pdf', '20261130_invoice_march_2.pdf'], ['Team  Photo 01.JPG', '20261130_team_photo_01.jpg'], ['notes.txt', '20261130_notes.txt']])],
  ("String replacements step by step; check collisions against the list so far.", "O(n²)", "O(n)"),
  ("A regex for separators and a counter dictionary for collisions.", "O(n)", "O(n)"),
  viz=((["A B.TXT"], "2026-01-01")))


@B
def bulk_rename(names, date):
    prefix = date.replace("-", "") + "_"
    out = []
    for n in names:
        stem, dot, ext = n.rpartition(".")
        stem = stem.lower().replace(" ", "_").replace("-", "_")
        while "__" in stem:
            stem = stem.replace("__", "_")
        base = prefix + stem
        cand, k = base + "." + ext.lower(), 1
        while any(c == cand for _, c in out):
            k += 1
            cand = f"{base}_{k}.{ext.lower()}"
        out.append([n, cand])
    return out


@O
def bulk_rename(names, date):
    prefix, used, out = date.replace("-", "") + "_", {}, []
    for n in names:
        stem, _, ext = n.rpartition(".")
        base = prefix + re.sub(r"[\s\-_]+", "_", stem.lower())
        used[base] = used.get(base, 0) + 1
        out.append([n, f"{base}{'' if used[base] == 1 else '_' + str(used[base])}.{ext.lower()}"])
    return out


# 19 --------------------------------------------------------------
Q(None, "Organise Downloads by Type", "Easy", "Group files into folders",
  "Sort a messy downloads folder: map each file to a folder by extension (Images: jpg, jpeg, png, gif; Documents: pdf, docx, txt, csv, xlsx; Archives: zip, tar, gz; everything else: Other). Return each folder's files sorted, skipping empty folders.",
  [((["report.PDF", "photo.jpg", "data.csv", "setup.exe", "backup.tar.gz", "scan.PNG", "notes", "slides.pptx"],), {'Archives': ['backup.tar.gz'], 'Documents': ['data.csv', 'report.PDF'], 'Images': ['photo.jpg', 'scan.PNG'], 'Other': ['notes', 'setup.exe', 'slides.pptx']})],
  ("An if/elif chain per file.", "O(n log n)", "O(n)"),
  ("A dictionary from extension to folder.", "O(n log n)", "O(n)"),
  viz=((["a.jpg", "b.pdf"],)))


@B
def organise(files):
    out = {}
    for f in files:
        ext = f.rsplit(".", 1)[1].lower() if "." in f else ""
        if ext in ("jpg", "jpeg", "png", "gif"):
            folder = "Images"
        elif ext in ("pdf", "docx", "txt", "csv", "xlsx"):
            folder = "Documents"
        elif ext in ("zip", "tar", "gz"):
            folder = "Archives"
        else:
            folder = "Other"
        out.setdefault(folder, []).append(f)
    return {k: sorted(v) for k, v in sorted(out.items())}


@O
def organise(files):
    kinds = {"Images": "jpg jpeg png gif", "Documents": "pdf docx txt csv xlsx", "Archives": "zip tar gz"}
    folder_of = {e: k for k, v in kinds.items() for e in v.split()}
    out = {}
    for f in files:
        ext = f.rsplit(".", 1)[-1].lower() if "." in f else ""
        out.setdefault(folder_of.get(ext, "Other"), []).append(f)
    return {k: sorted(v) for k, v in sorted(out.items())}


# 20 --------------------------------------------------------------
Q(None, "Summarise a Log File", "Medium", "The morning report, automated",
  "Lines look like '2026-11-30 09:14:02 ERROR payment: card declined'. Return counts per level (sorted by level), the most common ERROR message (component: text; ties: alphabetical) with its count, and the hour with the most errors.",
  [(("2026-11-30 09:14:02 ERROR payment: card declined\n2026-11-30 09:15:40 INFO api: GET /orders 200\n2026-11-30 09:20:11 ERROR payment: card declined\n2026-11-30 10:02:00 WARN db: slow query 1.2s\n2026-11-30 10:05:13 ERROR search: timeout\n2026-11-30 10:30:00 INFO api: GET /health 200\n2026-11-30 09:59:59 ERROR payment: gateway 503",), [{'ERROR': 4, 'INFO': 2, 'WARN': 1}, ['payment: card declined', 2], '09'])],
  ("Split each line by hand and count in dictionaries.", "O(n)", "O(k)"),
  ("A regex per line and <code>collections.Counter</code>.", "O(n)", "O(k)"),
  viz=(("2026-01-01 10:00:00 ERROR a: b",)))


@B
def log_summary(text):
    levels, msgs, hours = {}, {}, {}
    for line in text.splitlines():
        date, time, level, rest = line.split(" ", 3)
        levels[level] = levels.get(level, 0) + 1
        if level == "ERROR":
            msgs[rest] = msgs.get(rest, 0) + 1
            h = time[:2]
            hours[h] = hours.get(h, 0) + 1
    top = min(msgs, key=lambda m: (-msgs[m], m))
    hour = min(hours, key=lambda h: (-hours[h], h))
    return [{k: levels[k] for k in sorted(levels)}, [top, msgs[top]], hour]


@O
def log_summary(text):
    from collections import Counter
    rows = [re.match(r"\S+ (\d\d):\S+ (\w+) (.*)", l).groups() for l in text.splitlines()]
    levels = Counter(r[1] for r in rows)
    errs = Counter(r[2] for r in rows if r[1] == "ERROR")
    hours = Counter(r[0] for r in rows if r[1] == "ERROR")
    top = min(errs, key=lambda m: (-errs[m], m))
    return [dict(sorted(levels.items())), [top, errs[top]], min(hours, key=lambda h: (-hours[h], h))]
