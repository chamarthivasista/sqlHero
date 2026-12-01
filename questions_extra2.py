"""Extended questions, part 2: sessionization -> classics, real-world company scenarios, pipeline/DE scenarios."""
from questions import q

# ---------------- sessionization / funnel ----------------
SESS = """WITH x AS (SELECT user_id, event_ts, CASE WHEN (JULIANDAY(event_ts)-JULIANDAY(LAG(event_ts) OVER (PARTITION BY user_id ORDER BY event_ts)))*1440>30 THEN 1 ELSE 0 END AS nw FROM events),
s AS (SELECT user_id, event_ts, SUM(nw) OVER (PARTITION BY user_id ORDER BY event_ts) sid FROM x)"""
q("ss01", 3, "sessionization", "Events per session",
  "Sessionize events with a 30-minute inactivity gap. Return user_id, session number (from 0), first_ts, last_ts, n_events.",
  SESS + "\nSELECT user_id, sid AS session_no, MIN(event_ts) AS first_ts, MAX(event_ts) AS last_ts, COUNT(*) AS n_events FROM s GROUP BY user_id, sid")
q("ss02", 4, "sessionization", "Average session length",
  "Average session duration in minutes (last-first event, round 2), per user. Columns: user_id, avg_minutes.",
  SESS + ",\nd AS (SELECT user_id, sid, (JULIANDAY(MAX(event_ts))-JULIANDAY(MIN(event_ts)))*1440 m FROM s GROUP BY user_id, sid)\nSELECT user_id, ROUND(AVG(m),2) AS avg_minutes FROM d GROUP BY user_id")
q("ss03", 3, "funnel", "Funnel as % of views",
  "Distinct users reaching each stage and its percentage of users who viewed (round 2). Columns: event_type, users, pct_of_view.",
  """SELECT event_type, COUNT(DISTINCT user_id) AS users, ROUND(100.0*COUNT(DISTINCT user_id)/(SELECT COUNT(DISTINCT user_id) FROM events WHERE event_type='view'),2) AS pct_of_view
FROM events GROUP BY event_type""")
q("ss04", 5, "funnel", "Strict ordered funnel",
  "Users who did view, then add_to_cart, then purchase in that time order (a later stage strictly after the earlier one). Column: user_id.",
  """SELECT DISTINCT v.user_id FROM events v JOIN events a ON a.user_id=v.user_id AND a.event_type='add_to_cart' AND a.event_ts>v.event_ts
 JOIN events p ON p.user_id=v.user_id AND p.event_type='purchase' AND p.event_ts>a.event_ts WHERE v.event_type='view'""")
q("ss05", 4, "funnel", "Minutes to first purchase",
  "For users with a purchase: minutes (round 1) between their first event and first purchase. Columns: user_id, minutes.",
  """SELECT user_id, ROUND((JULIANDAY(MIN(CASE WHEN event_type='purchase' THEN event_ts END))-JULIANDAY(MIN(event_ts)))*1440,1) AS minutes
FROM events GROUP BY user_id HAVING SUM(event_type='purchase')>0""")

# ---------------- gaps & islands / overlaps ----------------
q("gi01", 2, "gaps-islands", "Users active on 3+ days",
  "Users with logins on at least 3 distinct days. Columns: user_id, days.",
  "SELECT user_id, COUNT(DISTINCT login_date) AS days FROM logins GROUP BY user_id HAVING COUNT(DISTINCT login_date)>=3")
ISL = """WITH d AS (SELECT DISTINCT user_id, login_date FROM logins),
g AS (SELECT user_id, login_date, DATE(login_date, '-'||(ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY login_date))||' days') grp FROM d),
st AS (SELECT user_id, MIN(login_date) s, MAX(login_date) e, COUNT(*) len FROM g GROUP BY user_id, grp)"""
q("gi02", 4, "gaps-islands", "All login streaks",
  "Every streak of consecutive login days per user. Columns: user_id, start_date, end_date, days.",
  ISL + "\nSELECT user_id, s AS start_date, e AS end_date, len AS days FROM st")
