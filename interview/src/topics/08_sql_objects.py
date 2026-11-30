from lib import *
import sqlite3
import json
import statistics

TOPIC(
    id="sql-objects", title="SQL Beyond SELECT: Schema, Views, Triggers & Procedures", glyph="DDL",
    blurb="The database-engineering side of SQL interviews: constraints and foreign keys with cascades, views and materialised views, soft deletes, triggers for audit logs and invariants, user-defined functions and aggregates, stored-procedure style transactions and savepoints, generated columns, composite indexes, normalisation and functional dependencies, JSON columns, isolation levels, partitioning and auto-increment behaviour.",
    theory="""
<h3>Cheat sheet</h3>
<pre><code class="py">CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
  qty INTEGER CHECK (qty > 0),
  total REAL GENERATED ALWAYS AS (qty * price) STORED);
CREATE VIEW active_users AS SELECT * FROM users WHERE deleted_at IS NULL;
CREATE TRIGGER audit AFTER UPDATE OF price ON products
BEGIN INSERT INTO audit VALUES (OLD.id, OLD.price, NEW.price); END;
CREATE INDEX idx_orders ON orders (customer_id, created_at);   -- leftmost prefix rule
-- PostgreSQL / MySQL also have stored procedures and functions:
CREATE PROCEDURE transfer(a INT, b INT, amt NUMERIC) ...         -- not in SQLite</code></pre>
<p>Every question runs on a fresh in-memory SQLite database. SQLite has no stored procedures, so those questions write the same logic as a Python function wrapping a transaction — exactly what a procedure does inside the database.</p>
""")


def fresh_db(script):
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(script)
    return conn


PRODUCTS = """
CREATE TABLE categories (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
INSERT INTO categories VALUES (1, 'shoes'), (2, 'bags');
CREATE TABLE products (
  id INTEGER PRIMARY KEY,
  sku TEXT NOT NULL UNIQUE,
  price REAL NOT NULL CHECK (price > 0),
  category_id INTEGER REFERENCES categories(id));
"""


# 1 ---------------------------------------------------------------
Q(None, "Constraints Catch Bad Rows", "Easy", "Let the database say no",
  "Insert each product (id, sku, price, category_id) into a table with NOT NULL, UNIQUE, CHECK (price &gt; 0) and a foreign key to categories. Return 'ok' or the kind of constraint that rejected it: 'NOT NULL', 'UNIQUE', 'CHECK' or 'FOREIGN KEY'.",
  [(([[1, "TR-1", 2499.0, 1], [2, "TR-1", 1999.0, 1], [3, None, 999.0, 2], [4, "BG-9", -5.0, 2], [5, "BG-7", 899.0, 9], [6, "BG-8", 899.0, 2]],), ['ok', 'UNIQUE', 'NOT NULL', 'CHECK', 'FOREIGN KEY', 'ok'])],
  ("Validate every rule in Python before inserting (and hope every code path does the same).", "O(n²)", "O(n)"),
  ("Declare the constraints once and catch <code>IntegrityError</code> — the database enforces them for every client.", "O(n log n)", "O(n)"),
  viz=(([[1, "A", 1.0, 1], [2, "A", 1.0, 1]],)))


@B
def constraint_check(rows):
    seen, cats, out = set(), {1, 2}, []
    for _id, sku, price, cat in rows:
        if sku is None or price is None:
            out.append("NOT NULL")
        elif sku in seen:
            out.append("UNIQUE")
        elif price <= 0:
            out.append("CHECK")
        elif cat is not None and cat not in cats:
            out.append("FOREIGN KEY")
        else:
            seen.add(sku)
            out.append("ok")
    return out


@O
def constraint_check(rows):
    conn, out = fresh_db(PRODUCTS), []
    for r in rows:
        try:
            conn.execute("INSERT INTO products VALUES (?, ?, ?, ?)", r)
            out.append("ok")
        except sqlite3.IntegrityError as e:
            out.append(str(e).split(" constraint")[0])
    return out


# 2 ---------------------------------------------------------------
Q(None, "ON DELETE CASCADE", "Easy", "No orphaned rows",
  "Customers have orders, and orders have items. Delete the given customers and return how many customers, orders and order_items remain. With ON DELETE CASCADE the database removes the children itself; without it you must delete bottom-up in the right order.",
  [(([2],), [2, 2, 2]), (([1, 3],), [1, 2, 3])],
  ("Delete items, then orders, then customers by hand.", "O(rows)", "O(1)"),
  ("Declare ON DELETE CASCADE on the foreign keys and delete only the parent.", "O(rows)", "O(1)"),
  viz=(([1],)))


SHOP = """
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);
INSERT INTO customers VALUES (1, 'Asha'), (2, 'Ben'), (3, 'Chen');
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id) {cascade});
INSERT INTO orders VALUES (10, 1), (11, 2), (12, 2), (13, 3);
CREATE TABLE order_items (id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES orders(id) {cascade}, sku TEXT);
INSERT INTO order_items VALUES (100, 10, 'a'), (101, 11, 'b'), (102, 11, 'c'), (103, 12, 'd'), (104, 13, 'e');
"""


