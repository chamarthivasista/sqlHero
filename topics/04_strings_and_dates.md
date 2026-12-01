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

<!-- PRACTICE:END -->

### Conceptual
1. Why are half-open date ranges preferred over `BETWEEN` for timestamps?
2. What does "sargable" mean and how do date functions break it?
3. How would you handle users in multiple time zones for a daily active users metric?
