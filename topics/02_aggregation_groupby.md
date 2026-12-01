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

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Grain
The meaning of **one row** in a table or result ("one row per order line", "one row per customer per month"). Every bug in a hard aggregation question is a grain bug. Before writing SQL say: *"input grain is X, output grain is Y"*.

### Fan-out (join multiplication)
When you join a parent to a child table, each parent row is repeated once per child. If you then `SUM` a parent column, it is **counted multiple times**.
```
orders (1 row, total=100)  JOIN  order_items (3 rows)   -> 3 rows, SUM(total)=300  (wrong!)
```
Fixes: (1) aggregate the child to the parent grain **first** in a CTE and join the 1:1 result; (2) sum a column that lives at the child grain (`quantity*unit_price`); (3) `COUNT(DISTINCT parent_id)` only for counts, never for sums. Joining **two** independent children (items **and** payments) multiplies both ways - aggregate each separately.

### Conditional aggregation
`SUM(CASE WHEN cond THEN x ELSE 0 END)` computes several filtered metrics in one pass (pivoting, return rate, funnel). `SUM(status='returned')` is the SQLite/MySQL shorthand (boolean = 0/1).

### Guarded ratio
Any division whose denominator can be 0 must be protected: `a / NULLIF(b,0)` returns NULL instead of an error. Multiply by `100.0` (decimal) **before** dividing, otherwise integer division truncates `1/3` to `0`.

### Subtotals / ROLLUP / grand total row
A report often needs detail rows plus a total. Portable approach: `UNION ALL` a second query that aggregates without the group key (`SELECT 'ALL', SUM(...)`). Warehouses offer `GROUP BY ROLLUP(a,b)` and `GROUPING SETS`; `GROUPING(col)` tells you whether a NULL is a subtotal marker or real NULL data.

### RANK ties in "peak per group"
`RANK()` returns **all** tied winners (both rows get 1); `ROW_NUMBER()` returns exactly one arbitrary winner. State which behaviour the business wants.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `CTE` | Common Table Expression | Named temporary result defined with WITH; lives for one statement. Example: WITH recent AS (SELECT * FROM orders WHERE order_date >= '2024-01-01') SELECT COUNT(*) FROM recent; |
| `HLL` | HyperLogLog | Probabilistic sketch for approximate distinct counts. Example: APPROX_COUNT_DISTINCT(user_id) gives about 2% error using little memory. |
| `SQL` | Structured Query Language | Declarative language for relational data. Example: SELECT name FROM customers WHERE city='Pune'; |
| `ROW_NUMBER` | SQL keyword/function | Window function: unique 1..n inside each partition by ORDER BY (no ties). Example: ROW_NUMBER() OVER (PARTITION BY email ORDER BY loaded_at DESC) -> 1 = latest row. |
| `RANK` | SQL keyword/function | Window function: ties share a rank and leave gaps (1,1,3). Example: Salaries 90,90,80 -> ranks 1,1,3. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `NULLIF` | SQL keyword/function | Returns NULL when both arguments are equal (guards divide-by-zero). Example: revenue / NULLIF(orders, 0) -> NULL instead of an error when orders = 0. |
| `HAVING` | SQL keyword/function | Filters groups after aggregation (WHERE filters rows before). Example: GROUP BY customer_id HAVING COUNT(*) > 3. |
| `UNION` | SQL keyword/function | Set operator: append results; UNION removes duplicates, UNION ALL keeps them. Example: UNION removes duplicates; UNION ALL keeps them (faster). |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `STRFTIME` | SQL keyword/function | SQLite date formatter: STRFTIME('%Y-%m', d) -> 'YYYY-MM'; '%w' = weekday 0 (Sun)-6. Example: STRFTIME('%Y-%m', order_date) -> '2024-03'. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `CASE` | SQL keyword/function | Conditional expression: CASE WHEN cond THEN a ELSE b END. Example: CASE WHEN amount >= 1000 THEN 'big' ELSE 'small' END. |
| `ROUND` | SQL keyword/function | Rounds a number to n decimals. Example: ROUND(3.14159, 2) = 3.14. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=aggregation -->
### ag01 · Units sold per product  _(Level 1)_
Total quantity sold per product across all orders. Columns: product_id, total_qty.

