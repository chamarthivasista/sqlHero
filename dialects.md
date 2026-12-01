# Dialect Cheat-Sheet (SQLite used here → what you'll meet in interviews)

| Need | SQLite (this repo) | Postgres | Snowflake | BigQuery |
|---|---|---|---|---|
| Month bucket | `STRFTIME('%Y-%m',d)` | `DATE_TRUNC('month',d)` | `DATE_TRUNC('month',d)` | `DATE_TRUNC(d, MONTH)` |
| Date diff (days) | `JULIANDAY(a)-JULIANDAY(b)` | `a - b` | `DATEDIFF(day,b,a)` | `DATE_DIFF(a,b,DAY)` |
| Add days | `DATE(d,'+1 day')` | `d + INTERVAL '1 day'` | `DATEADD(day,1,d)` | `DATE_ADD(d, INTERVAL 1 DAY)` |
| Substring | `SUBSTR` | `SUBSTRING` | `SUBSTR` | `SUBSTR` |
| Conditional count | `SUM(cond)` | `COUNT(*) FILTER (WHERE cond)` | `COUNT_IF(cond)` | `COUNTIF(cond)` |
| Top-N per group | `ROW_NUMBER()` | same | `QUALIFY ROW_NUMBER()...=1` | `QUALIFY` |
| Median | window trick | `PERCENTILE_CONT(.5)` | `MEDIAN()` | `APPROX_QUANTILES` |
| Date spine | recursive CTE | `generate_series` | `GENERATOR`/recursive | `GENERATE_DATE_ARRAY` |
| Upsert | `INSERT ... ON CONFLICT` | `INSERT ... ON CONFLICT` / `MERGE` (15+) | `MERGE` | `MERGE` |
| Pivot | conditional agg | conditional agg / `crosstab` | `PIVOT` | `PIVOT` |
