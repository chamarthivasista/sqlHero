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

<!-- PRACTICE:END -->

### Conceptual
1. Why does `NOT IN` misbehave with NULLs?
2. Difference between `COALESCE` and `NULLIF`?
3. What does `AVG(col)` do with NULLs and how can that bias metrics?
