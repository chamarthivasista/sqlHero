# 03 · NULLs & CASE

## Three-valued logic
Comparisons with NULL yield **UNKNOWN**, not TRUE/FALSE. `WHERE` keeps only TRUE.

| Expression | Result |
|---|---|
| `NULL = NULL` | UNKNOWN (use `IS NULL`) |
| `NULL AND FALSE` | FALSE |
| `NULL OR TRUE` | TRUE |
| `x NOT IN (1, NULL)` | UNKNOWN for every row → returns **nothing** |

## Handy functions
```sql
COALESCE(a, b, 'default')     -- first non-null
NULLIF(a, 0)                  -- returns NULL if a = 0 (safe division)
IFNULL / NVL / ISNULL         -- vendor variants of 2-arg COALESCE
a IS DISTINCT FROM b          -- null-safe inequality (PG/Snowflake/BigQuery)
```
- Aggregates ignore NULLs (except `COUNT(*)`).
- `ORDER BY` puts NULLs first or last depending on engine; control with `NULLS FIRST/LAST`.
- Joins: `NULL` never equals `NULL`, so NULL keys never match.

## CASE
```sql
CASE WHEN salary >= 150000 THEN 'high'
     WHEN salary >= 100000 THEN 'mid'
     ELSE 'low' END
```
- Evaluated top-down; first match wins → order conditions from most to least specific.
- Without `ELSE` unmatched rows become NULL.
- Use it inside aggregates for pivots, inside `ORDER BY` for custom ordering, and in `UPDATE`.

## Pitfalls
1. `NOT IN (subquery)` with a NULL in the subquery returns no rows → use `NOT EXISTS`.
2. `WHERE col <> 'x'` excludes NULL rows; add `OR col IS NULL` if needed.
3. Empty-string vs NULL are different; clean data first.

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Three-valued logic (TRUE / FALSE / UNKNOWN)
A comparison with NULL is **UNKNOWN**, not false. `WHERE` keeps only rows that evaluate to TRUE, so UNKNOWN rows vanish. `NULL = NULL` -> UNKNOWN; `NOT UNKNOWN` -> UNKNOWN. That is why you must write `IS NULL`.

### The NOT IN trap
`x NOT IN (1, 2, NULL)` expands to `x<>1 AND x<>2 AND x<>NULL` - the last term is UNKNOWN, so the whole thing is never TRUE and **zero rows** come back. Real-world cause: a nullable `manager_id` column. Use `NOT EXISTS` (NULL-safe) or filter `WHERE col IS NOT NULL` inside the subquery.

### Anti-join / semi-join
**Semi-join**: keep left rows that *have* a match (`EXISTS`, `IN`). **Anti-join**: keep left rows that have *no* match (`NOT EXISTS`, `LEFT JOIN ... WHERE right.key IS NULL`). Neither multiplies rows, unlike a normal join.

### COALESCE, NULLIF, IFNULL
`COALESCE(a,b,c)` = first non-NULL. `NULLIF(a,b)` = NULL when equal (turns sentinel `''`/`0` into NULL). Aggregates (`SUM`, `AVG`, `COUNT(col)`) **ignore** NULLs - `AVG` divides by the non-NULL count, which changes the metric if NULL really means 0.

### Custom ordering with CASE
`ORDER BY CASE status WHEN 'completed' THEN 1 WHEN 'returned' THEN 2 ELSE 3 END` gives business order instead of alphabetical; also used to push NULLs first/last portably.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `COALESCE` | SQL keyword/function | Returns the first non-NULL argument. Example: COALESCE(discount, 0) turns NULL into 0. |
| `NULLIF` | SQL keyword/function | Returns NULL when both arguments are equal (guards divide-by-zero). Example: revenue / NULLIF(orders, 0) -> NULL instead of an error when orders = 0. |
| `EXISTS` | SQL keyword/function | TRUE if the subquery returns at least one row (short-circuits). Example: WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) = customers without orders. |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `CASE` | SQL keyword/function | Conditional expression: CASE WHEN cond THEN a ELSE b END. Example: CASE WHEN amount >= 1000 THEN 'big' ELSE 'small' END. |
| `ROUND` | SQL keyword/function | Rounds a number to n decimals. Example: ROUND(3.14159, 2) = 3.14. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=null handling,case -->
### b05 · Employees with no manager  _(Level 1)_
Return names of employees whose manager_id is NULL.

