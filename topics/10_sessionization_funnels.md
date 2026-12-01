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

---
## Practice Questions
<!-- PRACTICE:START topics=sessionization,funnel -->
### d03 · Sessionize events (30 min gap)  _(Level 4)_
A new session starts when the gap from the user's previous event is > 30 minutes. Return user_id and number of sessions. Columns: user_id, sessions.

Answer in `answers/d03.sql` → `python3 practice.py check d03`

### d04 · Conversion funnel  _(Level 4)_
Distinct users reaching each stage: view, add_to_cart, checkout, purchase. Columns: event_type, users.

Answer in `answers/d04.sql` → `python3 practice.py check d04`

<!-- PRACTICE:END -->

### Conceptual
1. Walk through sessionization using LAG and a running SUM.
2. How do you build an ordered funnel with a 7-day conversion window?
3. How would you do this on billions of events (partitioning, incremental)?
