# 09 · Deduplication & Data Quality

## Detect duplicates
```sql
SELECT email, COUNT(*) FROM raw_users GROUP BY email HAVING COUNT(*) > 1;
```

## Keep one row per key (the #1 DE SQL pattern)
```sql
SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY email ORDER BY updated_at DESC, id DESC) rn
  FROM raw_users) WHERE rn = 1;
```
- Pick a **deterministic** rule: latest `updated_at`, tie-break on a unique id.
- Snowflake/BigQuery: `QUALIFY ROW_NUMBER() OVER (...) = 1`.
- Delete duplicates: `DELETE FROM t WHERE id NOT IN (SELECT MAX(id) FROM t GROUP BY email)` (or delete `rn > 1` via CTE/ctid).
- `SELECT DISTINCT` only removes **fully identical** rows.

## Data-quality checks (what tests dbt/Great Expectations automate)
| Check | SQL idea |
|---|---|
| Uniqueness | `GROUP BY key HAVING COUNT(*)>1` |
| Not null | `WHERE col IS NULL` count |
| Referential integrity | `LEFT JOIN dim ... WHERE dim.key IS NULL` |
| Accepted values | `WHERE status NOT IN (...)` |
| Row-count reconciliation | compare source vs target counts/sums |
| Freshness | `MAX(updated_at)` vs now |
| Ranges / outliers | negative amounts, future dates |

## Idempotent loads
- Re-running a pipeline must not create duplicates: use `MERGE`/upsert on business key, or delete-then-insert a partition.
- Late-arriving data: reprocess a lookback window.
- Keep raw (immutable) → staging (cleaned, deduped) → marts (modeled).

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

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

### Reload / restatement
A source sends the same business key again with corrected values. **Latest load wins** means keep the row with the greatest `loaded_at` (tie-break with a sequence id). **Inconsistent reloads** are keys whose repeated loads disagree: `GROUP BY key HAVING COUNT(DISTINCT amount) > 1`. Detecting these is a data-quality check; resolving them is a business rule.

### Bulk / outlier lines
A bulk line is a row far larger than its peers (e.g. quantity above a threshold). Hard questions combine it with grain: "orders that have more than one line **and** one bulk line" needs `GROUP BY order_id HAVING COUNT(*) > 1 AND MAX(qty) >= threshold`, not a row-level filter.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `CDC` | Change Data Capture | Reading the source DB's transaction log to get every insert/update/delete in order. Example: Log: (lsn=101, U, order 7 amount 50) then (lsn=102, U, order 7 amount 60) -> current amount is 60 (highest LSN). |
| `SQL` | Structured Query Language | Declarative language for relational data. Example: SELECT name FROM customers WHERE city='Pune'; |
| `ROW_NUMBER` | SQL keyword/function | Window function: unique 1..n inside each partition by ORDER BY (no ties). Example: ROW_NUMBER() OVER (PARTITION BY email ORDER BY loaded_at DESC) -> 1 = latest row. |
| `RANK` | SQL keyword/function | Window function: ties share a rank and leave gaps (1,1,3). Example: Salaries 90,90,80 -> ranks 1,1,3. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `HAVING` | SQL keyword/function | Filters groups after aggregation (WHERE filters rows before). Example: GROUP BY customer_id HAVING COUNT(*) > 3. |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=dedup,data quality -->
### dq01 · How bad are the duplicates?  _(Level 2)_
In raw_users: number of emails that appear more than once and the total number of surplus rows. Columns: dup_groups, extra_rows.

Answer in `answers/dq01.sql` → `python3 practice.py check dq01`

### dq03 · Exact duplicate loads  _(Level 2)_
raw_orders_load has no unique key and contains exact duplicate rows. Return the de-duplicated rows. Columns: order_id, order_date, loaded_at, amount.

Answer in `answers/dq03.sql` → `python3 practice.py check dq03`

### dq02 · Rows to delete  _(Level 3)_
Ids of raw_users rows that should be deleted when keeping only the latest per email (tie: highest id). Column: id.

Answer in `answers/dq02.sql` → `python3 practice.py check dq02`

### d01 · Latest record per email  _(Level 4)_
Deduplicate raw_users keeping the latest updated_at per email (tie -> highest id). Columns: id, email, name.

Answer in `answers/d01.sql` → `python3 practice.py check d01`

### d02 · Find duplicates  _(Level 4)_
Emails appearing more than once in raw_users. Columns: email, copies.

Answer in `answers/d02.sql` → `python3 practice.py check d02`

### dq04 · Latest load wins  _(Level 4)_
Orders were re-loaded with corrected amounts. Keep only the row with the latest loaded_at per order_id. Columns: order_id, loaded_at, amount.

Answer in `answers/dq04.sql` → `python3 practice.py check dq04`

### a09 · Multi-line orders with a bulk line  _(Level 5)_
Orders whose number of line items > 2 but any line has quantity = 3. Columns: order_id.

Answer in `answers/a09.sql` → `python3 practice.py check a09`

### dq05 · Orders with inconsistent reloads  _(Level 5)_
Order ids loaded more than once with DIFFERENT amounts (true restatements, not exact duplicates). Columns: order_id, distinct_amounts.

Answer in `answers/dq05.sql` → `python3 practice.py check dq05`

<!-- PRACTICE:END -->

### Conceptual
1. How do you deduplicate a 1B-row table efficiently?
2. What is an idempotent pipeline and how do you achieve it in SQL?
3. List 5 data-quality tests you'd put on a fact table.

<!-- QA:START -->
## Interview Q&A

**[Basic] Delete duplicate rows keeping one.**  
Rank with ROW_NUMBER() OVER (PARTITION BY business_key ORDER BY updated_at DESC, id DESC) and delete rn>1; or write the de-duplicated set into a new table and swap.

**[Intermediate] Which data-quality checks do you automate?**  
Uniqueness of keys, not-null, referential integrity, accepted values, freshness, volume anomalies (row counts vs trailing average), distribution drift, and reconciliation against the source (counts and sums).

**[Intermediate] Where do duplicates come from in pipelines?**  
At-least-once delivery, retries, overlapping incremental windows, CDC replays and non-idempotent loads. Fix with deterministic keys + MERGE/upsert, not with DISTINCT downstream.

**[Senior] Design a dedup strategy for a streaming event table without a unique id.**  
Derive a deterministic event hash from the business fields (or insist on an event_id at source), keep a bounded window state (watermark) in the stream processor, and de-duplicate again idempotently when landing with MERGE on the key.

**[Senior] How do you make dbt/SQL tests stop bad data from reaching consumers?**  
Fail-fast tests on staging + quarantine tables for failing rows, severity levels (warn vs error), contracts on published models, and alerting with owners; never silently drop rows.
<!-- QA:END -->
