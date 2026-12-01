"""Detailed terminology for Hard / Expert questions, keyed by topic file number.
Inserted into each topic's theory (before the practice section) by build_topics.py."""

G = {}

G["01"] = """
### Sargable predicate
**Search-ARGument-ABLE**: a filter the engine can answer with an index seek or partition prune instead of reading every row.
The rule: the indexed/partitioned column must stand **alone** on one side of the comparison.
| Not sargable (scan) | Sargable rewrite |
|---|---|
| `WHERE DATE(order_date) = '2024-05-01'` | `WHERE order_date >= '2024-05-01' AND order_date < '2024-05-02'` |
| `WHERE strftime('%Y',d) = '2024'` | `WHERE d >= '2024-01-01' AND d < '2025-01-01'` |
| `WHERE name LIKE '%son'` | store a reversed column / use full-text search |
| `WHERE id + 1 = 10` | `WHERE id = 9` |
*Why it matters at 10 years:* on a 5 TB partitioned table this is the difference between reading 1 partition and 1,000.

### Half-open interval  `[start, end)`
Include the start, exclude the end. `BETWEEN` is **closed on both ends**, so `BETWEEN '2024-01-01' AND '2024-01-31'` silently drops every timestamp on Jan 31 after midnight. Half-open ranges chain perfectly (`end` of one bucket = `start` of the next), so nothing is double counted or lost.

### Keyset (seek) pagination
`OFFSET n` makes the database read and throw away `n` rows, so page 10,000 is slow and results shift when rows are inserted. **Keyset pagination** remembers the last key of the previous page: `WHERE order_id > :last_id ORDER BY order_id LIMIT 5`. It is an index seek (constant cost) and stable. For multi-column sort use a tuple compare `(date, id) > (:d, :i)` or the expanded OR form. Requires a **unique, deterministic** sort key.

### Ties and "top N distinct values"
"Top 3 prices" is ambiguous: top 3 **rows** (`LIMIT 3`) or products priced at one of the top 3 **distinct** prices (can return more than 3 rows)? Always ask. The distinct-value form is `WHERE price IN (SELECT DISTINCT price ORDER BY price DESC LIMIT 3)` or `DENSE_RANK() <= 3`.

### Deterministic ordering
`ORDER BY` with ties gives no guarantee which tied row comes first, and it can change between runs. Add a **tiebreaker** (usually the primary key) whenever the order is observable (pagination, `LIMIT`, "first/latest" logic).
"""

G["02"] = """
### Grain
The meaning of **one row** in a table or result ("one row per order line", "one row per customer per month"). Every bug in a hard aggregation question is a grain bug. Before writing SQL say: *"input grain is X, output grain is Y"*.

### Fan-out (join multiplication)
When you join a parent to a child table, each parent row is repeated once per child. If you then `SUM` a parent column, it is **counted multiple times**.
```
orders (1 row, total=100)  JOIN  order_items (3 rows)   -> 3 rows, SUM(total)=300  (wrong!)
```
Fixes: (1) aggregate the child to the parent grain **first** in a CTE and join the 1:1 result; (2) sum a column that lives at the child grain (`quantity*unit_price`); (3) `COUNT(DISTINCT parent_id)` only for counts, never for sums. Joining **two** independent children (items **and** payments) multiplies both ways - aggregate each separately.

### Conditional aggregation
`SUM(CASE WHEN cond THEN x ELSE 0 END)` computes several filtered metrics in one pass (pivoting, return rate, funnel). `SUM(status='returned')` is the SQLite/MySQL shorthand (boolean = 0/1).

### Guarded ratio
Any division whose denominator can be 0 must be protected: `a / NULLIF(b,0)` returns NULL instead of an error. Multiply by `100.0` (decimal) **before** dividing, otherwise integer division truncates `1/3` to `0`.

### Subtotals / ROLLUP / grand total row
A report often needs detail rows plus a total. Portable approach: `UNION ALL` a second query that aggregates without the group key (`SELECT 'ALL', SUM(...)`). Warehouses offer `GROUP BY ROLLUP(a,b)` and `GROUPING SETS`; `GROUPING(col)` tells you whether a NULL is a subtotal marker or real NULL data.

### RANK ties in "peak per group"
`RANK()` returns **all** tied winners (both rows get 1); `ROW_NUMBER()` returns exactly one arbitrary winner. State which behaviour the business wants.
"""

G["03"] = """
### Three-valued logic (TRUE / FALSE / UNKNOWN)
A comparison with NULL is **UNKNOWN**, not false. `WHERE` keeps only rows that evaluate to TRUE, so UNKNOWN rows vanish. `NULL = NULL` -> UNKNOWN; `NOT UNKNOWN` -> UNKNOWN. That is why you must write `IS NULL`.

### The NOT IN trap
`x NOT IN (1, 2, NULL)` expands to `x<>1 AND x<>2 AND x<>NULL` - the last term is UNKNOWN, so the whole thing is never TRUE and **zero rows** come back. Real-world cause: a nullable `manager_id` column. Use `NOT EXISTS` (NULL-safe) or filter `WHERE col IS NOT NULL` inside the subquery.

### Anti-join / semi-join
**Semi-join**: keep left rows that *have* a match (`EXISTS`, `IN`). **Anti-join**: keep left rows that have *no* match (`NOT EXISTS`, `LEFT JOIN ... WHERE right.key IS NULL`). Neither multiplies rows, unlike a normal join.

### COALESCE, NULLIF, IFNULL
`COALESCE(a,b,c)` = first non-NULL. `NULLIF(a,b)` = NULL when equal (turns sentinel `''`/`0` into NULL). Aggregates (`SUM`, `AVG`, `COUNT(col)`) **ignore** NULLs - `AVG` divides by the non-NULL count, which changes the metric if NULL really means 0.

### Custom ordering with CASE
`ORDER BY CASE status WHEN 'completed' THEN 1 WHEN 'returned' THEN 2 ELSE 3 END` gives business order instead of alphabetical; also used to push NULLs first/last portably.
"""