@B
def cascade_delete(customer_ids):
    conn = fresh_db(SHOP.format(cascade=""))
    for c in customer_ids:
        conn.execute("DELETE FROM order_items WHERE order_id IN (SELECT id FROM orders WHERE customer_id = ?)", (c,))
        conn.execute("DELETE FROM orders WHERE customer_id = ?", (c,))
        conn.execute("DELETE FROM customers WHERE id = ?", (c,))
    return [conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("customers", "orders", "order_items")]


@O
def cascade_delete(customer_ids):
    conn = fresh_db(SHOP.format(cascade="ON DELETE CASCADE"))
    conn.executemany("DELETE FROM customers WHERE id = ?", [(c,) for c in customer_ids])
    return [conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("customers", "orders", "order_items")]


# 3 ---------------------------------------------------------------
SALES = """
CREATE TABLE sales (id INTEGER PRIMARY KEY, region TEXT, product TEXT, amount REAL, day TEXT);
INSERT INTO sales VALUES
 (1, 'north', 'shoes', 120, '2026-11-01'), (2, 'north', 'bags', 80, '2026-11-01'),
 (3, 'south', 'shoes', 200, '2026-11-02'), (4, 'south', 'shoes', 50, '2026-11-03'),
 (5, 'north', 'shoes', 90, '2026-11-03'), (6, 'east', 'bags', 40, '2026-11-03');
"""


Q(None, "A View for a Report", "Easy", "Name a query once, reuse it",
  "Create a view <code>region_sales</code> (region, revenue, orders) summarising sales, then answer: regions with revenue ≥ <code>min_rev</code>, highest revenue first. Return the rows.",
  [((200,), [['north', 290.0, 3], ['south', 250.0, 2]]), ((0,), [['north', 290.0, 3], ['south', 250.0, 2], ['east', 40.0, 1]])],
  ("Repeat the full aggregation query everywhere it's needed.", "O(n log n)", "O(r)"),
  ("<code>CREATE VIEW</code> once; every report selects from it, so the logic lives in one place.", "O(n log n)", "O(r)"),
  viz=((100,)))


@B
def region_report(min_rev):
    conn = fresh_db(SALES)
    return [list(r) for r in conn.execute("""
        SELECT region, SUM(amount), COUNT(*) FROM sales GROUP BY region
        HAVING SUM(amount) >= ? ORDER BY SUM(amount) DESC""", (min_rev,))]


@O
def region_report(min_rev):
    conn = fresh_db(SALES + """
        CREATE VIEW region_sales AS
        SELECT region, SUM(amount) AS revenue, COUNT(*) AS orders FROM sales GROUP BY region;""")
    return [list(r) for r in conn.execute("SELECT * FROM region_sales WHERE revenue >= ? ORDER BY revenue DESC", (min_rev,))]


# 4 ---------------------------------------------------------------
Q(None, "View vs Materialised View", "Medium", "Live or stored?",
  "A normal view recomputes every time; a materialised view (a summary table) is fast to read but stale until refreshed. After creating both, insert the new sales, then return: the live view's total per region, the summary table's totals before refresh, and after refresh (all sorted by region).",
  [(([["north", "bags", 60.0, "2026-11-04"], ["west", "shoes", 75.0, "2026-11-04"]],), [[['east', 40.0], ['north', 350.0], ['south', 250.0], ['west', 75.0]], [['east', 40.0], ['north', 290.0], ['south', 250.0]], [['east', 40.0], ['north', 350.0], ['south', 250.0], ['west', 75.0]]])],
  ("Recompute the totals in Python at each moment.", "O(n)", "O(r)"),
  ("A VIEW plus a summary table rebuilt by a refresh statement (PostgreSQL: REFRESH MATERIALIZED VIEW).", "O(n)", "O(r)"),
  viz=(([["north", "x", 1.0, "2026-11-05"]],)))


@B
def materialised(new_rows):
    conn = fresh_db(SALES)
    def totals():
        t = {}
        for region, amount in conn.execute("SELECT region, amount FROM sales"):
            t[region] = t.get(region, 0) + amount
        return [[k, t[k]] for k in sorted(t)]
    stale = totals()
    conn.executemany("INSERT INTO sales (region, product, amount, day) VALUES (?, ?, ?, ?)", new_rows)
    live = totals()
    return [live, stale, live]


@O
def materialised(new_rows):
    conn = fresh_db(SALES + """
        CREATE VIEW v_totals AS SELECT region, SUM(amount) AS total FROM sales GROUP BY region;
        CREATE TABLE mv_totals AS SELECT * FROM v_totals;""")
    conn.executemany("INSERT INTO sales (region, product, amount, day) VALUES (?, ?, ?, ?)", new_rows)
    q = lambda t: [list(r) for r in conn.execute(f"SELECT * FROM {t} ORDER BY region")]
    live, stale = q("v_totals"), q("mv_totals")
    conn.executescript("DELETE FROM mv_totals; INSERT INTO mv_totals SELECT * FROM v_totals;")
    return [live, stale, q("mv_totals")]


