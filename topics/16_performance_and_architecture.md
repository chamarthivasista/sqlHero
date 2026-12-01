# 16 · Performance, Indexing & Query Plans (theory)

## How a query runs
Parse → bind → **optimize (cost-based)** → execute. Inspect with `EXPLAIN` / `EXPLAIN ANALYZE` (SQLite: `EXPLAIN QUERY PLAN`).
Try: `python3 practice.py run "EXPLAIN QUERY PLAN SELECT * FROM orders WHERE customer_id=5"` then `CREATE INDEX` via `sqlite3 practice.db` and compare.

## Indexes (row stores)
- B-tree: equality + range + ordering. Composite index `(a,b)` helps `a`, `a AND b`, not `b` alone (leftmost prefix).
- Covering index: contains all needed columns → no table lookup.
- Cost: slower writes, more storage. Low-cardinality columns rarely benefit.
- **Sargable** predicates use indexes: `col >= x`; non-sargable: `FUNCTION(col) = x`, `col + 1 = x`, leading-wildcard `LIKE '%x'`, implicit casts.

## Analytical / distributed engines (Snowflake, BigQuery, Redshift, Spark)
- **Columnar** storage → select only needed columns; avoid `SELECT *`.
- **Partitioning** (by date) → partition pruning; **clustering/sort keys** → data skipping.
- **Predicate pushdown**, column pruning, compression.
- **Joins**: broadcast small dimension; shuffle large-large; fix **skew** (salting, filter hot keys).
- **Shuffle** is the expensive step: GROUP BY, JOIN, window PARTITION BY, DISTINCT.
- Approximate functions: `APPROX_COUNT_DISTINCT` (HyperLogLog).
- Avoid many small files; materialize heavy intermediate results; incremental models instead of full refresh.

## Query tuning checklist
1. Filter early, select fewer columns.
2. Pre-aggregate before joining.
3. Replace correlated subqueries with joins/windows.
4. `UNION ALL` over `UNION`; `EXISTS` over `IN` for big lists.
5. Avoid `DISTINCT` as a band-aid for join duplication — fix the join.
6. Look at the plan: scans vs seeks, row estimates vs actuals, spills.

## OLTP vs OLAP
| | OLTP | OLAP |
|---|---|---|
| Workload | many small reads/writes | big scans/aggregations |
| Storage | row | columnar |
| Schema | normalized (3NF) | star/denormalized |
| Examples | Postgres, MySQL | Snowflake, BigQuery, Redshift |

## Transactions
ACID; isolation levels: read uncommitted < read committed < repeatable read < serializable; anomalies: dirty read, non-repeatable read, phantom read.

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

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


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `OLTP` | Online Transaction Processing | Many small reads/writes, row store (operational DBs). Example: Placing an order: INSERT one row, millisecond latency. |
| `OLAP` | Online Analytical Processing | Analytical workloads over large datasets. Example: Revenue by month for 5 years: scan billions of rows. |
| `ACID` | Atomicity, Consistency, Isolation, Durability | Guarantees of a reliable transaction. Example: Transfer 100: debit and credit both commit or both roll back (atomicity). |
| `AQE` | Adaptive Query Execution | Spark feature that re-plans at runtime (skew joins, partition coalescing). Example: Spark splits one huge skewed partition at runtime so a join does not stall. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=__none__ -->
_No runnable SQL exercises here; see the conceptual questions below._

<!-- PRACTICE:END -->

### Conceptual
1. Why does `WHERE YEAR(date)=2024` hurt performance and how do you fix it?
2. Explain composite index column order.
3. A join of a 10B-row fact with a 5M-row dimension is slow — what do you check?
4. What is data skew and how do you mitigate it?
5. OLTP vs OLAP: why is columnar better for analytics?
6. Name the isolation levels and anomalies each prevents.

### Hands-on (SQLite)
- Run `EXPLAIN QUERY PLAN` on a filter on `orders.customer_id`; add an index; compare.
- Rewrite `WHERE STRFTIME('%Y',order_date)='2024'` as a range predicate and compare plans.

<!-- QA:START -->
## Interview Q&A

**[Basic] What does an index do and what does it cost?**  
A B-tree maps key -> row location for fast lookups/range scans/sorts; costs storage and slows writes. Index columns used in selective WHERE, JOIN and ORDER BY clauses.

**[Intermediate] Read an EXPLAIN plan: what are the red flags?**  
Full scans on big tables, row estimate mismatches (stale stats), nested loops over large inputs, spills to disk, sorts of huge sets, shuffles with skew, and non-pruned partitions.

**[Intermediate] Composite index column order?**  
Equality columns first, then range, then sort columns; leftmost-prefix rule - an index on (a,b) serves a and a+b but not b alone.

**[Senior] Partitioning vs clustering vs bucketing?**  
Partitioning splits data physically by a (low-cardinality, commonly filtered) key for pruning; clustering/sort keys order data within partitions for range pruning (Snowflake clustering, BigQuery clustering, Redshift sort keys); bucketing hashes into a fixed number of files to avoid shuffles on joins.

**[Senior] OLTP vs OLAP vs lakehouse: choose a store.**  
OLTP row stores for transactions and point lookups; OLAP columnar warehouses for scans/aggregates; lakehouse (Delta/Iceberg/Hudi on object storage) for open formats, schema evolution, time travel, MERGE and both batch + streaming at lower cost.

**[Senior] How do you handle a skewed key (e.g., one customer is 40% of data)?**  
Salt the key and aggregate in two phases, broadcast the small side, isolate the hot key into a separate path, or use engine skew-join settings (Spark AQE). Confirm skew by looking at task-time distribution.

**[Senior] Cost control in a cloud warehouse.**  
Prune partitions and columns, avoid repeated full scans via incremental/materialised models, right-size compute and auto-suspend, set query timeouts/quotas, and monitor top-cost queries.
<!-- QA:END -->
