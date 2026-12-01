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

---
## Practice Questions
<!-- PRACTICE:START topics=scd2 -->
### d10 · Point-in-time city lookup  _(Level 4)_
City of each customer in customer_dim as of 2023-09-15. Columns: customer_id, city.

Answer in `answers/d10.sql` → `python3 practice.py check d10`

### d11 · Current dimension rows  _(Level 4)_
Customers whose city changed at least twice. Columns: customer_id, changes (= versions-1).

Answer in `answers/d11.sql` → `python3 practice.py check d11`

### a08 · Build SCD2 from changes  _(Level 5)_
Given customer_dim, produce each version with valid_to recomputed as the day before the next valid_from (NULL for latest). Columns: customer_id, city, valid_from, recomputed_to.

Answer in `answers/a08.sql` → `python3 practice.py check a08`

<!-- PRACTICE:END -->

### Conceptual
1. Star vs snowflake schema trade-offs?
2. SCD types 1/2/3 – when each?
3. How do you ensure no overlaps/gaps in SCD2 ranges?
4. What is the grain of a fact table and why declare it first?
