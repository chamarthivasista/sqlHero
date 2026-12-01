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

---
## Practice Questions
<!-- PRACTICE:START topics=pivot,retention,cohort -->
### d08 · Pivot status by month  _(Level 4)_
One row per customer_id with counts of completed, returned, cancelled orders as columns completed, returned, cancelled (conditional aggregation).

Answer in `answers/d08.sql` → `python3 practice.py check d08`

### d09 · Repeat customers  _(Level 4)_
Percentage of ordering customers with >=8 orders, rounded to 2. Column: repeat_pct.

Answer in `answers/d09.sql` → `python3 practice.py check d09`

### a05 · Monthly signup cohorts retention  _(Level 5)_
Cohort = signup month of customer. For each cohort and months_since_signup (0..), count distinct customers who ordered in that month offset. Columns: cohort, months_since, active_customers.

Answer in `answers/a05.sql` → `python3 practice.py check a05`

<!-- PRACTICE:END -->

### Conceptual
1. Pivot without a PIVOT keyword?
2. Define classic vs rolling retention.
3. How do you compute churn with SQL?
