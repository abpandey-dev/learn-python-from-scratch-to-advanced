from lib import *

THEORY("SQL sub-languages", """
<table>
<tr><th>Part</th><th>Statements</th></tr>
<tr><td>DDL — definition</td><td>CREATE, ALTER, DROP, TRUNCATE, CREATE INDEX / VIEW / TRIGGER</td></tr>
<tr><td>DML — manipulation</td><td>INSERT, UPDATE, DELETE, MERGE / UPSERT</td></tr>
<tr><td>DQL — query</td><td>SELECT</td></tr>
<tr><td>DCL — control</td><td>GRANT, REVOKE</td></tr>
<tr><td>TCL — transactions</td><td>BEGIN, COMMIT, ROLLBACK, SAVEPOINT</td></tr>
</table>
""")

FAQ("View vs materialised view?", "<p>A view stores only the query and runs it every time, so it's always fresh but costs compute per read. A materialised view stores the result, so reads are fast but data is stale until refreshed.</p>")
FAQ("What are triggers good and bad for?", "<p>Good for audit logs, enforcing invariants and keeping derived data consistent in the same transaction. Bad when they hide business logic, chain unexpectedly, or slow down bulk writes.</p>")
FAQ("Stored procedure vs function?", "<p>A function returns a value and can be used inside queries; a procedure is called on its own (CALL), may return nothing, and can manage transactions. Both run inside the database.</p>")
FAQ("DELETE vs TRUNCATE vs DROP?", "<p>DELETE removes chosen rows (logged, fires triggers, can roll back); TRUNCATE empties the whole table quickly; DROP removes the table itself.</p>")
FAQ("What is normalisation and when do you denormalise?", "<p>Normalisation organises tables so each fact is stored once (1NF–3NF/BCNF), avoiding update anomalies. Denormalise for read-heavy analytics or hot paths, accepting duplication for fewer joins.</p>")
FAQ("Why doesn't my composite index get used?", "<p>Common causes: the filter skips the index's first column, a function or cast wraps the indexed column, low selectivity makes a scan cheaper, or statistics are stale. EXPLAIN shows the plan.</p>")
FAQ("What does each isolation level prevent?", "<p>READ COMMITTED prevents dirty reads; REPEATABLE READ also non-repeatable reads; SERIALIZABLE also phantoms and write skew. Higher levels mean more blocking or retries.</p>")
