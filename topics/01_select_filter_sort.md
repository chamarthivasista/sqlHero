# 01 · SELECT, Filtering & Sorting

## Why it matters
Every interview starts here. Interviewers check whether you know the **logical order of execution**, not just syntax.

## Logical execution order
`FROM/JOIN → WHERE → GROUP BY → HAVING → SELECT (aliases created) → DISTINCT → ORDER BY → LIMIT/OFFSET`
- Aliases defined in SELECT can be used in ORDER BY, but (in standard SQL) **not in WHERE**.
- `WHERE` filters rows *before* grouping; `HAVING` filters groups *after*.

## Core syntax
```sql
SELECT name, salary
FROM employees
WHERE dept_id = 1 AND salary > 130000
ORDER BY salary DESC, name      -- multi-column sort; ties broken by 2nd key
LIMIT 5 OFFSET 0;               -- Top-N (TOP in SQL Server, FETCH FIRST in Oracle/PG)
```

## Filtering operators
| Operator | Example | Notes |
|---|---|---|
| `=, <>, !=, <, >, <=, >=` | `salary >= 100000` | |
| `AND / OR / NOT` | | `AND` binds tighter than `OR` → use parentheses |
| `IN (...)` | `country IN ('US','IN')` | shorthand for ORs |
| `BETWEEN a AND b` | `signup_date BETWEEN '2023-03-01' AND '2023-06-30'` | **inclusive** both ends; risky with timestamps |
| `LIKE` | `name LIKE 'Customer 1%'` | `%` = any chars, `_` = one char |
| `IS NULL / IS NOT NULL` | | never `= NULL` |
| `DISTINCT` | `SELECT DISTINCT country` | applies to the whole row of selected columns |

## Pitfalls interviewers love
1. `OR` without parentheses: `a AND b OR c` ≠ `a AND (b OR c)`.
2. `BETWEEN` on timestamps: `BETWEEN '2024-01-01' AND '2024-01-31'` misses most of Jan 31. Use `>= start AND < next_day`.
3. Without `ORDER BY`, row order is **not guaranteed** — and `LIMIT` without it returns arbitrary rows.
4. Non-deterministic Top-N: always add a tie-breaker column.
5. `SELECT *` in production pipelines is a smell (schema drift, columnar scan cost).

## Mini-checklist
- Can I explain why `WHERE alias = ...` fails?
- Can I paginate with `LIMIT/OFFSET` and explain why OFFSET is slow for large pages (keyset pagination alternative)?

---
## Practice Questions
<!-- PRACTICE:START topics=select/filter -->
### b01 · High earners in Engineering  _(Level 1)_
List name and salary of employees in Engineering (dept_id=1) earning more than 130000, highest first.

Answer in `answers/b01.sql` → `python3 practice.py check b01`

### b02 · Top 5 priciest products  _(Level 1)_
Return the 5 most expensive products (name, price). Break ties by name.

Answer in `answers/b02.sql` → `python3 practice.py check b02`

### b13 · Pattern, IN and BETWEEN  _(Level 1)_
Customers from US or IN, signed up between 2023-03-01 and 2023-06-30, whose name LIKE 'Customer 1%'. Columns: customer_id, country.

Answer in `answers/b13.sql` → `python3 practice.py check b13`

<!-- PRACTICE:END -->

### Conceptual
1. What is the logical order of SQL clause execution?
2. Difference between `WHERE` and `HAVING`?
3. Why is `BETWEEN` dangerous on timestamp columns?
4. How do you get Top-N rows deterministically?