# 5 ---------------------------------------------------------------
Q(None, "An Audit-Log Trigger", "Medium", "Record every price change",
  "Apply price updates (product id, new price). Every change must leave an audit row (product id, old price, new price); updates that don't change the price leave none. Return the audit rows.",
  [(([[1, 2299.0], [2, 999.0], [1, 2299.0], [1, 2599.0]],), [[1, 2499.0, 2299.0], [2, 899.0, 999.0], [1, 2299.0, 2599.0]])],
  ("The application reads the old price and writes the audit row itself on every update path.", "O(u)", "O(u)"),
  ("An AFTER UPDATE trigger with WHEN OLD.price &lt;&gt; NEW.price — no client can forget it.", "O(u)", "O(u)"),
  viz=(([[1, 10.0]],)))


PRICES = """
CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, price REAL);
INSERT INTO products VALUES (1, 'Trail Runner', 2499.0), (2, 'Tote', 899.0);
CREATE TABLE audit (product_id INTEGER, old_price REAL, new_price REAL);
"""


@B
def audit_log(updates):
    conn = fresh_db(PRICES)
    for pid, price in updates:
        old = conn.execute("SELECT price FROM products WHERE id = ?", (pid,)).fetchone()[0]
        conn.execute("UPDATE products SET price = ? WHERE id = ?", (price, pid))
        if old != price:
            conn.execute("INSERT INTO audit VALUES (?, ?, ?)", (pid, old, price))
    return [list(r) for r in conn.execute("SELECT * FROM audit")]


@O
def audit_log(updates):
    conn = fresh_db(PRICES + """
        CREATE TRIGGER price_audit AFTER UPDATE OF price ON products
        WHEN OLD.price <> NEW.price
        BEGIN INSERT INTO audit VALUES (OLD.id, OLD.price, NEW.price); END;""")
    conn.executemany("UPDATE products SET price = ? WHERE id = ?", [(p, i) for i, p in updates])
    return [list(r) for r in conn.execute("SELECT * FROM audit")]


# 6 ---------------------------------------------------------------
Q(None, "Keep Stock in Sync With a Trigger", "Medium", "Derived data that can't drift",
  "Each order line (sku, qty) must reduce that product's stock. Insert the lines and return the final stock per sku (sorted).",
  [(([["tee", 3], ["cap", 1], ["tee", 2], ["sock", 5]],), [['cap', 3], ['sock', 15], ['tee', 5]])],
  ("Update the stock in application code after each insert.", "O(n)", "O(1)"),
  ("An AFTER INSERT trigger on order_lines updates stock in the same transaction.", "O(n)", "O(1)"),
  viz=(([["tee", 1]],)))


STOCK = """
CREATE TABLE stock (sku TEXT PRIMARY KEY, qty INTEGER);
INSERT INTO stock VALUES ('tee', 10), ('cap', 4), ('sock', 20);
CREATE TABLE order_lines (id INTEGER PRIMARY KEY, sku TEXT REFERENCES stock(sku), qty INTEGER);
"""


@B
def stock_sync(lines):
    conn = fresh_db(STOCK)
    for sku, q in lines:
        conn.execute("INSERT INTO order_lines (sku, qty) VALUES (?, ?)", (sku, q))
        conn.execute("UPDATE stock SET qty = qty - ? WHERE sku = ?", (q, sku))
    return [list(r) for r in conn.execute("SELECT * FROM stock ORDER BY sku")]


@O
def stock_sync(lines):
    conn = fresh_db(STOCK + """
        CREATE TRIGGER reduce_stock AFTER INSERT ON order_lines
        BEGIN UPDATE stock SET qty = qty - NEW.qty WHERE sku = NEW.sku; END;""")
    conn.executemany("INSERT INTO order_lines (sku, qty) VALUES (?, ?)", lines)
    return [list(r) for r in conn.execute("SELECT * FROM stock ORDER BY sku")]


# 7 ---------------------------------------------------------------
Q(None, "Block Invalid Updates", "Medium", "A BEFORE trigger that raises",
  "Accounts must never go negative. Apply each withdrawal (account, amount); a withdrawal that would overdraw is rejected and leaves the balance unchanged. Return 'ok' or 'rejected' for each, and the final balances.",
  [(([["A", 300], ["B", 50], ["A", 800], ["B", 60], ["A", 700]],), [['ok', 'ok', 'rejected', 'rejected', 'ok'], [['A', 0.0], ['B', 50.0]]])],
  ("Read the balance in the application and only update if it's enough (racy without a lock).", "O(n)", "O(1)"),
  ("A BEFORE UPDATE trigger that calls RAISE(ABORT, …) — or simply a CHECK (balance &gt;= 0).", "O(n)", "O(1)"),
  viz=(([["A", 5000]],)))


ACCOUNTS = """
CREATE TABLE accounts (id TEXT PRIMARY KEY, balance REAL);
INSERT INTO accounts VALUES ('A', 1000), ('B', 100);
"""