G["04"] = """
### Date spine (calendar table)
A table/CTE containing **every** date in a range, generated with a recursive CTE or a calendar dimension. `LEFT JOIN` facts onto it so days with no data show **0** instead of disappearing - mandatory for rolling windows, retention and charts.

### Bucketing / truncation
Mapping a timestamp to the start of its period: day, **week**, month, quarter. In SQLite the Monday-start week is `DATE(d,'weekday 0','-6 days')`; in other engines `DATE_TRUNC('week', d)` (Monday in Postgres/Snowflake default, Sunday in some). Always state the **week start convention** (ISO weeks start on Monday).

### Date arithmetic
Subtracting dates: `JULIANDAY(b)-JULIANDAY(a)` (SQLite) = days as a decimal; `DATEDIFF`/`b - a` in other engines. `CAST(... AS INT)` for whole days. Minutes between timestamps = days * 1440.

### Time zones and DST
Store UTC; convert to a business time zone only when you bucket by *local* day. Daylight-saving days have 23 or 25 hours, so "add 24 hours" is not "next day".

### Fiscal / ISO calendars
Fiscal years, 4-4-5 retail calendars and ISO week numbers (week 1 contains the first Thursday) differ from calendar months; keep them in a **date dimension** rather than recomputing them in every query.
"""

G["05"] = """
### Self join
Joining a table to itself with two aliases to relate rows of the same entity (employee -> manager, product pairs). Each alias is treated as a separate table. Two hops (manager's manager) = join twice.

### ON vs WHERE in outer joins
In a `LEFT JOIN`, the `ON` clause decides **which right rows match**; `WHERE` runs **after** the join and removes rows. Putting `WHERE right.col = 'x'` deletes the NULL-extended rows and silently turns the LEFT JOIN into an INNER JOIN. Filters on the right table belong in `ON`.

### Pair generation (`a.id < b.id`)
To list unordered pairs (customers who share products, double bookings) join a table to itself and require `a.id < b.id`. This removes self-pairs and the mirrored duplicate (A,B) vs (B,A). Cost is O(n^2) per group, so pre-filter and aggregate first.

### Join cardinality
1:1, 1:N, N:M. A join between two N-side tables creates a many-to-many explosion. Before joining, prove one side is unique on the join key (`GROUP BY key HAVING COUNT(*)>1` returns nothing).

### Physical join algorithms (senior)
**Nested loop** (small input, indexed lookup), **hash join** (build a hash table on the smaller side), **sort-merge join** (both sides sorted on key; scales to two huge tables), **broadcast join** (copy the small table to every worker, no shuffle). **Data skew** = one key holding most rows, making one worker do most of the work; fixed by salting the key, broadcasting, or isolating the hot key.
"""

G["06"] = """
### Correlated subquery
An inner query that references a column of the outer query, so it is (logically) re-evaluated for each outer row: `price > (SELECT AVG(price) FROM products WHERE category = p.category)`. Elegant but can be O(n^2); modern optimisers often decorrelate it into a join, and a window function (`AVG(price) OVER (PARTITION BY category)`) is usually faster and clearer.

### EXISTS / NOT EXISTS
Returns TRUE as soon as **one** matching row is found (short-circuits) and ignores what you SELECT (`SELECT 1`). NULL-safe, which makes `NOT EXISTS` the preferred anti-join.

### Universal quantification ("for ALL")
SQL has no `FORALL`. Express "every employee in the department earns >= 90000" as **"there does NOT exist an employee who earns less"**: `NOT EXISTS (SELECT 1 ... WHERE salary < 90000)`. Add an `EXISTS` for the group to avoid empty groups passing vacuously.

### Relational division
"Customers who bought **all** products of category X". Method: filter to X, `GROUP BY customer HAVING COUNT(DISTINCT product) = (SELECT COUNT(*) FROM products WHERE category='X')`. Equivalent double-`NOT EXISTS` form: no product of X exists that the customer did not buy.

### Set operators
`UNION` (distinct), `UNION ALL` (keep duplicates, faster), `INTERSECT` (in both), `EXCEPT`/`MINUS` (in left not right). They compare whole rows and treat **NULL = NULL** (unlike `=`). Column counts/types must match. `A EXCEPT B` plus `B EXCEPT A` is the classic **diff** used in reconciliation.
"""

G["07"] = """
### Window function / partition / frame
`func() OVER (PARTITION BY p ORDER BY o frame)`. **Partition** = the group the calculation restarts for. **Order** = sequence inside the partition. **Frame** = the sliding set of rows around the current row used by aggregate windows.

### ROWS vs RANGE frames
`ROWS BETWEEN 2 PRECEDING AND CURRENT ROW` = exactly the current row and 2 physical rows before. `RANGE` works on **values**: all rows with the same `ORDER BY` value ("peers") are included together. **Default frame** when `ORDER BY` is present = `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, so a running `SUM` jumps by the whole tie group at once. For a row-by-row running total always write `ROWS`.

### Running / cumulative total
`SUM(x) OVER (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`. Used for running balance, cumulative new customers, Pareto cumulative %, inventory balance (negative stock detection).

### LAG / LEAD
Read a value from the previous / next row in the partition: `LAG(x, 1, default)`. Core of gaps-and-islands, "time since previous order", day-over-day change, SCD2 `valid_to = LEAD(changed_at)`.

### Top-N per group and the tiebreaker
`ROW_NUMBER() OVER (PARTITION BY g ORDER BY metric DESC, id) <= N` -> exactly N rows. Use `RANK`/`DENSE_RANK` to include ties. Without a tiebreaker in `ORDER BY` the result is non-deterministic.

### Median / percentile without a built-in
Number rows (`ROW_NUMBER`) and count (`COUNT(*) OVER`), then average the middle one or two rows: `WHERE rn IN ((n+1)/2, (n+2)/2)`. Where available use `PERCENTILE_CONT(0.5)`; at scale `approx_percentile`/t-digest.

### Rolling window
Metric over the last k rows/days (moving average, rolling 3-month revenue). `ROWS` counts rows, **not** days - if dates can be missing, join to a date spine first.
"""

G["08"] = """
### Common Table Expression (CTE)
A named, temporary result defined with `WITH name AS (...)` that exists only for one statement. Benefit: readability and reuse inside the statement. It is **not** automatically cached; many engines inline it.

### Recursive CTE: anchor, recursive member, termination
```
WITH RECURSIVE t(emp_id, path) AS (
  SELECT emp_id, name FROM employees WHERE manager_id IS NULL     -- ANCHOR: starting rows
  UNION ALL
  SELECT e.emp_id, t.path||' > '||e.name                           -- RECURSIVE MEMBER: joins to t
  FROM employees e JOIN t ON e.manager_id = t.emp_id)
SELECT * FROM t;
```
The engine runs the anchor, then repeatedly feeds the **previous iteration's rows** into the recursive member until it returns no rows (**termination**). Guard against infinite loops with a **depth counter** or by tracking a visited path (cycles in bad data).

### Hierarchy terms
**Root** (no parent), **leaf** (no children), **depth/level** (distance from root), **path** (concatenated ancestors), **subtree**, **closure table** (stores every ancestor-descendant pair for fast queries), **materialised path** (stores the path string per node).

### Date-spine generation
A recursive CTE that adds one day per iteration produces a calendar for zero-filling: `SELECT '2024-03-01' UNION ALL SELECT DATE(dt,'+1 day') FROM d WHERE dt < '2024-03-10'`.

### Aggregating a tree
"Reports under each manager (all levels)": expand `(root, descendant)` pairs recursively, then `COUNT(*) GROUP BY root`.
"""

