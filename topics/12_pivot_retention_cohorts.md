# 12 · Pivoting, Retention & Cohorts

## Pivot / unpivot
**Pivot** (rows → columns): conditional aggregation — portable everywhere.
```sql
SELECT customer_id,
  SUM(status='completed') AS completed,        -- boolean→0/1 in SQLite/MySQL
  SUM(CASE WHEN status='returned' THEN 1 ELSE 0 END) AS returned
FROM orders GROUP BY customer_id;
```
Native: Snowflake/BigQuery/SQL Server `PIVOT`; PG `crosstab`. Columns must be known in advance (dynamic pivot needs generated SQL).
**Unpivot** (columns → rows): `UNION ALL` of per-column selects, or `UNPIVOT`/`LATERAL VALUES`.

## Cohort analysis
1. Assign each user a **cohort** = first event period (signup month, first purchase month).
2. Compute activity period for each action.
3. `months_since = (year_diff*12 + month_diff)`.
4. Count distinct users per (cohort, months_since); retention % = active / cohort_size (month 0).
```sql
SELECT cohort, months_since, COUNT(DISTINCT user_id) FROM ... GROUP BY 1,2;
```
Variants: classic (active in exact period N), rolling/unbounded (active in N or later), weekly/daily.

## Retention metrics
- **DAU/WAU/MAU**, stickiness = DAU/MAU.
- **Churn**: users active in period N-1 but not N (anti-join / LEFT JOIN).
- **Repeat rate**: % of customers with ≥2 orders.
- **Resurrection**: inactive then returned.

## Pitfalls
1. Cohort size must be the denominator, not "users active that month".
2. Missing periods (zero activity) need a spine/cross join to show 0 rather than missing rows.
3. Month arithmetic across year boundaries.

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Cohort
A group of users defined by a shared starting event/period (month of first order, signup week). Cohort analysis compares groups born at different times on equal footing.

### Retention (N-day, month-N, rolling)
**Retention(k)** = users from the cohort active in period *k* after the start / cohort size. **Day-7 retention** (classic/bounded) counts users active **exactly** on day 7; **rolling/unbounded retention** counts users active on day 7 **or later**. **Month-1 retention** = ordered again in the next calendar month. State the definition, the denominator and whether the start day counts as day 0.

### Cohort triangle
Rows = cohort, columns = periods since start, values = % retained. Always a triangle because younger cohorts have fewer observable periods.

### Rolling distinct actives (WAU/MAU)
Distinct users in the trailing 7/30 days **ending** each date. Built by joining a date spine to activity on `activity_date BETWEEN d-6 AND d`. You cannot sum daily DAU to get WAU (users repeat) - use `COUNT(DISTINCT)`.

### Stickiness (DAU/MAU)
Daily active / monthly active users: how often monthly users show up. 20% means the average monthly user is active ~6 days a month.

### Churn, resurrection
**Churned** = active last period, inactive now. **Resurrected** = inactive last period, active now after earlier activity. Needs a zero-filled user-period spine.

### Pivot
Turn row values into columns with conditional aggregation: `SUM(CASE WHEN q=1 THEN rev END) AS q1`. Column list must be known in advance (dynamic pivots need generated SQL).

### Binge / threshold-day logic
"Binge days" = days on which a user did more than N things (e.g. watched 5+ titles). Pattern: aggregate to the **user-day grain** first (`GROUP BY user_id, day HAVING COUNT(DISTINCT title_id) >= 5`), then count those days. Aggregating twice (day, then user) is the standard two-level group-by.

