# 07 · Window Functions

## Idea
A window function computes a value **per row** over a set of related rows **without collapsing** them (unlike GROUP BY).

```sql
func(args) OVER (
   PARTITION BY ...          -- groups (optional)
   ORDER BY ...              -- ordering inside group
   ROWS|RANGE BETWEEN ... AND ...   -- frame (optional)
)
```

## Families
| Family | Functions |
|---|---|
| Ranking | `ROW_NUMBER` (unique), `RANK` (ties share, gaps), `DENSE_RANK` (ties share, no gaps), `NTILE(n)` buckets |
| Offset | `LAG(col,n,default)`, `LEAD`, `FIRST_VALUE`, `LAST_VALUE`, `NTH_VALUE` |
| Aggregate | `SUM/AVG/COUNT/MIN/MAX OVER (...)` – running totals, moving averages, % of total |
| Distribution | `PERCENT_RANK`, `CUME_DIST`, `PERCENTILE_CONT` |

### ROW_NUMBER vs RANK vs DENSE_RANK (salaries 100, 100, 90)
| | ROW_NUMBER | RANK | DENSE_RANK |
|---|---|---|---|
| 100 | 1 | 1 | 1 |
| 100 | 2 | 1 | 1 |
| 90 | 3 | 3 | 2 |

## Frames
- `ROWS BETWEEN 2 PRECEDING AND CURRENT ROW` → physical rows (moving average).
- `RANGE` → value-based; ties (peers) are included together.
- **Default** with `ORDER BY`: `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` → running total that treats ties as one step. Prefer explicit `ROWS`.
- Without `ORDER BY` the frame is the whole partition (e.g. `SUM(x) OVER (PARTITION BY g)`).
- `LAST_VALUE` needs `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING` or it returns the current row.

## Patterns
```sql
-- Top-N per group
SELECT * FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY category ORDER BY price DESC) rn FROM products) WHERE rn <= 2;
-- Running total
SUM(rev) OVER (ORDER BY month)
-- MoM growth
(rev - LAG(rev) OVER (ORDER BY month)) / LAG(rev) OVER (ORDER BY month)
-- % of total
salary * 1.0 / SUM(salary) OVER (PARTITION BY dept_id)
```
Window functions run **after** WHERE/GROUP BY/HAVING, so you cannot filter on them directly → wrap in a subquery/CTE (or `QUALIFY` in Snowflake/BigQuery/DuckDB).

## Pitfalls
1. Non-deterministic `ROW_NUMBER` when ORDER BY has ties → add tie-breaker.
2. Forgetting `PARTITION BY` → one global window.
3. `LAG` returns NULL for the first row; supply a default if needed.

---
## Practice Questions
<!-- PRACTICE:START topics=window -->
### w01 · Rank salaries per department  _(Level 3)_
Rank employees by salary within department using DENSE_RANK. Columns: name, dept_id, salary, rnk.

Answer in `answers/w01.sql` → `python3 practice.py check w01`

### w02 · Second highest salary per department  _(Level 3)_
Return name, dept_id, salary of employees with the 2nd highest DISTINCT salary in their department.

Answer in `answers/w02.sql` → `python3 practice.py check w02`

### w03 · Top 2 products per category by price  _(Level 3)_
Top 2 priciest products per category (ROW_NUMBER, ties by name). Columns: category, name, price.

Answer in `answers/w03.sql` → `python3 practice.py check w03`

### w04 · Running total of monthly revenue  _(Level 3)_
Monthly revenue (completed orders) and its running total. Columns: month, revenue, running_revenue (both rounded to 2), ordered by month.

Answer in `answers/w04.sql` → `python3 practice.py check w04`

### w05 · Month-over-month growth  _(Level 3)_
For monthly completed revenue, compute pct growth vs previous month (rounded to 2; NULL for first). Columns: month, revenue, mom_pct. Order by month.

Answer in `answers/w05.sql` → `python3 practice.py check w05`

### w06 · 7-day moving average of stock  _(Level 3)_
3-row moving average of close per ticker (current + 2 preceding rows by date), rounded to 2. Columns: ticker, dt, close, ma3.

Answer in `answers/w06.sql` → `python3 practice.py check w06`

### w07 · Each customer's first and latest order  _(Level 3)_
For each customer with orders: customer_id, first_order_date, last_order_date, order_count.

Answer in `answers/w07.sql` → `python3 practice.py check w07`

### w08 · Percent of department payroll  _(Level 3)_
Each employee's % of department payroll, rounded to 2. Columns: name, dept_id, pct.

Answer in `answers/w08.sql` → `python3 practice.py check w08`

### w09 · Top spender per country  _(Level 3)_
Customer with highest completed-order spend in each country (assume no ties). Columns: country, customer_id, spend (rounded 2).

Answer in `answers/w09.sql` → `python3 practice.py check w09`

### w11 · Salary quartiles  _(Level 3)_
Assign each employee to a salary quartile (1 = lowest) using NTILE(4). Columns: name, salary, quartile.

Answer in `answers/w11.sql` → `python3 practice.py check w11`

### w12 · Gap to department top earner  _(Level 3)_
Salary difference between the department's highest salary and each employee's (FIRST_VALUE). Columns: name, dept_id, gap.

Answer in `answers/w12.sql` → `python3 practice.py check w12`

<!-- PRACTICE:END -->

### Conceptual
1. ROW_NUMBER vs RANK vs DENSE_RANK?
2. What is the default frame and why can it surprise you with ties?
3. Why can't you use a window function in WHERE? Two workarounds?
4. How do you compute a 7-day moving average when some days are missing?
