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

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Window function / partition / frame
`func() OVER (PARTITION BY p ORDER BY o frame)`. **Partition** = the group the calculation restarts for. **Order** = sequence inside the partition. **Frame** = the sliding set of rows around the current row used by aggregate windows.

### ROWS vs RANGE frames
`ROWS BETWEEN 2 PRECEDING AND CURRENT ROW` = exactly the current row and 2 physical rows before. `RANGE` works on **values**: all rows with the same `ORDER BY` value ("peers") are included together. **Default frame** when `ORDER BY` is present = `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, so a running `SUM` jumps by the whole tie group at once. For a row-by-row running total always write `ROWS`.

### Running / cumulative total
`SUM(x) OVER (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`. Used for running balance, cumulative new customers, Pareto cumulative %, inventory balance (negative stock detection).

### LAG / LEAD
Read a value from the previous / next row in the partition: `LAG(x, 1, default)`. Core of gaps-and-islands, "time since previous order", day-over-day change, SCD2 `valid_to = LEAD(changed_at)`.

### Top-N per group and the tiebreaker
`ROW_NUMBER() OVER (PARTITION BY g ORDER BY metric DESC, id) <= N` -> exactly N rows. Use `RANK`/`DENSE_RANK` to include ties. Without a tiebreaker in `ORDER BY` the result is non-deterministic.

### Median / percentile without a built-in
Number rows (`ROW_NUMBER`) and count (`COUNT(*) OVER`), then average the middle one or two rows: `WHERE rn IN ((n+1)/2, (n+2)/2)`. Where available use `PERCENTILE_CONT(0.5)`; at scale `approx_percentile`/t-digest.

### Rolling window
Metric over the last k rows/days (moving average, rolling 3-month revenue). `ROWS` counts rows, **not** days - if dates can be missing, join to a date spine first.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `SCD2` | Slowly Changing Dimension Type 2 | A new row per change with valid_from / valid_to / is_current - keeps full history. Example: (cust 1, Pune, 2023-01-01, 2023-06-30, 0), (cust 1, Delhi, 2023-07-01, 9999-12-31, 1). |
| `ROW_NUMBER` | SQL keyword/function | Window function: unique 1..n inside each partition by ORDER BY (no ties). Example: ROW_NUMBER() OVER (PARTITION BY email ORDER BY loaded_at DESC) -> 1 = latest row. |
| `RANK` | SQL keyword/function | Window function: ties share a rank and leave gaps (1,1,3). Example: Salaries 90,90,80 -> ranks 1,1,3. |
| `DENSE_RANK` | SQL keyword/function | Window function: ties share a rank, no gaps (1,1,2). Example: Salaries 90,90,80 -> 1,1,2 (use for Nth highest). |
| `NTILE` | SQL keyword/function | Window function: splits rows into n equal buckets (quartiles = NTILE(4)). Example: NTILE(4) OVER (ORDER BY revenue) -> quartile 1..4. |
| `LAG` | SQL keyword/function | Window function: value from the previous row in the partition. Example: amount - LAG(amount) OVER (ORDER BY order_date) = change vs previous order. |
| `LEAD` | SQL keyword/function | Window function: value from the next row in the partition. Example: LEAD(event_time) OVER (PARTITION BY user_id ORDER BY event_time) = next event. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `UNBOUNDED` | SQL keyword/function | UNBOUNDED PRECEDING = from the first row of the partition. Example: SUM(x) OVER (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) = running total. |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `STRFTIME` | SQL keyword/function | SQLite date formatter: STRFTIME('%Y-%m', d) -> 'YYYY-MM'; '%w' = weekday 0 (Sun)-6. Example: STRFTIME('%Y-%m', order_date) -> '2024-03'. |
| `JULIANDAY` | SQL keyword/function | SQLite: date as a decimal day number; subtract two to get days between. Example: JULIANDAY('2024-03-10') - JULIANDAY('2024-03-01') = 9 days. |
| `CAST` | SQL keyword/function | Converts a value to another type, e.g. CAST(x AS INT). Example: CAST('42' AS INTEGER) = 42; CAST(a AS REAL)/b avoids integer division. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
| `ROUND` | SQL keyword/function | Rounds a number to n decimals. Example: ROUND(3.14159, 2) = 3.14. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=window -->
### wf01 · Nth order of each customer  _(Level 2)_
Number each order of customers 1..5 by date (ties: order_id). Columns: customer_id, order_id, nth.

Answer in `answers/wf01.sql` → `python3 practice.py check wf01`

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

### wf02 · Latest order per customer  _(Level 3)_
Latest order per customer (tie: highest order_id). Columns: customer_id, order_id.

Answer in `answers/wf02.sql` → `python3 practice.py check wf02`

### wf03 · Running order count  _(Level 3)_
Running count of orders per customer for customers 1..3 (by date, then order_id). Columns: customer_id, order_id, running_orders.

Answer in `answers/wf03.sql` → `python3 practice.py check wf03`

### wf04 · Best day of each month  _(Level 4)_
Day with the highest completed revenue in each month (ties allowed). Columns: month, order_date, revenue (round 2).

Answer in `answers/wf04.sql` → `python3 practice.py check wf04`

### wf05 · Orders bigger than the previous one  _(Level 4)_
Orders whose total value is larger than the same customer's previous order total. Columns: order_id, prev_total, total (round 2).

Answer in `answers/wf05.sql` → `python3 practice.py check wf05`

### wf06 · Rolling 3-month revenue  _(Level 4)_
Completed revenue per month and the rolling sum of the current + 2 previous months. Columns: month, revenue, rolling_3m (round 2), ordered by month.

Answer in `answers/wf06.sql` → `python3 practice.py check wf06`

### wf07 · Median order value per segment  _(Level 5)_
Median completed-order value per customer segment (average the 2 middle values when even), rounded 2. Columns: segment, median_total.

Answer in `answers/wf07.sql` → `python3 practice.py check wf07`

### wf08 · Longest gap between orders  _(Level 5)_
For customers with at least 2 orders, the longest gap in whole days between consecutive orders. Columns: customer_id, max_gap_days.

Answer in `answers/wf08.sql` → `python3 practice.py check wf08`

<!-- PRACTICE:END -->

### Conceptual
1. ROW_NUMBER vs RANK vs DENSE_RANK?
2. What is the default frame and why can it surprise you with ties?
3. Why can't you use a window function in WHERE? Two workarounds?
4. How do you compute a 7-day moving average when some days are missing?

<!-- QA:START -->
## Interview Q&A

**[Basic] ROW_NUMBER vs RANK vs DENSE_RANK?**  
ROW_NUMBER: unique 1..n; RANK: ties share a rank and leave gaps (1,1,3); DENSE_RANK: ties share a rank without gaps (1,1,2).

**[Basic] Window function vs GROUP BY?**  
GROUP BY collapses rows; window functions keep every row and add computed columns over a frame/partition.

**[Intermediate] Default frame with ORDER BY, and the gotcha?**  
RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW: peers with equal ORDER BY values are included, so a running SUM jumps for ties. Specify ROWS explicitly for row-by-row running totals.

**[Intermediate] How do you get the latest row per key and the top N per group?**  
ROW_NUMBER() OVER (PARTITION BY key ORDER BY ts DESC) = 1; top N: <= N (ROW_NUMBER for exactly N, RANK/DENSE_RANK to include ties). Always add a deterministic tiebreaker.

**[Senior] Cost of window functions at scale?**  
Each distinct PARTITION BY/ORDER BY requires a shuffle and sort; reuse identical window specs, filter before windowing, and watch for skewed partitions (a single huge key). QUALIFY (Snowflake/BigQuery/Databricks) avoids a wrapper subquery.
<!-- QA:END -->
