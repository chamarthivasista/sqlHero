# 10 · Sessionization & Funnels

## Sessionization (event stream → sessions)
Rule: a new session begins when the gap since the user's previous event exceeds a threshold (commonly 30 min).

Recipe (memorize):
1. `LAG(event_ts) OVER (PARTITION BY user ORDER BY event_ts)` → previous timestamp.
2. Flag `1` when previous is NULL or gap > 30 min.
3. Running `SUM(flag) OVER (PARTITION BY user ORDER BY event_ts)` → session number.
4. Group by user + session number for duration, event counts, first/last event.

```sql
WITH f AS (
  SELECT *, CASE WHEN LAG(event_ts) OVER w IS NULL
                  OR (JULIANDAY(event_ts)-JULIANDAY(LAG(event_ts) OVER w))*1440 > 30 THEN 1 ELSE 0 END AS new_s
  FROM events WINDOW w AS (PARTITION BY user_id ORDER BY event_ts))
SELECT *, SUM(new_s) OVER (PARTITION BY user_id ORDER BY event_ts) AS session_no FROM f;
```

## Funnels
- Count **distinct users** at each step (`COUNT(DISTINCT user_id)` by event type).
- Strict funnel: user must do steps in order → compare per-user `MIN(ts)` of each step and require `view_ts < cart_ts < purchase_ts`.
- Conversion rate = step_n_users / step_(n-1)_users (use `LAG`).
- Pivot users to one row with `MIN(CASE WHEN event_type='x' THEN ts END)` per step.

## Pitfalls
1. Counting events instead of users.
2. Ignoring order/time windows ("purchase within 7 days of view").
3. Duplicate events (at-least-once delivery) → dedupe by event_id first.
4. Time zones for daily boundaries.

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Event, event time vs processing time
An **event** is one logged user action with a timestamp. **Event time** = when it happened on the device; **processing/ingest time** = when your system received it. Sessions must use event time; the gap between them is *lateness*.

### Session and inactivity timeout
A **session** is a burst of activity by one user separated from other bursts by more than an **inactivity gap** (conventionally 30 minutes). It is a business definition, not a physical fact - write it down.

### Sessionization algorithm (4 steps)
1. `LAG(event_ts)` per user -> previous event time.
2. Flag `1` when `gap > 30 min` (or first event), else `0`.
3. Running `SUM(flag)` per user -> **session number**.
4. `GROUP BY user, session` -> start, end, event count, duration.
This "flag + running sum" trick is the same one used in merging intervals and gaps-and-islands.

### Conversion funnel
Ordered stages (view -> cart -> checkout -> purchase). **Unordered funnel** counts distinct users who ever did each stage. **Strict (ordered) funnel** requires stage N to occur **after** stage N-1 for the same user. Report **conversion from the top** and **step-to-step drop-off**.

### Time-to-convert
`MIN(first purchase ts) - MIN(first event ts)` per user; use conditional `MIN(CASE WHEN event_type='purchase' THEN event_ts END)`.

### Bounce / session length
Session length = last event - first event (a single-event session has length 0 - define how to treat bounces).


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `HLL` | HyperLogLog | Probabilistic sketch for approximate distinct counts. Example: APPROX_COUNT_DISTINCT(user_id) gives about 2% error using little memory. |
| `SQL` | Structured Query Language | Declarative language for relational data. Example: SELECT name FROM customers WHERE city='Pune'; |
| `LAG` | SQL keyword/function | Window function: value from the previous row in the partition. Example: amount - LAG(amount) OVER (ORDER BY order_date) = change vs previous order. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `HAVING` | SQL keyword/function | Filters groups after aggregation (WHERE filters rows before). Example: GROUP BY customer_id HAVING COUNT(*) > 3. |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `JULIANDAY` | SQL keyword/function | SQLite: date as a decimal day number; subtract two to get days between. Example: JULIANDAY('2024-03-10') - JULIANDAY('2024-03-01') = 9 days. |
| `CASE` | SQL keyword/function | Conditional expression: CASE WHEN cond THEN a ELSE b END. Example: CASE WHEN amount >= 1000 THEN 'big' ELSE 'small' END. |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
| `ROUND` | SQL keyword/function | Rounds a number to n decimals. Example: ROUND(3.14159, 2) = 3.14. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=sessionization,funnel -->
### ss01 · Events per session  _(Level 3)_
Sessionize events with a 30-minute inactivity gap. Return user_id, session number (from 0), first_ts, last_ts, n_events.

Answer in `answers/ss01.sql` → `python3 practice.py check ss01`

### ss03 · Funnel as % of views  _(Level 3)_
Distinct users reaching each stage and its percentage of users who viewed (round 2). Columns: event_type, users, pct_of_view.

Answer in `answers/ss03.sql` → `python3 practice.py check ss03`

### d03 · Sessionize events (30 min gap)  _(Level 4)_
A new session starts when the gap from the user's previous event is > 30 minutes. Return user_id and number of sessions. Columns: user_id, sessions.

Answer in `answers/d03.sql` → `python3 practice.py check d03`

### d04 · Conversion funnel  _(Level 4)_
Distinct users reaching each stage: view, add_to_cart, checkout, purchase. Columns: event_type, users.

Answer in `answers/d04.sql` → `python3 practice.py check d04`

### ss02 · Average session length  _(Level 4)_
Average session duration in minutes (last-first event, round 2), per user. Columns: user_id, avg_minutes.

Answer in `answers/ss02.sql` → `python3 practice.py check ss02`

### ss05 · Minutes to first purchase  _(Level 4)_
For users with a purchase: minutes (round 1) between their first event and first purchase. Columns: user_id, minutes.

Answer in `answers/ss05.sql` → `python3 practice.py check ss05`

### ss04 · Strict ordered funnel  _(Level 5)_
Users who did view, then add_to_cart, then purchase in that time order (a later stage strictly after the earlier one). Column: user_id.

Answer in `answers/ss04.sql` → `python3 practice.py check ss04`

<!-- PRACTICE:END -->

### Conceptual
1. Walk through sessionization using LAG and a running SUM.
2. How do you build an ordered funnel with a 7-day conversion window?
3. How would you do this on billions of events (partitioning, incremental)?

<!-- QA:START -->
## Interview Q&A

**[Basic] What is a session and how do you define it?**  
A group of events by one user with no gap longer than a timeout (commonly 30 min). Definition is a business decision - document it.

**[Intermediate] Steps to sessionize with SQL.**  
LAG(ts) over user ordered by ts -> flag = gap > 30 min (or first event) -> running SUM(flag) = session id -> aggregate per (user, session).

**[Intermediate] Funnel: ordered vs unordered counting?**  
Unordered: distinct users per stage. Ordered/strict: stage N timestamp > stage N-1 timestamp per user (min per stage with conditional aggregation or self-joins). Report both conversion from the top and step-to-step.

**[Senior] How would you compute funnels for 1B events/day cheaply?**  
Pre-aggregate per user per day into a stage-timestamps table (first time per stage), partition by date, use bitmaps/HLL for approximate unique counts, and avoid self-joins on raw events.

**[Senior] Late and out-of-order events in sessionization?**  
Use event time with watermarks, allow re-computation of sessions for the affected user/day window (idempotent overwrite of the partition) and track processing_time vs event_time.
<!-- QA:END -->
