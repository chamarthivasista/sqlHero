"""Extended questions, part 1: fundamentals -> dedup. Levels: 1 Easy, 2 Easy+, 3 Medium, 4 Hard, 5 Expert."""
from questions import q

# ---------------- select / filter ----------------
q("sf01", 1, "select/filter", "Q1 non-cancelled orders",
  "Return order_id and order_date of orders placed in Q1 2024 (Jan-Mar) whose status is not 'cancelled', newest first (tie: order_id ascending).",
  "SELECT order_id, order_date FROM orders WHERE order_date>='2024-01-01' AND order_date<'2024-04-01' AND status<>'cancelled' ORDER BY order_date DESC, order_id", True)
q("sf02", 2, "select/filter", "Distinct countries of enterprise customers",
  "How many distinct countries do enterprise-segment customers come from? Column: n_countries.",
  "SELECT COUNT(DISTINCT country) AS n_countries FROM customers WHERE segment='enterprise'")
q("sf03", 3, "select/filter", "Keyset pagination",
  "Pagination without OFFSET: return the next 5 orders (order_id, customer_id) after order_id 20, ordered by order_id.",
  "SELECT order_id, customer_id FROM orders WHERE order_id>20 ORDER BY order_id LIMIT 5", True)
q("sf04", 3, "select/filter", "Top 3 distinct prices incl. ties",
  "Products whose price is among the 3 highest DISTINCT prices (ties included). Columns: name, price.",
  "SELECT name, price FROM products WHERE price IN (SELECT DISTINCT price FROM products ORDER BY price DESC LIMIT 3)")
q("sf05", 4, "select/filter", "Weekend bulk orders",
  "order_ids placed on a Saturday or Sunday that have at least 3 line items. Column: order_id.",
  "SELECT o.order_id FROM orders o JOIN order_items oi USING(order_id) WHERE STRFTIME('%w',o.order_date) IN ('0','6') GROUP BY o.order_id HAVING COUNT(*)>=3")

# ---------------- aggregation ----------------
q("ag01", 1, "aggregation", "Units sold per product",
  "Total quantity sold per product across all orders. Columns: product_id, total_qty.",
  "SELECT product_id, SUM(quantity) AS total_qty FROM order_items GROUP BY product_id")
q("ag02", 2, "aggregation", "Average order value by country",
  "Average order value (revenue per completed order) per customer country, rounded to 2. Columns: country, aov.",
  """WITH ov AS (SELECT o.order_id, o.customer_id, SUM(oi.quantity*oi.unit_price) v FROM orders o JOIN order_items oi USING(order_id)
 WHERE o.status='completed' GROUP BY o.order_id)
SELECT c.country, ROUND(AVG(v),2) AS aov FROM ov JOIN customers c USING(customer_id) GROUP BY c.country""")
q("ag03", 3, "aggregation", "Customer summary without fan-out",
  "For completed orders, per customer: distinct orders, total items (sum of quantity) and revenue (round 2). Columns: customer_id, orders, items, revenue.",
  """SELECT o.customer_id, COUNT(DISTINCT o.order_id) AS orders, SUM(oi.quantity) AS items, ROUND(SUM(oi.quantity*oi.unit_price),2) AS revenue
FROM orders o JOIN order_items oi USING(order_id) WHERE o.status='completed' GROUP BY o.customer_id""")
q("ag04", 3, "aggregation", "Subtotals with a grand total row",
  "Completed revenue per product category plus one extra row category='ALL' holding the grand total (UNION ALL / ROLLUP idea). Columns: category, revenue (round 2).",
  """WITH r AS (SELECT p.category, SUM(oi.quantity*oi.unit_price) rev FROM order_items oi JOIN orders o USING(order_id)
 JOIN products p USING(product_id) WHERE o.status='completed' GROUP BY p.category)
SELECT category, ROUND(rev,2) AS revenue FROM r UNION ALL SELECT 'ALL', ROUND(SUM(rev),2) FROM r""")
q("ag05", 4, "aggregation", "Peak month per segment",
  "For each customer segment, the month (YYYY-MM) with the most completed orders; include ties. Columns: segment, month, orders.",
  """WITH m AS (SELECT c.segment, STRFTIME('%Y-%m',o.order_date) AS month, COUNT(*) AS orders FROM orders o JOIN customers c USING(customer_id)
 WHERE o.status='completed' GROUP BY 1,2),
r AS (SELECT *, RANK() OVER (PARTITION BY segment ORDER BY orders DESC) rk FROM m)
SELECT segment, month, orders FROM r WHERE rk=1""")
q("ag06", 4, "aggregation", "Guarded return rate by category",
  "Return rate % per category = returned revenue / (completed + returned revenue) * 100, rounded 2; guard against division by zero. Columns: category, return_pct.",
  """SELECT p.category, ROUND(100.0*SUM(CASE WHEN o.status='returned' THEN oi.quantity*oi.unit_price ELSE 0 END)
 / NULLIF(SUM(CASE WHEN o.status IN ('completed','returned') THEN oi.quantity*oi.unit_price ELSE 0 END),0),2) AS return_pct
FROM order_items oi JOIN orders o USING(order_id) JOIN products p USING(product_id) GROUP BY p.category""")