@B
def guarded_withdrawals(ops):
    conn, out = fresh_db(ACCOUNTS), []
    for acc, amt in ops:
        bal = conn.execute("SELECT balance FROM accounts WHERE id = ?", (acc,)).fetchone()[0]
        if bal - amt < 0:
            out.append("rejected")
        else:
            conn.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (amt, acc))
            out.append("ok")
    return [out, [list(r) for r in conn.execute("SELECT * FROM accounts ORDER BY id")]]


@O
def guarded_withdrawals(ops):
    conn = fresh_db(ACCOUNTS + """
        CREATE TRIGGER no_overdraft BEFORE UPDATE OF balance ON accounts
        WHEN NEW.balance < 0 BEGIN SELECT RAISE(ABORT, 'insufficient funds'); END;""")
    out = []
    for acc, amt in ops:
        try:
            conn.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (amt, acc))
            out.append("ok")
        except sqlite3.IntegrityError:
            out.append("rejected")
    return [out, [list(r) for r in conn.execute("SELECT * FROM accounts ORDER BY id")]]


# 8 ---------------------------------------------------------------
Q(None, "Soft Delete With a View", "Easy", "Hide rows instead of losing them",
  "Instead of DELETE, set deleted_at. Soft-delete the given user ids, then return the active users (from a view that hides deleted rows) and the total row count still in the table.",
  [(([2, 4],), [['a@x.io', 'c@x.io'], 4])],
  ("Remember to add WHERE deleted_at IS NULL to every query.", "O(n)", "O(n)"),
  ("A view <code>active_users</code> that every read uses.", "O(n)", "O(n)"),
  viz=(([1],)))


USERS = """
CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, deleted_at TEXT);
INSERT INTO users (id, email) VALUES (1, 'a@x.io'), (2, 'b@x.io'), (3, 'c@x.io'), (4, 'd@x.io');
"""


@B
def soft_delete(ids):
    conn = fresh_db(USERS)
    conn.executemany("UPDATE users SET deleted_at = '2026-11-30' WHERE id = ?", [(i,) for i in ids])
    active = [r[0] for r in conn.execute("SELECT email FROM users WHERE deleted_at IS NULL ORDER BY id")]
    return [active, conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]]


@O
def soft_delete(ids):
    conn = fresh_db(USERS + "CREATE VIEW active_users AS SELECT * FROM users WHERE deleted_at IS NULL;")
    conn.executemany("UPDATE users SET deleted_at = '2026-11-30' WHERE id = ?", [(i,) for i in ids])
    return [[r[0] for r in conn.execute("SELECT email FROM active_users ORDER BY id")], conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]]


# 9 ---------------------------------------------------------------
def slugify(s):
    out = []
    for ch in s.lower():
        if ch.isalnum():
            out.append(ch)
        elif out and out[-1] != "-":
            out.append("-")
    return "".join(out).strip("-")


Q(None, "A Python Function Inside SQL", "Medium", "User-defined functions",
  "Register a Python <code>slugify</code> function in SQLite and use it in a query to return (id, slug) for every product, sorted by slug. In PostgreSQL you'd write CREATE FUNCTION; in BigQuery or Snowflake, a UDF.",
  [(([[1, "Trail Runner GTX"], [2, "Tote — Canvas, Large"], [3, "  City Walker  "]],), [[3, 'city-walker'], [2, 'tote-canvas-large'], [1, 'trail-runner-gtx']])],
  ("Fetch every row and slugify in Python.", "O(n log n)", "O(n)"),
  ("<code>conn.create_function('slugify', 1, slugify)</code>, then ORDER BY slugify(name) in SQL.", "O(n log n)", "O(n)"),
  viz=(([[1, "A B"]],)))


@B
def udf_slugs(rows):
    conn = fresh_db("CREATE TABLE products (id INTEGER, name TEXT);")
    conn.executemany("INSERT INTO products VALUES (?, ?)", rows)
    out = [[i, slugify(n)] for i, n in conn.execute("SELECT id, name FROM products")]
    return sorted(out, key=lambda r: r[1])


@O
def udf_slugs(rows):
    conn = fresh_db("CREATE TABLE products (id INTEGER, name TEXT);")
    conn.create_function("slugify", 1, slugify)
    conn.executemany("INSERT INTO products VALUES (?, ?)", rows)
    return [list(r) for r in conn.execute("SELECT id, slugify(name) AS s FROM products ORDER BY s")]


# 10 --------------------------------------------------------------
class Median:
    def __init__(self):
        self.values = []

    def step(self, v):
        if v is not None:
            self.values.append(v)

    def finalize(self):
        return statistics.median(self.values) if self.values else None


Q(None, "A Custom Aggregate: Median", "Medium", "SQLite has no MEDIAN",
  "Register a MEDIAN aggregate (a class with step and finalize) and return the median sale amount per region, sorted by region. PostgreSQL has percentile_cont(0.5) WITHIN GROUP (ORDER BY …) built in.",
  [((), [['east', 40.0], ['north', 90.0], ['south', 125.0]])],
  ("Pull all rows into Python and group by hand.", "O(n log n)", "O(n)"),
  ("<code>conn.create_aggregate('median', 1, Median)</code> and GROUP BY in SQL.", "O(n log n)", "O(n)"))


