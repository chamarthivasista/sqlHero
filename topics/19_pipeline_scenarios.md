# 19 · Data-Pipeline & Warehouse Scenarios (CDC, late data, reconciliation, anomalies)

## What senior DE rounds probe
At 10 years' experience the SQL is assumed; the signal is whether you design **correct, idempotent, observable** pipelines.

## Core ideas
- **Append-only raw layer** + **latest-version view**: `ROW_NUMBER() OVER (PARTITION BY key ORDER BY loaded_at DESC) = 1`.
- **CDC replay**: order by `(changed_at, change_id)`; the last op wins; `D` removes the entity; delete-then-reinsert is a valid new life.
- **SCD2 from CDC**: `valid_to = LEAD(changed_at)` over the entity's changes; ignore delete rows as versions.
- **Late-arriving data**: compare `loaded_at` with event date; re-process the affected partitions; keep a lateness SLA.
- **Reconciliation**: aggregate both sides to the same grain, `FULL OUTER JOIN` / `EXCEPT` both ways, classify (missing / extra / amount diff) with a tolerance.
- **Anomaly detection**: compare today with a trailing baseline (excluding today) using window frames; alert on % deviation or z-score.
- **Idempotency**: reruns must not change results — `MERGE`, partition overwrite, deterministic keys.

## Gotchas
- Tie timestamps in CDC → always add a monotonically increasing tiebreaker (log sequence number).
- `ROWS` frames count rows; use a date spine if days can be missing.
- Compare floats with a tolerance, not `=`.

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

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


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `CDC` | Change Data Capture | Reading the source DB's transaction log to get every insert/update/delete in order. Example: Log: (lsn=101, U, order 7 amount 50) then (lsn=102, U, order 7 amount 60) -> current amount is 60 (highest LSN). |
| `SCD2` | Slowly Changing Dimension Type 2 | A new row per change with valid_from / valid_to / is_current - keeps full history. Example: (cust 1, Pune, 2023-01-01, 2023-06-30, 0), (cust 1, Delhi, 2023-07-01, 9999-12-31, 1). |
| `OLTP` | Online Transaction Processing | Many small reads/writes, row store (operational DBs). Example: Placing an order: INSERT one row, millisecond latency. |
| `SLA` | Service Level Agreement | Promise to consumers, e.g. data ready by 07:00. Example: Dashboard tables refreshed by 07:00 IST on 99% of days. |
| `SLO` | Service Level Objective | Internal target that backs an SLA. Example: Internal target: pipeline finishes by 06:30 so the 07:00 SLA has buffer. |
| `DQ` | Data Quality | Checks for uniqueness, completeness, validity, consistency, freshness. Example: Checks: order_id unique, amount NOT NULL, status in an allowed list, loaded today. |
| `BI` | Business Intelligence | Dashboards and reporting tools reading the warehouse. Example: Tableau / Power BI / Looker dashboard reading a gold table. |
| `ROW_NUMBER` | SQL keyword/function | Window function: unique 1..n inside each partition by ORDER BY (no ties). Example: ROW_NUMBER() OVER (PARTITION BY email ORDER BY loaded_at DESC) -> 1 = latest row. |
| `LAG` | SQL keyword/function | Window function: value from the previous row in the partition. Example: amount - LAG(amount) OVER (ORDER BY order_date) = change vs previous order. |
| `LEAD` | SQL keyword/function | Window function: value from the next row in the partition. Example: LEAD(event_time) OVER (PARTITION BY user_id ORDER BY event_time) = next event. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `EXCEPT` | SQL keyword/function | Set operator: rows in the left query that are not in the right (MINUS in Oracle). Example: SELECT id FROM a EXCEPT SELECT id FROM b = ids only in a. |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `JULIANDAY` | SQL keyword/function | SQLite: date as a decimal day number; subtract two to get days between. Example: JULIANDAY('2024-03-10') - JULIANDAY('2024-03-01') = 9 days. |
| `CAST` | SQL keyword/function | Converts a value to another type, e.g. CAST(x AS INT). Example: CAST('42' AS INTEGER) = 42; CAST(a AS REAL)/b avoids integer division. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `CASE` | SQL keyword/function | Conditional expression: CASE WHEN cond THEN a ELSE b END. Example: CASE WHEN amount >= 1000 THEN 'big' ELSE 'small' END. |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
| `ABS` | SQL keyword/function | Absolute value. Example: ABS(-5) = 5. |
| `ROUND` | SQL keyword/function | Rounds a number to n decimals. Example: ROUND(3.14159, 2) = 3.14. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=pipeline -->
### pl01 · Late-arriving data  _(Level 3)_
In raw_orders_load, rows that arrived more than 1 day after their order_date. Columns: order_id, order_date, loaded_at, lag_days (whole days).