Answer in `answers/b05.sql` → `python3 practice.py check b05`

### b06 · Active subscriptions  _(Level 1)_
Return sub_id and an end_label (COALESCE(end_date,'open')) for subscriptions still active (end_date IS NULL).

Answer in `answers/b06.sql` → `python3 practice.py check b06`

### b09 · Salary bands  _(Level 1)_
Label each employee: 'high' (>=150000), 'mid' (100000-149999), else 'low'. Columns: name, band.

Answer in `answers/b09.sql` → `python3 practice.py check b09`

### b12 · COUNT(*) vs COUNT(col)  _(Level 1)_
One row: total_emps = COUNT(*), with_manager = COUNT(manager_id), avg_manager_id = AVG(manager_id) rounded to 2.

Answer in `answers/b12.sql` → `python3 practice.py check b12`

### nu01 · Manager or 'No manager'  _(Level 1)_
Employee name with their manager's name, or the text 'No manager' when there is none. Columns: name, manager.

Answer in `answers/nu01.sql` → `python3 practice.py check nu01`

### nu02 · Safe ratio  _(Level 2)_
Per department: avg salary (round 2) and max/min salary ratio (round 2) written so a zero minimum cannot cause a division error (NULLIF). Columns: dept_id, avg_salary, max_min_ratio.

Answer in `answers/nu02.sql` → `python3 practice.py check nu02`

### nu03 · Leaf employees (NOT IN trap)  _(Level 3)_
Employees who manage nobody. manager_id contains NULLs, so a naive NOT IN returns nothing - use NOT EXISTS. Column: emp_id.

Answer in `answers/nu03.sql` → `python3 practice.py check nu03`

### nu04 · Custom sort order with CASE  _(Level 3)_
Order counts per status, listed in the order completed, returned, cancelled. Columns: status, n.

Answer in `answers/nu04.sql` → `python3 practice.py check nu04`

### nu05 · Segment share per country  _(Level 3)_
Percentage of each country's customers that are enterprise, rounded 2. Columns: country, enterprise_pct.

Answer in `answers/nu05.sql` → `python3 practice.py check nu05`

<!-- PRACTICE:END -->

### Conceptual
1. Why does `NOT IN` misbehave with NULLs?
2. Difference between `COALESCE` and `NULLIF`?
3. What does `AVG(col)` do with NULLs and how can that bias metrics?

<!-- QA:START -->
## Interview Q&A

**[Basic] How does NULL behave in comparisons?**  
NULL = NULL is UNKNOWN, not TRUE; use IS NULL / IS NOT NULL. Three-valued logic: TRUE AND UNKNOWN = UNKNOWN, and WHERE keeps only TRUE.

**[Basic] COALESCE vs NULLIF?**  
COALESCE returns the first non-NULL argument (defaults). NULLIF(a,b) returns NULL when a=b (turn 0 or '' into NULL, avoid divide-by-zero).

**[Intermediate] Why can NOT IN return no rows?**  
If the subquery returns a single NULL, x NOT IN (...) evaluates to UNKNOWN for every row. Use NOT EXISTS or filter NULLs out of the subquery.

**[Intermediate] Do aggregates ignore NULLs? What does AVG do with them?**  
SUM/AVG/MIN/MAX/COUNT(col) ignore NULLs, so AVG divides by the non-NULL count. If NULL means zero, COALESCE first - this is a classic metric-definition bug.

**[Senior] How do you treat NULLs in joins and in data contracts?**  
NULL keys never match with =, so rows silently drop in inner joins; use IS NOT DISTINCT FROM where available or COALESCE with a sentinel. Define NOT NULL, defaults and 'unknown' members in the contract/dimension rather than patching in every query.
<!-- QA:END -->
