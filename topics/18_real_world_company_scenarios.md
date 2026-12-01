# 18 · Real-World Company Scenarios (Amazon, Google, Meta, Uber, Netflix, Airbnb)

## How these rounds work
Big-tech data-engineer SQL rounds are **short business stories** over 2–4 tables, not syntax quizzes. The interviewer watches for: clarifying the **grain**, handling **ties / NULLs / duplicates**, correct **rate definitions**, and whether you can **explain trade-offs** and scale the solution.

## Patterns you must recognise
| Company flavour | Typical question | Pattern |
|---|---|---|
| Amazon | Top-N products per category, rating thresholds, inventory running balance, payment reconciliation | `ROW_NUMBER` per group, `HAVING`, running `SUM`, anti-join + tolerance |
| Google | Ad CTR, top ads with min volume, invalid clicks, rolling 7-day actives | conditional aggregation, `NOT EXISTS`, date spine + range join |
| Meta | Friend-request acceptance, top friend counts, people you may know, D7 retention, DAU/MAU | self-joins on edges, cohort + `EXISTS`, distinct counts over windows |
| Uber | Cancellation rate excluding banned users (LeetCode 262), top driver per city, 2nd trip in 7 days | filtered joins on both sides, `RANK`, `ROW_NUMBER` rn=1 / rn=2 |
| Netflix | Favourite genre, binge sessions, above-genre-average titles | aggregate-then-rank, `HAVING COUNT(DISTINCT)`, window `AVG` |
| Airbnb | Overlapping bookings, occupancy per month | interval overlap `a.start < b.end AND b.start < a.end`, clipping with `MIN/MAX` |

## Interview playbook
1. **Restate** the metric: numerator, denominator, population, period.
2. **State assumptions**: ties, NULLs, time zone, inclusive/exclusive ends.
3. Write the simple version, then **sanity-check** counts at every join (no fan-out).
4. Mention **scale**: partition pruning, pre-aggregation, approximate distinct counts.

## Tables used here
`product_reviews, inventory_moves, payments, ads, ad_events, friend_requests, friends, user_activity, users_ride, trips, titles, watch_history, listings, bookings` (see the schema drawer).

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Rate metrics (CTR, acceptance, cancellation)
Always define **numerator, denominator and eligible population**. **CTR** = clicks / impressions. **Acceptance rate** = accepted requests / requests sent. **Cancellation rate** = cancelled trips / all requested trips **among eligible (non-banned) users**. Compute from summed counts, never "average of averages", and guard zero denominators.

### Minimum-volume threshold
Ranking rates without a volume floor lets 1 click / 1 impression (100% CTR) beat a real ad. Filter with `HAVING impressions >= 50` first - it is a statistical-significance guard.

### Click fraud / invalid traffic
Clicks that cannot be legitimate: **no preceding impression** by that user for that ad, impossibly fast after the impression, or abnormal rates per user/IP. Detect with `NOT EXISTS` on an earlier impression.

### Social graph terms
**Edge** = relationship (friendship), **node** = user. **Symmetric/undirected**: store both directions or a canonical `(min,max)` pair. **Mutual friends**: self-join edges on the shared friend. **People-you-may-know**: pairs with >= k mutual friends who are not yet connected (`NOT EXISTS`). **Degree** = number of friends; high-degree "celebrity" nodes cause skew.

### DAU, WAU, MAU, stickiness, D7 retention
Daily/weekly/monthly **active users** = distinct users with activity in the period. **Stickiness** = DAU / MAU. **D7 retention** = share of a start-day cohort active exactly 7 days later.

### Reconciliation (payments)
Compare two systems at the same grain (order). Classify: **missing** (no payment), **short-paid**, **over-paid**, **duplicate**, **matched** (within a tolerance such as 0.01 to absorb float rounding).

### Inventory running balance
`SUM(qty) OVER (PARTITION BY sku ORDER BY date, move_id)`; the first row where balance < 0 is when stock went negative (oversell / data error).