# ---------------- null handling / case ----------------
q("nu01", 1, "null handling", "Manager or 'No manager'",
  "Employee name with their manager's name, or the text 'No manager' when there is none. Columns: name, manager.",
  "SELECT e.name, COALESCE(m.name,'No manager') AS manager FROM employees e LEFT JOIN employees m ON m.emp_id=e.manager_id")
q("nu02", 2, "null handling", "Safe ratio",
  "Per department: avg salary (round 2) and max/min salary ratio (round 2) written so a zero minimum cannot cause a division error (NULLIF). Columns: dept_id, avg_salary, max_min_ratio.",
  "SELECT dept_id, ROUND(AVG(salary),2) AS avg_salary, ROUND(1.0*MAX(salary)/NULLIF(MIN(salary),0),2) AS max_min_ratio FROM employees GROUP BY dept_id")
q("nu03", 3, "null handling", "Leaf employees (NOT IN trap)",
  "Employees who manage nobody. manager_id contains NULLs, so a naive NOT IN returns nothing - use NOT EXISTS. Column: emp_id.",
  "SELECT emp_id FROM employees e WHERE NOT EXISTS (SELECT 1 FROM employees x WHERE x.manager_id=e.emp_id)")
q("nu04", 3, "case", "Custom sort order with CASE",
  "Order counts per status, listed in the order completed, returned, cancelled. Columns: status, n.",
  "SELECT status, COUNT(*) AS n FROM orders GROUP BY status ORDER BY CASE status WHEN 'completed' THEN 1 WHEN 'returned' THEN 2 ELSE 3 END", True)
q("nu05", 3, "case", "Segment share per country",
  "Percentage of each country's customers that are enterprise, rounded 2. Columns: country, enterprise_pct.",
  "SELECT country, ROUND(100.0*SUM(segment='enterprise')/COUNT(*),2) AS enterprise_pct FROM customers GROUP BY country")

# ---------------- strings / dates ----------------
q("sd01", 1, "string/date", "Names ending in 7",
  "Customers whose name ends with '7'. Columns: customer_id, country in upper case (country).",
  "SELECT customer_id, UPPER(country) AS country FROM customers WHERE name LIKE '%7'")
q("sd02", 2, "string/date", "Orders per weekday",
  "Number of orders per weekday number (STRFTIME('%w'): 0=Sunday). Columns: weekday, orders.",
  "SELECT STRFTIME('%w',order_date) AS weekday, COUNT(*) AS orders FROM orders GROUP BY 1")