@B
def median_by_region():
    conn = fresh_db(SALES)
    groups = {}
    for region, amount in conn.execute("SELECT region, amount FROM sales"):
        groups.setdefault(region, []).append(amount)
    return [[r, statistics.median(v)] for r, v in sorted(groups.items())]


@O
def median_by_region():
    conn = fresh_db(SALES)
    conn.create_aggregate("median", 1, Median)
    return [list(r) for r in conn.execute("SELECT region, median(amount) FROM sales GROUP BY region ORDER BY region")]


# 11 --------------------------------------------------------------
Q(None, "A Stored-Procedure Style Transfer", "Medium", "All or nothing",
  "Write <code>transfer(src, dst, amount)</code> like a stored procedure: inside one transaction, check the source exists and has enough money, debit, credit, and log it; on any failure, roll back and report why ('ok', 'no such account', 'insufficient funds'). Run the transfers and return the results and final balances.",
  [(([["A", "B", 300], ["A", "Z", 50], ["B", "A", 1000], ["B", "A", 400]],), [['ok', 'no such account', 'insufficient funds', 'ok'], [['A', 1100.0], ['B', 100.0]]])],
  ("Separate statements with checks in between — a crash midway leaves money debited but never credited.", "O(t)", "O(1)"),
  ("One transaction per transfer (<code>with conn:</code> commits or rolls back), with the checks raising errors.", "O(t)", "O(1)"),
  viz=(([["A", "B", 10]],)))


BANK = """
CREATE TABLE accounts (id TEXT PRIMARY KEY, balance REAL CHECK (balance >= 0));
INSERT INTO accounts VALUES ('A', 1000), ('B', 200);
CREATE TABLE ledger (src TEXT, dst TEXT, amount REAL);
"""


@B
def transfers(ops):
    conn, out = fresh_db(BANK), []
    for src, dst, amt in ops:
        ids = [r[0] for r in conn.execute("SELECT id FROM accounts")]
        if src not in ids or dst not in ids:
            out.append("no such account")
            continue
        bal = conn.execute("SELECT balance FROM accounts WHERE id = ?", (src,)).fetchone()[0]
        if bal < amt:
            out.append("insufficient funds")
            continue
        conn.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (amt, src))
        conn.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (amt, dst))
        conn.execute("INSERT INTO ledger VALUES (?, ?, ?)", (src, dst, amt))
        out.append("ok")
    return [out, [list(r) for r in conn.execute("SELECT * FROM accounts ORDER BY id")]]


@O
def transfers(ops):
    conn, out = fresh_db(BANK), []

    def transfer(src, dst, amt):
        with conn:
            for acc in (src, dst):
                if conn.execute("SELECT 1 FROM accounts WHERE id = ?", (acc,)).fetchone() is None:
                    raise LookupError("no such account")
            try:
                conn.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (amt, src))
            except sqlite3.IntegrityError:
                raise ValueError("insufficient funds")
            conn.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (amt, dst))
            conn.execute("INSERT INTO ledger VALUES (?, ?, ?)", (src, dst, amt))
    for src, dst, amt in ops:
        try:
            transfer(src, dst, amt)
            out.append("ok")
        except (LookupError, ValueError) as e:
            out.append(str(e))
    return [out, [list(r) for r in conn.execute("SELECT * FROM accounts ORDER BY id")]]


# 12 --------------------------------------------------------------
Q(None, "Savepoints: Partial Rollback", "Medium", "Undo part of a transaction",
  "Process a list of steps inside one transaction: ('insert', sku), ('savepoint', name), ('rollback_to', name). Rolling back to a savepoint undoes everything after it but keeps earlier work. Return the skus present at the end (after commit), sorted.",
  [(([["insert", "a"], ["savepoint", "s1"], ["insert", "b"], ["insert", "c"], ["savepoint", "s2"], ["insert", "d"], ["rollback_to", "s2"], ["insert", "e"], ["rollback_to", "s1"], ["insert", "f"]],), ['a', 'f'])],
  ("Simulate with a list and remembered list lengths for each savepoint.", "O(steps)", "O(rows)"),
  ("Real SQL: SAVEPOINT name / ROLLBACK TO name inside BEGIN … COMMIT.", "O(steps)", "O(rows)"),
  viz=(([["insert", "x"], ["savepoint", "p"], ["insert", "y"], ["rollback_to", "p"]],)))


@B
def savepoints(steps):
    rows, marks = [], {}
    for kind, arg in steps:
        if kind == "insert":
            rows.append(arg)
        elif kind == "savepoint":
            marks[arg] = len(rows)
        else:
            rows = rows[:marks[arg]]
    return sorted(rows)


@O
def savepoints(steps):
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.execute("CREATE TABLE t (sku TEXT)")
    conn.execute("BEGIN")
    for kind, arg in steps:
        if kind == "insert":
            conn.execute("INSERT INTO t VALUES (?)", (arg,))
        elif kind == "savepoint":
            conn.execute(f"SAVEPOINT {arg}")
        else:
            conn.execute(f"ROLLBACK TO {arg}")
    conn.execute("COMMIT")
    return [r[0] for r in conn.execute("SELECT sku FROM t ORDER BY sku")]


