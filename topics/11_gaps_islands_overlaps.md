# 11 · Gaps & Islands, Overlaps

## Islands (consecutive groups)
Problem: find streaks (consecutive days, consecutive IDs, continuous subscription periods).

**Row-number trick**: for consecutive dates, `date - ROW_NUMBER()` is constant within an island.
```sql
WITH d AS (SELECT DISTINCT user_id, login_date FROM logins),
g AS (SELECT user_id, login_date,
        DATE(login_date, '-'||ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY login_date)||' day') AS grp FROM d)
SELECT user_id, grp, MIN(login_date) start_d, MAX(login_date) end_d, COUNT(*) len
FROM g GROUP BY user_id, grp;
```
Always **dedupe** first, or duplicates break the arithmetic.

**LAG flag method** (works for any "break" condition): flag a new island when `curr - prev > 1`, then running SUM of flags.

## Gaps
Find missing numbers/dates: compare each row to `LAG`/`LEAD`; gap exists when difference > 1.
```sql
SELECT prev_end, start_date FROM (
  SELECT start_date, LAG(end_date) OVER (PARTITION BY customer_id ORDER BY start_date) prev_end FROM subscriptions)
WHERE JULIANDAY(start_date)-JULIANDAY(prev_end) > 1;
```
Or anti-join against a date spine.

## Overlapping intervals
Two ranges [s1,e1] and [s2,e2] overlap iff `s1 <= e2 AND s2 <= e1`. Treat open-ended as far future (`COALESCE(end,'9999-12-31')`). Self-join with `a.id < b.id` to avoid duplicates/self-pairs.

Merging overlapping intervals: sort by start, running `MAX(end)` of previous rows via window, flag a new group when `start > prev_max_end`.

## Pitfalls
1. Duplicates in dates.
2. Inclusive vs exclusive ends (end_date = next start - 1 day?).
3. NULL end dates.

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Gaps and islands
An **island** is a maximal run of consecutive values (consecutive login days); a **gap** is the missing stretch between islands. Typical asks: longest streak, all streaks, missing days, active periods.

### The ROW_NUMBER difference trick
For consecutive days: `login_date - ROW_NUMBER()` is **constant** inside an island and changes at every gap. Example: dates Jan 1,2,3,5,6 with row numbers 1..5 -> Jan 0, 0, 0, 1(Jan 5-4), 1. Group by that constant to get islands (`MIN`=start, `MAX`=end, `COUNT`=length). **De-duplicate dates first** (`DISTINCT`) or two logins on one day break the trick.

### Interval overlap
Intervals `[a_start, a_end)` and `[b_start, b_end)` overlap iff `a_start < b_end AND b_start < a_end`. Use `<=` if end dates are inclusive. Back-to-back stays (checkout = next checkin) do **not** overlap in the half-open convention.

### Merging overlapping intervals
Order by start; compute the **running max of previous end dates**; start a new group when `start > running_max_end` (or `> +1 day` if touching periods should merge); `SUM(new_group_flag)` = group id; then `MIN(start), MAX(end)` per group. An open-ended period (NULL end) is treated as `9999-12-31`.

### Concurrency / peak load
Convert each interval to events `+1` at start and `-1` at end, order by time (ends before starts at ties), running `SUM` = concurrent count; `MAX` = peak.

### Merging overlapping intervals
Sort by start; keep a running **maximum end** with `MAX(end) OVER (ORDER BY start ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)`. A row starts a **new block** when its start is greater than that running max (a gap). A running sum of that 0/1 flag labels each merged block; then `MIN(start), MAX(end)` per block. Example: (1-5),(3-8),(10-12) -> (1-8),(10-12).

