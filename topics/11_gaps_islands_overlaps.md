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

---
## Practice Questions
<!-- PRACTICE:START topics=gaps-islands,overlaps -->
### d05 · Consecutive login streaks  _(Level 4)_
Longest streak of consecutive login days per user. Columns: user_id, longest_streak.

Answer in `answers/d05.sql` → `python3 practice.py check d05`

### d06 · Subscription gaps  _(Level 4)_
Customers with a gap between one subscription's end_date and the next start_date (> 1 day gap). Columns: customer_id, prev_end, next_start.

Answer in `answers/d06.sql` → `python3 practice.py check d06`

### d07 · Overlapping subscriptions  _(Level 4)_
Pairs of subscription ids for the same customer whose date ranges overlap (open end_date = still running). Columns: a, b with a<b.

Answer in `answers/d07.sql` → `python3 practice.py check d07`

<!-- PRACTICE:END -->

### Conceptual
1. Explain the `date - ROW_NUMBER()` trick.
2. State the interval overlap condition and why it's correct.
3. How would you merge overlapping intervals into continuous periods?