q("gi03", 4, "gaps-islands", "Longest streak per user",
  "Each user's longest consecutive-day login streak. Columns: user_id, longest.",
  ISL + "\nSELECT user_id, MAX(len) AS longest FROM st GROUP BY user_id")
q("gi04", 5, "gaps-islands", "Users with a gap in logins",
  "Users whose first-to-last login span is longer than their distinct login days (i.e. they have missing days). Columns: user_id, missing_days.",
  """SELECT user_id, CAST(JULIANDAY(MAX(login_date))-JULIANDAY(MIN(login_date))+1-COUNT(DISTINCT login_date) AS INT) AS missing_days
FROM logins GROUP BY user_id HAVING JULIANDAY(MAX(login_date))-JULIANDAY(MIN(login_date))+1>COUNT(DISTINCT login_date)""")
q("gi05", 5, "overlaps", "Merge overlapping subscriptions",
  "Merge each customer's overlapping/touching subscription periods (ignore plan) into continuous coverage; NULL end_date = still open. Columns: customer_id, start_date, end_date (NULL if open).",
  """WITH s AS (SELECT customer_id, start_date, COALESCE(end_date,'9999-12-31') e FROM subscriptions),
m AS (SELECT *, MAX(e) OVER (PARTITION BY customer_id ORDER BY start_date, e ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) pm FROM s),
f AS (SELECT *, CASE WHEN pm IS NULL OR start_date>DATE(pm,'+1 day') THEN 1 ELSE 0 END nw FROM m),
g AS (SELECT *, SUM(nw) OVER (PARTITION BY customer_id ORDER BY start_date, e) grp FROM f)
SELECT customer_id, MIN(start_date) AS start_date, NULLIF(MAX(e),'9999-12-31') AS end_date FROM g GROUP BY customer_id, grp""")

# ---------------- pivot / retention / cohort ----------------
q("pc01", 3, "pivot", "Orders by status per month",
  "Pivot: one row per month with counts of completed, returned and cancelled orders. Columns: month, completed, returned, cancelled.",
  """SELECT STRFTIME('%Y-%m',order_date) AS month, SUM(status='completed') AS completed, SUM(status='returned') AS returned, SUM(status='cancelled') AS cancelled
FROM orders GROUP BY 1""")
q("pc02", 3, "retention", "Month-1 retention by first-order month",
  "Cohort = month of a customer's first order. Per cohort: size and customers who ordered again in the NEXT calendar month, with pct (round 2). Columns: cohort, size, retained, pct.",
  """WITH o AS (SELECT DISTINCT customer_id, STRFTIME('%Y-%m',order_date) m FROM orders),
f AS (SELECT customer_id, MIN(m) cohort FROM o GROUP BY 1)
SELECT f.cohort, COUNT(*) AS size, SUM(EXISTS (SELECT 1 FROM o WHERE o.customer_id=f.customer_id AND o.m=STRFTIME('%Y-%m',DATE(f.cohort||'-01','+1 month')))) AS retained,
 ROUND(100.0*SUM(EXISTS (SELECT 1 FROM o WHERE o.customer_id=f.customer_id AND o.m=STRFTIME('%Y-%m',DATE(f.cohort||'-01','+1 month'))))/COUNT(*),2) AS pct
FROM f GROUP BY f.cohort""")
q("pc03", 4, "pivot", "Category by quarter",
  "Completed 2024 revenue per product category as rows and quarters Q1..Q4 as columns (round 2, 0 if none). Columns: category, q1, q2, q3, q4.",
  """SELECT p.category,
 ROUND(SUM(CASE WHEN o.order_date<'2024-04-01' THEN oi.quantity*oi.unit_price ELSE 0 END),2) q1,
 ROUND(SUM(CASE WHEN o.order_date>='2024-04-01' AND o.order_date<'2024-07-01' THEN oi.quantity*oi.unit_price ELSE 0 END),2) q2,
 ROUND(SUM(CASE WHEN o.order_date>='2024-07-01' AND o.order_date<'2024-10-01' THEN oi.quantity*oi.unit_price ELSE 0 END),2) q3,
 ROUND(SUM(CASE WHEN o.order_date>='2024-10-01' THEN oi.quantity*oi.unit_price ELSE 0 END),2) q4
FROM orders o JOIN order_items oi USING(order_id) JOIN products p USING(product_id) WHERE o.status='completed' AND o.order_date>='2024-01-01' GROUP BY p.category""")
q("pc04", 4, "retention", "Churn-risk: long gaps",
  "Customers who ever went more than 60 days between two consecutive orders. Columns: customer_id, longest_gap_days.",
  """WITH g AS (SELECT customer_id, JULIANDAY(order_date)-JULIANDAY(LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, order_id)) gap FROM orders)
SELECT customer_id, CAST(MAX(gap) AS INT) AS longest_gap_days FROM g GROUP BY customer_id HAVING MAX(gap)>60""")
q("pc05", 5, "retention", "Rolling 7-day active customers",
  "For each date 2024-02-01..2024-02-10: number of DISTINCT customers who ordered in the 7 days ending that date (inclusive). Columns: dt, active_7d.",
  """WITH RECURSIVE d(dt) AS (SELECT '2024-02-01' UNION ALL SELECT DATE(dt,'+1 day') FROM d WHERE dt<'2024-02-10')
SELECT d.dt, COUNT(DISTINCT o.customer_id) AS active_7d FROM d LEFT JOIN orders o ON o.order_date BETWEEN DATE(d.dt,'-6 days') AND d.dt GROUP BY d.dt""")