G["09"] = """
### Duplicate vs restatement
An **exact duplicate** repeats every column (typically a retry or double load) - drop with `DISTINCT` or `ROW_NUMBER`. A **restatement/correction** has the same business key but different values (an amended order) - you keep the **latest version**, you do not blindly de-duplicate. Distinguish them: `COUNT(DISTINCT amount) > 1` for the same key = real change.

### Surrogate vs natural vs business key
A **natural/business key** has real-world meaning (email, order number); a **surrogate key** is a meaningless generated id. De-duplicate on the business key; keep the surrogate only to tie-break.

### "Keep latest per key" pattern
`ROW_NUMBER() OVER (PARTITION BY key ORDER BY updated_at DESC, id DESC) = 1`. The `id` tiebreaker makes it deterministic when two versions share a timestamp.

### Append-only (immutable) loading
Land every load as new rows with `loaded_at` metadata, never update in place; derive "current state" with the pattern above. Gives audit history and safe replays.

### Data-quality dimensions
**Uniqueness, completeness (NOT NULL), validity (accepted values/ranges), consistency (cross-table/referential), timeliness (freshness), accuracy (matches source).** Automate as tests; quarantine failing rows rather than silently dropping them.

### Idempotent load
Running the same load twice leaves the same result. Achieved by deterministic keys + upsert/`MERGE` or partition overwrite - not by hoping nobody reruns the job.
"""

G["10"] = """
### Event, event time vs processing time
An **event** is one logged user action with a timestamp. **Event time** = when it happened on the device; **processing/ingest time** = when your system received it. Sessions must use event time; the gap between them is *lateness*.

### Session and inactivity timeout
A **session** is a burst of activity by one user separated from other bursts by more than an **inactivity gap** (conventionally 30 minutes). It is a business definition, not a physical fact - write it down.

### Sessionization algorithm (4 steps)
1. `LAG(event_ts)` per user -> previous event time.
2. Flag `1` when `gap > 30 min` (or first event), else `0`.
3. Running `SUM(flag)` per user -> **session number**.
4. `GROUP BY user, session` -> start, end, event count, duration.
This "flag + running sum" trick is the same one used in merging intervals and gaps-and-islands.

### Conversion funnel
Ordered stages (view -> cart -> checkout -> purchase). **Unordered funnel** counts distinct users who ever did each stage. **Strict (ordered) funnel** requires stage N to occur **after** stage N-1 for the same user. Report **conversion from the top** and **step-to-step drop-off**.

### Time-to-convert
`MIN(first purchase ts) - MIN(first event ts)` per user; use conditional `MIN(CASE WHEN event_type='purchase' THEN event_ts END)`.

### Bounce / session length
Session length = last event - first event (a single-event session has length 0 - define how to treat bounces).
"""

G["11"] = """
### Gaps and islands
An **island** is a maximal run of consecutive values (consecutive login days); a **gap** is the missing stretch between islands. Typical asks: longest streak, all streaks, missing days, active periods.

### The ROW_NUMBER difference trick
For consecutive days: `login_date - ROW_NUMBER()` is **constant** inside an island and changes at every gap. Example: dates Jan 1,2,3,5,6 with row numbers 1..5 -> Jan 0, 0, 0, 1(Jan 5-4), 1. Group by that constant to get islands (`MIN`=start, `MAX`=end, `COUNT`=length). **De-duplicate dates first** (`DISTINCT`) or two logins on one day break the trick.

### Interval overlap
Intervals `[a_start, a_end)` and `[b_start, b_end)` overlap iff `a_start < b_end AND b_start < a_end`. Use `<=` if end dates are inclusive. Back-to-back stays (checkout = next checkin) do **not** overlap in the half-open convention.

### Merging overlapping intervals
Order by start; compute the **running max of previous end dates**; start a new group when `start > running_max_end` (or `> +1 day` if touching periods should merge); `SUM(new_group_flag)` = group id; then `MIN(start), MAX(end)` per group. An open-ended period (NULL end) is treated as `9999-12-31`.

### Concurrency / peak load
Convert each interval to events `+1` at start and `-1` at end, order by time (ends before starts at ties), running `SUM` = concurrent count; `MAX` = peak.
"""

G["12"] = """
### Cohort
A group of users defined by a shared starting event/period (month of first order, signup week). Cohort analysis compares groups born at different times on equal footing.

### Retention (N-day, month-N, rolling)
**Retention(k)** = users from the cohort active in period *k* after the start / cohort size. **Day-7 retention** (classic/bounded) counts users active **exactly** on day 7; **rolling/unbounded retention** counts users active on day 7 **or later**. **Month-1 retention** = ordered again in the next calendar month. State the definition, the denominator and whether the start day counts as day 0.

### Cohort triangle
Rows = cohort, columns = periods since start, values = % retained. Always a triangle because younger cohorts have fewer observable periods.

### Rolling distinct actives (WAU/MAU)
Distinct users in the trailing 7/30 days **ending** each date. Built by joining a date spine to activity on `activity_date BETWEEN d-6 AND d`. You cannot sum daily DAU to get WAU (users repeat) - use `COUNT(DISTINCT)`.

### Stickiness (DAU/MAU)
Daily active / monthly active users: how often monthly users show up. 20% means the average monthly user is active ~6 days a month.

### Churn, resurrection
**Churned** = active last period, inactive now. **Resurrected** = inactive last period, active now after earlier activity. Needs a zero-filled user-period spine.

### Pivot
Turn row values into columns with conditional aggregation: `SUM(CASE WHEN q=1 THEN rev END) AS q1`. Column list must be known in advance (dynamic pivots need generated SQL).
"""

