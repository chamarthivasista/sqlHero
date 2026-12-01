# 08 · CTEs & Recursive Queries

## CTE (WITH)
Named, query-scoped temporary result set — improves readability and lets you build logic step by step.
```sql
WITH monthly AS (
  SELECT STRFTIME('%Y-%m',order_date) m, COUNT(*) n FROM orders GROUP BY 1
), ranked AS (
  SELECT *, RANK() OVER (ORDER BY n DESC) r FROM monthly
)
SELECT * FROM ranked WHERE r <= 3;
```
- Can reference earlier CTEs; can be referenced multiple times.
- Some engines inline CTEs, others materialize them (PG ≥12 inlines unless `MATERIALIZED`). Don't assume it's a performance cache.
- CTE vs subquery vs temp table: CTE = readability; temp table = reuse across statements/index/stats.

## Recursive CTE
Structure: **anchor** `UNION ALL` **recursive member**, with a termination condition.
```sql
WITH RECURSIVE t(emp_id, name, lvl) AS (
  SELECT emp_id, name, 1 FROM employees WHERE manager_id IS NULL     -- anchor
  UNION ALL
  SELECT e.emp_id, e.name, t.lvl+1 FROM employees e JOIN t ON e.manager_id = t.emp_id  -- recursion
)
SELECT * FROM t;
```
Uses: org charts/hierarchies, bill of materials, graph traversal, date/number series, path building.

## Safety
- Cycles → infinite recursion; track a path or depth limit (`WHERE lvl < 20`).
- Use `UNION` (dedupe) to stop cycles in simple graphs.
- Engines cap recursion depth (e.g. SQL Server `MAXRECURSION`).

## Date spine
```sql
WITH RECURSIVE d(dt) AS (SELECT '2024-06-01' UNION ALL SELECT DATE(dt,'+1 day') FROM d WHERE dt < '2024-06-10')
SELECT dt FROM d;
```
(PG: `generate_series`; BigQuery: `GENERATE_DATE_ARRAY`.)

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Common Table Expression (CTE)
A named, temporary result defined with `WITH name AS (...)` that exists only for one statement. Benefit: readability and reuse inside the statement. It is **not** automatically cached; many engines inline it.

### Recursive CTE: anchor, recursive member, termination
```
WITH RECURSIVE t(emp_id, path) AS (
  SELECT emp_id, name FROM employees WHERE manager_id IS NULL     -- ANCHOR: starting rows
  UNION ALL
  SELECT e.emp_id, t.path||' > '||e.name                           -- RECURSIVE MEMBER: joins to t
  FROM employees e JOIN t ON e.manager_id = t.emp_id)
SELECT * FROM t;
```
The engine runs the anchor, then repeatedly feeds the **previous iteration's rows** into the recursive member until it returns no rows (**termination**). Guard against infinite loops with a **depth counter** or by tracking a visited path (cycles in bad data).

### Hierarchy terms
**Root** (no parent), **leaf** (no children), **depth/level** (distance from root), **path** (concatenated ancestors), **subtree**, **closure table** (stores every ancestor-descendant pair for fast queries), **materialised path** (stores the path string per node).

### Date-spine generation
A recursive CTE that adds one day per iteration produces a calendar for zero-filling: `SELECT '2024-03-01' UNION ALL SELECT DATE(dt,'+1 day') FROM d WHERE dt < '2024-03-10'`.

### Aggregating a tree
"Reports under each manager (all levels)": expand `(root, descendant)` pairs recursively, then `COUNT(*) GROUP BY root`.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `CTE` | Common Table Expression | Named temporary result defined with WITH; lives for one statement. Example: WITH recent AS (SELECT * FROM orders WHERE order_date >= '2024-01-01') SELECT COUNT(*) FROM recent; |
| `ETL` | Extract, Transform, Load | Transform data before loading it into the warehouse. Example: Clean and aggregate in Spark, then load only the result into the warehouse. |
| `BI` | Business Intelligence | Dashboards and reporting tools reading the warehouse. Example: Tableau / Power BI / Looker dashboard reading a gold table. |
| `SQL` | Structured Query Language | Declarative language for relational data. Example: SELECT name FROM customers WHERE city='Pune'; |
| `ROW_NUMBER` | SQL keyword/function | Window function: unique 1..n inside each partition by ORDER BY (no ties). Example: ROW_NUMBER() OVER (PARTITION BY email ORDER BY loaded_at DESC) -> 1 = latest row. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `RECURSIVE` | SQL keyword/function | WITH RECURSIVE: a CTE with an anchor part and a recursive part that references itself. Example: WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<5) SELECT * FROM n; |
| `COALESCE` | SQL keyword/function | Returns the first non-NULL argument. Example: COALESCE(discount, 0) turns NULL into 0. |
| `EXISTS` | SQL keyword/function | TRUE if the subquery returns at least one row (short-circuits). Example: WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) = customers without orders. |
| `UNION` | SQL keyword/function | Set operator: append results; UNION removes duplicates, UNION ALL keeps them. Example: UNION removes duplicates; UNION ALL keeps them (faster). |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `LIMIT` | SQL keyword/function | Returns only the first n rows (TOP / FETCH FIRST in other engines). Example: ORDER BY revenue DESC LIMIT 3 = top 3. |
| `LIKE` | SQL keyword/function | Pattern match: % = any characters, _ = one character. Example: name LIKE 'A%' = starts with A; '%son' = ends with son. |
| `ROUND` | SQL keyword/function | Rounds a number to n decimals. Example: ROUND(3.14159, 2) = 3.14. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=cte,recursive cte -->
### ct01 · Frequent customers  _(Level 2)_
Using a CTE: customers whose number of orders is above the average orders per customer. Column: customer_id.

