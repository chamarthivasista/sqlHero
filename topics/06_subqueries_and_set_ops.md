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

---
## Practice Questions
<!-- PRACTICE:START topics=subquery,set ops -->
### j06 · Above department average  _(Level 2)_
Employees earning more than their department's average salary. Columns: name, dept_id, salary.

Answer in `answers/j06.sql` → `python3 practice.py check j06`

### j07 · Customers in both segments of activity  _(Level 2)_
customer_ids that placed a 'completed' order AND a 'returned' order (use INTERSECT).

Answer in `answers/j07.sql` → `python3 practice.py check j07`

### j10 · Customers who bought a Laptop  _(Level 2)_
Customers with at least one order item of category 'Laptop' (use EXISTS). Column: customer_id.

Answer in `answers/j10.sql` → `python3 practice.py check j10`

<!-- PRACTICE:END -->

### Conceptual
1. `UNION` vs `UNION ALL`?
2. Why is `NOT EXISTS` safer than `NOT IN`?
3. Rewrite a correlated subquery with a window function. When is it faster?