### Stickiness (DAU/MAU)
Daily active users divided by monthly active users for the same day/window. Near 1 means users come back almost every day; 0.2 means about 6 days a month. Because MAU is a distinct count over a **window**, it cannot be summed from daily numbers.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `DAU` | Daily Active Users | Distinct users with activity on a day. Example: COUNT(DISTINCT user_id) for one event_date. |
| `WAU` | Weekly Active Users | Distinct users active in a 7-day window (not the sum of DAU). Example: COUNT(DISTINCT user_id) over the last 7 days, not SUM of 7 DAUs. |
| `MAU` | Monthly Active Users | Distinct users active in a 30-day / calendar-month window. Example: COUNT(DISTINCT user_id) over the last 30 days. |
| `SQL` | Structured Query Language | Declarative language for relational data. Example: SELECT name FROM customers WHERE city='Pune'; |
| `LAG` | SQL keyword/function | Window function: value from the previous row in the partition. Example: amount - LAG(amount) OVER (ORDER BY order_date) = change vs previous order. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `UNBOUNDED` | SQL keyword/function | UNBOUNDED PRECEDING = from the first row of the partition. Example: SUM(x) OVER (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) = running total. |
| `RECURSIVE` | SQL keyword/function | WITH RECURSIVE: a CTE with an anchor part and a recursive part that references itself. Example: WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<5) SELECT * FROM n; |
| `EXISTS` | SQL keyword/function | TRUE if the subquery returns at least one row (short-circuits). Example: WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) = customers without orders. |
| `HAVING` | SQL keyword/function | Filters groups after aggregation (WHERE filters rows before). Example: GROUP BY customer_id HAVING COUNT(*) > 3. |
| `UNION` | SQL keyword/function | Set operator: append results; UNION removes duplicates, UNION ALL keeps them. Example: UNION removes duplicates; UNION ALL keeps them (faster). |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `STRFTIME` | SQL keyword/function | SQLite date formatter: STRFTIME('%Y-%m', d) -> 'YYYY-MM'; '%w' = weekday 0 (Sun)-6. Example: STRFTIME('%Y-%m', order_date) -> '2024-03'. |
| `JULIANDAY` | SQL keyword/function | SQLite: date as a decimal day number; subtract two to get days between. Example: JULIANDAY('2024-03-10') - JULIANDAY('2024-03-01') = 9 days. |
| `CAST` | SQL keyword/function | Converts a value to another type, e.g. CAST(x AS INT). Example: CAST('42' AS INTEGER) = 42; CAST(a AS REAL)/b avoids integer division. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `CASE` | SQL keyword/function | Conditional expression: CASE WHEN cond THEN a ELSE b END. Example: CASE WHEN amount >= 1000 THEN 'big' ELSE 'small' END. |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
| `ROUND` | SQL keyword/function | Rounds a number to n decimals. Example: ROUND(3.14159, 2) = 3.14. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=pivot,retention,cohort -->
### pc01 · Orders by status per month  _(Level 3)_
Pivot: one row per month with counts of completed, returned and cancelled orders. Columns: month, completed, returned, cancelled.

Answer in `answers/pc01.sql` → `python3 practice.py check pc01`

### pc02 · Month-1 retention by first-order month  _(Level 3)_
Cohort = month of a customer's first order. Per cohort: size and customers who ordered again in the NEXT calendar month, with pct (round 2). Columns: cohort, size, retained, pct.

Answer in `answers/pc02.sql` → `python3 practice.py check pc02`

### d08 · Pivot status by month  _(Level 4)_
One row per customer_id with counts of completed, returned, cancelled orders as columns completed, returned, cancelled (conditional aggregation).

Answer in `answers/d08.sql` → `python3 practice.py check d08`

### d09 · Repeat customers  _(Level 4)_
Percentage of ordering customers with >=8 orders, rounded to 2. Column: repeat_pct.

Answer in `answers/d09.sql` → `python3 practice.py check d09`

### pc03 · Category by quarter  _(Level 4)_
Completed 2024 revenue per product category as rows and quarters Q1..Q4 as columns (round 2, 0 if none). Columns: category, q1, q2, q3, q4.

Answer in `answers/pc03.sql` → `python3 practice.py check pc03`

### pc04 · Churn-risk: long gaps  _(Level 4)_
Customers who ever went more than 60 days between two consecutive orders. Columns: customer_id, longest_gap_days.

Answer in `answers/pc04.sql` → `python3 practice.py check pc04`

### a05 · Monthly signup cohorts retention  _(Level 5)_
Cohort = signup month of customer. For each cohort and months_since_signup (0..), count distinct customers who ordered in that month offset. Columns: cohort, months_since, active_customers.

Answer in `answers/a05.sql` → `python3 practice.py check a05`

### pc05 · Rolling 7-day active customers  _(Level 5)_
For each date 2024-02-01..2024-02-10: number of DISTINCT customers who ordered in the 7 days ending that date (inclusive). Columns: dt, active_7d.

Answer in `answers/pc05.sql` → `python3 practice.py check pc05`

<!-- PRACTICE:END -->

### Conceptual
1. Pivot without a PIVOT keyword?
2. Define classic vs rolling retention.
3. How do you compute churn with SQL?

<!-- QA:START -->
## Interview Q&A

**[Basic] How do you pivot rows to columns in standard SQL?**  
Conditional aggregation: SUM(CASE WHEN cat='A' THEN x END) per output column (works everywhere); PIVOT/UNPIVOT is dialect sugar and needs the column list up front.

**[Intermediate] Define cohort retention and how to compute it.**  
Cohort = first activity period; retention(k) = users from the cohort active in period +k / cohort size. Join activity to cohort on user, compute period_diff, and group by cohort and period_diff.

**[Intermediate] Day-N retention vs rolling retention?**  
Day-N counts users active exactly on day N; rolling (unbounded) counts users active on or after day N. Pick one and state it.

**[Senior] How do you build churn and resurrection metrics?**  
Classify each user-period as new / retained / resurrected / churned by comparing the previous and current active flags (LAG over a user-period spine) - requires zero-filled spine.

**[Senior] Scale cohort tables to hundreds of millions of users.**  
Maintain an incremental user-day activity table (bitmask or array of active days per user), compute cohorts from first_active_date once, and aggregate on the compact structure rather than on raw events.
<!-- QA:END -->