# ---------------- SCD2 ----------------
q("sc01", 2, "scd2", "Current city",
  "Current city of each customer from customer_dim. Columns: customer_id, city.",
  "SELECT customer_id, city FROM customer_dim WHERE is_current=1")
q("sc02", 3, "scd2", "City on a given date",
  "City of each customer as of 2024-02-15. Columns: customer_id, city.",
  "SELECT customer_id, city FROM customer_dim WHERE '2024-02-15' BETWEEN valid_from AND valid_to")
q("sc03", 4, "scd2", "Point-in-time revenue by city",
  "Completed revenue (round 2) attributed to the city the customer lived in AT ORDER TIME. Columns: city, revenue.",
  """SELECT d.city, ROUND(SUM(oi.quantity*oi.unit_price),2) AS revenue FROM orders o JOIN order_items oi USING(order_id)
 JOIN customer_dim d ON d.customer_id=o.customer_id AND o.order_date BETWEEN d.valid_from AND d.valid_to WHERE o.status='completed' GROUP BY d.city""")
q("sc04", 4, "scd2", "Days spent per city",
  "Days each customer lived in each city up to 2024-12-31 (inclusive of both ends; open rows end at 2024-12-31). Columns: customer_id, city, days.",
  "SELECT customer_id, city, CAST(JULIANDAY(MIN(valid_to,'2024-12-31'))-JULIANDAY(valid_from)+1 AS INT) AS days FROM customer_dim WHERE valid_from<='2024-12-31'")

# ---------------- analytics / fill-forward ----------------
q("an01", 2, "analytics", "Average close per ticker",
  "Average closing price per ticker (round 2). Columns: ticker, avg_close.",
  "SELECT ticker, ROUND(AVG(close),2) AS avg_close FROM stock_prices GROUP BY ticker")
q("an02", 3, "analytics", "Daily return %",
  "Day-over-day % return per ticker/day (round 2), skipping the first day. Columns: ticker, dt, return_pct.",
  """SELECT ticker, dt, ROUND(100.0*(close-prev)/prev,2) AS return_pct FROM (SELECT ticker, dt, close, LAG(close) OVER (PARTITION BY ticker ORDER BY dt) prev FROM stock_prices) WHERE prev IS NOT NULL""")
q("an03", 5, "analytics", "Worst drawdown",
  "Maximum drawdown per ticker = min over days of (close / running max close - 1) * 100, rounded 2. Columns: ticker, max_drawdown_pct.",
  """SELECT ticker, ROUND(MIN(100.0*(close/rm-1)),2) AS max_drawdown_pct FROM (SELECT ticker, close, MAX(close) OVER (PARTITION BY ticker ORDER BY dt ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) rm FROM stock_prices) GROUP BY ticker""")
