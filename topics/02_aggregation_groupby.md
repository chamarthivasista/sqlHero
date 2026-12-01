# 02 · Aggregation & GROUP BY

## Concepts
Aggregation collapses many rows into one per **group**. The **grain** of the result = the columns in `GROUP BY`.

| Function | Notes |
|---|---|
| `COUNT(*)` | counts rows, including NULLs |
| `COUNT(col)` | counts **non-NULL** values of col |
| `COUNT(DISTINCT col)` | unique non-NULL values (expensive at scale) |
| `SUM, AVG, MIN, MAX` | ignore NULLs (`AVG` = sum of non-nulls / count of non-nulls!) |

```sql
SELECT status, COUNT(*) AS order_count
FROM orders
GROUP BY status
HAVING COUNT(*) > 10;       -- filter on aggregates
```

## Rules
- Every non-aggregated column in SELECT must be in GROUP BY (SQLite/MySQL are lenient – don't rely on it).
- `WHERE` before grouping, `HAVING` after.
- `GROUP BY 1,2` positional references are okay for speed, risky in production code.
- `GROUP BY ROLLUP/CUBE/GROUPING SETS` give subtotals/grand totals (Postgres, Snowflake, BigQuery, Spark).

## Conditional aggregation (very common)
```sql
SELECT customer_id,
       SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) AS completed,
       COUNT(*) FILTER (WHERE status='returned') AS returned   -- Postgres
FROM orders GROUP BY customer_id;
```

## Pitfalls
1. **Join fan-out**: joining orders→items then `SUM(order_total)` double counts. Aggregate at the right grain first (CTE), then join.
2. `AVG` ignores NULLs: `AVG(COALESCE(x,0))` gives a different answer.
3. Integer division: `100 * a / b` with ints truncates in many engines → multiply by `1.0`.
4. `COUNT(DISTINCT a, b)` isn't portable; use a subquery or concatenation.
5. Division by zero → `NULLIF(denominator, 0)`.

---
## Practice Questions
<!-- PRACTICE:START topics=aggregation -->
### b03 · Orders per status  _(Level 1)_
Count orders per status. Columns: status, order_count.

Answer in `answers/b03.sql` → `python3 practice.py check b03`

### b04 · Customers by country (>=10)  _(Level 1)_
Countries with at least 10 customers. Columns: country, customers.

Answer in `answers/b04.sql` → `python3 practice.py check b04`

<!-- PRACTICE:END -->

### Conceptual
1. `COUNT(*)` vs `COUNT(col)` vs `COUNT(DISTINCT col)`?
2. How does a join fan-out inflate a SUM and how do you prevent it?
3. When would you use `GROUPING SETS`?
