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

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Self join
Joining a table to itself with two aliases to relate rows of the same entity (employee -> manager, product pairs). Each alias is treated as a separate table. Two hops (manager's manager) = join twice.

### ON vs WHERE in outer joins
In a `LEFT JOIN`, the `ON` clause decides **which right rows match**; `WHERE` runs **after** the join and removes rows. Putting `WHERE right.col = 'x'` deletes the NULL-extended rows and silently turns the LEFT JOIN into an INNER JOIN. Filters on the right table belong in `ON`.

### Pair generation (`a.id < b.id`)
To list unordered pairs (customers who share products, double bookings) join a table to itself and require `a.id < b.id`. This removes self-pairs and the mirrored duplicate (A,B) vs (B,A). Cost is O(n^2) per group, so pre-filter and aggregate first.

### Join cardinality
1:1, 1:N, N:M. A join between two N-side tables creates a many-to-many explosion. Before joining, prove one side is unique on the join key (`GROUP BY key HAVING COUNT(*)>1` returns nothing).

### Physical join algorithms (senior)
**Nested loop** (small input, indexed lookup), **hash join** (build a hash table on the smaller side), **sort-merge join** (both sides sorted on key; scales to two huge tables), **broadcast join** (copy the small table to every worker, no shuffle). **Data skew** = one key holding most rows, making one worker do most of the work; fixed by salting the key, broadcasting, or isolating the hot key.

### Anti-join
Rows in A with **no match** in B. Three spellings: `LEFT JOIN b ... WHERE b.key IS NULL`, `NOT EXISTS (SELECT 1 FROM b WHERE b.key = a.key)`, and `NOT IN` (avoid: breaks on NULLs). Example: customers with no orders = `FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL`.

### Filter in ON vs WHERE (outer joins)
For a LEFT JOIN, a condition in `ON` decides **which right rows match** (unmatched left rows survive with NULLs); a condition on the right table in `WHERE` runs **after** the join and removes the NULL rows, silently turning the LEFT JOIN into an INNER JOIN. Example: `LEFT JOIN orders o ON o.customer_id=c.id AND o.status='completed'` keeps customers with no completed orders; moving the status test to WHERE drops them.

### CROSS JOIN and the Cartesian product
Every row of A paired with every row of B (n x m rows). Useful on purpose to build a grid (all customers x all months) that is then LEFT JOINed to facts so missing combinations show as 0. An accidental one (missing join condition) is a classic cause of exploding row counts.

### Self-join for pairs (market-basket / co-occurrence)
Join a table to itself on the same group key (`a.order_id = b.order_id`) with `a.product_id < b.product_id` to list each unordered pair **once** (`<>` would give both (A,B) and (B,A) and `=` would pair an item with itself). Counting pairs per order gives **support** (how often two products appear together). **Lift** = support(A,B) / (support(A) x support(B)); lift > 1 means they are bought together more than chance.

### Set similarity (Jaccard)
Similarity of two sets = size of intersection / size of union. For customers A and B, `COUNT(shared products) / (COUNT(A) + COUNT(B) - shared)`. Computed with a self-join on product_id grouped by the customer pair. Same idea powers "people you may know" (count **mutual friends** = shared neighbours).


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `AQE` | Adaptive Query Execution | Spark feature that re-plans at runtime (skew joins, partition coalescing). Example: Spark splits one huge skewed partition at runtime so a join does not stall. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `EXISTS` | SQL keyword/function | TRUE if the subquery returns at least one row (short-circuits). Example: WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) = customers without orders. |
| `HAVING` | SQL keyword/function | Filters groups after aggregation (WHERE filters rows before). Example: GROUP BY customer_id HAVING COUNT(*) > 3. |
| `UNION` | SQL keyword/function | Set operator: append results; UNION removes duplicates, UNION ALL keeps them. Example: UNION removes duplicates; UNION ALL keeps them (faster). |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `STRFTIME` | SQL keyword/function | SQLite date formatter: STRFTIME('%Y-%m', d) -> 'YYYY-MM'; '%w' = weekday 0 (Sun)-6. Example: STRFTIME('%Y-%m', order_date) -> '2024-03'. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `LIMIT` | SQL keyword/function | Returns only the first n rows (TOP / FETCH FIRST in other engines). Example: ORDER BY revenue DESC LIMIT 3 = top 3. |
| `LIKE` | SQL keyword/function | Pattern match: % = any characters, _ = one character. Example: name LIKE 'A%' = starts with A; '%son' = ends with son. |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
| `ROUND` | SQL keyword/function | Rounds a number to n decimals. Example: ROUND(3.14159, 2) = 3.14. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=joins,joins+agg -->
### jn01 · Orders with customer names  _(Level 1)_
First 10 orders by order_id with the customer name. Columns: order_id, name.