q("an04", 4, "analytics", "Pareto: products making 80% of revenue",
  "Rank products by completed revenue and show cumulative revenue percent (round 2); return the products up to and including the first one that crosses 80%. Columns: product_id, revenue (round 2), cum_pct.",
  """WITH r AS (SELECT oi.product_id, SUM(oi.quantity*oi.unit_price) rev FROM order_items oi JOIN orders o USING(order_id) WHERE o.status='completed' GROUP BY 1),
c AS (SELECT product_id, rev, 100.0*SUM(rev) OVER (ORDER BY rev DESC, product_id)/SUM(rev) OVER () cum FROM r),
p AS (SELECT *, LAG(cum,1,0) OVER (ORDER BY rev DESC, product_id) prev_cum FROM c)
SELECT product_id, ROUND(rev,2) AS revenue, ROUND(cum,2) AS cum_pct FROM p WHERE prev_cum<80""")

# ---------------- interview classics ----------------
q("ic01", 2, "interview classic", "Department with highest average salary",
  "The department id with the highest average salary. Columns: dept_id, avg_salary (round 2).",
  "SELECT dept_id, ROUND(AVG(salary),2) AS avg_salary FROM employees GROUP BY dept_id ORDER BY AVG(salary) DESC LIMIT 1")
q("ic02", 3, "interview classic", "Top earner of each department",
  "Employees earning the maximum salary in their department (ties included). Columns: name, dept_id, salary.",
  "SELECT name, dept_id, salary FROM employees e WHERE salary=(SELECT MAX(salary) FROM employees WHERE dept_id=e.dept_id)")
q("ic03", 3, "interview classic", "Returned latest order",
  "Customers whose MOST RECENT order (tie: highest order_id) has status 'returned'. Column: customer_id.",
  "SELECT customer_id FROM (SELECT customer_id, status, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC, order_id DESC) rn FROM orders) WHERE rn=1 AND status='returned'")
q("ic04", 4, "interview classic", "Consecutive non-completed orders",
  "Order ids where this order AND the next order_id (id+1) are both not 'completed' (LeetCode 'consecutive seats' style). Column: order_id.",
  "SELECT a.order_id FROM orders a JOIN orders b ON b.order_id=a.order_id+1 WHERE a.status<>'completed' AND b.status<>'completed'")
q("ic05", 4, "interview classic", "2nd highest revenue product per category",
  "Second-highest completed-revenue product in every category. Columns: category, product_id, revenue (round 2).",
  """WITH r AS (SELECT p.category, p.product_id, SUM(oi.quantity*oi.unit_price) rev FROM order_items oi JOIN orders o USING(order_id) JOIN products p USING(product_id)
 WHERE o.status='completed' GROUP BY 1,2),
k AS (SELECT *, DENSE_RANK() OVER (PARTITION BY category ORDER BY rev DESC) rk FROM r)
SELECT category, product_id, ROUND(rev,2) AS revenue FROM k WHERE rk=2""")
q("ic06", 4, "interview classic", "Cumulative new customers",
  "Per month of first order: new customers and the cumulative total. Columns: month, new_customers, cumulative.",
  """WITH f AS (SELECT customer_id, STRFTIME('%Y-%m',MIN(order_date)) m FROM orders GROUP BY 1),
n AS (SELECT m AS month, COUNT(*) new_customers FROM f GROUP BY m)
SELECT month, new_customers, SUM(new_customers) OVER (ORDER BY month) AS cumulative FROM n""")
q("ic07", 3, "interview classic", "Top earner's payroll share",
  "For each department: the top salary as a percentage of that department's total payroll (round 2). Columns: dept_id, top_share_pct.",
  "SELECT dept_id, ROUND(100.0*MAX(salary)/SUM(salary),2) AS top_share_pct FROM employees GROUP BY dept_id")

# ================= REAL-WORLD (company-style) =================
# ---- Amazon ----
q("rw01", 2, "real-world", "Highly rated products", "Products with an average rating >= 4.0 and at least 10 reviews. Columns: product_id, avg_rating (round 2), reviews.",
  "SELECT product_id, ROUND(AVG(rating),2) AS avg_rating, COUNT(*) AS reviews FROM product_reviews GROUP BY product_id HAVING COUNT(*)>=10 AND AVG(rating)>=4.0", company="Amazon")