G["13"] = """
### Dimension vs fact, grain, star schema
**Fact** = measurable events (orders, clicks) at a stated **grain**. **Dimension** = descriptive context (customer, product, date). **Star schema** = a fact table surrounded by denormalised dimensions; **snowflake** normalises the dimensions further.

### Surrogate key and business key
The dimension's **surrogate key** (`sk`) is a generated integer identifying one *version* of a member; the **business/natural key** (`customer_id`) is the real-world identifier shared by all versions. Facts join on the surrogate key to land on the correct historical version.

### Slowly Changing Dimension (SCD) types
| Type | Behaviour | History |
|---|---|---|
| 0 | never changes | - |
| 1 | overwrite | none |
| 2 | add a new row per change (`valid_from`, `valid_to`, `is_current`) | full |
| 3 | add a "previous value" column | one step |
| 6 | hybrid of 1+2+3 | full + current attribute |

### Validity range and half-open convention
Each SCD2 row is valid in `[valid_from, valid_to)`; the current row has `valid_to = '9999-12-31'` (or NULL) and `is_current = 1`. Using half-open ranges guarantees exactly **one** version matches any date; with inclusive `BETWEEN` a change-day can match two rows.

### Point-in-time (as-of) join
Attribute the fact to the dimension version that was **valid at event time**: `JOIN dim d ON d.cid = f.cid AND f.order_date >= d.valid_from AND f.order_date < d.valid_to`. Joining to `is_current = 1` instead rewrites history (all old revenue moves to today's city).

### SCD2 load logic
Hash the tracked attributes; if staging hash differs from the current row: **close** the old row (`valid_to = load_ts`, `is_current = 0`) and **insert** a new row. Must be idempotent - rerunning must not create another version.

### Late-arriving dimension / inferred member
A fact arrives before its dimension row. Insert a placeholder (**inferred member**) with the key and "Unknown" attributes, then update/version it when the real data arrives.
"""

G["14"] = """
### Drawdown
How far a value has fallen from its **previous peak**: `close / running_max_close - 1`. **Maximum drawdown** = the worst (most negative) value over the period; a risk metric. Needs a **running max** window: `MAX(close) OVER (PARTITION BY ticker ORDER BY dt ROWS UNBOUNDED PRECEDING)`.

### Pareto / ABC analysis (80/20)
Rank items by contribution, compute **cumulative percent** of the total; the items that take you to 80% are the "vital few". Needs `SUM(x) OVER (ORDER BY x DESC)` divided by `SUM(x) OVER ()`. Return rows up to and including the first one crossing the threshold by comparing to the **previous** cumulative value (`LAG`).

### Returns and growth rates
**Day-over-day return** = `(close - prev) / prev`. **YoY / WoW / MoM growth** = `(current - previous_period) / previous_period`, with `LAG(x, 12)` for monthly YoY (requires no missing months -> date spine). Always guard `prev = 0`.

### Moving average
`AVG(x) OVER (ORDER BY dt ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)` smooths noise. `ROWS` = rows, not calendar days.

### Forward fill (last observation carried forward)
Fill NULL/missing values with the last known value. Portable: a running `COUNT(value)` forms a group id (increments on each non-NULL), then `MAX(value)` per group. `LAST_VALUE(x IGNORE NULLS)` where supported.

### Percentile, median, quartile
Value below which p% of data falls. Median = p50. Exact versions need a sort; approximate sketches (**t-digest, HyperLogLog for distinct counts**) trade tiny error for big speed.
"""

G["15"] = """
### Nth highest with ties
`DENSE_RANK() = N` returns the Nth highest **distinct** value (ties share a rank, no gaps) - the correct tool for "2nd highest salary". `RANK` would skip a number after ties; `ROW_NUMBER` ignores ties.

### Consecutive-row problems ("seats")
Find runs of adjacent ids that satisfy a condition. Options: self-join on `id+1`, `LAG/LEAD` checks, or the gaps-and-islands trick (`id - ROW_NUMBER()`). Know all three.

### Latest-record logic
"Customers whose **most recent** order is returned": rank orders per customer newest first and filter `rn = 1 AND status = 'returned'`. Filtering `status='returned'` *before* ranking answers a different question (have they ever returned).

### Share-of-total
`100.0 * part / SUM(part) OVER (PARTITION BY group)` or grouped `MAX(x)/SUM(x)`; always state the denominator.

### Interview technique
Restate -> clarify grain/ties/NULLs -> simple version -> edge-case test -> optimise. Interviewers grade the *process* as much as the result.
"""

G["16"] = """
### Query execution & the optimiser
Parse -> bind -> **cost-based optimisation** (chooses join order and access paths using table **statistics**) -> execute. `EXPLAIN` shows the chosen plan; `EXPLAIN ANALYZE` adds real timings and row counts. **Cardinality estimate** = optimiser's guess of rows; large mismatches versus actual mean stale statistics and bad plans.

### Index types and rules
A **B-tree index** keeps keys sorted for equality, range and ORDER BY. **Composite index** `(a,b,c)`: usable by the **leftmost prefix** (`a`, `a,b`, ...); order columns **equality first, then range, then sort**. **Covering index** contains every column the query needs, avoiding the table lookup. Indexes speed reads and cost writes/storage.

### Scan types
**Full table scan** (read everything), **index seek** (jump to matches), **index scan** (walk the index), **partition pruning** (skip partitions that cannot match), **predicate pushdown** (apply filters at storage/Parquet level).

### Partitioning, clustering, bucketing
**Partitioning**: physically split by a low-cardinality column (date) so queries prune whole folders. **Clustering / sort keys / Z-order**: order data inside partitions so min/max statistics skip files. **Bucketing**: hash rows into a fixed number of buckets on the join key to avoid a shuffle.

### Data skew
Uneven key distribution (one customer = 40% of rows) overloads a single worker. Remedies: **salting** (append a random suffix, aggregate in two phases), broadcast the small side, isolate the hot key, adaptive query execution.

### Shuffle
Moving data between workers to regroup by key (for `GROUP BY`, joins, windows). The most expensive step in distributed engines; minimise by filtering early, pre-aggregating and reusing the same partitioning.

### OLTP vs OLAP, row vs column store, lakehouse
OLTP: many small transactions, row store. OLAP: few huge scans/aggregations, **columnar** storage (reads only needed columns, compresses well). **Lakehouse** (Delta/Iceberg/Hudi): open files on object storage with ACID, time travel and schema evolution.
"""