q("sd03", 3, "string/date", "Days since previous order",
  "For each order that has a previous order by the same customer, the whole days since that previous order. Columns: customer_id, order_date, days.",
  """SELECT customer_id, order_date, days FROM (SELECT customer_id, order_date,
 CAST(JULIANDAY(order_date)-JULIANDAY(LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, order_id)) AS INT) AS days FROM orders)
WHERE days IS NOT NULL""")
q("sd04", 3, "string/date", "Parse numbers out of names",
  "Customer names look like 'Customer 42'. Return customer_id and the numeric part n for customers whose n is divisible by 10.",
  "SELECT customer_id, CAST(SUBSTR(name,10) AS INT) AS n FROM customers WHERE CAST(SUBSTR(name,10) AS INT)%10=0")
q("sd05", 4, "string/date", "Orders per week (Monday start)",
  "Number of orders per week, where the week is identified by its Monday date. Columns: week_start, orders.",
  "SELECT DATE(order_date,'weekday 0','-6 days') AS week_start, COUNT(*) AS orders FROM orders GROUP BY 1")
q("sd06", 4, "string/date", "Account age buckets",
  "As of 2024-01-01 bucket customers by account age in days: '<90', '90-179', '180+'. Columns: bucket, customers.",
  """SELECT CASE WHEN d<90 THEN '<90' WHEN d<180 THEN '90-179' ELSE '180+' END AS bucket, COUNT(*) AS customers
FROM (SELECT JULIANDAY('2024-01-01')-JULIANDAY(signup_date) AS d FROM customers) GROUP BY 1""")

# ---------------- joins ----------------
q("jn01", 1, "joins", "Orders with customer names",
  "First 10 orders by order_id with the customer name. Columns: order_id, name.",
  "SELECT o.order_id, c.name FROM orders o JOIN customers c USING(customer_id) ORDER BY o.order_id LIMIT 10", True)
q("jn02", 2, "joins", "Ordered in Jan but not in Feb",
  "Customers who placed an order in 2024-01 but none in 2024-02 (anti-join). Column: customer_id.",
  "SELECT DISTINCT customer_id FROM orders WHERE order_date LIKE '2024-01%' AND customer_id NOT IN (SELECT customer_id FROM orders WHERE order_date LIKE '2024-02%')")
q("jn03", 3, "joins", "Top 3 customers with country",
  "Top 3 customers by completed revenue with their country. Columns: customer_id, country, revenue (round 2), highest first.",
  """SELECT o.customer_id, c.country, ROUND(SUM(oi.quantity*oi.unit_price),2) AS revenue FROM orders o JOIN order_items oi USING(order_id)
 JOIN customers c USING(customer_id) WHERE o.status='completed' GROUP BY o.customer_id ORDER BY SUM(oi.quantity*oi.unit_price) DESC LIMIT 3""", True)
q("jn04", 3, "joins", "Category explorers",
  "Customers who bought from at least 5 distinct product categories (any order status). Columns: customer_id, categories.",
  """SELECT o.customer_id, COUNT(DISTINCT p.category) AS categories FROM orders o JOIN order_items oi USING(order_id) JOIN products p USING(product_id)
GROUP BY o.customer_id HAVING COUNT(DISTINCT p.category)>=5""")
q("jn05", 4, "joins", "Two levels below the CEO",
  "Employees whose manager's manager is Asha (emp_id=1) - a double self join. Column: name.",
  "SELECT e.name FROM employees e JOIN employees m ON m.emp_id=e.manager_id JOIN employees g ON g.emp_id=m.manager_id WHERE g.emp_id=1")
q("jn06", 4, "joins", "LEFT JOIN with filter in ON",
  "For customers 1..5, count their RETURNED orders, showing 0 when none (the status filter must go in ON, not WHERE). Columns: customer_id, returned_orders.",
  "SELECT c.customer_id, COUNT(o.order_id) AS returned_orders FROM customers c LEFT JOIN orders o ON o.customer_id=c.customer_id AND o.status='returned' WHERE c.customer_id<=5 GROUP BY c.customer_id")
