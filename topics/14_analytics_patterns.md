# 14 · Analytics Patterns (Pareto, Basket, Fill-forward, Time series)

## Pareto / ABC analysis
Rank entities by value, compute cumulative share, keep those until 80% reached.
```sql
SUM(rev) OVER (ORDER BY rev DESC ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)  -- revenue *before* this row
-- keep rows where COALESCE(prior,0) < 0.8 * total
```
(Using "before" ensures the row that crosses 80% is included.)

## Market basket / co-occurrence
Self-join line items on the same order with `a.product < b.product` to count each pair once; `HAVING COUNT(*) >= threshold`. Metrics: support, confidence, lift.

## Time-series patterns
- **Date spine** + LEFT JOIN to show zero/NULL days (see topic 08).
- **Forward fill**: last known value ≤ date: correlated subquery `ORDER BY dt DESC LIMIT 1`, or window `LAST_VALUE(x IGNORE NULLS)` (Snowflake/BigQuery/Oracle), or running-`MAX` group-id trick:
  `grp = COUNT(x) OVER (ORDER BY dt)` then `MAX(x) OVER (PARTITION BY grp)`.
- **Moving average**: `AVG(x) OVER (ORDER BY dt ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)` (rows, not days — spine first for calendar days).
- **YoY/MoM**: `LAG(x, 12)` over monthly series with no missing months.
- **Running totals / YTD**: `SUM() OVER (PARTITION BY year ORDER BY month)`.
- **Percentiles/median**: `PERCENTILE_CONT(.5)` or ROW_NUMBER middle trick.

## Top-K and ratios
- Ratio of ratios: aggregate numerator/denominator separately, then divide (never average ratios).
- Weighted averages: `SUM(x*w)/SUM(w)`.

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Drawdown
How far a value has fallen from its **previous peak**: `close / running_max_close - 1`. **Maximum drawdown** = the worst (most negative) value over the period; a risk metric. Needs a **running max** window: `MAX(close) OVER (PARTITION BY ticker ORDER BY dt ROWS UNBOUNDED PRECEDING)`.

### Pareto / ABC analysis (80/20)
Rank items by contribution, compute **cumulative percent** of the total; the items that take you to 80% are the "vital few". Needs `SUM(x) OVER (ORDER BY x DESC)` divided by `SUM(x) OVER ()`. Return rows up to and including the first one crossing the threshold by comparing to the **previous** cumulative value (`LAG`).

### Returns and growth rates
**Day-over-day return** = `(close - prev) / prev`. **YoY / WoW / MoM growth** = `(current - previous_period) / previous_period`, with `LAG(x, 12)` for monthly YoY (requires no missing months -> date spine). Always guard `prev = 0`.

### Moving average
`AVG(x) OVER (ORDER BY dt ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)` smooths noise. `ROWS` = rows, not calendar days.

### Forward fill (last observation carried forward)
Fill NULL/missing values with the last known value. Portable: a running `COUNT(value)` forms a group id (increments on each non-NULL), then `MAX(value)` per group. `LAST_VALUE(x IGNORE NULLS)` where supported.

### Percentile, median, quartile
Value below which p% of data falls. Median = p50. Exact versions need a sort; approximate sketches (**t-digest, HyperLogLog for distinct counts**) trade tiny error for big speed.

### Z-score and anomaly thresholds
`z = (value - mean) / stddev` says how many standard deviations a point is from normal; |z| > 3 is a common alert. SQLite lacks STDDEV, so compute `AVG(x*x) - AVG(x)*AVG(x)` for variance, or compare with a simple **baseline** (trailing 7-day average +/- percentage band). Always exclude the current point from its own baseline.

### Week-over-week (WoW) change
`(this_week - last_week) / NULLIF(last_week, 0)`. Get last week with `LAG(x) OVER (ORDER BY week)`. NULLIF avoids divide-by-zero; the first week has no previous value and returns NULL, which is correct.

