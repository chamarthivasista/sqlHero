"""Question bank. Each: (id, level, topic, title, prompt, ordered, solution). SQLite dialect."""

Q = []


def q(id, level, topic, title, prompt, solution, ordered=False, company=""):
    Q.append(dict(id=id, level=level, topic=topic, title=title, prompt=prompt.strip(),
                  solution=solution.strip(), ordered=ordered, company=company))


# ---------------- LEVEL 1: BASICS ----------------
q("b01", 1, "select/filter", "High earners in Engineering",
  "List name and salary of employees in Engineering (dept_id=1) earning more than 130000, highest first.",
  "SELECT name, salary FROM employees WHERE dept_id=1 AND salary>130000 ORDER BY salary DESC, name", True)
q("b02", 1, "select/filter", "Top 5 priciest products",
  "Return the 5 most expensive products (name, price). Break ties by name.",
  "SELECT name, price FROM products ORDER BY price DESC, name LIMIT 5", True)
q("b03", 1, "aggregation", "Orders per status",
  "Count orders per status. Columns: status, order_count.",
  "SELECT status, COUNT(*) AS order_count FROM orders GROUP BY status")
q("b04", 1, "aggregation", "Customers by country (>=10)",
  "Countries with at least 10 customers. Columns: country, customers.",
  "SELECT country, COUNT(*) AS customers FROM customers GROUP BY country HAVING COUNT(*)>=10")
q("b05", 1, "null handling", "Employees with no manager",
  "Return names of employees whose manager_id is NULL.",
  "SELECT name FROM employees WHERE manager_id IS NULL")
q("b06", 1, "null handling", "Active subscriptions",
  "Return sub_id and an end_label (COALESCE(end_date,'open')) for subscriptions still active (end_date IS NULL).",
  "SELECT sub_id, COALESCE(end_date,'open') AS end_label FROM subscriptions WHERE end_date IS NULL")
q("b07", 1, "string/date", "Email domains",
  "For raw_users, return distinct email domain (text after '@') as domain.",
  "SELECT DISTINCT SUBSTR(email, INSTR(email,'@')+1) AS domain FROM raw_users")
q("b08", 1, "string/date", "Orders per month",
  "Number of orders per month in 2024. Columns: month (YYYY-MM), orders.",
  "SELECT STRFTIME('%Y-%m', order_date) AS month, COUNT(*) AS orders FROM orders GROUP BY 1")
q("b09", 1, "case", "Salary bands",
  "Label each employee: 'high' (>=150000), 'mid' (100000-149999), else 'low'. Columns: name, band.",
  "SELECT name, CASE WHEN salary>=150000 THEN 'high' WHEN salary>=100000 THEN 'mid' ELSE 'low' END AS band FROM employees")

q("b10", 1, "string/date", "Clean user names",
  "From raw_users return id, name_clean = UPPER(TRIM(name)), username = text before '@' in email, name_len = LENGTH(name).",
  "SELECT id, UPPER(TRIM(name)) AS name_clean, SUBSTR(email,1,INSTR(email,'@')-1) AS username, LENGTH(name) AS name_len FROM raw_users")
q("b11", 1, "string/date", "Tenure in days",
  "Days between customer signup_date and 2023-12-31 as integer days_since_signup, for customers whose signup_date is in 2023 H2 (>= 2023-07-01). Columns: customer_id, days_since_signup.",
  "SELECT customer_id, CAST(JULIANDAY('2023-12-31')-JULIANDAY(signup_date) AS INT) AS days_since_signup FROM customers WHERE signup_date>='2023-07-01' AND signup_date<='2023-12-31'")
q("b12", 1, "null handling", "COUNT(*) vs COUNT(col)",
  "One row: total_emps = COUNT(*), with_manager = COUNT(manager_id), avg_manager_id = AVG(manager_id) rounded to 2.",
  "SELECT COUNT(*) AS total_emps, COUNT(manager_id) AS with_manager, ROUND(AVG(manager_id),2) AS avg_manager_id FROM employees")