### Gap threshold
The maximum silence still considered "the same run/session". Streaks use 1 day; sessions often use 30 minutes. A gap **greater than** the threshold starts a new group, so define whether the boundary is `>` or `>=`.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `SQL` | Structured Query Language | Declarative language for relational data. Example: SELECT name FROM customers WHERE city='Pune'; |
| `ROW_NUMBER` | SQL keyword/function | Window function: unique 1..n inside each partition by ORDER BY (no ties). Example: ROW_NUMBER() OVER (PARTITION BY email ORDER BY loaded_at DESC) -> 1 = latest row. |
| `LAG` | SQL keyword/function | Window function: value from the previous row in the partition. Example: amount - LAG(amount) OVER (ORDER BY order_date) = change vs previous order. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `UNBOUNDED` | SQL keyword/function | UNBOUNDED PRECEDING = from the first row of the partition. Example: SUM(x) OVER (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) = running total. |
| `COALESCE` | SQL keyword/function | Returns the first non-NULL argument. Example: COALESCE(discount, 0) turns NULL into 0. |
| `NULLIF` | SQL keyword/function | Returns NULL when both arguments are equal (guards divide-by-zero). Example: revenue / NULLIF(orders, 0) -> NULL instead of an error when orders = 0. |
| `HAVING` | SQL keyword/function | Filters groups after aggregation (WHERE filters rows before). Example: GROUP BY customer_id HAVING COUNT(*) > 3. |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `JULIANDAY` | SQL keyword/function | SQLite: date as a decimal day number; subtract two to get days between. Example: JULIANDAY('2024-03-10') - JULIANDAY('2024-03-01') = 9 days. |
| `CAST` | SQL keyword/function | Converts a value to another type, e.g. CAST(x AS INT). Example: CAST('42' AS INTEGER) = 42; CAST(a AS REAL)/b avoids integer division. |
| `CASE` | SQL keyword/function | Conditional expression: CASE WHEN cond THEN a ELSE b END. Example: CASE WHEN amount >= 1000 THEN 'big' ELSE 'small' END. |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=gaps-islands,overlaps -->
### gi01 · Users active on 3+ days  _(Level 2)_
Users with logins on at least 3 distinct days. Columns: user_id, days.

Answer in `answers/gi01.sql` → `python3 practice.py check gi01`

### d05 · Consecutive login streaks  _(Level 4)_
Longest streak of consecutive login days per user. Columns: user_id, longest_streak.

Answer in `answers/d05.sql` → `python3 practice.py check d05`

### d06 · Subscription gaps  _(Level 4)_
Customers with a gap between one subscription's end_date and the next start_date (> 1 day gap). Columns: customer_id, prev_end, next_start.

Answer in `answers/d06.sql` → `python3 practice.py check d06`

### d07 · Overlapping subscriptions  _(Level 4)_
Pairs of subscription ids for the same customer whose date ranges overlap (open end_date = still running). Columns: a, b with a<b.

Answer in `answers/d07.sql` → `python3 practice.py check d07`

### gi02 · All login streaks  _(Level 4)_
Every streak of consecutive login days per user. Columns: user_id, start_date, end_date, days.

Answer in `answers/gi02.sql` → `python3 practice.py check gi02`

### gi03 · Longest streak per user  _(Level 4)_
Each user's longest consecutive-day login streak. Columns: user_id, longest.

Answer in `answers/gi03.sql` → `python3 practice.py check gi03`

### gi04 · Users with a gap in logins  _(Level 5)_
Users whose first-to-last login span is longer than their distinct login days (i.e. they have missing days). Columns: user_id, missing_days.

Answer in `answers/gi04.sql` → `python3 practice.py check gi04`

### gi05 · Merge overlapping subscriptions  _(Level 5)_
Merge each customer's overlapping/touching subscription periods (ignore plan) into continuous coverage; NULL end_date = still open. Columns: customer_id, start_date, end_date (NULL if open).

Answer in `answers/gi05.sql` → `python3 practice.py check gi05`

<!-- PRACTICE:END -->

### Conceptual
1. Explain the `date - ROW_NUMBER()` trick.
2. State the interval overlap condition and why it's correct.
3. How would you merge overlapping intervals into continuous periods?

<!-- QA:START -->
## Interview Q&A

**[Basic] What is the gaps-and-islands problem?**  
Group consecutive runs (islands) in an ordered sequence, such as consecutive login days, and find the gaps between them.

**[Intermediate] Core trick for consecutive dates?**  
date - ROW_NUMBER() over the ordered distinct dates is constant within an island; group by it. For integers use id - ROW_NUMBER().

**[Intermediate] Detect overlapping intervals.**  
Two intervals overlap when a.start < b.end AND b.start < a.end (use <= if end is inclusive). Self-join with a.id < b.id to list each pair once.

**[Senior] Merge overlapping intervals in SQL.**  
Order by start, compute the running max(end) of previous rows, start a new group when start > that max (+1 day if touching counts), then SUM the flags as a group id and MIN/MAX per group.

**[Senior] Compute concurrent users/rooms at peak.**  
Explode intervals into +1 (start) and -1 (end) events, order by time (ends before starts at the same time), running SUM = concurrency, take MAX.
<!-- QA:END -->