### Forward-fill
Carry the last known value into later gaps (prices that only change on some days). Spine the dates, LEFT JOIN the facts, then take the latest non-NULL value up to each date: a correlated subquery `ORDER BY date DESC LIMIT 1`, or a running `MAX(date_with_value)` window followed by a self-lookup.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `YoY` | Year over Year | Growth vs the same period last year: (current - last_year) / last_year. Example: Revenue 120 this Jan vs 100 last Jan -> (120-100)/100 = +20%. |
| `WoW` | Week over Week | Growth vs the previous week. Example: (this_week - last_week) / NULLIF(last_week,0). |
| `MoM` | Month over Month | Growth vs the previous month. Example: Feb 90 vs Jan 100 -> -10%. |
| `BI` | Business Intelligence | Dashboards and reporting tools reading the warehouse. Example: Tableau / Power BI / Looker dashboard reading a gold table. |
| `SQL` | Structured Query Language | Declarative language for relational data. Example: SELECT name FROM customers WHERE city='Pune'; |
| `ROW_NUMBER` | SQL keyword/function | Window function: unique 1..n inside each partition by ORDER BY (no ties). Example: ROW_NUMBER() OVER (PARTITION BY email ORDER BY loaded_at DESC) -> 1 = latest row. |
| `RANK` | SQL keyword/function | Window function: ties share a rank and leave gaps (1,1,3). Example: Salaries 90,90,80 -> ranks 1,1,3. |
| `LAG` | SQL keyword/function | Window function: value from the previous row in the partition. Example: amount - LAG(amount) OVER (ORDER BY order_date) = change vs previous order. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `UNBOUNDED` | SQL keyword/function | UNBOUNDED PRECEDING = from the first row of the partition. Example: SUM(x) OVER (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) = running total. |
| `RECURSIVE` | SQL keyword/function | WITH RECURSIVE: a CTE with an anchor part and a recursive part that references itself. Example: WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<5) SELECT * FROM n; |
| `COALESCE` | SQL keyword/function | Returns the first non-NULL argument. Example: COALESCE(discount, 0) turns NULL into 0. |
| `NULLIF` | SQL keyword/function | Returns NULL when both arguments are equal (guards divide-by-zero). Example: revenue / NULLIF(orders, 0) -> NULL instead of an error when orders = 0. |
| `HAVING` | SQL keyword/function | Filters groups after aggregation (WHERE filters rows before). Example: GROUP BY customer_id HAVING COUNT(*) > 3. |
| `UNION` | SQL keyword/function | Set operator: append results; UNION removes duplicates, UNION ALL keeps them. Example: UNION removes duplicates; UNION ALL keeps them (faster). |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `LIMIT` | SQL keyword/function | Returns only the first n rows (TOP / FETCH FIRST in other engines). Example: ORDER BY revenue DESC LIMIT 3 = top 3. |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
| `ROUND` | SQL keyword/function | Rounds a number to n decimals. Example: ROUND(3.14159, 2) = 3.14. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=analytics,fill-forward -->
### an01 · Average close per ticker  _(Level 2)_
Average closing price per ticker (round 2). Columns: ticker, avg_close.

Answer in `answers/an01.sql` → `python3 practice.py check an01`

### an02 · Daily return %  _(Level 3)_
Day-over-day % return per ticker/day (round 2), skipping the first day. Columns: ticker, dt, return_pct.

Answer in `answers/an02.sql` → `python3 practice.py check an02`

### an04 · Pareto: products making 80% of revenue  _(Level 4)_
Rank products by completed revenue and show cumulative revenue percent (round 2); return the products up to and including the first one that crosses 80%. Columns: product_id, revenue (round 2), cum_pct.

Answer in `answers/an04.sql` → `python3 practice.py check an04`

### a04 · Forward-fill stock prices  _(Level 5)_
Using the date spine in a03, fill missing AAA closes with the last known close. Columns: dt, close_ffill. (Hint: correlated subquery or window MAX trick.)

Answer in `answers/a04.sql` → `python3 practice.py check a04`

### a06 · Pareto: customers making 80% of revenue  _(Level 5)_
Rank customers by completed revenue; return customers whose cumulative share BEFORE them is < 80% (i.e. smallest set reaching 80%). Column: customer_id.

Answer in `answers/a06.sql` → `python3 practice.py check a06`

### a07 · Market basket pairs  _(Level 5)_
Product pairs (a<b) bought together in the same order, with co-occurrence count >= 8. Columns: a, b, together.

Answer in `answers/a07.sql` → `python3 practice.py check a07`

### an03 · Worst drawdown  _(Level 5)_
Maximum drawdown per ticker = min over days of (close / running max close - 1) * 100, rounded 2. Columns: ticker, max_drawdown_pct.

Answer in `answers/an03.sql` → `python3 practice.py check an03`

<!-- PRACTICE:END -->

### Conceptual
1. Why not average pre-computed percentages?
2. Implement forward-fill in an engine without IGNORE NULLS.
3. ROWS vs RANGE for a "7-day" moving average over irregular data?

<!-- QA:START -->
## Interview Q&A

**[Basic] How do you compute a moving average?**  
AVG(x) OVER (ORDER BY dt ROWS BETWEEN 6 PRECEDING AND CURRENT ROW); use a date spine if days can be missing, since ROWS counts rows not days.

**[Intermediate] Year-over-year growth query.**  
Aggregate to month, then LAG(rev,12) OVER (ORDER BY month) on a continuous month spine, growth = (rev - prev) / NULLIF(prev,0).

**[Intermediate] Percentiles and median in SQL.**  
PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY x) where supported; otherwise ROW_NUMBER/COUNT averaging the middle one or two values; at scale use approx_percentile / t-digest.

**[Senior] Forward-fill a sparse series.**  
LAST_VALUE(x IGNORE NULLS) OVER (...) where supported; portable: running COUNT(x) as group id then MAX(x) over that group.

**[Senior] Design a metrics layer so 'revenue' means one thing.**  
Define metrics once (semantic layer / dbt metrics) over certified fact tables with a documented grain, consistent filters (e.g. exclude cancelled), currency and timezone rules; BI queries the layer not raw tables.
<!-- QA:END -->