G["17"] = """
### Idempotency
An operation that produces the **same final state however many times it runs**. The foundation of safe retries and backfills: `MERGE`/upsert on a key, `INSERT OR REPLACE`, partition overwrite (`INSERT OVERWRITE`), never blind `INSERT` of a batch that may be re-run.

### MERGE / UPSERT
`MERGE INTO target USING source ON key WHEN MATCHED [AND changed] THEN UPDATE WHEN NOT MATCHED THEN INSERT [WHEN NOT MATCHED BY SOURCE THEN DELETE]`. The `AND changed` (hash compare) avoids rewriting unchanged rows. Postgres: `INSERT ... ON CONFLICT DO UPDATE`; MySQL: `ON DUPLICATE KEY UPDATE`; SQLite: `INSERT ... ON CONFLICT`.

### Incremental load, watermark, high-water mark
Load only new/changed rows since the last successful run. The **watermark** is the stored max `updated_at`/offset processed. Re-read a small **overlap window** (e.g. last 2 days) and de-duplicate, because late rows arrive after the watermark moved.

### CDC (Change Data Capture)
Reading the source database's transaction log to get every insert/update/delete with order (`op`, `lsn`/`change_id`, `ts`). Captures hard deletes and intermediate versions which timestamp-based extraction misses.

### Delivery semantics
**At-most-once** (may lose), **at-least-once** (may duplicate), **exactly-once** (effect happens once). In practice: *at-least-once delivery + idempotent writes = effectively exactly-once*.

### Backfill
Re-processing historical partitions (bug fix, new column). Safe recipe: parameterise by date, run in chunks, write to a shadow table, validate counts/sums, then atomically swap.

### ACID and isolation levels
**A**tomic, **C**onsistent, **I**solated, **D**urable. Isolation anomalies: **dirty read**, **non-repeatable read**, **phantom read**, **write skew**. Levels: READ UNCOMMITTED < READ COMMITTED < REPEATABLE READ/SNAPSHOT < SERIALIZABLE.

### DELETE vs TRUNCATE vs DROP
DELETE: row-by-row, logged, `WHERE`. TRUNCATE: deallocates pages, fast, no `WHERE`. DROP: removes the table definition too.
"""

G["18"] = """
### Rate metrics (CTR, acceptance, cancellation)
Always define **numerator, denominator and eligible population**. **CTR** = clicks / impressions. **Acceptance rate** = accepted requests / requests sent. **Cancellation rate** = cancelled trips / all requested trips **among eligible (non-banned) users**. Compute from summed counts, never "average of averages", and guard zero denominators.

### Minimum-volume threshold
Ranking rates without a volume floor lets 1 click / 1 impression (100% CTR) beat a real ad. Filter with `HAVING impressions >= 50` first - it is a statistical-significance guard.

### Click fraud / invalid traffic
Clicks that cannot be legitimate: **no preceding impression** by that user for that ad, impossibly fast after the impression, or abnormal rates per user/IP. Detect with `NOT EXISTS` on an earlier impression.

### Social graph terms
**Edge** = relationship (friendship), **node** = user. **Symmetric/undirected**: store both directions or a canonical `(min,max)` pair. **Mutual friends**: self-join edges on the shared friend. **People-you-may-know**: pairs with >= k mutual friends who are not yet connected (`NOT EXISTS`). **Degree** = number of friends; high-degree "celebrity" nodes cause skew.

### DAU, WAU, MAU, stickiness, D7 retention
Daily/weekly/monthly **active users** = distinct users with activity in the period. **Stickiness** = DAU / MAU. **D7 retention** = share of a start-day cohort active exactly 7 days later.

### Reconciliation (payments)
Compare two systems at the same grain (order). Classify: **missing** (no payment), **short-paid**, **over-paid**, **duplicate**, **matched** (within a tolerance such as 0.01 to absorb float rounding).

### Inventory running balance
`SUM(qty) OVER (PARTITION BY sku ORDER BY date, move_id)`; the first row where balance < 0 is when stock went negative (oversell / data error).

### Interval occupancy and double booking
Overlap test `a.checkin < b.checkout AND b.checkin < a.checkout`. **Occupancy** nights = days in the month covered: clip each stay to the month with `MIN(checkout, month_end) - MAX(checkin, month_start)`. Prevention needs a write-time constraint (exclusion constraint / lock), not just detection queries.
"""

G["19"] = """
### Medallion layers (bronze / silver / gold)
**Bronze** = raw, append-only landing (keeps everything incl. duplicates and bad rows, plus `loaded_at`). **Silver** = cleaned, de-duplicated, typed, conformed. **Gold** = business-ready marts/aggregates for BI. Reprocess upward from bronze whenever logic changes.

### Late-arriving data
Records whose event date is **older** than the time they are loaded (`loaded_at - event_date` large). Consequences: closed reports change. Handle with overlap windows, partition re-processing, and a documented **lateness SLA/allowed lateness**.

### Change Data Capture log semantics
Operation codes **I/U/D**. **Current state** = the last operation per entity ordered by `(changed_at, change_id)`; if the last op is `D` the entity is deleted. A **delete followed by re-insert** is a new lifetime. When two changes share a timestamp, the **log sequence number / change_id** is the tie-breaker - never trust timestamps alone.

### Building SCD2 from CDC
Each I/U row becomes a version: `valid_from = changed_at`, `valid_to = LEAD(changed_at) OVER (PARTITION BY entity ORDER BY changed_at, change_id)` (NULL for the latest). A delete row **closes** the previous version but is not itself a version.

### Reconciliation / data diff
Aggregate both sides to a common grain; `FULL OUTER JOIN` (or `EXCEPT` both directions) to find **missing**, **extra** and **changed** rows; compare counts, sums and per-partition checksums; apply a **tolerance** to floats; alert above thresholds.

### Anomaly detection with a trailing baseline
Compare today's value with the average of the previous N days **excluding today** (`ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING`), flag when `ABS(value - baseline) > k * baseline` (or beyond k standard deviations). Require a full baseline window before alerting to avoid false alarms at the start of the series.

### Restatement
A later load corrects an earlier value. Track versions with `LAG(amount) OVER (PARTITION BY id ORDER BY loaded_at)` and report `% change`; downstream aggregates must be recomputed.

### Data freshness / SLA / SLO
**Freshness** = how stale the newest data is. **SLA** = promise to consumers (ready by 07:00); **SLO** = internal target; monitor `max(event_ts)` lag and partition arrival.
"""

G["20"] = """
### Grain, keys and contracts
**Grain** = what one row means; **keys** = how rows are uniquely identified; a **data contract** is an agreed, versioned schema + semantics + SLAs between producer and consumers, enforced by tests.

### Batch vs streaming, lambda vs kappa
**Batch** processes bounded data on a schedule; **streaming** processes unbounded data continuously. **Lambda** = separate batch and speed layers; **Kappa** = one streaming engine, replay the log for reprocessing.

### Exactly-once, idempotency, watermark
See topic 17. A **watermark** says "all events with time <= T have arrived"; windows close once the watermark passes, and later events are dropped or routed to a **late-data** path.

### Lineage, catalog, observability
**Lineage** = which upstream sources/transformations produce a dataset (impact analysis). **Catalog** = searchable metadata/ownership. **Observability** = freshness, volume, schema and distribution monitoring with alerting.

### Governance and PII
Classify sensitive columns, **pseudonymise/tokenise**, restrict access (RBAC, row/column-level security), honour **right-to-erasure** (GDPR) through key-based deletes and partition rewrites.

### Cost and performance levers
Partition/column pruning, incremental models, materialised aggregates, right-sizing compute with auto-suspend, avoiding repeated full scans, file compaction (small-files problem).

### STAR answer format (behavioural)
**S**ituation, **T**ask, **A**ction, **R**esult - quantify the result (hours saved, $ cost, % latency) and name what you would do differently.
"""