### Interval occupancy and double booking
Overlap test `a.checkin < b.checkout AND b.checkin < a.checkout`. **Occupancy** nights = days in the month covered: clip each stay to the month with `MIN(checkout, month_end) - MAX(checkin, month_start)`. Prevention needs a write-time constraint (exclusion constraint / lock), not just detection queries.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `DAU` | Daily Active Users | Distinct users with activity on a day. Example: COUNT(DISTINCT user_id) for one event_date. |
| `WAU` | Weekly Active Users | Distinct users active in a 7-day window (not the sum of DAU). Example: COUNT(DISTINCT user_id) over the last 7 days, not SUM of 7 DAUs. |
| `MAU` | Monthly Active Users | Distinct users active in a 30-day / calendar-month window. Example: COUNT(DISTINCT user_id) over the last 30 days. |
| `CTR` | Click-Through Rate | clicks / impressions (usually x100 for %). Example: 50 clicks / 1000 impressions = 5%. |
| `D7` | Day-7 (retention) | Share of a start-day cohort active exactly 7 days later. Example: 100 users signed up on day 0, 18 returned on day 7 -> D7 retention 18%. |
| `SQL` | Structured Query Language | Declarative language for relational data. Example: SELECT name FROM customers WHERE city='Pune'; |
| `ROW_NUMBER` | SQL keyword/function | Window function: unique 1..n inside each partition by ORDER BY (no ties). Example: ROW_NUMBER() OVER (PARTITION BY email ORDER BY loaded_at DESC) -> 1 = latest row. |
| `RANK` | SQL keyword/function | Window function: ties share a rank and leave gaps (1,1,3). Example: Salaries 90,90,80 -> ranks 1,1,3. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `RECURSIVE` | SQL keyword/function | WITH RECURSIVE: a CTE with an anchor part and a recursive part that references itself. Example: WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<5) SELECT * FROM n; |
| `COALESCE` | SQL keyword/function | Returns the first non-NULL argument. Example: COALESCE(discount, 0) turns NULL into 0. |
| `NULLIF` | SQL keyword/function | Returns NULL when both arguments are equal (guards divide-by-zero). Example: revenue / NULLIF(orders, 0) -> NULL instead of an error when orders = 0. |
| `EXISTS` | SQL keyword/function | TRUE if the subquery returns at least one row (short-circuits). Example: WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) = customers without orders. |
| `HAVING` | SQL keyword/function | Filters groups after aggregation (WHERE filters rows before). Example: GROUP BY customer_id HAVING COUNT(*) > 3. |
| `UNION` | SQL keyword/function | Set operator: append results; UNION removes duplicates, UNION ALL keeps them. Example: UNION removes duplicates; UNION ALL keeps them (faster). |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `JULIANDAY` | SQL keyword/function | SQLite: date as a decimal day number; subtract two to get days between. Example: JULIANDAY('2024-03-10') - JULIANDAY('2024-03-01') = 9 days. |
| `CAST` | SQL keyword/function | Converts a value to another type, e.g. CAST(x AS INT). Example: CAST('42' AS INTEGER) = 42; CAST(a AS REAL)/b avoids integer division. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `LIMIT` | SQL keyword/function | Returns only the first n rows (TOP / FETCH FIRST in other engines). Example: ORDER BY revenue DESC LIMIT 3 = top 3. |
| `LIKE` | SQL keyword/function | Pattern match: % = any characters, _ = one character. Example: name LIKE 'A%' = starts with A; '%son' = ends with son. |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
| `ABS` | SQL keyword/function | Absolute value. Example: ABS(-5) = 5. |
| `ROUND` | SQL keyword/function | Rounds a number to n decimals. Example: ROUND(3.14159, 2) = 3.14. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=real-world -->
### rw01 · Highly rated products  _(Level 2 · Amazon)_
Products with an average rating >= 4.0 and at least 10 reviews. Columns: product_id, avg_rating (round 2), reviews.

Answer in `answers/rw01.sql` → `python3 practice.py check rw01`

### rw06 · Ad click-through rate  _(Level 2 · Google)_
CTR per ad = clicks / impressions * 100 (round 2). Columns: ad_id, ctr.

Answer in `answers/rw06.sql` → `python3 practice.py check rw06`

### rw10 · Friend request acceptance rate  _(Level 2 · Meta)_
Overall acceptance rate = accepted requests / total requests (round 2, fraction 0..1). Column: acceptance_rate.

Answer in `answers/rw10.sql` → `python3 practice.py check rw10`

### rw02 · Top 3 products per category  _(Level 3 · Amazon)_
Top 3 products by completed revenue within each category (ROW_NUMBER, tie: lower product_id). Columns: category, product_id, revenue (round 2), rn.

Answer in `answers/rw02.sql` → `python3 practice.py check rw02`

### rw07 · Top-2 ads by CTR (min volume)  _(Level 3 · Google)_
Among ads with at least 50 impressions, the 2 with highest CTR (round 2). Columns: ad_id, ctr, highest first.

Answer in `answers/rw07.sql` → `python3 practice.py check rw07`

### rw11 · Users with the most friends  _(Level 3 · Meta)_
Top 3 users by friend count from the symmetric friends table (tie: lower id). Columns: user_id, friends.

Answer in `answers/rw11.sql` → `python3 practice.py check rw11`

### rw15 · Cancellation rate (LeetCode 262)  _(Level 3 · Uber)_
For 2024-10-01..2024-10-03: per day the share of trips cancelled (by driver or client) among trips where BOTH client and driver are not banned. Round 2. Columns: day, cancellation_rate.

Answer in `answers/rw15.sql` → `python3 practice.py check rw15`

### rw18 · Favourite genre per user  _(Level 3 · Netflix)_
For each user the genre with the most watched minutes (ties: alphabetical first). Columns: user_id, genre, minutes.