q("rw02", 3, "real-world", "Top 3 products per category", "Top 3 products by completed revenue within each category (ROW_NUMBER, tie: lower product_id). Columns: category, product_id, revenue (round 2), rn.",
  """WITH r AS (SELECT p.category, p.product_id, SUM(oi.quantity*oi.unit_price) rev FROM order_items oi JOIN orders o USING(order_id) JOIN products p USING(product_id) WHERE o.status='completed' GROUP BY 1,2)
SELECT category, product_id, ROUND(rev,2) AS revenue, rn FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY category ORDER BY rev DESC, product_id) rn FROM r) WHERE rn<=3""", company="Amazon")
q("rw03", 4, "real-world", "When did stock first go negative?", "inventory_moves has signed qty (+receipt, -shipment). Per sku, the first move_date on which the running balance (ordered by move_date, move_id) fell below 0. Skus that never do are excluded. Columns: sku, first_negative_date.",
  """SELECT sku, MIN(move_date) AS first_negative_date FROM (SELECT sku, move_date, SUM(qty) OVER (PARTITION BY sku ORDER BY move_date, move_id) bal FROM inventory_moves) WHERE bal<0 GROUP BY sku""", company="Amazon")
q("rw04", 5, "real-world", "Payment reconciliation exceptions", "Compare completed orders with payments (sum per order). List orders with NO payment or whose paid total differs from the order value by more than 0.01. Columns: order_id, order_value, paid (0 if none), both round 2.",
  """WITH v AS (SELECT o.order_id, SUM(oi.quantity*oi.unit_price) val FROM orders o JOIN order_items oi USING(order_id) WHERE o.status='completed' GROUP BY 1),
p AS (SELECT order_id, SUM(amount) paid FROM payments GROUP BY 1)
SELECT v.order_id, ROUND(v.val,2) AS order_value, ROUND(COALESCE(p.paid,0),2) AS paid FROM v LEFT JOIN p USING(order_id) WHERE ABS(v.val-COALESCE(p.paid,0))>0.01""", company="Amazon")

# ---- Google ----
q("rw06", 2, "real-world", "Ad click-through rate", "CTR per ad = clicks / impressions * 100 (round 2). Columns: ad_id, ctr.",
  "SELECT ad_id, ROUND(100.0*SUM(event_type='click')/NULLIF(SUM(event_type='impression'),0),2) AS ctr FROM ad_events GROUP BY ad_id", company="Google")
q("rw07", 3, "real-world", "Top-2 ads by CTR (min volume)", "Among ads with at least 50 impressions, the 2 with highest CTR (round 2). Columns: ad_id, ctr, highest first.",
  "SELECT ad_id, ROUND(100.0*SUM(event_type='click')/SUM(event_type='impression'),2) AS ctr FROM ad_events GROUP BY ad_id HAVING SUM(event_type='impression')>=50 ORDER BY 2 DESC, ad_id LIMIT 2", True, company="Google")
q("rw08", 4, "real-world", "Invalid (click-fraud) clicks", "Clicks by a user on an ad where that user has NO earlier impression (lower event_id) for the same ad. Columns: ad_id, invalid_clicks.",
  """SELECT c.ad_id, COUNT(*) AS invalid_clicks FROM ad_events c WHERE c.event_type='click'
 AND NOT EXISTS (SELECT 1 FROM ad_events i WHERE i.event_type='impression' AND i.ad_id=c.ad_id AND i.user_id=c.user_id AND i.event_id<c.event_id) GROUP BY c.ad_id""", company="Google")
q("rw09", 5, "real-world", "Rolling 7-day active users", "From user_activity: for each date 2024-03-07..2024-03-14, distinct users active in the 7 days ending that date. Columns: dt, wau.",
  """WITH RECURSIVE d(dt) AS (SELECT '2024-03-07' UNION ALL SELECT DATE(dt,'+1 day') FROM d WHERE dt<'2024-03-14')
SELECT d.dt, COUNT(DISTINCT a.user_id) AS wau FROM d LEFT JOIN user_activity a ON a.activity_date BETWEEN DATE(d.dt,'-6 days') AND d.dt GROUP BY d.dt""", company="Google")

