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

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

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


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `CDC` | Change Data Capture | Reading the source DB's transaction log to get every insert/update/delete in order. Example: Log: (lsn=101, U, order 7 amount 50) then (lsn=102, U, order 7 amount 60) -> current amount is 60 (highest LSN). |
| `ACID` | Atomicity, Consistency, Isolation, Durability | Guarantees of a reliable transaction. Example: Transfer 100: debit and credit both commit or both roll back (atomicity). |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
<!-- GLOSSARY:END -->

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

<!-- QA:START -->
## Interview Q&A

**[Basic] DELETE vs TRUNCATE vs DROP?**  
DELETE: row-by-row, logged, WHERE allowed, triggers. TRUNCATE: fast deallocation, no WHERE, resets identity. DROP: removes the object itself.

**[Intermediate] Write an idempotent upsert.**  
MERGE INTO tgt USING src ON tgt.key = src.key WHEN MATCHED AND src.hash <> tgt.hash THEN UPDATE ... WHEN NOT MATCHED THEN INSERT ...; or INSERT ... ON CONFLICT DO UPDATE (Postgres) / ON DUPLICATE KEY UPDATE (MySQL). Rerunning the same batch leaves the table unchanged.

**[Intermediate] Incremental load strategies?**  
Timestamp/watermark (needs reliable updated_at), CDC log, partition overwrite (idempotent), and full refresh for small tables. Re-read an overlap window to tolerate late rows and de-duplicate by key.

**[Senior] How do you achieve exactly-once results in a batch/stream pipeline?**  
Effectively-once = at-least-once delivery + idempotent writes: deterministic keys, MERGE/partition overwrite, transactional commits (Delta/Iceberg), and offset/watermark checkpoints stored atomically with the output.

**[Senior] Backfill a year of data safely.**  
Parameterise by date partition, run in chunks, write to a shadow table, validate counts/sums against the old output, then swap (atomic rename/partition exchange). Throttle to protect sources and downstream consumers.

**[Senior] ACID and isolation levels - what breaks at READ COMMITTED?**  
Non-repeatable reads and phantoms: two reads in one transaction can differ. REPEATABLE READ/SNAPSHOT fixes most; SERIALIZABLE prevents write skew. Warehouses typically give snapshot isolation per statement.
<!-- QA:END -->