# ---------------------------------------------------------------------------
# Abbreviations (matched case-sensitively as whole words)
ABBR = {
 "CTE": ("Common Table Expression", "Named temporary result defined with WITH; lives for one statement."),
 "CDC": ("Change Data Capture", "Reading the source DB's transaction log to get every insert/update/delete in order."),
 "SCD": ("Slowly Changing Dimension", "A dimension whose attributes change over time (customer city); types 1/2/3/6 define how history is kept."),
 "SCD2": ("Slowly Changing Dimension Type 2", "A new row per change with valid_from / valid_to / is_current - keeps full history."),
 "DAU": ("Daily Active Users", "Distinct users with activity on a day."),
 "WAU": ("Weekly Active Users", "Distinct users active in a 7-day window (not the sum of DAU)."),
 "MAU": ("Monthly Active Users", "Distinct users active in a 30-day / calendar-month window."),
 "CTR": ("Click-Through Rate", "clicks / impressions (usually x100 for %)."),
 "AOV": ("Average Order Value", "Revenue / number of orders."),
 "YoY": ("Year over Year", "Growth vs the same period last year: (current - last_year) / last_year."),
 "WoW": ("Week over Week", "Growth vs the previous week."),
 "MoM": ("Month over Month", "Growth vs the previous month."),
 "D7": ("Day-7 (retention)", "Share of a start-day cohort active exactly 7 days later."),
 "ETL": ("Extract, Transform, Load", "Transform data before loading it into the warehouse."),
 "ELT": ("Extract, Load, Transform", "Load raw data first, transform inside the warehouse with SQL."),
 "OLTP": ("Online Transaction Processing", "Many small reads/writes, row store (operational DBs)."),
 "OLAP": ("Online Analytical Processing", "Few huge scans/aggregations, usually columnar warehouses."),
 "ACID": ("Atomicity, Consistency, Isolation, Durability", "Guarantees of a reliable transaction."),
 "DDL": ("Data Definition Language", "CREATE / ALTER / DROP - defines structure."),
 "DML": ("Data Manipulation Language", "INSERT / UPDATE / DELETE / MERGE - changes data."),
 "PK": ("Primary Key", "Column(s) uniquely identifying a row, NOT NULL."),
 "FK": ("Foreign Key", "Column referencing another table's key (the N side of a relationship)."),
 "ER": ("Entity-Relationship (diagram)", "Picture of tables and how they relate."),
 "SLA": ("Service Level Agreement", "Promise to consumers, e.g. data ready by 07:00."),
 "SLO": ("Service Level Objective", "Internal target that backs an SLA."),
 "LSN": ("Log Sequence Number", "Monotonic id of a log entry - the safe tie-breaker for CDC ordering."),
 "DQ": ("Data Quality", "Checks for uniqueness, completeness, validity, consistency, freshness."),
 "DE": ("Data Engineer / Data Engineering", "Role/discipline building data pipelines and platforms."),
 "PII": ("Personally Identifiable Information", "Data identifying a person; needs masking and access control."),
 "GDPR": ("General Data Protection Regulation", "EU privacy law incl. the right to erasure."),
 "UTC": ("Coordinated Universal Time", "Reference time zone for storing timestamps."),
 "ISO": ("International Organization for Standardization", "ISO weeks start Monday; week 1 contains the first Thursday."),
 "LPA": ("Lakhs Per Annum", "Indian salary unit (1 LPA = 100,000 INR a year); 1 Cr = 100 LPA."),
 "TTL": ("Time To Live", "How long data is kept before expiring."),
 "HLL": ("HyperLogLog", "Probabilistic sketch for approximate distinct counts."),
 "KPI": ("Key Performance Indicator", "A headline business metric."),
 "BI": ("Business Intelligence", "Dashboards and reporting tools reading the warehouse."),
 "AQE": ("Adaptive Query Execution", "Spark feature that re-plans at runtime (skew joins, partition coalescing)."),
 "SQL": ("Structured Query Language", "Declarative language for relational data."),
 "UDF": ("User-Defined Function", "Custom function; often slow because the optimiser cannot see inside it."),
 "OLAP": ("Online Analytical Processing", "Analytical workloads over large datasets."),
 "CSV": ("Comma-Separated Values", "Plain-text tabular file format."),
 "LTV": ("Lifetime Value", "Total revenue expected from a customer over their lifetime."),
 "SKU": ("Stock Keeping Unit", "Identifier of a distinct sellable/stocked item."),
 "ROI": ("Return on Investment", "(gain - cost) / cost."),
}

# SQL constructs (matched case-insensitively as whole words in the reference solution / prompt)
SQLK = {
 "ROW_NUMBER": "Window function: unique 1..n inside each partition by ORDER BY (no ties).",
 "RANK": "Window function: ties share a rank and leave gaps (1,1,3).",
 "DENSE_RANK": "Window function: ties share a rank, no gaps (1,1,2).",
 "NTILE": "Window function: splits rows into n equal buckets (quartiles = NTILE(4)).",
 "LAG": "Window function: value from the previous row in the partition.",
 "LEAD": "Window function: value from the next row in the partition.",
 "OVER": "Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame).",
 "PARTITION": "PARTITION BY restarts a window calculation for each group without collapsing rows.",
 "ROWS": "Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW).",
 "UNBOUNDED": "UNBOUNDED PRECEDING = from the first row of the partition.",
 "RECURSIVE": "WITH RECURSIVE: a CTE with an anchor part and a recursive part that references itself.",
 "COALESCE": "Returns the first non-NULL argument.",
 "NULLIF": "Returns NULL when both arguments are equal (guards divide-by-zero).",
 "EXISTS": "TRUE if the subquery returns at least one row (short-circuits).",
 "HAVING": "Filters groups after aggregation (WHERE filters rows before).",
 "EXCEPT": "Set operator: rows in the left query that are not in the right (MINUS in Oracle).",
 "INTERSECT": "Set operator: rows present in both queries.",
 "UNION": "Set operator: append results; UNION removes duplicates, UNION ALL keeps them.",
 "DISTINCT": "Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)).",
 "STRFTIME": "SQLite date formatter: STRFTIME('%Y-%m', d) -> 'YYYY-MM'; '%w' = weekday 0 (Sun)-6.",
 "JULIANDAY": "SQLite: date as a decimal day number; subtract two to get days between.",
 "CAST": "Converts a value to another type, e.g. CAST(x AS INT).",
 "USING": "Join shortcut when both tables share the column name: JOIN t USING(id).",
 "LIMIT": "Returns only the first n rows (TOP / FETCH FIRST in other engines).",
 "CASE": "Conditional expression: CASE WHEN cond THEN a ELSE b END.",
 "LIKE": "Pattern match: % = any characters, _ = one character.",
 "BETWEEN": "Inclusive range test (both ends included) - avoid for timestamps.",
 "ABS": "Absolute value.",
 "ROUND": "Rounds a number to n decimals.",
 "SUBSTR": "Substring: SUBSTR(text, start, length), 1-based.",
}


