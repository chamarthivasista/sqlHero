# 17 · DDL, DML, MERGE & Incremental Loads

## DDL
```sql
CREATE TABLE t (id INTEGER PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
ALTER TABLE t ADD COLUMN status TEXT;
CREATE INDEX idx_t_email ON t(email);
CREATE VIEW v AS SELECT ...;           -- view = stored query; materialized view = stored results
DROP TABLE t;  TRUNCATE (not in SQLite; DELETE FROM t)
```
Constraints: PRIMARY KEY, FOREIGN KEY, UNIQUE, NOT NULL, CHECK (warehouses often don't enforce them – they are metadata).

## DML
```sql
INSERT INTO t(a,b) VALUES (1,2), (3,4);
INSERT INTO t SELECT ...;
UPDATE t SET a = a + 1 WHERE id = 5;
DELETE FROM t WHERE ...;
```
DELETE vs TRUNCATE vs DROP: row-level & logged / fast reset / removes the object.

## Upsert / MERGE
```sql
-- SQLite / Postgres
INSERT INTO users(id,email) VALUES (1,'a@x.com')
ON CONFLICT(id) DO UPDATE SET email = excluded.email;

-- Snowflake / BigQuery / SQL Server / Oracle
MERGE INTO target t USING staging s ON t.id = s.id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET ...
WHEN NOT MATCHED THEN INSERT (...) VALUES (...);
```

## Incremental load patterns
- **Full refresh** vs **incremental** (watermark `updated_at > last_run`).
- **Delete + insert partition** (idempotent for date partitions).
- **CDC** (insert/update/delete flags) applied via MERGE; deletes as soft deletes (`is_deleted`).
- Handle **late-arriving** records with lookback window; handle **out-of-order** by comparing `updated_at`.
- Dedup the staging batch before MERGE (MERGE errors if multiple source rows match one target).

## Transactions
`BEGIN; ... COMMIT;` / `ROLLBACK;` — keep multi-step loads atomic.

---
## Practice Questions
<!-- PRACTICE:START topics=__none__ -->
_No runnable SQL exercises here; see the conceptual questions below._

<!-- PRACTICE:END -->

### Hands-on (run in `sqlite3 practice.db`; rebuild anytime with `python3 setup_db.py`)
1. Create `orders_summary(customer_id, orders, revenue)` from orders + items, then write an UPSERT that refreshes it for a single customer.
2. Add a `loaded_at` column and write a watermark-based incremental insert from `raw_users` into a new `users_clean` table (latest per email).
3. Write a MERGE (pseudo-code OK) that implements SCD2 for `customer_dim` when a customer's city changes.
4. Delete duplicates from a copy of `raw_users`, keeping the latest per email.

### Conceptual
1. DELETE vs TRUNCATE vs DROP?
2. How do you make a pipeline idempotent?
3. Why can MERGE fail with duplicate source keys?
4. View vs materialized view?