# ---- Meta ----
q("rw10", 2, "real-world", "Friend request acceptance rate", "Overall acceptance rate = accepted requests / total requests (round 2, fraction 0..1). Column: acceptance_rate.",
  "SELECT ROUND(1.0*SUM(accepted_date IS NOT NULL)/COUNT(*),2) AS acceptance_rate FROM friend_requests", company="Meta")
q("rw11", 3, "real-world", "Users with the most friends", "Top 3 users by friend count from the symmetric friends table (tie: lower id). Columns: user_id, friends.",
  "SELECT user_id, COUNT(*) AS friends FROM friends GROUP BY user_id ORDER BY 2 DESC, user_id LIMIT 3", True, company="Meta")
q("rw12", 5, "real-world", "People you may know", "Pairs (a<b) who are NOT friends but share at least 3 mutual friends. Columns: a, b, mutual.",
  """SELECT x.user_id AS a, y.user_id AS b, COUNT(*) AS mutual FROM friends x JOIN friends y ON x.friend_id=y.friend_id AND x.user_id<y.user_id
WHERE NOT EXISTS (SELECT 1 FROM friends f WHERE f.user_id=x.user_id AND f.friend_id=y.user_id) GROUP BY 1,2 HAVING COUNT(*)>=3""", company="Meta")
q("rw13", 4, "real-world", "Day-7 retention", "Users first active on 2024-03-01: how many were also active exactly 7 days later (2024-03-08)? Columns: cohort_size, retained, pct (round 2).",
  """WITH c AS (SELECT DISTINCT user_id FROM user_activity WHERE activity_date='2024-03-01' AND user_id NOT IN (SELECT user_id FROM user_activity WHERE activity_date<'2024-03-01'))
SELECT COUNT(*) AS cohort_size, SUM(EXISTS (SELECT 1 FROM user_activity a WHERE a.user_id=c.user_id AND a.activity_date='2024-03-08')) AS retained,
 ROUND(100.0*SUM(EXISTS (SELECT 1 FROM user_activity a WHERE a.user_id=c.user_id AND a.activity_date='2024-03-08'))/COUNT(*),2) AS pct FROM c""", company="Meta")
q("rw14", 5, "real-world", "DAU / MAU stickiness", "For each day 2024-03-30..2024-04-05: DAU, trailing-30-day MAU (distinct users in the 30 days ending that date) and DAU/MAU (round 3). Columns: dt, dau, mau, stickiness.",
  """WITH RECURSIVE d(dt) AS (SELECT '2024-03-30' UNION ALL SELECT DATE(dt,'+1 day') FROM d WHERE dt<'2024-04-05'),
x AS (SELECT d.dt, (SELECT COUNT(DISTINCT user_id) FROM user_activity WHERE activity_date=d.dt) dau,
 (SELECT COUNT(DISTINCT user_id) FROM user_activity WHERE activity_date BETWEEN DATE(d.dt,'-29 days') AND d.dt) mau FROM d)
SELECT dt, dau, mau, ROUND(1.0*dau/mau,3) AS stickiness FROM x""", company="Meta")