# 13 --------------------------------------------------------------
Q(None, "Generated Columns", "Easy", "Computed once, never wrong",
  "Store order lines (sku, qty, unit_price, discount_pct) and expose line_total = qty × unit_price × (1 − discount_pct/100) rounded to 2. Return (sku, line_total) sorted by line_total descending.",
  [(([["tee", 3, 499.0, 10], ["cap", 1, 299.0, 0], ["sock", 6, 99.0, 50]],), [['tee', 1347.3], ['cap', 299.0], ['sock', 297.0]])],
  ("Compute the expression in every query (easy to get inconsistent).", "O(n log n)", "O(n)"),
  ("GENERATED ALWAYS AS (…) STORED: the database maintains it.", "O(n log n)", "O(n)"),
  viz=(([["a", 1, 10.0, 0]],)))


@B
def generated_totals(lines):
    conn = fresh_db("CREATE TABLE lines (sku TEXT, qty INTEGER, unit_price REAL, discount_pct REAL);")
    conn.executemany("INSERT INTO lines VALUES (?, ?, ?, ?)", lines)
    return [list(r) for r in conn.execute("""
        SELECT sku, ROUND(qty * unit_price * (1 - discount_pct / 100.0), 2) AS t FROM lines ORDER BY t DESC""")]


@O
def generated_totals(lines):
    conn = fresh_db("""CREATE TABLE lines (sku TEXT, qty INTEGER, unit_price REAL, discount_pct REAL,
        line_total REAL GENERATED ALWAYS AS (ROUND(qty * unit_price * (1 - discount_pct / 100.0), 2)) STORED);""")
    conn.executemany("INSERT INTO lines (sku, qty, unit_price, discount_pct) VALUES (?, ?, ?, ?)", lines)
    return [list(r) for r in conn.execute("SELECT sku, line_total FROM lines ORDER BY line_total DESC")]


# 14 --------------------------------------------------------------
Q(None, "The Leftmost-Prefix Rule", "Medium", "When a composite index helps",
  "With an index on orders(customer_id, created_at), which WHERE clauses can use it? A B-tree index on (a, b) helps filters on a, or on a and b — but not on b alone. Return, for each WHERE clause, whether SQLite's query plan searches using the index.",
  [((["customer_id = 7", "customer_id = 7 AND created_at > '2026-11-01'", "created_at > '2026-11-01'", "status = 'paid'", "customer_id IN (1, 2) AND status = 'paid'"],), [True, True, False, False, True])],
  ("Reason from the rule: does the clause constrain the index's first column?", "O(q)", "O(1)"),
  ("Ask the database: EXPLAIN QUERY PLAN and look for 'SEARCH … USING INDEX'.", "O(q)", "O(1)"),
  viz=((["customer_id = 1"],)))


@B
def uses_index(clauses):
    return [("customer_id" in c.split(" AND ")[0]) or any(p.strip().startswith("customer_id") for p in c.split(" AND ")) for c in clauses]


@O
def uses_index(clauses):
    conn = fresh_db("""CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, created_at TEXT, status TEXT);
        CREATE INDEX idx_cust_time ON orders (customer_id, created_at);""")
    out = []
    for c in clauses:
        plan = " ".join(r[-1] for r in conn.execute(f"EXPLAIN QUERY PLAN SELECT * FROM orders WHERE {c}"))
        out.append("USING INDEX idx_cust_time" in plan and "SEARCH" in plan)
    return out


# 15 --------------------------------------------------------------
Q(None, "Normalise a Flat Table", "Medium", "Remove repetition",
  "A spreadsheet export repeats customer and product details on every order row: (order_id, customer, city, product, price). Split it into customers, products and orders tables (orders reference the others by id, assigned in first-seen order), and check that joining them back reproduces the original rows. Return the three row counts and whether the join matches.",
  [(([[1, "Asha", "Pune", "Tee", 499.0], [2, "Asha", "Pune", "Cap", 299.0], [3, "Ben", "Delhi", "Tee", 499.0], [4, "Chen", "Pune", "Sock", 99.0], [5, "Ben", "Delhi", "Cap", 299.0]],), [3, 3, 5, True])],
  ("Dictionaries in Python to assign ids.", "O(n)", "O(n)"),
  ("INSERT … SELECT DISTINCT into new tables, then a three-way JOIN to verify.", "O(n log n)", "O(n)"),
  viz=(([[1, "A", "X", "p", 1.0]],)))


@B
def normalise(rows):
    custs, prods, orders = {}, {}, []
    for oid, c, city, p, price in rows:
        custs.setdefault((c, city), len(custs) + 1)
        prods.setdefault((p, price), len(prods) + 1)
        orders.append((oid, custs[(c, city)], prods[(p, price)]))
    cinv = {v: k for k, v in custs.items()}
    pinv = {v: k for k, v in prods.items()}
    rebuilt = [[oid, *cinv[c], *pinv[p]] for oid, c, p in orders]
    return [len(custs), len(prods), len(orders), rebuilt == [list(r) for r in rows]]


