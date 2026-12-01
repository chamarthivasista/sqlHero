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

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Sargable predicate
**Search-ARGument-ABLE**: a filter the engine can answer with an index seek or partition prune instead of reading every row.
The rule: the indexed/partitioned column must stand **alone** on one side of the comparison.
| Not sargable (scan) | Sargable rewrite |
|---|---|
| `WHERE DATE(order_date) = '2024-05-01'` | `WHERE order_date >= '2024-05-01' AND order_date < '2024-05-02'` |
| `WHERE strftime('%Y',d) = '2024'` | `WHERE d >= '2024-01-01' AND d < '2025-01-01'` |
| `WHERE name LIKE '%son'` | store a reversed column / use full-text search |
| `WHERE id + 1 = 10` | `WHERE id = 9` |
*Why it matters at 10 years:* on a 5 TB partitioned table this is the difference between reading 1 partition and 1,000.

### Half-open interval  `[start, end)`
Include the start, exclude the end. `BETWEEN` is **closed on both ends**, so `BETWEEN '2024-01-01' AND '2024-01-31'` silently drops every timestamp on Jan 31 after midnight. Half-open ranges chain perfectly (`end` of one bucket = `start` of the next), so nothing is double counted or lost.

### Keyset (seek) pagination
`OFFSET n` makes the database read and throw away `n` rows, so page 10,000 is slow and results shift when rows are inserted. **Keyset pagination** remembers the last key of the previous page: `WHERE order_id > :last_id ORDER BY order_id LIMIT 5`. It is an index seek (constant cost) and stable. For multi-column sort use a tuple compare `(date, id) > (:d, :i)` or the expanded OR form. Requires a **unique, deterministic** sort key.

### Ties and "top N distinct values"
"Top 3 prices" is ambiguous: top 3 **rows** (`LIMIT 3`) or products priced at one of the top 3 **distinct** prices (can return more than 3 rows)? Always ask. The distinct-value form is `WHERE price IN (SELECT DISTINCT price ORDER BY price DESC LIMIT 3)` or `DENSE_RANK() <= 3`.

### Deterministic ordering
`ORDER BY` with ties gives no guarantee which tied row comes first, and it can change between runs. Add a **tiebreaker** (usually the primary key) whenever the order is observable (pagination, `LIMIT`, "first/latest" logic).


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `DENSE_RANK` | SQL keyword/function | Window function: ties share a rank, no gaps (1,1,2). Example: Salaries 90,90,80 -> 1,1,2 (use for Nth highest). |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `HAVING` | SQL keyword/function | Filters groups after aggregation (WHERE filters rows before). Example: GROUP BY customer_id HAVING COUNT(*) > 3. |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `STRFTIME` | SQL keyword/function | SQLite date formatter: STRFTIME('%Y-%m', d) -> 'YYYY-MM'; '%w' = weekday 0 (Sun)-6. Example: STRFTIME('%Y-%m', order_date) -> '2024-03'. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `LIMIT` | SQL keyword/function | Returns only the first n rows (TOP / FETCH FIRST in other engines). Example: ORDER BY revenue DESC LIMIT 3 = top 3. |
| `LIKE` | SQL keyword/function | Pattern match: % = any characters, _ = one character. Example: name LIKE 'A%' = starts with A; '%son' = ends with son. |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
<!-- GLOSSARY:END -->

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

### sf01 · Q1 non-cancelled orders  _(Level 1)_
Return order_id and order_date of orders placed in Q1 2024 (Jan-Mar) whose status is not 'cancelled', newest first (tie: order_id ascending).

Answer in `answers/sf01.sql` → `python3 practice.py check sf01`

### sf02 · Distinct countries of enterprise customers  _(Level 2)_
How many distinct countries do enterprise-segment customers come from? Column: n_countries.

Answer in `answers/sf02.sql` → `python3 practice.py check sf02`

### sf03 · Keyset pagination  _(Level 3)_
Pagination without OFFSET: return the next 5 orders (order_id, customer_id) after order_id 20, ordered by order_id.

Answer in `answers/sf03.sql` → `python3 practice.py check sf03`

### sf04 · Top 3 distinct prices incl. ties  _(Level 3)_
Products whose price is among the 3 highest DISTINCT prices (ties included). Columns: name, price.

Answer in `answers/sf04.sql` → `python3 practice.py check sf04`

### sf05 · Weekend bulk orders  _(Level 4)_
order_ids placed on a Saturday or Sunday that have at least 3 line items. Column: order_id.

Answer in `answers/sf05.sql` → `python3 practice.py check sf05`

<!-- PRACTICE:END -->

### Conceptual
1. What is the logical order of SQL clause execution?
2. Difference between `WHERE` and `HAVING`?
3. Why is `BETWEEN` dangerous on timestamp columns?
4. How do you get Top-N rows deterministically?

<!-- QA:START -->
## Interview Q&A

**[Basic] Logical order of execution of a SELECT?**  
FROM/JOIN -> WHERE -> GROUP BY -> HAVING -> window functions -> SELECT -> DISTINCT -> ORDER BY -> LIMIT. This is why a SELECT alias works in ORDER BY but not in WHERE, and why window functions cannot be filtered in WHERE.

**[Basic] WHERE vs HAVING?**  
WHERE filters rows before grouping (can use indexes, cannot use aggregates). HAVING filters groups after aggregation. Push every non-aggregate predicate into WHERE for speed.

**[Intermediate] Why is OFFSET pagination slow, and what is the alternative?**  
OFFSET n scans and discards n rows, so page 10,000 is O(n). Keyset (seek) pagination: WHERE (sort_key, id) > (:last_key, :last_id) ORDER BY sort_key, id LIMIT k uses an index seek and has stable results under inserts.

**[Intermediate] Is SELECT * acceptable in production pipelines?**  
No: it breaks on schema drift, defeats columnar pruning (Parquet/BigQuery bill by columns read) and blocks covering-index usage. Name the columns.

**[Senior] What makes a predicate sargable? Give a rewrite.**  
The indexed column must be bare on one side. WHERE DATE(ts)='2024-05-01' (or YEAR(ts)=2024) forces a scan; rewrite as ts >= '2024-05-01' AND ts < '2024-05-02'. Same for LIKE '%x' (leading wildcard) and implicit type casts.
<!-- QA:END -->