# ---- Uber ----
q("rw15", 3, "real-world", "Cancellation rate (LeetCode 262)", "For 2024-10-01..2024-10-03: per day the share of trips cancelled (by driver or client) among trips where BOTH client and driver are not banned. Round 2. Columns: day, cancellation_rate.",
  """SELECT t.request_date AS day, ROUND(1.0*SUM(t.status<>'completed')/COUNT(*),2) AS cancellation_rate FROM trips t
 JOIN users_ride c ON c.user_id=t.client_id AND c.banned='No' JOIN users_ride d ON d.user_id=t.driver_id AND d.banned='No'
WHERE t.request_date BETWEEN '2024-10-01' AND '2024-10-03' GROUP BY t.request_date""", company="Uber")
q("rw16", 4, "real-world", "Top driver per city", "For each city_id the driver with the most completed trips (ties allowed). Columns: city_id, driver_id, trips.",
  """WITH c AS (SELECT city_id, driver_id, COUNT(*) trips FROM trips WHERE status='completed' GROUP BY 1,2),
r AS (SELECT *, RANK() OVER (PARTITION BY city_id ORDER BY trips DESC) rk FROM c) SELECT city_id, driver_id, trips FROM r WHERE rk=1""", company="Uber")
q("rw17", 5, "real-world", "Second trip within 7 days", "Percentage of clients (with at least one completed trip) whose SECOND completed trip happened within 7 days of their first (round 2). Column: pct.",
  """WITH t AS (SELECT client_id, request_date, ROW_NUMBER() OVER (PARTITION BY client_id ORDER BY request_date, trip_id) rn FROM trips WHERE status='completed'),
f AS (SELECT a.client_id, COALESCE(JULIANDAY(b.request_date)-JULIANDAY(a.request_date)<=7,0) AS ok FROM t a LEFT JOIN t b ON b.client_id=a.client_id AND b.rn=2 WHERE a.rn=1)
SELECT ROUND(100.0*SUM(ok)/COUNT(*),2) AS pct FROM f""", company="Uber")

# ---- Netflix ----
q("rw18", 3, "real-world", "Favourite genre per user", "For each user the genre with the most watched minutes (ties: alphabetical first). Columns: user_id, genre, minutes.",
  """WITH g AS (SELECT w.user_id, t.genre, SUM(w.minutes) m FROM watch_history w JOIN titles t USING(title_id) GROUP BY 1,2)
SELECT user_id, genre, m AS minutes FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY m DESC, genre) rn FROM g) WHERE rn=1""", company="Netflix")
q("rw19", 4, "real-world", "Binge days", "Users with a day on which they watched at least 5 DISTINCT titles. Columns: user_id, watch_date, titles.",
  "SELECT user_id, watch_date, COUNT(DISTINCT title_id) AS titles FROM watch_history GROUP BY user_id, watch_date HAVING COUNT(DISTINCT title_id)>=5", company="Netflix")
q("rw20", 4, "real-world", "Titles above their genre average", "Titles whose total minutes watched exceed the average per-title total within the same genre. Columns: title, genre, minutes.",
  """WITH t AS (SELECT ti.title, ti.genre, SUM(w.minutes) m FROM watch_history w JOIN titles ti USING(title_id) GROUP BY ti.title_id)
SELECT title, genre, m AS minutes FROM (SELECT *, AVG(m) OVER (PARTITION BY genre) a FROM t) WHERE m>a""", company="Netflix")

# ---- Airbnb ----
q("rw21", 4, "real-world", "Double bookings", "Pairs of bookings (a<b) on the same listing whose stays overlap (checkout day is free for the next guest). Columns: listing_id, a, b.",
  "SELECT x.listing_id, x.booking_id AS a, y.booking_id AS b FROM bookings x JOIN bookings y ON x.listing_id=y.listing_id AND x.booking_id<y.booking_id AND x.checkin<y.checkout AND y.checkin<x.checkout", company="Airbnb")
q("rw22", 5, "real-world", "November occupancy", "Nights booked per listing during 2024-11 (checkout day not counted; clip stays to the month). Columns: listing_id, nights.",
  """SELECT listing_id, SUM(CAST(JULIANDAY(MIN(checkout,'2024-12-01'))-JULIANDAY(MAX(checkin,'2024-11-01')) AS INT)) AS nights FROM bookings
WHERE checkin<'2024-12-01' AND checkout>'2024-11-01' GROUP BY listing_id""", company="Airbnb")

# ================= PIPELINE / DATA-ENGINEERING SCENARIOS =================
q("pl01", 3, "pipeline", "Late-arriving data", "In raw_orders_load, rows that arrived more than 1 day after their order_date. Columns: order_id, order_date, loaded_at, lag_days (whole days).",
  "SELECT order_id, order_date, loaded_at, CAST(JULIANDAY(loaded_at)-JULIANDAY(order_date) AS INT) AS lag_days FROM raw_orders_load WHERE JULIANDAY(loaded_at)-JULIANDAY(order_date)>1")