@O
def normalise(rows):
    conn = fresh_db("""CREATE TABLE flat (order_id INTEGER, customer TEXT, city TEXT, product TEXT, price REAL);""")
    conn.executemany("INSERT INTO flat VALUES (?, ?, ?, ?, ?)", rows)
    conn.executescript("""
        CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT, UNIQUE (name, city));
        INSERT INTO customers (name, city) SELECT customer, city FROM flat GROUP BY customer, city ORDER BY MIN(order_id);
        CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, price REAL, UNIQUE (name, price));
        INSERT INTO products (name, price) SELECT product, price FROM flat GROUP BY product, price ORDER BY MIN(order_id);
        CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id), product_id INTEGER REFERENCES products(id));
        INSERT INTO orders SELECT f.order_id, c.id, p.id FROM flat f
          JOIN customers c ON c.name = f.customer AND c.city = f.city
          JOIN products p ON p.name = f.product AND p.price = f.price;""")
    rebuilt = conn.execute("""SELECT o.id, c.name, c.city, p.name, p.price FROM orders o
        JOIN customers c ON c.id = o.customer_id JOIN products p ON p.id = o.product_id ORDER BY o.id""").fetchall()
    counts = [conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("customers", "products", "orders")]
    return counts + [[list(r) for r in rebuilt] == [list(r) for r in rows]]


# 16 --------------------------------------------------------------
Q(None, "Does A Determine B?", "Easy", "Functional dependencies",
  "A functional dependency A → B holds if every value of A always comes with the same B (e.g. zip → city). Check each dependency on the rows and return, for each, whether it holds and the A values that violate it (sorted).",
  [(([{"zip": "411001", "city": "Pune", "state": "MH"}, {"zip": "411001", "city": "Pune", "state": "MH"}, {"zip": "110001", "city": "Delhi", "state": "DL"}, {"zip": "560001", "city": "Bengaluru", "state": "KA"}, {"zip": "560001", "city": "Bangalore", "state": "KA"}], [["zip", "city"], ["zip", "state"], ["city", "state"]]), [[False, ['560001']], [True, []], [True, []]])],
  ("A dictionary of A → set of B values.", "O(n · d)", "O(n)"),
  ("SQL: GROUP BY a HAVING COUNT(DISTINCT b) &gt; 1.", "O(n log n · d)", "O(n)"),
  viz=(([{"a": "1", "b": "x"}, {"a": "1", "b": "y"}], [["a", "b"]])))


@B
def functional_deps(rows, deps):
    out = []
    for a, b in deps:
        seen = {}
        for r in rows:
            seen.setdefault(r[a], set()).add(r[b])
        bad = sorted(k for k, v in seen.items() if len(v) > 1)
        out.append([not bad, bad])
    return out


@O
def functional_deps(rows, deps):
    cols = list(rows[0])
    conn = fresh_db(f"CREATE TABLE t ({', '.join(cols)});")
    conn.executemany(f"INSERT INTO t VALUES ({', '.join('?' * len(cols))})", [tuple(r[c] for c in cols) for r in rows])
    out = []
    for a, b in deps:
        bad = [r[0] for r in conn.execute(f"SELECT {a} FROM t GROUP BY {a} HAVING COUNT(DISTINCT {b}) > 1 ORDER BY {a}")]
        out.append([not bad, bad])
    return out


# 17 --------------------------------------------------------------
Q(None, "Query a JSON Column", "Medium", "Semi-structured data in SQL",
  "Events store their payload as JSON text. Return (event id, plan, amount) for 'upgrade' events with amount ≥ <code>min_amount</code>, sorted by amount descending. PostgreSQL uses payload->>'plan' with a JSONB column.",
  [((500,), [[3, 'team', 2999], [1, 'pro', 999]])],
  ("Load every row and parse the JSON in Python.", "O(n log n)", "O(n)"),
  ("<code>json_extract(payload, '$.plan')</code> in the WHERE and SELECT.", "O(n log n)", "O(n)"),
  viz=((0,)))


EVENTS = """
CREATE TABLE events (id INTEGER PRIMARY KEY, kind TEXT, payload TEXT);
INSERT INTO events VALUES
 (1, 'upgrade', '{"plan": "pro", "amount": 999, "coupon": null}'),
 (2, 'signup', '{"source": "ads"}'),
 (3, 'upgrade', '{"plan": "team", "amount": 2999}'),
 (4, 'upgrade', '{"plan": "pro", "amount": 499, "coupon": "DIWALI"}'),
 (5, 'cancel', '{"reason": "price"}');
"""


@B
def json_column(min_amount):
    conn = fresh_db(EVENTS)
    out = []
    for i, kind, payload in conn.execute("SELECT * FROM events"):
        d = json.loads(payload)
        if kind == "upgrade" and d["amount"] >= min_amount:
            out.append([i, d["plan"], d["amount"]])
    return sorted(out, key=lambda r: -r[2])


@O
def json_column(min_amount):
    conn = fresh_db(EVENTS)
    return [list(r) for r in conn.execute("""
        SELECT id, json_extract(payload, '$.plan'), json_extract(payload, '$.amount') AS amt
        FROM events WHERE kind = 'upgrade' AND amt >= ? ORDER BY amt DESC""", (min_amount,))]