q("jn07", 5, "joins", "Customers with similar baskets",
  "Pairs of customers (a<b) from the same country who have both bought at least 8 of the same distinct products. Columns: a, b, shared.",
  """WITH cp AS (SELECT DISTINCT o.customer_id, oi.product_id FROM orders o JOIN order_items oi USING(order_id))
SELECT x.customer_id AS a, y.customer_id AS b, COUNT(*) AS shared FROM cp x JOIN cp y ON x.product_id=y.product_id AND x.customer_id<y.customer_id
 JOIN customers cx ON cx.customer_id=x.customer_id JOIN customers cy ON cy.customer_id=y.customer_id AND cy.country=cx.country
GROUP BY 1,2 HAVING COUNT(*)>=8""")

# ---------------- subqueries / set ops ----------------
q("sq01", 1, "subquery", "Above company average",
  "Employees earning more than the company-wide average salary. Column: name.",
  "SELECT name FROM employees WHERE salary>(SELECT AVG(salary) FROM employees)")
q("sq02", 2, "subquery", "Above category average price",
  "Products priced above the average price of their own category (correlated subquery). Columns: name, price.",
  "SELECT name, price FROM products p WHERE price>(SELECT AVG(price) FROM products WHERE category=p.category)")
q("sq03", 3, "subquery", "Above-average spenders",
  "Customers whose completed spend is above the average spend per spending customer. Column: customer_id.",
  """WITH s AS (SELECT o.customer_id, SUM(oi.quantity*oi.unit_price) rev FROM orders o JOIN order_items oi USING(order_id) WHERE o.status='completed' GROUP BY 1)
SELECT customer_id FROM s WHERE rev>(SELECT AVG(rev) FROM s)""")
q("sq04", 3, "set ops", "Never returned (EXCEPT)",
  "Customers who have ordered but never had a returned order, using EXCEPT. Column: customer_id.",
  "SELECT customer_id FROM orders EXCEPT SELECT customer_id FROM orders WHERE status='returned'")
q("sq05", 4, "subquery", "Departments where everyone earns >= 90000",
  "Departments that have employees and where ALL of them earn at least 90000 (NOT EXISTS pattern). Column: dept_id.",
  """SELECT d.dept_id FROM departments d WHERE EXISTS (SELECT 1 FROM employees e WHERE e.dept_id=d.dept_id)
 AND NOT EXISTS (SELECT 1 FROM employees e WHERE e.dept_id=d.dept_id AND e.salary<90000)""")
q("sq06", 5, "subquery", "Relational division",
  "Customers who have bought ALL products of the 'Cable' category (any order status). Column: customer_id.",
  """SELECT o.customer_id FROM orders o JOIN order_items oi USING(order_id) JOIN products p USING(product_id) WHERE p.category='Cable'
GROUP BY o.customer_id HAVING COUNT(DISTINCT p.product_id)=(SELECT COUNT(*) FROM products WHERE category='Cable')""")

# ---------------- window functions ----------------
q("wf01", 2, "window", "Nth order of each customer",
  "Number each order of customers 1..5 by date (ties: order_id). Columns: customer_id, order_id, nth.",
  "SELECT customer_id, order_id, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, order_id) AS nth FROM orders WHERE customer_id<=5")
q("wf02", 3, "window", "Latest order per customer",
  "Latest order per customer (tie: highest order_id). Columns: customer_id, order_id.",
  "SELECT customer_id, order_id FROM (SELECT customer_id, order_id, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC, order_id DESC) rn FROM orders) WHERE rn=1")
q("wf03", 3, "window", "Running order count",
  "Running count of orders per customer for customers 1..3 (by date, then order_id). Columns: customer_id, order_id, running_orders.",
  "SELECT customer_id, order_id, COUNT(*) OVER (PARTITION BY customer_id ORDER BY order_date, order_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_orders FROM orders WHERE customer_id<=3")
