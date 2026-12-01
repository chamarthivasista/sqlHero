# 05 · Joins

## Join types
| Join | Returns |
|---|---|
| `INNER JOIN` | rows matching in both |
| `LEFT JOIN` | all left rows + matches (NULL where none) |
| `RIGHT JOIN` | mirror of left (rarely used) |
| `FULL OUTER JOIN` | all rows from both |
| `CROSS JOIN` | Cartesian product (n × m) – useful for calendars/combinations |
| Self join | table joined to itself (employee → manager) |
| `SEMI` (`EXISTS`/`IN`) | left rows that have a match, no duplication |
| `ANTI` (`NOT EXISTS` / `LEFT JOIN ... IS NULL`) | left rows with no match |

```sql
-- Anti-join: customers who never ordered
SELECT c.customer_id
FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id
WHERE o.order_id IS NULL;
```

## Key rules
- **ON vs WHERE with LEFT JOIN**: filter on the right table in `ON`, else the LEFT JOIN degrades into an INNER JOIN.
  ```sql
  LEFT JOIN orders o ON o.customer_id=c.customer_id AND o.status='completed'   -- keeps customers w/o orders
  ```
- **Cardinality**: know 1:1, 1:N, N:M. Joining on a non-unique key multiplies rows (**fan-out**).
- `USING(col)` merges the join column; `ON` is more explicit.
- Join keys with NULL never match.
- Non-equi joins (`a.start <= b.ts AND b.ts < a.end`) are used for ranges/SCD2 lookups.

## Pitfalls
1. Duplicate rows after join → check uniqueness of keys on both sides (`GROUP BY key HAVING COUNT(*)>1`).
2. Aggregating after fan-out → pre-aggregate in CTEs.
3. Many-to-many joins on dates without bounds explode.
4. In distributed engines, joins on skewed keys cause hot partitions; broadcast small tables.

## Algorithms (performance talk)
Nested loop (small/indexed), hash join (large unsorted, equality), merge join (sorted inputs). Know that `EXPLAIN` reveals which.

---
## Practice Questions
<!-- PRACTICE:START topics=joins,joins+agg -->
### j01 · Employees with department name  _(Level 2)_
List employee name and dept_name. Include all employees.

Answer in `answers/j01.sql` → `python3 practice.py check j01`

### j02 · Departments with no employees  _(Level 2)_
Return dept_name for departments that have no employees (LEFT JOIN anti-join).

Answer in `answers/j02.sql` → `python3 practice.py check j02`

### j03 · Customers who never ordered  _(Level 2)_
Return customer_id of customers with zero orders. Do it with NOT EXISTS.

Answer in `answers/j03.sql` → `python3 practice.py check j03`

### j04 · Employee and manager  _(Level 2)_
Self join: employee name and their manager's name (manager_name NULL if none).

Answer in `answers/j04.sql` → `python3 practice.py check j04`

### j05 · Revenue per category (completed orders)  _(Level 2)_
Revenue = SUM(quantity*unit_price) per product category for completed orders. Columns: category, revenue (rounded to 2).

Answer in `answers/j05.sql` → `python3 practice.py check j05`

### j08 · Cross join calendar x category  _(Level 2)_
Pitfall: every (category, month) combination for 2024-01..2024-03 with order count (0 if none), using orders of any status. Columns: category, month, orders (distinct order count).

Answer in `answers/j08.sql` → `python3 practice.py check j08`

### j09 · Employee count per department incl. empty  _(Level 2)_
Every department with its employee count (0 if none). Columns: dept_name, emp_count.

Answer in `answers/j09.sql` → `python3 practice.py check j09`

<!-- PRACTICE:END -->

### Conceptual
1. LEFT JOIN with a condition on the right table in WHERE – what happens?
2. Explain semi-join vs anti-join and give two ways to write each.
3. How do you detect and fix a many-to-many join explosion?
4. Describe hash join vs merge join vs nested loop.