q("pl02", 4, "pipeline", "Current snapshot from append-only loads", "Build today's snapshot: one row per order_id taking the version with the latest loaded_at. Columns: order_id, amount.",
  "SELECT order_id, amount FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY loaded_at DESC) rn FROM raw_orders_load) WHERE rn=1")
q("pl03", 4, "pipeline", "Replay CDC to current state", "cdc_log has op I/U/D. Current state per entity_id = last change by (changed_at, change_id); exclude entities whose last op is D. Columns: entity_id, email.",
  "SELECT entity_id, email FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY entity_id ORDER BY changed_at DESC, change_id DESC) rn FROM cdc_log) WHERE rn=1 AND op<>'D'")
q("pl04", 5, "pipeline", "Build SCD2 history from CDC", "Convert I/U rows of cdc_log into SCD2 versions: valid_from = changed_at, valid_to = next change's changed_at (any op, order by changed_at, change_id) or NULL if last. D rows are not versions. Columns: entity_id, email, valid_from, valid_to.",
  """SELECT entity_id, email, changed_at AS valid_from, valid_to FROM (SELECT *, LEAD(changed_at) OVER (PARTITION BY entity_id ORDER BY changed_at, change_id) valid_to FROM cdc_log) WHERE op<>'D'""")
q("pl05", 4, "pipeline", "Payment reconciliation status", "For completed orders classify: 'unpaid' (no payment), 'underpaid', 'overpaid', or 'fully_paid' (within 0.01). Columns: status, orders (count).",
  """WITH v AS (SELECT o.order_id, SUM(oi.quantity*oi.unit_price) val FROM orders o JOIN order_items oi USING(order_id) WHERE o.status='completed' GROUP BY 1),
p AS (SELECT order_id, SUM(amount) paid FROM payments GROUP BY 1)
SELECT CASE WHEN p.paid IS NULL THEN 'unpaid' WHEN p.paid<v.val-0.01 THEN 'underpaid' WHEN p.paid>v.val+0.01 THEN 'overpaid' ELSE 'fully_paid' END AS status, COUNT(*) AS orders
FROM v LEFT JOIN p USING(order_id) GROUP BY 1""")
q("pl06", 5, "pipeline", "Metric anomaly detection", "Flag days where the revenue metric deviates more than 50% from the average of the previous 7 days (excluding the day itself; need 7 prior days). Columns: dt, value, avg_prev7 (round 2).",
  """SELECT dt, value, ROUND(a,2) AS avg_prev7 FROM (SELECT dt, value, AVG(value) OVER (ORDER BY dt ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING) a, COUNT(*) OVER (ORDER BY dt ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING) n
 FROM daily_metrics WHERE metric='revenue') WHERE n=7 AND ABS(value-a)>0.5*a""")
q("pl07", 4, "pipeline", "Week-over-week change", "For the dau metric: weekly (Monday-start) average value and % change vs the previous week (round 2; NULL for first week). Columns: week_start, avg_dau, wow_pct.",
  """WITH w AS (SELECT DATE(dt,'weekday 0','-6 days') week_start, AVG(value) a FROM daily_metrics WHERE metric='dau' GROUP BY 1)
SELECT week_start, ROUND(a,2) AS avg_dau, ROUND(100.0*(a-LAG(a) OVER (ORDER BY week_start))/LAG(a) OVER (ORDER BY week_start),2) AS wow_pct FROM w""")
q("pl08", 4, "pipeline", "Restated amounts", "Orders whose amount changed between consecutive distinct loads (by loaded_at). Columns: order_id, old_amount, new_amount, change_pct (round 2).",
  """SELECT order_id, old_amount, amount AS new_amount, ROUND(100.0*(amount-old_amount)/old_amount,2) AS change_pct FROM
 (SELECT order_id, amount, LAG(amount) OVER (PARTITION BY order_id ORDER BY loaded_at) old_amount FROM (SELECT DISTINCT order_id, loaded_at, amount FROM raw_orders_load))
WHERE old_amount IS NOT NULL AND amount<>old_amount""")