q("wf04", 4, "window", "Best day of each month",
  "Day with the highest completed revenue in each month (ties allowed). Columns: month, order_date, revenue (round 2).",
  """WITH d AS (SELECT o.order_date, STRFTIME('%Y-%m',o.order_date) month, SUM(oi.quantity*oi.unit_price) rev FROM orders o JOIN order_items oi USING(order_id)
 WHERE o.status='completed' GROUP BY o.order_date),
r AS (SELECT *, RANK() OVER (PARTITION BY month ORDER BY rev DESC) rk FROM d)
SELECT month, order_date, ROUND(rev,2) AS revenue FROM r WHERE rk=1""")
q("wf05", 4, "window", "Orders bigger than the previous one",
  "Orders whose total value is larger than the same customer's previous order total. Columns: order_id, prev_total, total (round 2).",
  """WITH t AS (SELECT o.order_id, o.customer_id, o.order_date, SUM(oi.quantity*oi.unit_price) tot FROM orders o JOIN order_items oi USING(order_id) GROUP BY o.order_id),
l AS (SELECT order_id, tot, LAG(tot) OVER (PARTITION BY customer_id ORDER BY order_date, order_id) prev FROM t)
SELECT order_id, ROUND(prev,2) AS prev_total, ROUND(tot,2) AS total FROM l WHERE prev IS NOT NULL AND tot>prev""")
q("wf06", 4, "window", "Rolling 3-month revenue",
  "Completed revenue per month and the rolling sum of the current + 2 previous months. Columns: month, revenue, rolling_3m (round 2), ordered by month.",
  """WITH m AS (SELECT STRFTIME('%Y-%m',o.order_date) month, SUM(oi.quantity*oi.unit_price) rev FROM orders o JOIN order_items oi USING(order_id) WHERE o.status='completed' GROUP BY 1)
SELECT month, ROUND(rev,2) AS revenue, ROUND(SUM(rev) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),2) AS rolling_3m FROM m ORDER BY month""", True)
q("wf07", 5, "window", "Median order value per segment",
  "Median completed-order value per customer segment (average the 2 middle values when even), rounded 2. Columns: segment, median_total.",
  """WITH t AS (SELECT c.segment, SUM(oi.quantity*oi.unit_price) tot FROM orders o JOIN order_items oi USING(order_id) JOIN customers c USING(customer_id)
 WHERE o.status='completed' GROUP BY o.order_id),
r AS (SELECT segment, tot, ROW_NUMBER() OVER (PARTITION BY segment ORDER BY tot) rn, COUNT(*) OVER (PARTITION BY segment) n FROM t)
SELECT segment, ROUND(AVG(tot),2) AS median_total FROM r WHERE rn IN ((n+1)/2,(n+2)/2) GROUP BY segment""")
q("wf08", 5, "window", "Longest gap between orders",
  "For customers with at least 2 orders, the longest gap in whole days between consecutive orders. Columns: customer_id, max_gap_days.",
  """WITH g AS (SELECT customer_id, JULIANDAY(order_date)-JULIANDAY(LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, order_id)) gap FROM orders)
SELECT customer_id, CAST(MAX(gap) AS INT) AS max_gap_days FROM g WHERE gap IS NOT NULL GROUP BY customer_id""")

# ---------------- CTEs / recursive ----------------
q("ct01", 2, "cte", "Frequent customers",
  "Using a CTE: customers whose number of orders is above the average orders per customer. Column: customer_id.",
  "WITH c AS (SELECT customer_id, COUNT(*) n FROM orders GROUP BY 1) SELECT customer_id FROM c WHERE n>(SELECT AVG(n) FROM c)")