q("b13", 1, "select/filter", "Pattern, IN and BETWEEN",
  "Customers from US or IN, signed up between 2023-03-01 and 2023-06-30, whose name LIKE 'Customer 1%'. Columns: customer_id, country.",
  "SELECT customer_id, country FROM customers WHERE country IN ('US','IN') AND signup_date BETWEEN '2023-03-01' AND '2023-06-30' AND name LIKE 'Customer 1%'")

# ---------------- LEVEL 2: JOINS & SUBQUERIES ----------------
q("j01", 2, "joins", "Employees with department name",
  "List employee name and dept_name. Include all employees.",
  "SELECT e.name, d.dept_name FROM employees e JOIN departments d USING(dept_id)")
q("j02", 2, "joins", "Departments with no employees",
  "Return dept_name for departments that have no employees (LEFT JOIN anti-join).",
  "SELECT d.dept_name FROM departments d LEFT JOIN employees e ON e.dept_id=d.dept_id WHERE e.emp_id IS NULL")
q("j03", 2, "joins", "Customers who never ordered",
  "Return customer_id of customers with zero orders. Do it with NOT EXISTS.",
  "SELECT c.customer_id FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id=c.customer_id)")
q("j04", 2, "joins", "Employee and manager",
  "Self join: employee name and their manager's name (manager_name NULL if none).",
  "SELECT e.name, m.name AS manager_name FROM employees e LEFT JOIN employees m ON m.emp_id=e.manager_id")
q("j05", 2, "joins+agg", "Revenue per category (completed orders)",
  "Revenue = SUM(quantity*unit_price) per product category for completed orders. Columns: category, revenue (rounded to 2).",
  """SELECT p.category, ROUND(SUM(oi.quantity*oi.unit_price),2) AS revenue
FROM order_items oi JOIN orders o USING(order_id) JOIN products p USING(product_id)
WHERE o.status='completed' GROUP BY p.category""")
q("j06", 2, "subquery", "Above department average",
  "Employees earning more than their department's average salary. Columns: name, dept_id, salary.",
  """SELECT name, dept_id, salary FROM employees e
WHERE salary > (SELECT AVG(salary) FROM employees WHERE dept_id=e.dept_id)""")
q("j07", 2, "set ops", "Customers in both segments of activity",
  "customer_ids that placed a 'completed' order AND a 'returned' order (use INTERSECT).",
  "SELECT customer_id FROM orders WHERE status='completed' INTERSECT SELECT customer_id FROM orders WHERE status='returned'")
q("j08", 2, "joins", "Cross join calendar x category",
  "Pitfall: every (category, month) combination for 2024-01..2024-03 with order count (0 if none), using orders of any status. Columns: category, month, orders (distinct order count).",
  """WITH months(m) AS (VALUES('2024-01'),('2024-02'),('2024-03')),
cats AS (SELECT DISTINCT category FROM products)
SELECT c.category, mo.m AS month, COUNT(DISTINCT o.order_id) AS orders
FROM cats c CROSS JOIN months mo
LEFT JOIN products p ON p.category=c.category
LEFT JOIN order_items oi ON oi.product_id=p.product_id
LEFT JOIN orders o ON o.order_id=oi.order_id AND STRFTIME('%Y-%m',o.order_date)=mo.m
GROUP BY 1,2""")

q("j09", 2, "joins", "Employee count per department incl. empty",
  "Every department with its employee count (0 if none). Columns: dept_name, emp_count.",
  "SELECT d.dept_name, COUNT(e.emp_id) AS emp_count FROM departments d LEFT JOIN employees e USING(dept_id) GROUP BY d.dept_id")
q("j10", 2, "subquery", "Customers who bought a Laptop",
  "Customers with at least one order item of category 'Laptop' (use EXISTS). Column: customer_id.",
  """SELECT c.customer_id FROM customers c WHERE EXISTS (
 SELECT 1 FROM orders o JOIN order_items oi USING(order_id) JOIN products p USING(product_id)
 WHERE o.customer_id=c.customer_id AND p.category='Laptop')""")