# ---- additional terminology found missing in the Hard/Expert audit ----
def _add(k, text):
    G[k] = G.get(k, "").rstrip() + "\n\n" + text.strip() + "\n"

_add("05", """
### Anti-join
Rows in A with **no match** in B. Three spellings: `LEFT JOIN b ... WHERE b.key IS NULL`, `NOT EXISTS (SELECT 1 FROM b WHERE b.key = a.key)`, and `NOT IN` (avoid: breaks on NULLs). Example: customers with no orders = `FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL`.

### Filter in ON vs WHERE (outer joins)
For a LEFT JOIN, a condition in `ON` decides **which right rows match** (unmatched left rows survive with NULLs); a condition on the right table in `WHERE` runs **after** the join and removes the NULL rows, silently turning the LEFT JOIN into an INNER JOIN. Example: `LEFT JOIN orders o ON o.customer_id=c.id AND o.status='completed'` keeps customers with no completed orders; moving the status test to WHERE drops them.

### CROSS JOIN and the Cartesian product
Every row of A paired with every row of B (n x m rows). Useful on purpose to build a grid (all customers x all months) that is then LEFT JOINed to facts so missing combinations show as 0. An accidental one (missing join condition) is a classic cause of exploding row counts.

### Self-join for pairs (market-basket / co-occurrence)
Join a table to itself on the same group key (`a.order_id = b.order_id`) with `a.product_id < b.product_id` to list each unordered pair **once** (`<>` would give both (A,B) and (B,A) and `=` would pair an item with itself). Counting pairs per order gives **support** (how often two products appear together). **Lift** = support(A,B) / (support(A) x support(B)); lift > 1 means they are bought together more than chance.

### Set similarity (Jaccard)
Similarity of two sets = size of intersection / size of union. For customers A and B, `COUNT(shared products) / (COUNT(A) + COUNT(B) - shared)`. Computed with a self-join on product_id grouped by the customer pair. Same idea powers "people you may know" (count **mutual friends** = shared neighbours).
""")

_add("09", """
### Reload / restatement
A source sends the same business key again with corrected values. **Latest load wins** means keep the row with the greatest `loaded_at` (tie-break with a sequence id). **Inconsistent reloads** are keys whose repeated loads disagree: `GROUP BY key HAVING COUNT(DISTINCT amount) > 1`. Detecting these is a data-quality check; resolving them is a business rule.

### Bulk / outlier lines
A bulk line is a row far larger than its peers (e.g. quantity above a threshold). Hard questions combine it with grain: "orders that have more than one line **and** one bulk line" needs `GROUP BY order_id HAVING COUNT(*) > 1 AND MAX(qty) >= threshold`, not a row-level filter.
""")

_add("11", """
### Merging overlapping intervals
Sort by start; keep a running **maximum end** with `MAX(end) OVER (ORDER BY start ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)`. A row starts a **new block** when its start is greater than that running max (a gap). A running sum of that 0/1 flag labels each merged block; then `MIN(start), MAX(end)` per block. Example: (1-5),(3-8),(10-12) -> (1-8),(10-12).

### Gap threshold
The maximum silence still considered "the same run/session". Streaks use 1 day; sessions often use 30 minutes. A gap **greater than** the threshold starts a new group, so define whether the boundary is `>` or `>=`.
""")

_add("12", """
### Binge / threshold-day logic
"Binge days" = days on which a user did more than N things (e.g. watched 5+ titles). Pattern: aggregate to the **user-day grain** first (`GROUP BY user_id, day HAVING COUNT(DISTINCT title_id) >= 5`), then count those days. Aggregating twice (day, then user) is the standard two-level group-by.

### Stickiness (DAU/MAU)
Daily active users divided by monthly active users for the same day/window. Near 1 means users come back almost every day; 0.2 means about 6 days a month. Because MAU is a distinct count over a **window**, it cannot be summed from daily numbers.
""")

_add("14", """
### Z-score and anomaly thresholds
`z = (value - mean) / stddev` says how many standard deviations a point is from normal; |z| > 3 is a common alert. SQLite lacks STDDEV, so compute `AVG(x*x) - AVG(x)*AVG(x)` for variance, or compare with a simple **baseline** (trailing 7-day average +/- percentage band). Always exclude the current point from its own baseline.

### Week-over-week (WoW) change
`(this_week - last_week) / NULLIF(last_week, 0)`. Get last week with `LAG(x) OVER (ORDER BY week)`. NULLIF avoids divide-by-zero; the first week has no previous value and returns NULL, which is correct.

### Forward-fill
Carry the last known value into later gaps (prices that only change on some days). Spine the dates, LEFT JOIN the facts, then take the latest non-NULL value up to each date: a correlated subquery `ORDER BY date DESC LIMIT 1`, or a running `MAX(date_with_value)` window followed by a self-lookup.
""")

