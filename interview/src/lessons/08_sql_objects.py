from lib import *


LESSON("Basics", "DDL: designing tables that protect themselves", """
<p>SQL has two halves: queries (SELECT, the DQL) and the language that shapes data — <b>DDL</b> (CREATE, ALTER, DROP) and <b>DML</b> (INSERT, UPDATE, DELETE). Good schemas push rules into the database so every application obeys them:</p>
<table>
<tr><th>Constraint</th><th>Guarantees</th></tr>
<tr><td>PRIMARY KEY</td><td>each row has a unique, non-null identifier</td></tr>
<tr><td>NOT NULL, UNIQUE</td><td>a value must exist / can't repeat</td></tr>
<tr><td>CHECK (price &gt; 0)</td><td>any rule about a row's own values</td></tr>
<tr><td>FOREIGN KEY … ON DELETE CASCADE / SET NULL / RESTRICT</td><td>references point at real rows; deletes don't leave orphans</td></tr>
<tr><td>GENERATED ALWAYS AS (…)</td><td>derived columns that can't drift</td></tr>
</table>
<pre><code class="py">ALTER TABLE orders ADD COLUMN coupon TEXT;          -- schema changes go in versioned migrations
DROP TABLE IF EXISTS staging_orders;
TRUNCATE TABLE logs;                                 -- PostgreSQL/MySQL: empty fast (SQLite: DELETE FROM)
</code></pre>
""", practice=["Constraints Catch Bad Rows", "ON DELETE CASCADE", "Generated Columns", "Are IDs Ever Reused?"])


LESSON("Core", "Views, materialised views and soft deletes", """
<p>A <b>view</b> is a saved query you select from like a table: it hides complexity, gives one definition of a metric, and can limit which columns or rows users see (a simple form of row-level security). A <b>materialised view</b> stores the result for fast reads and must be refreshed (PostgreSQL REFRESH MATERIALIZED VIEW, dbt incremental models, Snowflake dynamic tables).</p>
<p><b>Soft delete</b> marks rows with deleted_at instead of removing them, keeping history and making undo possible; read through a view that filters them out.</p>
""", practice=["A View for a Report", "View vs Materialised View", "Soft Delete With a View"])


LESSON("Core", "Triggers", """
<p>A <b>trigger</b> runs SQL automatically BEFORE or AFTER an INSERT, UPDATE or DELETE on a table, inside the same transaction. Good uses: audit logs, maintaining derived values, enforcing rules that CHECK can't express. Use them sparingly: hidden logic surprises developers, slows writes and is hard to test — for cross-service workflows prefer application code or events.</p>
<pre><code class="py">CREATE TRIGGER price_audit AFTER UPDATE OF price ON products
WHEN OLD.price &lt;&gt; NEW.price
BEGIN
  INSERT INTO audit (product_id, old_price, new_price) VALUES (OLD.id, OLD.price, NEW.price);
END;
</code></pre>
""", practice=["An Audit-Log Trigger", "Keep Stock in Sync With a Trigger", "Block Invalid Updates"])


LESSON("Core", "Functions and stored procedures", """
<p>Databases let you put code next to the data:</p>
<ul>
<li><b>User-defined functions</b> (scalar) and <b>aggregates</b>: PostgreSQL CREATE FUNCTION, BigQuery/Snowflake UDFs, and in SQLite <code>conn.create_function</code> / <code>create_aggregate</code> from Python.</li>
<li><b>Stored procedures</b> (PostgreSQL, MySQL, SQL Server): named routines with parameters, variables, IF/LOOP and transaction control, called with CALL. They keep multi-step operations atomic and close to the data, but are harder to version, test and scale than application code.</li>
</ul>
<pre><code class="py">CREATE PROCEDURE transfer(src INT, dst INT, amt NUMERIC)
LANGUAGE plpgsql AS $$
BEGIN
  UPDATE accounts SET balance = balance - amt WHERE id = src;
  UPDATE accounts SET balance = balance + amt WHERE id = dst;
END $$;
CALL transfer(1, 2, 300);
</code></pre>
""", practice=["A Python Function Inside SQL", "A Custom Aggregate: Median", "A Stored-Procedure Style Transfer"])


LESSON("Advanced", "Transactions, isolation and savepoints", """
<p>A <b>transaction</b> groups statements so they all happen or none do (ACID). <b>Savepoints</b> mark points you can roll back to without abandoning the whole transaction. <b>Isolation levels</b> trade correctness for concurrency: READ COMMITTED (PostgreSQL's default) avoids dirty reads; REPEATABLE READ keeps your snapshot stable; SERIALIZABLE behaves as if transactions ran one at a time, retrying on conflicts.</p>
""", practice=["Savepoints: Partial Rollback", "Isolation Levels and Anomalies"])


LESSON("Advanced", "Indexes, normalisation, JSON and partitioning", """
<ul>
<li>A composite B-tree index on (a, b) is sorted by a then b, so it serves filters on a, or a and b — the <b>leftmost-prefix rule</b>. Check with EXPLAIN (QUERY PLAN).</li>
<li><b>Normalisation</b> removes repetition: 1NF atomic values, 2NF/3NF no column depending on part of a key or on another non-key column (functional dependencies). Analytics warehouses deliberately denormalise (star schemas) for faster reads.</li>
<li><b>JSON columns</b> (PostgreSQL JSONB, SQLite json_extract) hold flexible payloads; index the fields you filter on.</li>
<li><b>Partitioning</b> splits a big table by date or key so queries scan less and old data drops cheaply.</li>
</ul>
""", practice=["The Leftmost-Prefix Rule", "Normalise a Flat Table", "Does A Determine B?", "Query a JSON Column", "Partition a Table by Month"])