# ---------------- LEVEL 3: WINDOW FUNCTIONS & CTEs ----------------
q("w01", 3, "window", "Rank salaries per department",
  "Rank employees by salary within department using DENSE_RANK. Columns: name, dept_id, salary, rnk.",
  "SELECT name, dept_id, salary, DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rnk FROM employees")
q("w02", 3, "window", "Second highest salary per department",
  "Return name, dept_id, salary of employees with the 2nd highest DISTINCT salary in their department.",
  """SELECT name, dept_id, salary FROM (
 SELECT *, DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) r FROM employees) WHERE r=2""")
q("w03", 3, "window", "Top 2 products per category by price",
  "Top 2 priciest products per category (ROW_NUMBER, ties by name). Columns: category, name, price.",
  """SELECT category, name, price FROM (
 SELECT *, ROW_NUMBER() OVER (PARTITION BY category ORDER BY price DESC, name) rn FROM products) WHERE rn<=2""")
q("w04", 3, "window", "Running total of monthly revenue",
  "Monthly revenue (completed orders) and its running total. Columns: month, revenue, running_revenue (both rounded to 2), ordered by month.",
  """WITH m AS (SELECT STRFTIME('%Y-%m',o.order_date) AS month, SUM(oi.quantity*oi.unit_price) AS rev
 FROM orders o JOIN order_items oi USING(order_id) WHERE o.status='completed' GROUP BY 1)
SELECT month, ROUND(rev,2) AS revenue, ROUND(SUM(rev) OVER (ORDER BY month),2) AS running_revenue FROM m ORDER BY month""", True)
q("w05", 3, "window", "Month-over-month growth",
  "For monthly completed revenue, compute pct growth vs previous month (rounded to 2; NULL for first). Columns: month, revenue, mom_pct. Order by month.",
  """WITH m AS (SELECT STRFTIME('%Y-%m',o.order_date) AS month, SUM(oi.quantity*oi.unit_price) AS rev
 FROM orders o JOIN order_items oi USING(order_id) WHERE o.status='completed' GROUP BY 1)
SELECT month, ROUND(rev,2) AS revenue,
 ROUND(100.0*(rev-LAG(rev) OVER (ORDER BY month))/LAG(rev) OVER (ORDER BY month),2) AS mom_pct
FROM m ORDER BY month""", True)
q("w06", 3, "window", "7-day moving average of stock",
  "3-row moving average of close per ticker (current + 2 preceding rows by date), rounded to 2. Columns: ticker, dt, close, ma3.",
  """SELECT ticker, dt, close, ROUND(AVG(close) OVER (PARTITION BY ticker ORDER BY dt ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),2) AS ma3
FROM stock_prices""")
q("w07", 3, "window", "Each customer's first and latest order",
  "For each customer with orders: customer_id, first_order_date, last_order_date, order_count.",
  "SELECT customer_id, MIN(order_date) AS first_order_date, MAX(order_date) AS last_order_date, COUNT(*) AS order_count FROM orders GROUP BY customer_id")
q("w08", 3, "window", "Percent of department payroll",
  "Each employee's % of department payroll, rounded to 2. Columns: name, dept_id, pct.",
  "SELECT name, dept_id, ROUND(100.0*salary/SUM(salary) OVER (PARTITION BY dept_id),2) AS pct FROM employees")
