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
