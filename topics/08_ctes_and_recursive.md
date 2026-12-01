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

---
## Practice Questions
<!-- PRACTICE:START topics=cte,recursive cte -->
### w10 · Median salary  _(Level 3)_
Median salary overall (average the two middle values if even). Column: median_salary.

Answer in `answers/w10.sql` → `python3 practice.py check w10`

### a01 · Org chart depth  _(Level 5)_
Recursive CTE: each employee's level (CEO=1). Columns: name, level.

Answer in `answers/a01.sql` → `python3 practice.py check a01`

### a02 · All reports of a manager  _(Level 5)_
All direct and indirect reports of Chen (emp_id=3). Column: name.

Answer in `answers/a02.sql` → `python3 practice.py check a02`

### a03 · Generate a date spine  _(Level 5)_
Generate every date from 2024-06-01 to 2024-06-10 and show closing price of AAA (NULL if no trade). Columns: dt, close.

Answer in `answers/a03.sql` → `python3 practice.py check a03`

<!-- PRACTICE:END -->

### Conceptual
1. CTE vs subquery vs temp table vs view?
2. How does a recursive CTE execute step by step?
3. How do you protect against cycles in hierarchical data?
