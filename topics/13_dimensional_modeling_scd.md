# 13 · Dimensional Modeling & SCD

## Star schema
- **Fact table**: measurable events (orders, clicks); declared **grain** (one row per order line); foreign keys + numeric measures (additive, semi-additive, non-additive).
- **Dimension tables**: descriptive context (customer, product, date); denormalized, surrogate keys.
- Snowflake schema = normalized dimensions (more joins, less redundancy).
- Fact types: transaction, periodic snapshot, accumulating snapshot, factless.
- Conformed dimensions are shared across facts; degenerate dims (order number) live in the fact; junk dims bundle flags; role-playing dims (order_date/ship_date).

## Slowly Changing Dimensions
| Type | Behaviour | Use |
|---|---|---|
| 0 | never change | birth date |
| 1 | overwrite | corrections, no history |
| 2 | new row per change with `valid_from/valid_to/is_current` | full history (most common) |
| 3 | extra column for previous value | limited history |
| 6 | hybrid 1+2+3 | |

SCD2 table (see `customer_dim`):
`sk, customer_id, city, valid_from, valid_to ('9999-12-31' for current), is_current`.

### Point-in-time lookup
```sql
WHERE '2023-09-15' BETWEEN valid_from AND valid_to      -- or valid_from <= d AND d < valid_to
```
### Joining facts to SCD2 dims
```sql
JOIN customer_dim d ON d.customer_id = o.customer_id AND o.order_date >= d.valid_from AND o.order_date < d.valid_to
```
### Build/maintain with MERGE (pseudo)
1. Close current row where tracked attributes changed (`valid_to = change_date - 1`, `is_current=0`).
2. Insert new row with `valid_from = change_date`, `valid_to = '9999-12-31'`.
3. Derive `valid_to` with `LEAD(valid_from)` when building from a change log.

## Pitfalls
1. Overlapping or gapped validity ranges — add a test.
2. Inclusive vs exclusive end dates inconsistently used.
3. Joining on natural key without date predicate duplicates facts.

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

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


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `SCD` | Slowly Changing Dimension | A dimension whose attributes change over time (customer city); types 1/2/3/6 define how history is kept. Example: Customer moves Pune -> Delhi: Type 1 overwrites city, Type 2 adds a new row and closes the old one. |
| `SCD2` | Slowly Changing Dimension Type 2 | A new row per change with valid_from / valid_to / is_current - keeps full history. Example: (cust 1, Pune, 2023-01-01, 2023-06-30, 0), (cust 1, Delhi, 2023-07-01, 9999-12-31, 1). |
| `BI` | Business Intelligence | Dashboards and reporting tools reading the warehouse. Example: Tableau / Power BI / Looker dashboard reading a gold table. |
| `LEAD` | SQL keyword/function | Window function: value from the next row in the partition. Example: LEAD(event_time) OVER (PARTITION BY user_id ORDER BY event_time) = next event. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `HAVING` | SQL keyword/function | Filters groups after aggregation (WHERE filters rows before). Example: GROUP BY customer_id HAVING COUNT(*) > 3. |
| `JULIANDAY` | SQL keyword/function | SQLite: date as a decimal day number; subtract two to get days between. Example: JULIANDAY('2024-03-10') - JULIANDAY('2024-03-01') = 9 days. |
| `CAST` | SQL keyword/function | Converts a value to another type, e.g. CAST(x AS INT). Example: CAST('42' AS INTEGER) = 42; CAST(a AS REAL)/b avoids integer division. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
| `ROUND` | SQL keyword/function | Rounds a number to n decimals. Example: ROUND(3.14159, 2) = 3.14. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=scd2 -->
### sc01 · Current city  _(Level 2)_
Current city of each customer from customer_dim. Columns: customer_id, city.

Answer in `answers/sc01.sql` → `python3 practice.py check sc01`

### sc02 · City on a given date  _(Level 3)_
City of each customer as of 2024-02-15. Columns: customer_id, city.

Answer in `answers/sc02.sql` → `python3 practice.py check sc02`

### d10 · Point-in-time city lookup  _(Level 4)_
City of each customer in customer_dim as of 2023-09-15. Columns: customer_id, city.

Answer in `answers/d10.sql` → `python3 practice.py check d10`

### d11 · Current dimension rows  _(Level 4)_
Customers whose city changed at least twice. Columns: customer_id, changes (= versions-1).

Answer in `answers/d11.sql` → `python3 practice.py check d11`

### sc03 · Point-in-time revenue by city  _(Level 4)_
Completed revenue (round 2) attributed to the city the customer lived in AT ORDER TIME. Columns: city, revenue.

Answer in `answers/sc03.sql` → `python3 practice.py check sc03`

### sc04 · Days spent per city  _(Level 4)_
Days each customer lived in each city up to 2024-12-31 (inclusive of both ends; open rows end at 2024-12-31). Columns: customer_id, city, days.

Answer in `answers/sc04.sql` → `python3 practice.py check sc04`

### a08 · Build SCD2 from changes  _(Level 5)_
Given customer_dim, produce each version with valid_to recomputed as the day before the next valid_from (NULL for latest). Columns: customer_id, city, valid_from, recomputed_to.

Answer in `answers/a08.sql` → `python3 practice.py check a08`

<!-- PRACTICE:END -->

### Conceptual
1. Star vs snowflake schema trade-offs?
2. SCD types 1/2/3 – when each?
3. How do you ensure no overlaps/gaps in SCD2 ranges?
4. What is the grain of a fact table and why declare it first?

<!-- QA:START -->
## Interview Q&A

**[Basic] SCD Type 1 vs 2 vs 3?**  
Type 1 overwrite (no history), Type 2 new row with valid_from/valid_to/is_current (full history), Type 3 extra column for previous value (limited history).

**[Intermediate] Write the point-in-time join for an SCD2 dimension.**  
JOIN dim d ON d.key = f.key AND f.event_date >= d.valid_from AND f.event_date < d.valid_to (half-open validity ranges avoid double matching on boundary days).

**[Intermediate] Implement an SCD2 load.**  
Compare staging to current rows by hash of tracked attributes; in one MERGE (or two steps) close the old row (valid_to = load_ts, is_current=0) and insert the new version. Make it idempotent so reruns do not create extra versions.

**[Senior] Star vs snowflake vs data vault vs One Big Table?**  
Star: simple, fast BI. Snowflake: normalised dims, less redundancy, more joins. Data vault: hubs/links/satellites for auditable, parallel loads from many sources. OBT: denormalised for columnar engines; cheap reads but hard to govern and update. Choose by consumers, change rate and platform cost model.

**[Senior] Late-arriving dimension and fact rows?**  
Insert an 'inferred member' placeholder row for unknown keys and update it when the real attributes arrive; for late facts, re-run the point-in-time join for the affected partitions.
<!-- QA:END -->