# 18 --------------------------------------------------------------
Q(None, "Isolation Levels and Anomalies", "Easy", "What can go wrong at each level?",
  "For each isolation level, return which anomalies the SQL standard still allows among 'dirty read', 'non-repeatable read' and 'phantom read' (in that order). PostgreSQL's REPEATABLE READ actually prevents phantoms too, and SERIALIZABLE also prevents write skew.",
  [((["READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"],), [['dirty read', 'non-repeatable read', 'phantom read'], ['non-repeatable read', 'phantom read'], ['phantom read'], []])],
  ("Nested if/else per level.", "O(l)", "O(1)"),
  ("A table of which anomaly each level first prevents.", "O(l)", "O(1)"),
  viz=((["SERIALIZABLE"],)))


@B
def isolation(levels):
    out = []
    for lv in levels:
        if lv == "READ UNCOMMITTED":
            out.append(["dirty read", "non-repeatable read", "phantom read"])
        elif lv == "READ COMMITTED":
            out.append(["non-repeatable read", "phantom read"])
        elif lv == "REPEATABLE READ":
            out.append(["phantom read"])
        else:
            out.append([])
    return out


@O
def isolation(levels):
    order = ["READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"]
    anomalies = ["dirty read", "non-repeatable read", "phantom read"]
    return [anomalies[order.index(lv):] for lv in levels]


# 19 --------------------------------------------------------------
Q(None, "Partition a Table by Month", "Medium", "Smaller tables, one view",
  "Large event tables are split into partitions (PostgreSQL: PARTITION BY RANGE). Route each event (day, amount) into a table per month, expose them through a UNION ALL view, and return the row count per partition (sorted by month) and the total amount from the view.",
  [(([["2026-09-14", 10.0], ["2026-10-01", 20.0], ["2026-10-31", 5.0], ["2026-11-02", 7.5], ["2026-11-30", 2.5], ["2026-09-01", 1.0]],), [[['2026-09', 2], ['2026-10', 2], ['2026-11', 2]], 46.0])],
  ("Bucket rows in a Python dictionary by month.", "O(n)", "O(n)"),
  ("CREATE TABLE per month, INSERT into each, and a UNION ALL view over them.", "O(n)", "O(n)"),
  viz=(([["2026-01-01", 1.0]],)))


@B
def partitions(events):
    parts = {}
    for day, amt in events:
        parts.setdefault(day[:7], []).append(amt)
    return [[[m, len(v)] for m, v in sorted(parts.items())], sum(sum(v) for v in parts.values())]


@O
def partitions(events):
    conn = sqlite3.connect(":memory:")
    months = sorted({d[:7] for d, _ in events})
    for m in months:
        t = "events_" + m.replace("-", "_")
        conn.execute(f"CREATE TABLE {t} (day TEXT, amount REAL)")
        conn.executemany(f"INSERT INTO {t} VALUES (?, ?)", [e for e in events if e[0][:7] == m])
    conn.execute("CREATE VIEW events_all AS " + " UNION ALL ".join(f"SELECT * FROM events_{m.replace('-', '_')}" for m in months))
    counts = [[m, conn.execute(f"SELECT COUNT(*) FROM events_{m.replace('-', '_')}").fetchone()[0]] for m in months]
    return [counts, conn.execute("SELECT SUM(amount) FROM events_all").fetchone()[0]]


# 20 --------------------------------------------------------------
Q(None, "Are IDs Ever Reused?", "Medium", "INTEGER PRIMARY KEY vs AUTOINCREMENT",
  "Insert three rows, delete the newest, then insert another. In SQLite an INTEGER PRIMARY KEY takes max(id) + 1, so a deleted top id gets reused; AUTOINCREMENT never reuses ids. Return the final ids under each. Reused ids can wrongly link old logs or caches to new records.",
  [((["a", "b", "c"], "d"), [[1, 2, 3], [1, 2, 4]])],
  ("Simulate both rules in Python.", "O(n)", "O(n)"),
  ("Create both tables in SQLite and observe.", "O(n)", "O(n)"),
  viz=((["a"], "b")))


@B
def id_reuse(first, extra):
    plain = list(range(1, len(first) + 1))
    plain.pop()
    plain.append(max(plain, default=0) + 1)
    auto = list(range(1, len(first) + 1))
    high = auto[-1]
    auto.pop()
    auto.append(high + 1)
    return [plain, auto]


@O
def id_reuse(first, extra):
    conn = sqlite3.connect(":memory:")
    out = []
    for kind in ("INTEGER PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT"):
        t = "t_auto" if "AUTO" in kind else "t_plain"
        conn.execute(f"CREATE TABLE {t} (id {kind}, v TEXT)")
        conn.executemany(f"INSERT INTO {t} (v) VALUES (?)", [(v,) for v in first])
        conn.execute(f"DELETE FROM {t} WHERE id = (SELECT MAX(id) FROM {t})")
        conn.execute(f"INSERT INTO {t} (v) VALUES (?)", (extra,))
        out.append([r[0] for r in conn.execute(f"SELECT id FROM {t} ORDER BY id")])
    return out