Answer in `answers/jn01.sql` → `python3 practice.py check jn01`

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

### jn02 · Ordered in Jan but not in Feb  _(Level 2)_
Customers who placed an order in 2024-01 but none in 2024-02 (anti-join). Column: customer_id.

Answer in `answers/jn02.sql` → `python3 practice.py check jn02`

### jn03 · Top 3 customers with country  _(Level 3)_
Top 3 customers by completed revenue with their country. Columns: customer_id, country, revenue (round 2), highest first.

Answer in `answers/jn03.sql` → `python3 practice.py check jn03`

### jn04 · Category explorers  _(Level 3)_
Customers who bought from at least 5 distinct product categories (any order status). Columns: customer_id, categories.

Answer in `answers/jn04.sql` → `python3 practice.py check jn04`

### jn05 · Two levels below the CEO  _(Level 4)_
Employees whose manager's manager is Asha (emp_id=1) - a double self join. Column: name.

Answer in `answers/jn05.sql` → `python3 practice.py check jn05`

### jn06 · LEFT JOIN with filter in ON  _(Level 4)_
For customers 1..5, count their RETURNED orders, showing 0 when none (the status filter must go in ON, not WHERE). Columns: customer_id, returned_orders.

Answer in `answers/jn06.sql` → `python3 practice.py check jn06`

### jn07 · Customers with similar baskets  _(Level 5)_
Pairs of customers (a<b) from the same country who have both bought at least 8 of the same distinct products. Columns: a, b, shared.

Answer in `answers/jn07.sql` → `python3 practice.py check jn07`

<!-- PRACTICE:END -->

### Conceptual
1. LEFT JOIN with a condition on the right table in WHERE – what happens?
2. Explain semi-join vs anti-join and give two ways to write each.
3. How do you detect and fix a many-to-many join explosion?
4. Describe hash join vs merge join vs nested loop.

<!-- QA:START -->
## Interview Q&A

**[Basic] INNER vs LEFT vs FULL OUTER vs CROSS join?**  
INNER: matches only; LEFT: all left rows + matches; FULL: all rows from both; CROSS: cartesian product (use for date spines / combinations).

**[Basic] Why does a WHERE filter on the right table turn a LEFT JOIN into an inner join?**  
NULL-extended rows fail the predicate. Put the right-table filter in the ON clause (or use IS NULL deliberately for anti-joins).

**[Intermediate] Anti-join options and their trade-offs?**  
NOT EXISTS (NULL-safe, usually best), LEFT JOIN ... IS NULL (readable), NOT IN (NULL trap). Optimisers treat the first two as anti-joins.

**[Senior] Explain broadcast, shuffle-hash and sort-merge joins and when each wins.**  
Broadcast: small table copied to all nodes, no shuffle. Shuffle-hash: both sides repartitioned by key, build hash on the smaller. Sort-merge: both sorted, scalable for two large tables. Skewed keys break the latter two: salt hot keys, or broadcast/isolate them.

**[Senior] A join between two big tables is slow. Steps?**  
Check explain plan and row estimates, filter and project before the join, co-locate/bucket by the join key, fix skew (salting, AQE skew hints), remove duplicates on the build side, and verify join keys have the same type (implicit casts kill index/partition pruning).
<!-- QA:END -->