Answer in `answers/rw18.sql` → `python3 practice.py check rw18`

### rw03 · When did stock first go negative?  _(Level 4 · Amazon)_
inventory_moves has signed qty (+receipt, -shipment). Per sku, the first move_date on which the running balance (ordered by move_date, move_id) fell below 0. Skus that never do are excluded. Columns: sku, first_negative_date.

Answer in `answers/rw03.sql` → `python3 practice.py check rw03`

### rw08 · Invalid (click-fraud) clicks  _(Level 4 · Google)_
Clicks by a user on an ad where that user has NO earlier impression (lower event_id) for the same ad. Columns: ad_id, invalid_clicks.

Answer in `answers/rw08.sql` → `python3 practice.py check rw08`

### rw13 · Day-7 retention  _(Level 4 · Meta)_
Users first active on 2024-03-01: how many were also active exactly 7 days later (2024-03-08)? Columns: cohort_size, retained, pct (round 2).

Answer in `answers/rw13.sql` → `python3 practice.py check rw13`

### rw16 · Top driver per city  _(Level 4 · Uber)_
For each city_id the driver with the most completed trips (ties allowed). Columns: city_id, driver_id, trips.

Answer in `answers/rw16.sql` → `python3 practice.py check rw16`

### rw19 · Binge days  _(Level 4 · Netflix)_
Users with a day on which they watched at least 5 DISTINCT titles. Columns: user_id, watch_date, titles.

Answer in `answers/rw19.sql` → `python3 practice.py check rw19`

### rw20 · Titles above their genre average  _(Level 4 · Netflix)_
Titles whose total minutes watched exceed the average per-title total within the same genre. Columns: title, genre, minutes.

Answer in `answers/rw20.sql` → `python3 practice.py check rw20`

### rw21 · Double bookings  _(Level 4 · Airbnb)_
Pairs of bookings (a<b) on the same listing whose stays overlap (checkout day is free for the next guest). Columns: listing_id, a, b.

Answer in `answers/rw21.sql` → `python3 practice.py check rw21`

### rw04 · Payment reconciliation exceptions  _(Level 5 · Amazon)_
Compare completed orders with payments (sum per order). List orders with NO payment or whose paid total differs from the order value by more than 0.01. Columns: order_id, order_value, paid (0 if none), both round 2.

Answer in `answers/rw04.sql` → `python3 practice.py check rw04`

### rw09 · Rolling 7-day active users  _(Level 5 · Google)_
From user_activity: for each date 2024-03-07..2024-03-14, distinct users active in the 7 days ending that date. Columns: dt, wau.

Answer in `answers/rw09.sql` → `python3 practice.py check rw09`

### rw12 · People you may know  _(Level 5 · Meta)_
Pairs (a<b) who are NOT friends but share at least 3 mutual friends. Columns: a, b, mutual.

Answer in `answers/rw12.sql` → `python3 practice.py check rw12`

### rw14 · DAU / MAU stickiness  _(Level 5 · Meta)_
For each day 2024-03-30..2024-04-05: DAU, trailing-30-day MAU (distinct users in the 30 days ending that date) and DAU/MAU (round 3). Columns: dt, dau, mau, stickiness.

Answer in `answers/rw14.sql` → `python3 practice.py check rw14`

### rw17 · Second trip within 7 days  _(Level 5 · Uber)_
Percentage of clients (with at least one completed trip) whose SECOND completed trip happened within 7 days of their first (round 2). Column: pct.

Answer in `answers/rw17.sql` → `python3 practice.py check rw17`

### rw22 · November occupancy  _(Level 5 · Airbnb)_
Nights booked per listing during 2024-11 (checkout day not counted; clip stays to the month). Columns: listing_id, nights.

Answer in `answers/rw22.sql` → `python3 practice.py check rw22`

<!-- PRACTICE:END -->

<!-- QA:START -->
## Interview Q&A

**[Intermediate] How do you reason about 'rate' metrics like CTR or cancellation rate?**  
Define numerator/denominator and eligible population explicitly (e.g. exclude banned users), compute from counts not averages of averages, guard zero denominators, and apply minimum-volume thresholds before ranking.

**[Senior] Friend-recommendation (mutual friends) at 1B edges?**  
Store edges once in a canonical (min,max) form or both directions, join on the shared neighbour with partitioning by node, cap high-degree nodes (celebrities), and compute incrementally from new edges.

**[Senior] Detecting click fraud with SQL?**  
Compare behaviour to baselines: clicks without prior impressions, impossibly fast click-after-impression, extreme per-user/IP rates, and CTR outliers vs ad cohort; surface features to a model/rules engine rather than hard-coding one rule.

**[Senior] Booking/availability double-booking prevention?**  
Detection by interval overlap in SQL; prevention at write time with an exclusion constraint (Postgres tstzrange EXCLUDE) or transactional locking on the listing row - queries alone cannot stop races.
<!-- QA:END -->