Answer in `answers/ag01.sql` → `python3 practice.py check ag01`

### b03 · Orders per status  _(Level 1)_
Count orders per status. Columns: status, order_count.

Answer in `answers/b03.sql` → `python3 practice.py check b03`

### b04 · Customers by country (>=10)  _(Level 1)_
Countries with at least 10 customers. Columns: country, customers.

Answer in `answers/b04.sql` → `python3 practice.py check b04`

### ag02 · Average order value by country  _(Level 2)_
Average order value (revenue per completed order) per customer country, rounded to 2. Columns: country, aov.

Answer in `answers/ag02.sql` → `python3 practice.py check ag02`

### ag03 · Customer summary without fan-out  _(Level 3)_
For completed orders, per customer: distinct orders, total items (sum of quantity) and revenue (round 2). Columns: customer_id, orders, items, revenue.

Answer in `answers/ag03.sql` → `python3 practice.py check ag03`

### ag04 · Subtotals with a grand total row  _(Level 3)_
Completed revenue per product category plus one extra row category='ALL' holding the grand total (UNION ALL / ROLLUP idea). Columns: category, revenue (round 2).

Answer in `answers/ag04.sql` → `python3 practice.py check ag04`

### ag05 · Peak month per segment  _(Level 4)_
For each customer segment, the month (YYYY-MM) with the most completed orders; include ties. Columns: segment, month, orders.

Answer in `answers/ag05.sql` → `python3 practice.py check ag05`

### ag06 · Guarded return rate by category  _(Level 4)_
Return rate % per category = returned revenue / (completed + returned revenue) * 100, rounded 2; guard against division by zero. Columns: category, return_pct.

Answer in `answers/ag06.sql` → `python3 practice.py check ag06`

<!-- PRACTICE:END -->

### Conceptual
1. `COUNT(*)` vs `COUNT(col)` vs `COUNT(DISTINCT col)`?
2. How does a join fan-out inflate a SUM and how do you prevent it?
3. When would you use `GROUPING SETS`?

<!-- QA:START -->
## Interview Q&A

**[Basic] COUNT(*) vs COUNT(col) vs COUNT(DISTINCT col)?**  
COUNT(*) counts rows; COUNT(col) skips NULLs; COUNT(DISTINCT col) counts unique non-NULL values.

**[Basic] Why does 'SELECT dept, name, MAX(salary) GROUP BY dept' misbehave?**  
Every non-aggregated selected column must be in GROUP BY (standard SQL). SQLite/MySQL silently pick an arbitrary row; use a window function or a join back to the per-group max.

**[Intermediate] Explain fan-out (join multiplication) and how to avoid it.**  
Joining a parent to two independent child tables multiplies rows (orders x items x payments) and inflates SUMs. Aggregate each child to the parent grain in a CTE first, then join; or use COUNT(DISTINCT) only when sums are unaffected.

**[Intermediate] How do you compute a percentage of total?**  
100.0 * SUM(x) / SUM(SUM(x)) OVER () after GROUP BY, or divide by a scalar subquery. Always guard the denominator with NULLIF(...,0) and use a decimal literal to avoid integer division.

**[Senior] GROUP BY is slow on a billion rows. What do you check?**  
Cardinality of the keys and data skew (one hot key = one slow reducer), partial/pre-aggregation before shuffles, pruning partitions/columns, approximate aggregates (HLL, approx_count_distinct) when exactness is not required, and incremental aggregates (daily rollup tables) instead of rescanning history.
<!-- QA:END -->
