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

---
## Practice Questions
<!-- PRACTICE:START topics=analytics,fill-forward -->
### a04 · Forward-fill stock prices  _(Level 5)_
Using the date spine in a03, fill missing AAA closes with the last known close. Columns: dt, close_ffill. (Hint: correlated subquery or window MAX trick.)

Answer in `answers/a04.sql` → `python3 practice.py check a04`

### a06 · Pareto: customers making 80% of revenue  _(Level 5)_
Rank customers by completed revenue; return customers whose cumulative share BEFORE them is < 80% (i.e. smallest set reaching 80%). Column: customer_id.

Answer in `answers/a06.sql` → `python3 practice.py check a06`

### a07 · Market basket pairs  _(Level 5)_
Product pairs (a<b) bought together in the same order, with co-occurrence count >= 8. Columns: a, b, together.

Answer in `answers/a07.sql` → `python3 practice.py check a07`

<!-- PRACTICE:END -->

### Conceptual
1. Why not average pre-computed percentages?
2. Implement forward-fill in an engine without IGNORE NULLS.
3. ROWS vs RANGE for a "7-day" moving average over irregular data?
