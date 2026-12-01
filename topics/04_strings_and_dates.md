# 04 · Strings & Dates

## Strings (SQLite → general)
| Task | SQLite | Others |
|---|---|---|
| Length | `LENGTH(s)` | `LEN` (SQL Server) |
| Case / trim | `UPPER, LOWER, TRIM, LTRIM, RTRIM` | same |
| Substring | `SUBSTR(s, start, len)` (1-based) | `SUBSTRING` |
| Position | `INSTR(s, 'x')` | `POSITION`, `STRPOS`, `CHARINDEX` |
| Replace | `REPLACE(s,'a','b')` | same |
| Concat | `a || b` | `CONCAT()`, `CONCAT_WS()` |
| Regex | not built in | `REGEXP_REPLACE`, `REGEXP_EXTRACT`, `~` |
| Split | – | `SPLIT_PART` (PG), `SPLIT` (BQ/Spark) |

Example – domain from email: `SUBSTR(email, INSTR(email,'@')+1)`.

## Dates & timestamps
```sql
STRFTIME('%Y-%m', order_date)          -- month bucket (PG: DATE_TRUNC('month', d))
DATE(d, '+7 day')                      -- add days (PG: d + INTERVAL '7 day')
JULIANDAY(a) - JULIANDAY(b)            -- day difference (PG: a - b)
```
Key ideas:
- **Truncate** to bucket (day/week/month) before grouping.
- Store dates in ISO `YYYY-MM-DD` so string comparison = chronological comparison.
- Use half-open ranges: `ts >= '2024-01-01' AND ts < '2024-02-01'`.
- **Time zones**: store UTC, convert at the edge; "daily" metrics depend on zone.
- Week definition (Mon vs Sun start) differs by engine — state your assumption.
- Age/tenure in months ≠ days/30; compute with year*12+month difference.

## Pitfalls
1. Implicit casting of strings → dates can break index usage and silently mis-sort (`'9' > '10'`).
2. Applying a function to a column in `WHERE` (`WHERE STRFTIME(...)=...`) prevents index use (non-sargable); compare against a range instead.
3. Leap years/month ends when adding months.

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Date spine (calendar table)
A table/CTE containing **every** date in a range, generated with a recursive CTE or a calendar dimension. `LEFT JOIN` facts onto it so days with no data show **0** instead of disappearing - mandatory for rolling windows, retention and charts.

### Bucketing / truncation
Mapping a timestamp to the start of its period: day, **week**, month, quarter. In SQLite the Monday-start week is `DATE(d,'weekday 0','-6 days')`; in other engines `DATE_TRUNC('week', d)` (Monday in Postgres/Snowflake default, Sunday in some). Always state the **week start convention** (ISO weeks start on Monday).

### Date arithmetic
Subtracting dates: `JULIANDAY(b)-JULIANDAY(a)` (SQLite) = days as a decimal; `DATEDIFF`/`b - a` in other engines. `CAST(... AS INT)` for whole days. Minutes between timestamps = days * 1440.

### Time zones and DST
Store UTC; convert to a business time zone only when you bucket by *local* day. Daylight-saving days have 23 or 25 hours, so "add 24 hours" is not "next day".

### Fiscal / ISO calendars
Fiscal years, 4-4-5 retail calendars and ISO week numbers (week 1 contains the first Thursday) differ from calendar months; keep them in a **date dimension** rather than recomputing them in every query.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `CTE` | Common Table Expression | Named temporary result defined with WITH; lives for one statement. Example: WITH recent AS (SELECT * FROM orders WHERE order_date >= '2024-01-01') SELECT COUNT(*) FROM recent; |
| `UTC` | Coordinated Universal Time | Reference time zone for storing timestamps. Example: Store 2024-03-01T10:00:00Z, convert to IST (+05:30) only for display. |
| `ISO` | International Organization for Standardization | ISO weeks start Monday; week 1 contains the first Thursday. Example: STRFTIME('%W', d) is Monday-based week number in SQLite. |
| `LAG` | SQL keyword/function | Window function: value from the previous row in the partition. Example: amount - LAG(amount) OVER (ORDER BY order_date) = change vs previous order. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `RECURSIVE` | SQL keyword/function | WITH RECURSIVE: a CTE with an anchor part and a recursive part that references itself. Example: WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<5) SELECT * FROM n; |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `STRFTIME` | SQL keyword/function | SQLite date formatter: STRFTIME('%Y-%m', d) -> 'YYYY-MM'; '%w' = weekday 0 (Sun)-6. Example: STRFTIME('%Y-%m', order_date) -> '2024-03'. |
| `JULIANDAY` | SQL keyword/function | SQLite: date as a decimal day number; subtract two to get days between. Example: JULIANDAY('2024-03-10') - JULIANDAY('2024-03-01') = 9 days. |
| `CAST` | SQL keyword/function | Converts a value to another type, e.g. CAST(x AS INT). Example: CAST('42' AS INTEGER) = 42; CAST(a AS REAL)/b avoids integer division. |
| `CASE` | SQL keyword/function | Conditional expression: CASE WHEN cond THEN a ELSE b END. Example: CASE WHEN amount >= 1000 THEN 'big' ELSE 'small' END. |
| `LIKE` | SQL keyword/function | Pattern match: % = any characters, _ = one character. Example: name LIKE 'A%' = starts with A; '%son' = ends with son. |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
| `SUBSTR` | SQL keyword/function | Substring: SUBSTR(text, start, length), 1-based. Example: SUBSTR('Hello', 2, 3) = 'ell'. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=string/date -->
### b07 · Email domains  _(Level 1)_
For raw_users, return distinct email domain (text after '@') as domain.