# Worked examples shown next to abbreviations / keywords
EX = {
 "CTE": "WITH recent AS (SELECT * FROM orders WHERE order_date >= '2024-01-01') SELECT COUNT(*) FROM recent;",
 "CDC": "Log: (lsn=101, U, order 7 amount 50) then (lsn=102, U, order 7 amount 60) -> current amount is 60 (highest LSN).",
 "SCD": "Customer moves Pune -> Delhi: Type 1 overwrites city, Type 2 adds a new row and closes the old one.",
 "SCD2": "(cust 1, Pune, 2023-01-01, 2023-06-30, 0), (cust 1, Delhi, 2023-07-01, 9999-12-31, 1).",
 "DAU": "COUNT(DISTINCT user_id) for one event_date.",
 "WAU": "COUNT(DISTINCT user_id) over the last 7 days, not SUM of 7 DAUs.",
 "MAU": "COUNT(DISTINCT user_id) over the last 30 days.",
 "CTR": "50 clicks / 1000 impressions = 5%.",
 "AOV": "Revenue 10,000 / 40 orders = 250.",
 "YoY": "Revenue 120 this Jan vs 100 last Jan -> (120-100)/100 = +20%.",
 "WoW": "(this_week - last_week) / NULLIF(last_week,0).",
 "MoM": "Feb 90 vs Jan 100 -> -10%.",
 "D7": "100 users signed up on day 0, 18 returned on day 7 -> D7 retention 18%.",
 "ETL": "Clean and aggregate in Spark, then load only the result into the warehouse.",
 "ELT": "Land raw files in the lake/warehouse, then run SQL (dbt) to build tables.",
 "OLTP": "Placing an order: INSERT one row, millisecond latency.",
 "OLAP": "Revenue by month for 5 years: scan billions of rows.",
 "ACID": "Transfer 100: debit and credit both commit or both roll back (atomicity).",
 "DDL": "CREATE TABLE t (id INT PRIMARY KEY);",
 "DML": "UPDATE orders SET status='shipped' WHERE id=7;",
 "PK": "customers.id uniquely identifies each customer.",
 "FK": "orders.customer_id REFERENCES customers(id).",
 "ER": "customers 1--N orders 1--N order_items N--1 products.",
 "SLA": "Dashboard tables refreshed by 07:00 IST on 99% of days.",
 "SLO": "Internal target: pipeline finishes by 06:30 so the 07:00 SLA has buffer.",
 "LSN": "Order CDC rows by LSN, not by timestamp, because timestamps can tie.",
 "DQ": "Checks: order_id unique, amount NOT NULL, status in an allowed list, loaded today.",
 "DE": "Builds ingestion, modelling and quality checks so analysts can trust data.",
 "PII": "Email, phone, address -> hash or mask in analytics tables.",
 "GDPR": "On an erasure request delete or anonymise that user's rows everywhere.",
 "UTC": "Store 2024-03-01T10:00:00Z, convert to IST (+05:30) only for display.",
 "ISO": "STRFTIME('%W', d) is Monday-based week number in SQLite.",
 "LPA": "50 LPA = 5,000,000 INR per year; 1 Cr = 100 LPA.",
 "TTL": "Keep raw logs 30 days, then delete automatically.",
 "HLL": "APPROX_COUNT_DISTINCT(user_id) gives about 2% error using little memory.",
 "KPI": "Monthly revenue, D7 retention, order success rate.",
 "BI": "Tableau / Power BI / Looker dashboard reading a gold table.",
 "AQE": "Spark splits one huge skewed partition at runtime so a join does not stall.",
 "SQL": "SELECT name FROM customers WHERE city='Pune';",
 "UDF": "A Python UDF blocks predicate pushdown; prefer built-in functions.",
 "CSV": "id,name,city  /  1,Asha,Pune",
 "LTV": "Customer spent 12,000 over 3 years and is expected to continue -> LTV about 20,000.",
 "SKU": "TSHIRT-RED-M is one SKU; TSHIRT-RED-L is another.",
 "ROI": "Spend 100, gain 150 -> (150-100)/100 = 50%.",
}
EX_SQL = {
 "ROW_NUMBER": "ROW_NUMBER() OVER (PARTITION BY email ORDER BY loaded_at DESC) -> 1 = latest row.",
 "RANK": "Salaries 90,90,80 -> ranks 1,1,3.",
 "DENSE_RANK": "Salaries 90,90,80 -> 1,1,2 (use for Nth highest).",
 "NTILE": "NTILE(4) OVER (ORDER BY revenue) -> quartile 1..4.",
 "LAG": "amount - LAG(amount) OVER (ORDER BY order_date) = change vs previous order.",
 "LEAD": "LEAD(event_time) OVER (PARTITION BY user_id ORDER BY event_time) = next event.",
 "OVER": "SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total.",
 "PARTITION": "PARTITION BY region -> running total restarts in every region.",
 "ROWS": "AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average.",
 "UNBOUNDED": "SUM(x) OVER (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) = running total.",
 "RECURSIVE": "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<5) SELECT * FROM n;",
 "COALESCE": "COALESCE(discount, 0) turns NULL into 0.",
 "NULLIF": "revenue / NULLIF(orders, 0) -> NULL instead of an error when orders = 0.",
 "EXISTS": "WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) = customers without orders.",
 "HAVING": "GROUP BY customer_id HAVING COUNT(*) > 3.",
 "EXCEPT": "SELECT id FROM a EXCEPT SELECT id FROM b = ids only in a.",
 "INTERSECT": "SELECT id FROM a INTERSECT SELECT id FROM b = ids in both.",
 "UNION": "UNION removes duplicates; UNION ALL keeps them (faster).",
 "DISTINCT": "COUNT(DISTINCT customer_id) = unique customers.",
 "STRFTIME": "STRFTIME('%Y-%m', order_date) -> '2024-03'.",
 "JULIANDAY": "JULIANDAY('2024-03-10') - JULIANDAY('2024-03-01') = 9 days.",
 "CAST": "CAST('42' AS INTEGER) = 42; CAST(a AS REAL)/b avoids integer division.",
 "USING": "FROM orders JOIN customers USING (customer_id).",
 "LIMIT": "ORDER BY revenue DESC LIMIT 3 = top 3.",
 "CASE": "CASE WHEN amount >= 1000 THEN 'big' ELSE 'small' END.",
 "LIKE": "name LIKE 'A%' = starts with A; '%son' = ends with son.",
 "BETWEEN": "x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive).",
 "ABS": "ABS(-5) = 5.",
 "ROUND": "ROUND(3.14159, 2) = 3.14.",
 "SUBSTR": "SUBSTR('Hello', 2, 3) = 'ell'.",
}

import re as _re


def terms_for(*texts):
    """Return [(term, full, explanation)] for abbreviations/SQL constructs found in the given texts."""
    blob = "\n".join(texts)
    out = []
    for k, (full, exp) in ABBR.items():
        if _re.search(r"(?<![A-Za-z0-9_])" + _re.escape(k) + r"(?![A-Za-z0-9_])", blob):
            out.append((k, full, exp + (" Example: " + EX[k] if k in EX else "")))
    for k, exp in SQLK.items():
        if _re.search(r"(?<![A-Za-z0-9_])" + k + r"(?![A-Za-z0-9_])", blob, _re.I):
            out.append((k, "SQL", exp + (" Example: " + EX_SQL[k] if k in EX_SQL else "")))
    return out