Answer in `answers/ct01.sql` → `python3 practice.py check ct01`

### ct02 · Country conversion funnel  _(Level 3)_
Per country: total customers, customers with at least one order, and the percentage (round 2). Columns: country, customers, ordering, pct.

Answer in `answers/ct02.sql` → `python3 practice.py check ct02`

### ct03 · Daily orders with zero days  _(Level 3)_
Completed orders per day for 2024-03-01..2024-03-10 including days with zero orders (date spine). Columns: dt, orders.

Answer in `answers/ct03.sql` → `python3 practice.py check ct03`

### w10 · Median salary  _(Level 3)_
Median salary overall (average the two middle values if even). Column: median_salary.

Answer in `answers/w10.sql` → `python3 practice.py check w10`

### ct04 · Reporting path  _(Level 4)_
Full management path for each employee from the top, like 'Asha > Chen > Divya'. Columns: name, path.

Answer in `answers/ct04.sql` → `python3 practice.py check ct04`

### ct05 · Team size under each manager  _(Level 4)_
For every manager, the number of direct + indirect reports. Columns: manager_id, reports.

Answer in `answers/ct05.sql` → `python3 practice.py check ct05`

### a01 · Org chart depth  _(Level 5)_
Recursive CTE: each employee's level (CEO=1). Columns: name, level.

Answer in `answers/a01.sql` → `python3 practice.py check a01`

### a02 · All reports of a manager  _(Level 5)_
All direct and indirect reports of Chen (emp_id=3). Column: name.

Answer in `answers/a02.sql` → `python3 practice.py check a02`

### a03 · Generate a date spine  _(Level 5)_
Generate every date from 2024-06-01 to 2024-06-10 and show closing price of AAA (NULL if no trade). Columns: dt, close.

Answer in `answers/a03.sql` → `python3 practice.py check a03`

### ct06 · Category tree paths  _(Level 5)_
Using the categories table (cat_id, parent_id, name) build each category's full path 'Electronics > Computers > Laptops' and its depth (roots = 1). Columns: cat_id, path, depth.

Answer in `answers/ct06.sql` → `python3 practice.py check ct06`

<!-- PRACTICE:END -->

### Conceptual
1. CTE vs subquery vs temp table vs view?
2. How does a recursive CTE execute step by step?
3. How do you protect against cycles in hierarchical data?

<!-- QA:START -->
## Interview Q&A

**[Basic] When do you use a CTE?**  
To name intermediate steps and make queries readable, reuse a result in the same statement, or write recursive queries.

**[Intermediate] Are CTEs materialised?**  
Engine dependent: Postgres 12+ inlines unless MATERIALIZED / referenced multiple times; SQL Server inlines; Snowflake/BigQuery generally inline. Do not assume a CTE is a cache.

**[Intermediate] Anatomy of a recursive CTE and how to prevent infinite loops?**  
Anchor member UNION ALL recursive member joined to the CTE. Stop conditions: natural termination, depth counter (WHERE depth < N), cycle detection (path/visited set), engine limit (MAXRECURSION).

**[Senior] Traversing a hierarchy at scale (millions of nodes)?**  
Recursive CTEs are iterative and slow on deep trees; precompute closure tables / materialised paths / nested sets, or flatten the hierarchy in the ETL and store level columns (L1..L6) for BI.

**[Senior] Temp table vs CTE vs view?**  
CTE: scoped to a statement. Temp table: materialised and statistics/indexes possible (good for reuse and complex pipelines). View: stored definition only. Materialised view: stored results refreshed by the engine.
<!-- QA:END -->
