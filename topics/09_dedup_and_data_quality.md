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

---
## Practice Questions
<!-- PRACTICE:START topics=dedup,data quality -->
### d01 · Latest record per email  _(Level 4)_
Deduplicate raw_users keeping the latest updated_at per email (tie -> highest id). Columns: id, email, name.

Answer in `answers/d01.sql` → `python3 practice.py check d01`

### d02 · Find duplicates  _(Level 4)_
Emails appearing more than once in raw_users. Columns: email, copies.

Answer in `answers/d02.sql` → `python3 practice.py check d02`

### a09 · Multi-line orders with a bulk line  _(Level 5)_
Orders whose number of line items > 2 but any line has quantity = 3. Columns: order_id.

Answer in `answers/a09.sql` → `python3 practice.py check a09`

<!-- PRACTICE:END -->

### Conceptual
1. How do you deduplicate a 1B-row table efficiently?
2. What is an idempotent pipeline and how do you achieve it in SQL?
3. List 5 data-quality tests you'd put on a fact table.
