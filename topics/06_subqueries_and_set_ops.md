# 06 · Subqueries & Set Operations

## Subquery kinds
| Kind | Example | Notes |
|---|---|---|
| Scalar | `WHERE salary > (SELECT AVG(salary) FROM employees)` | must return 1 row/1 col |
| Row/Column list | `WHERE id IN (SELECT ...)` | |
| Derived table | `FROM (SELECT ...) t` | needs alias |
| Correlated | `WHERE salary > (SELECT AVG(salary) FROM employees WHERE dept_id = e.dept_id)` | re-evaluated per outer row (conceptually); optimizers often decorrelate |
| `EXISTS` | `WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id)` | stops at first match; NULL-safe |

## IN vs EXISTS vs JOIN
- `EXISTS`/`IN` = semi-join, no row duplication. JOIN may duplicate.
- `NOT IN` + NULL = trap → use `NOT EXISTS`.
- Modern optimizers usually plan IN/EXISTS identically; choose for clarity/safety.

## Set operations
| Op | Behaviour |
|---|---|
| `UNION` | combine + **dedupe** (sorts/hashes: slower) |
| `UNION ALL` | combine, keep duplicates (faster – default choice) |
| `INTERSECT` | rows in both (distinct) |
| `EXCEPT` / `MINUS` | rows in first not in second |
Rules: same number of columns, compatible types; column names come from the first query.

## Pitfalls
1. Scalar subquery returning >1 row → error.
2. `UNION` when `UNION ALL` is intended hides duplicates and costs performance.
3. Correlated subqueries on big tables → rewrite with window functions/joins.

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Correlated subquery
An inner query that references a column of the outer query, so it is (logically) re-evaluated for each outer row: `price > (SELECT AVG(price) FROM products WHERE category = p.category)`. Elegant but can be O(n^2); modern optimisers often decorrelate it into a join, and a window function (`AVG(price) OVER (PARTITION BY category)`) is usually faster and clearer.

### EXISTS / NOT EXISTS
Returns TRUE as soon as **one** matching row is found (short-circuits) and ignores what you SELECT (`SELECT 1`). NULL-safe, which makes `NOT EXISTS` the preferred anti-join.

### Universal quantification ("for ALL")
SQL has no `FORALL`. Express "every employee in the department earns >= 90000" as **"there does NOT exist an employee who earns less"**: `NOT EXISTS (SELECT 1 ... WHERE salary < 90000)`. Add an `EXISTS` for the group to avoid empty groups passing vacuously.

### Relational division
"Customers who bought **all** products of category X". Method: filter to X, `GROUP BY customer HAVING COUNT(DISTINCT product) = (SELECT COUNT(*) FROM products WHERE category='X')`. Equivalent double-`NOT EXISTS` form: no product of X exists that the customer did not buy.

### Set operators
`UNION` (distinct), `UNION ALL` (keep duplicates, faster), `INTERSECT` (in both), `EXCEPT`/`MINUS` (in left not right). They compare whole rows and treat **NULL = NULL** (unlike `=`). Column counts/types must match. `A EXCEPT B` plus `B EXCEPT A` is the classic **diff** used in reconciliation.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `SQL` | Structured Query Language | Declarative language for relational data. Example: SELECT name FROM customers WHERE city='Pune'; |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `EXISTS` | SQL keyword/function | TRUE if the subquery returns at least one row (short-circuits). Example: WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) = customers without orders. |
| `HAVING` | SQL keyword/function | Filters groups after aggregation (WHERE filters rows before). Example: GROUP BY customer_id HAVING COUNT(*) > 3. |
| `EXCEPT` | SQL keyword/function | Set operator: rows in the left query that are not in the right (MINUS in Oracle). Example: SELECT id FROM a EXCEPT SELECT id FROM b = ids only in a. |
| `INTERSECT` | SQL keyword/function | Set operator: rows present in both queries. Example: SELECT id FROM a INTERSECT SELECT id FROM b = ids in both. |
| `UNION` | SQL keyword/function | Set operator: append results; UNION removes duplicates, UNION ALL keeps them. Example: UNION removes duplicates; UNION ALL keeps them (faster). |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `CASE` | SQL keyword/function | Conditional expression: CASE WHEN cond THEN a ELSE b END. Example: CASE WHEN amount >= 1000 THEN 'big' ELSE 'small' END. |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=subquery,set ops -->
### sq01 · Above company average  _(Level 1)_
Employees earning more than the company-wide average salary. Column: name.

Answer in `answers/sq01.sql` → `python3 practice.py check sq01`

### j06 · Above department average  _(Level 2)_
Employees earning more than their department's average salary. Columns: name, dept_id, salary.

Answer in `answers/j06.sql` → `python3 practice.py check j06`

### j07 · Customers in both segments of activity  _(Level 2)_
customer_ids that placed a 'completed' order AND a 'returned' order (use INTERSECT).

Answer in `answers/j07.sql` → `python3 practice.py check j07`

### j10 · Customers who bought a Laptop  _(Level 2)_
Customers with at least one order item of category 'Laptop' (use EXISTS). Column: customer_id.

Answer in `answers/j10.sql` → `python3 practice.py check j10`

### sq02 · Above category average price  _(Level 2)_
Products priced above the average price of their own category (correlated subquery). Columns: name, price.

Answer in `answers/sq02.sql` → `python3 practice.py check sq02`

### sq03 · Above-average spenders  _(Level 3)_
Customers whose completed spend is above the average spend per spending customer. Column: customer_id.

Answer in `answers/sq03.sql` → `python3 practice.py check sq03`

### sq04 · Never returned (EXCEPT)  _(Level 3)_
Customers who have ordered but never had a returned order, using EXCEPT. Column: customer_id.

Answer in `answers/sq04.sql` → `python3 practice.py check sq04`

### sq05 · Departments where everyone earns >= 90000  _(Level 4)_
Departments that have employees and where ALL of them earn at least 90000 (NOT EXISTS pattern). Column: dept_id.

Answer in `answers/sq05.sql` → `python3 practice.py check sq05`

### sq06 · Relational division  _(Level 5)_
Customers who have bought ALL products of the 'Cable' category (any order status). Column: customer_id.

Answer in `answers/sq06.sql` → `python3 practice.py check sq06`

<!-- PRACTICE:END -->

### Conceptual
1. `UNION` vs `UNION ALL`?
2. Why is `NOT EXISTS` safer than `NOT IN`?
3. Rewrite a correlated subquery with a window function. When is it faster?

<!-- QA:START -->
## Interview Q&A

**[Basic] Correlated vs uncorrelated subquery?**  
Uncorrelated runs once; correlated references the outer row and logically runs per row (optimisers often decorrelate to a join). Prefer window functions for per-group comparisons.

**[Basic] UNION vs UNION ALL?**  
UNION de-duplicates (sort/hash cost); UNION ALL just appends. Use UNION ALL unless you need distinct rows.

**[Intermediate] EXISTS vs IN?**  
Semantically similar for non-NULL data; EXISTS stops at the first match and is NULL-safe in the NOT case. Modern optimisers treat both as semi-joins.

**[Intermediate] How do you express 'customers who bought ALL items of X'?**  
Relational division: GROUP BY customer HAVING COUNT(DISTINCT item) = (SELECT COUNT(*) FROM items WHERE ...).

**[Senior] INTERSECT/EXCEPT vs joins?**  
Set operators compare entire rows using NULL-equals semantics (NULLs are treated as equal), unlike = in joins; they also de-duplicate. Useful for reconciliation diffs between source and target (A EXCEPT B, B EXCEPT A).
<!-- QA:END -->