Answer in `answers/b07.sql` → `python3 practice.py check b07`

### b08 · Orders per month  _(Level 1)_
Number of orders per month in 2024. Columns: month (YYYY-MM), orders.

Answer in `answers/b08.sql` → `python3 practice.py check b08`

### b10 · Clean user names  _(Level 1)_
From raw_users return id, name_clean = UPPER(TRIM(name)), username = text before '@' in email, name_len = LENGTH(name).

Answer in `answers/b10.sql` → `python3 practice.py check b10`

### b11 · Tenure in days  _(Level 1)_
Days between customer signup_date and 2023-12-31 as integer days_since_signup, for customers whose signup_date is in 2023 H2 (>= 2023-07-01). Columns: customer_id, days_since_signup.

Answer in `answers/b11.sql` → `python3 practice.py check b11`

### sd01 · Names ending in 7  _(Level 1)_
Customers whose name ends with '7'. Columns: customer_id, country in upper case (country).

Answer in `answers/sd01.sql` → `python3 practice.py check sd01`

### sd02 · Orders per weekday  _(Level 2)_
Number of orders per weekday number (STRFTIME('%w'): 0=Sunday). Columns: weekday, orders.

Answer in `answers/sd02.sql` → `python3 practice.py check sd02`

### sd03 · Days since previous order  _(Level 3)_
For each order that has a previous order by the same customer, the whole days since that previous order. Columns: customer_id, order_date, days.

Answer in `answers/sd03.sql` → `python3 practice.py check sd03`

### sd04 · Parse numbers out of names  _(Level 3)_
Customer names look like 'Customer 42'. Return customer_id and the numeric part n for customers whose n is divisible by 10.

Answer in `answers/sd04.sql` → `python3 practice.py check sd04`

### sd05 · Orders per week (Monday start)  _(Level 4)_
Number of orders per week, where the week is identified by its Monday date. Columns: week_start, orders.

Answer in `answers/sd05.sql` → `python3 practice.py check sd05`

### sd06 · Account age buckets  _(Level 4)_
As of 2024-01-01 bucket customers by account age in days: '<90', '90-179', '180+'. Columns: bucket, customers.

Answer in `answers/sd06.sql` → `python3 practice.py check sd06`

<!-- PRACTICE:END -->

### Conceptual
1. Why are half-open date ranges preferred over `BETWEEN` for timestamps?
2. What does "sargable" mean and how do date functions break it?
3. How would you handle users in multiple time zones for a daily active users metric?

<!-- QA:START -->
## Interview Q&A

**[Basic] How do you extract the month or truncate to a month?**  
EXTRACT(MONTH FROM d) / STRFTIME('%m',d); truncate with DATE_TRUNC('month',d) (Postgres/Snowflake/BigQuery), STRFTIME('%Y-%m-01',d) in SQLite.

**[Intermediate] Pitfalls of BETWEEN with timestamps?**  
BETWEEN is inclusive on both ends so '2024-01-31' misses 2024-01-31 15:00. Use half-open ranges: ts >= start AND ts < next_start.

**[Intermediate] How do you handle time zones in a warehouse?**  
Store timestamps in UTC (TIMESTAMP WITH TIME ZONE / TIMESTAMP_NTZ + explicit tz column), convert to the business tz only when bucketing by local day. Daylight-saving days have 23/25 hours - never bucket with fixed offsets.

**[Intermediate] Count business days between two dates?**  
Use a calendar dimension (is_business_day flag, holidays) and COUNT rows between the dates; arithmetic with weekday math breaks on holidays.

**[Senior] Why have a date dimension / date spine?**  
It lets you zero-fill missing days, join fiscal calendars, weeks, holidays and make reports independent of data gaps. Build once, join everywhere.
<!-- QA:END -->