q("w09", 3, "window", "Top spender per country",
  "Customer with highest completed-order spend in each country (assume no ties). Columns: country, customer_id, spend (rounded 2).",
  """WITH s AS (SELECT c.country, c.customer_id, SUM(oi.quantity*oi.unit_price) AS spend
 FROM customers c JOIN orders o USING(customer_id) JOIN order_items oi USING(order_id) WHERE o.status='completed' GROUP BY 1,2),
r AS (SELECT *, RANK() OVER (PARTITION BY country ORDER BY spend DESC) rk FROM s)
SELECT country, customer_id, ROUND(spend,2) AS spend FROM r WHERE rk=1""")
q("w10", 3, "cte", "Median salary",
  "Median salary overall (average the two middle values if even). Column: median_salary.",
  """WITH r AS (SELECT salary, ROW_NUMBER() OVER (ORDER BY salary) rn, COUNT(*) OVER () n FROM employees)
SELECT AVG(salary) AS median_salary FROM r WHERE rn IN ((n+1)/2, (n+2)/2)""")

q("w11", 3, "window", "Salary quartiles",
  "Assign each employee to a salary quartile (1 = lowest) using NTILE(4). Columns: name, salary, quartile.",
  "SELECT name, salary, NTILE(4) OVER (ORDER BY salary, emp_id) AS quartile FROM employees")
q("w12", 3, "window", "Gap to department top earner",
  "Salary difference between the department's highest salary and each employee's (FIRST_VALUE). Columns: name, dept_id, gap.",
  "SELECT name, dept_id, FIRST_VALUE(salary) OVER (PARTITION BY dept_id ORDER BY salary DESC)-salary AS gap FROM employees")

# ---------------- LEVEL 4: INTERMEDIATE DE PATTERNS ----------------
q("d01", 4, "dedup", "Latest record per email",
  "Deduplicate raw_users keeping the latest updated_at per email (tie -> highest id). Columns: id, email, name.",
  """SELECT id, email, name FROM (
 SELECT *, ROW_NUMBER() OVER (PARTITION BY email ORDER BY updated_at DESC, id DESC) rn FROM raw_users) WHERE rn=1""")
q("d02", 4, "dedup", "Find duplicates",
  "Emails appearing more than once in raw_users. Columns: email, copies.",
  "SELECT email, COUNT(*) AS copies FROM raw_users GROUP BY email HAVING COUNT(*)>1")
q("d03", 4, "sessionization", "Sessionize events (30 min gap)",
  "A new session starts when the gap from the user's previous event is > 30 minutes. Return user_id and number of sessions. Columns: user_id, sessions.",
  """WITH g AS (SELECT user_id, event_ts,
 CASE WHEN (JULIANDAY(event_ts)-JULIANDAY(LAG(event_ts) OVER (PARTITION BY user_id ORDER BY event_ts)))*1440 > 30
      OR LAG(event_ts) OVER (PARTITION BY user_id ORDER BY event_ts) IS NULL THEN 1 ELSE 0 END AS new_s FROM events)
SELECT user_id, SUM(new_s) AS sessions FROM g GROUP BY user_id""")
q("d04", 4, "funnel", "Conversion funnel",
  "Distinct users reaching each stage: view, add_to_cart, checkout, purchase. Columns: event_type, users.",
  "SELECT event_type, COUNT(DISTINCT user_id) AS users FROM events GROUP BY event_type")
q("d05", 4, "gaps-islands", "Consecutive login streaks",
  "Longest streak of consecutive login days per user. Columns: user_id, longest_streak.",
  """WITH d AS (SELECT DISTINCT user_id, login_date FROM logins),
g AS (SELECT user_id, login_date, DATE(login_date, '-'||(ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY login_date))||' day') AS grp FROM d),
s AS (SELECT user_id, grp, COUNT(*) AS len FROM g GROUP BY user_id, grp)
SELECT user_id, MAX(len) AS longest_streak FROM s GROUP BY user_id""")
q("d06", 4, "gaps-islands", "Subscription gaps",
  "Customers with a gap between one subscription's end_date and the next start_date (> 1 day gap). Columns: customer_id, prev_end, next_start.",
  """SELECT customer_id, prev_end, start_date AS next_start FROM (
 SELECT customer_id, start_date, LAG(end_date) OVER (PARTITION BY customer_id ORDER BY start_date) AS prev_end FROM subscriptions)
WHERE prev_end IS NOT NULL AND JULIANDAY(start_date)-JULIANDAY(prev_end) > 1""")
q("d07", 4, "overlaps", "Overlapping subscriptions",
  "Pairs of subscription ids for the same customer whose date ranges overlap (open end_date = still running). Columns: a, b with a<b.",
  """SELECT s1.sub_id AS a, s2.sub_id AS b FROM subscriptions s1 JOIN subscriptions s2
 ON s1.customer_id=s2.customer_id AND s1.sub_id<s2.sub_id
 AND s1.start_date <= COALESCE(s2.end_date,'9999-12-31') AND s2.start_date <= COALESCE(s1.end_date,'9999-12-31')""")