q("ct02", 3, "cte", "Country conversion funnel",
  "Per country: total customers, customers with at least one order, and the percentage (round 2). Columns: country, customers, ordering, pct.",
  """WITH a AS (SELECT country, COUNT(*) customers FROM customers GROUP BY country),
b AS (SELECT c.country, COUNT(DISTINCT c.customer_id) ordering FROM customers c JOIN orders o USING(customer_id) GROUP BY c.country)
SELECT a.country, a.customers, COALESCE(b.ordering,0) AS ordering, ROUND(100.0*COALESCE(b.ordering,0)/a.customers,2) AS pct FROM a LEFT JOIN b USING(country)""")
q("ct03", 3, "cte", "Daily orders with zero days",
  "Completed orders per day for 2024-03-01..2024-03-10 including days with zero orders (date spine). Columns: dt, orders.",
  """WITH RECURSIVE d(dt) AS (SELECT '2024-03-01' UNION ALL SELECT DATE(dt,'+1 day') FROM d WHERE dt<'2024-03-10')
SELECT d.dt, COUNT(o.order_id) AS orders FROM d LEFT JOIN orders o ON o.order_date=d.dt AND o.status='completed' GROUP BY d.dt""")
q("ct04", 4, "recursive cte", "Reporting path",
  "Full management path for each employee from the top, like 'Asha > Chen > Divya'. Columns: name, path.",
  """WITH RECURSIVE t(emp_id,name,path) AS (SELECT emp_id,name,name FROM employees WHERE manager_id IS NULL
 UNION ALL SELECT e.emp_id,e.name,t.path||' > '||e.name FROM employees e JOIN t ON e.manager_id=t.emp_id)
SELECT name, path FROM t""")
q("ct05", 4, "recursive cte", "Team size under each manager",
  "For every manager, the number of direct + indirect reports. Columns: manager_id, reports.",
  """WITH RECURSIVE r(root,emp) AS (SELECT manager_id, emp_id FROM employees WHERE manager_id IS NOT NULL
 UNION ALL SELECT r.root, e.emp_id FROM employees e JOIN r ON e.manager_id=r.emp)
SELECT root AS manager_id, COUNT(*) AS reports FROM r GROUP BY root""")
q("ct06", 5, "recursive cte", "Category tree paths",
  "Using the categories table (cat_id, parent_id, name) build each category's full path 'Electronics > Computers > Laptops' and its depth (roots = 1). Columns: cat_id, path, depth.",
  """WITH RECURSIVE t(cat_id,path,depth) AS (SELECT cat_id,name,1 FROM categories WHERE parent_id IS NULL
 UNION ALL SELECT c.cat_id,t.path||' > '||c.name,t.depth+1 FROM categories c JOIN t ON c.parent_id=t.cat_id)
SELECT cat_id, path, depth FROM t""")

# ---------------- dedup / data quality ----------------
q("dq01", 2, "dedup", "How bad are the duplicates?",
  "In raw_users: number of emails that appear more than once and the total number of surplus rows. Columns: dup_groups, extra_rows.",
  "SELECT COUNT(*) AS dup_groups, SUM(c-1) AS extra_rows FROM (SELECT COUNT(*) c FROM raw_users GROUP BY email HAVING COUNT(*)>1)")
q("dq02", 3, "dedup", "Rows to delete",
  "Ids of raw_users rows that should be deleted when keeping only the latest per email (tie: highest id). Column: id.",
  "SELECT id FROM (SELECT id, ROW_NUMBER() OVER (PARTITION BY email ORDER BY updated_at DESC, id DESC) rn FROM raw_users) WHERE rn>1")
q("dq03", 2, "dedup", "Exact duplicate loads",
  "raw_orders_load has no unique key and contains exact duplicate rows. Return the de-duplicated rows. Columns: order_id, order_date, loaded_at, amount.",
  "SELECT DISTINCT order_id, order_date, loaded_at, amount FROM raw_orders_load")
q("dq04", 4, "dedup", "Latest load wins",
  "Orders were re-loaded with corrected amounts. Keep only the row with the latest loaded_at per order_id. Columns: order_id, loaded_at, amount.",
  "SELECT order_id, loaded_at, amount FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY loaded_at DESC) rn FROM raw_orders_load) WHERE rn=1")
q("dq05", 5, "data quality", "Orders with inconsistent reloads",
  "Order ids loaded more than once with DIFFERENT amounts (true restatements, not exact duplicates). Columns: order_id, distinct_amounts.",
  "SELECT order_id, COUNT(DISTINCT amount) AS distinct_amounts FROM raw_orders_load GROUP BY order_id HAVING COUNT(DISTINCT amount)>1")