Answer in `answers/pl01.sql` → `python3 practice.py check pl01`

### pl02 · Current snapshot from append-only loads  _(Level 4)_
Build today's snapshot: one row per order_id taking the version with the latest loaded_at. Columns: order_id, amount.

Answer in `answers/pl02.sql` → `python3 practice.py check pl02`

### pl03 · Replay CDC to current state  _(Level 4)_
cdc_log has op I/U/D. Current state per entity_id = last change by (changed_at, change_id); exclude entities whose last op is D. Columns: entity_id, email.

Answer in `answers/pl03.sql` → `python3 practice.py check pl03`

### pl05 · Payment reconciliation status  _(Level 4)_
For completed orders classify: 'unpaid' (no payment), 'underpaid', 'overpaid', or 'fully_paid' (within 0.01). Columns: status, orders (count).

Answer in `answers/pl05.sql` → `python3 practice.py check pl05`

### pl07 · Week-over-week change  _(Level 4)_
For the dau metric: weekly (Monday-start) average value and % change vs the previous week (round 2; NULL for first week). Columns: week_start, avg_dau, wow_pct.

Answer in `answers/pl07.sql` → `python3 practice.py check pl07`

### pl08 · Restated amounts  _(Level 4)_
Orders whose amount changed between consecutive distinct loads (by loaded_at). Columns: order_id, old_amount, new_amount, change_pct (round 2).

Answer in `answers/pl08.sql` → `python3 practice.py check pl08`

### pl04 · Build SCD2 history from CDC  _(Level 5)_
Convert I/U rows of cdc_log into SCD2 versions: valid_from = changed_at, valid_to = next change's changed_at (any op, order by changed_at, change_id) or NULL if last. D rows are not versions. Columns: entity_id, email, valid_from, valid_to.

Answer in `answers/pl04.sql` → `python3 practice.py check pl04`

### pl06 · Metric anomaly detection  _(Level 5)_
Flag days where the revenue metric deviates more than 50% from the average of the previous 7 days (excluding the day itself; need 7 prior days). Columns: dt, value, avg_prev7 (round 2).

Answer in `answers/pl06.sql` → `python3 practice.py check pl06`

<!-- PRACTICE:END -->

<!-- QA:START -->
## Interview Q&A

**[Intermediate] Design a daily batch pipeline for orders (OLTP -> warehouse).**  
Raw/bronze append-only landing with load metadata -> cleaned/silver (dedup, typing, DQ checks) -> gold marts (facts/dimensions, aggregates). Orchestrate with dependencies, retries, SLAs, idempotent partition overwrites and lineage.

**[Senior] CDC vs timestamp-based incremental extraction?**  
CDC (log-based) captures deletes and every intermediate change with low source impact but needs infra and ordering handling; timestamp extraction is simple but misses hard deletes and rows whose updated_at is not maintained.

**[Senior] How do you reconcile source and warehouse?**  
Compare row counts, sums of key measures and hash/checksum per partition; list mismatches with FULL OUTER JOIN or EXCEPT in both directions; classify (missing/extra/changed) and alert on thresholds.

**[Senior] Handle schema evolution without breaking consumers.**  
Additive changes by default, contracts/versioned views for published datasets, schema registry for streams (backward/forward compatibility), and expand-migrate-contract for breaking changes.

**[Senior] Data freshness and SLAs - how do you monitor them?**  
Record load timestamps/watermarks per table, test max(event_ts) lag vs expectation, alert on missing partitions and volume drops, and expose a status table for downstream teams.
<!-- QA:END -->