q("d08", 4, "pivot", "Pivot status by month",
  "One row per customer_id with counts of completed, returned, cancelled orders as columns completed, returned, cancelled (conditional aggregation).",
  """SELECT customer_id,
 SUM(status='completed') AS completed, SUM(status='returned') AS returned, SUM(status='cancelled') AS cancelled
FROM orders GROUP BY customer_id""")
q("d09", 4, "retention", "Repeat customers",
  "Percentage of ordering customers with >=8 orders, rounded to 2. Column: repeat_pct.",
  """SELECT ROUND(100.0*SUM(c>=8)/COUNT(*),2) AS repeat_pct FROM (SELECT customer_id, COUNT(*) c FROM orders GROUP BY customer_id)""")
q("d10", 4, "scd2", "Point-in-time city lookup",
  "City of each customer in customer_dim as of 2023-09-15. Columns: customer_id, city.",
  "SELECT customer_id, city FROM customer_dim WHERE '2023-09-15' BETWEEN valid_from AND valid_to")
q("d11", 4, "scd2", "Current dimension rows",
  "Customers whose city changed at least twice. Columns: customer_id, changes (= versions-1).",
  "SELECT customer_id, COUNT(*)-1 AS changes FROM customer_dim GROUP BY customer_id HAVING COUNT(*)-1>=2")

# ---------------- LEVEL 5: ADVANCED ----------------
q("a01", 5, "recursive cte", "Org chart depth",
  "Recursive CTE: each employee's level (CEO=1). Columns: name, level.",
  """WITH RECURSIVE t(emp_id,name,lvl) AS (
 SELECT emp_id,name,1 FROM employees WHERE manager_id IS NULL
 UNION ALL SELECT e.emp_id,e.name,t.lvl+1 FROM employees e JOIN t ON e.manager_id=t.emp_id)
SELECT name, lvl AS level FROM t""")
q("a02", 5, "recursive cte", "All reports of a manager",
  "All direct and indirect reports of Chen (emp_id=3). Column: name.",
  """WITH RECURSIVE r(emp_id,name) AS (
 SELECT emp_id,name FROM employees WHERE manager_id=3
 UNION ALL SELECT e.emp_id,e.name FROM employees e JOIN r ON e.manager_id=r.emp_id)
SELECT name FROM r""")
q("a03", 5, "recursive cte", "Generate a date spine",
  "Generate every date from 2024-06-01 to 2024-06-10 and show closing price of AAA (NULL if no trade). Columns: dt, close.",
  """WITH RECURSIVE d(dt) AS (SELECT '2024-06-01' UNION ALL SELECT DATE(dt,'+1 day') FROM d WHERE dt<'2024-06-10')
SELECT d.dt, s.close FROM d LEFT JOIN stock_prices s ON s.dt=d.dt AND s.ticker='AAA'""")
q("a04", 5, "fill-forward", "Forward-fill stock prices",
  "Using the date spine in a03, fill missing AAA closes with the last known close. Columns: dt, close_ffill. (Hint: correlated subquery or window MAX trick.)",
  """WITH RECURSIVE d(dt) AS (SELECT '2024-06-01' UNION ALL SELECT DATE(dt,'+1 day') FROM d WHERE dt<'2024-06-10')
SELECT d.dt, (SELECT close FROM stock_prices s WHERE s.ticker='AAA' AND s.dt<=d.dt ORDER BY s.dt DESC LIMIT 1) AS close_ffill FROM d""")
q("a05", 5, "cohort", "Monthly signup cohorts retention",
  "Cohort = signup month of customer. For each cohort and months_since_signup (0..), count distinct customers who ordered in that month offset. Columns: cohort, months_since, active_customers.",
  """SELECT STRFTIME('%Y-%m',c.signup_date) AS cohort,
 (CAST(STRFTIME('%Y',o.order_date) AS INT)-CAST(STRFTIME('%Y',c.signup_date) AS INT))*12
 +CAST(STRFTIME('%m',o.order_date) AS INT)-CAST(STRFTIME('%m',c.signup_date) AS INT) AS months_since,
 COUNT(DISTINCT c.customer_id) AS active_customers
FROM customers c JOIN orders o USING(customer_id) GROUP BY 1,2""")
q("a06", 5, "analytics", "Pareto: customers making 80% of revenue",
  "Rank customers by completed revenue; return customers whose cumulative share BEFORE them is < 80% (i.e. smallest set reaching 80%). Column: customer_id.",
  """WITH s AS (SELECT o.customer_id, SUM(oi.quantity*oi.unit_price) AS rev FROM orders o JOIN order_items oi USING(order_id) WHERE o.status='completed' GROUP BY 1),
c AS (SELECT customer_id, rev, SUM(rev) OVER (ORDER BY rev DESC, customer_id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prior, SUM(rev) OVER () AS tot FROM s)
SELECT customer_id FROM c WHERE COALESCE(prior,0) < 0.8*tot""")
q("a07", 5, "analytics", "Market basket pairs",
  "Product pairs (a<b) bought together in the same order, with co-occurrence count >= 8. Columns: a, b, together.",
  """SELECT x.product_id AS a, y.product_id AS b, COUNT(*) AS together FROM order_items x JOIN order_items y
 ON x.order_id=y.order_id AND x.product_id<y.product_id GROUP BY 1,2 HAVING COUNT(*)>=8""")
q("a08", 5, "scd2", "Build SCD2 from changes",
  "Given customer_dim, produce each version with valid_to recomputed as the day before the next valid_from (NULL for latest). Columns: customer_id, city, valid_from, recomputed_to.",
  """SELECT customer_id, city, valid_from, DATE(LEAD(valid_from) OVER (PARTITION BY customer_id ORDER BY valid_from),'-1 day') AS recomputed_to FROM customer_dim""")
q("a09", 5, "data quality", "Multi-line orders with a bulk line",
  "Orders whose number of line items > 2 but any line has quantity = 3. Columns: order_id.",
  "SELECT order_id FROM order_items GROUP BY order_id HAVING COUNT(*)>2 AND MAX(quantity)=3")
q("a10", 5, "interview classic", "Employees earning more than their manager",
  "Return employee names who earn more than their manager.",
  "SELECT e.name FROM employees e JOIN employees m ON m.emp_id=e.manager_id WHERE e.salary>m.salary")
q("a11", 5, "interview classic", "Nth highest salary without window",
  "3rd highest DISTINCT salary using only subqueries/LIMIT-OFFSET. Column: salary.",
  "SELECT DISTINCT salary FROM employees ORDER BY salary DESC LIMIT 1 OFFSET 2")
q("a12", 5, "interview classic", "Customers ordering every month Jan-Mar 2024",
  "Customers with at least one order in each of 2024-01, 2024-02, 2024-03. Column: customer_id.",
  """SELECT customer_id FROM orders WHERE STRFTIME('%Y-%m',order_date) IN ('2024-01','2024-02','2024-03')
GROUP BY customer_id HAVING COUNT(DISTINCT STRFTIME('%Y-%m',order_date))=3""")


# Extended banks (easy -> expert for every topic, plus real-world company scenarios)
import questions_extra  # noqa: E402,F401
import questions_extra2  # noqa: E402,F401
