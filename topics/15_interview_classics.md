# 15 · Classic Interview Questions

Short list of questions that appear in nearly every SQL round. Aim to write each in under 5 minutes and explain alternatives.

| Classic | Approaches |
|---|---|
| Nth highest salary | `DENSE_RANK`, `LIMIT/OFFSET` on DISTINCT, correlated subquery count |
| Employees earning more than their manager | self join |
| Duplicate rows / delete duplicates | `GROUP BY HAVING`, `ROW_NUMBER` |
| Customers who bought in every period | `HAVING COUNT(DISTINCT period) = N` |
| Customers with no orders | anti-join (`NOT EXISTS`) |
| Top N per group | window `ROW_NUMBER` |
| Running total / MoM | window |
| Consecutive days | gaps & islands |
| Median | window / percentile |
| Swap values with CASE / transpose | conditional aggregation |

## How to communicate
1. Restate the problem + the **grain** of output.
2. Ask about ties, NULLs, duplicates, inclusivity.
3. Outline: "CTE 1 does X, CTE 2 does Y".
4. Write, then test with an edge case (empty group, tie, NULL).
5. Mention complexity/scale and an alternative.

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Nth highest with ties
`DENSE_RANK() = N` returns the Nth highest **distinct** value (ties share a rank, no gaps) - the correct tool for "2nd highest salary". `RANK` would skip a number after ties; `ROW_NUMBER` ignores ties.

### Consecutive-row problems ("seats")
Find runs of adjacent ids that satisfy a condition. Options: self-join on `id+1`, `LAG/LEAD` checks, or the gaps-and-islands trick (`id - ROW_NUMBER()`). Know all three.

### Latest-record logic
"Customers whose **most recent** order is returned": rank orders per customer newest first and filter `rn = 1 AND status = 'returned'`. Filtering `status='returned'` *before* ranking answers a different question (have they ever returned).

### Share-of-total
`100.0 * part / SUM(part) OVER (PARTITION BY group)` or grouped `MAX(x)/SUM(x)`; always state the denominator.

### Interview technique
Restate -> clarify grain/ties/NULLs -> simple version -> edge-case test -> optimise. Interviewers grade the *process* as much as the result.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `SQL` | Structured Query Language | Declarative language for relational data. Example: SELECT name FROM customers WHERE city='Pune'; |
| `ROW_NUMBER` | SQL keyword/function | Window function: unique 1..n inside each partition by ORDER BY (no ties). Example: ROW_NUMBER() OVER (PARTITION BY email ORDER BY loaded_at DESC) -> 1 = latest row. |
| `RANK` | SQL keyword/function | Window function: ties share a rank and leave gaps (1,1,3). Example: Salaries 90,90,80 -> ranks 1,1,3. |
| `DENSE_RANK` | SQL keyword/function | Window function: ties share a rank, no gaps (1,1,2). Example: Salaries 90,90,80 -> 1,1,2 (use for Nth highest). |
| `LAG` | SQL keyword/function | Window function: value from the previous row in the partition. Example: amount - LAG(amount) OVER (ORDER BY order_date) = change vs previous order. |
| `LEAD` | SQL keyword/function | Window function: value from the next row in the partition. Example: LEAD(event_time) OVER (PARTITION BY user_id ORDER BY event_time) = next event. |
| `OVER` | SQL keyword/function | Starts a window definition: OVER (PARTITION BY .. ORDER BY .. frame). Example: SUM(amount) OVER (PARTITION BY customer_id) keeps every row and adds the customer total. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `HAVING` | SQL keyword/function | Filters groups after aggregation (WHERE filters rows before). Example: GROUP BY customer_id HAVING COUNT(*) > 3. |
| `DISTINCT` | SQL keyword/function | Removes duplicate rows (or duplicate values inside COUNT(DISTINCT x)). Example: COUNT(DISTINCT customer_id) = unique customers. |
| `STRFTIME` | SQL keyword/function | SQLite date formatter: STRFTIME('%Y-%m', d) -> 'YYYY-MM'; '%w' = weekday 0 (Sun)-6. Example: STRFTIME('%Y-%m', order_date) -> '2024-03'. |
| `USING` | SQL keyword/function | Join shortcut when both tables share the column name: JOIN t USING(id). Example: FROM orders JOIN customers USING (customer_id). |
| `LIMIT` | SQL keyword/function | Returns only the first n rows (TOP / FETCH FIRST in other engines). Example: ORDER BY revenue DESC LIMIT 3 = top 3. |
| `CASE` | SQL keyword/function | Conditional expression: CASE WHEN cond THEN a ELSE b END. Example: CASE WHEN amount >= 1000 THEN 'big' ELSE 'small' END. |
| `ROUND` | SQL keyword/function | Rounds a number to n decimals. Example: ROUND(3.14159, 2) = 3.14. |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=interview classic -->
### ic01 · Department with highest average salary  _(Level 2)_
The department id with the highest average salary. Columns: dept_id, avg_salary (round 2).

Answer in `answers/ic01.sql` → `python3 practice.py check ic01`

### ic02 · Top earner of each department  _(Level 3)_
Employees earning the maximum salary in their department (ties included). Columns: name, dept_id, salary.

Answer in `answers/ic02.sql` → `python3 practice.py check ic02`

### ic03 · Returned latest order  _(Level 3)_
Customers whose MOST RECENT order (tie: highest order_id) has status 'returned'. Column: customer_id.

Answer in `answers/ic03.sql` → `python3 practice.py check ic03`

### ic07 · Top earner's payroll share  _(Level 3)_
For each department: the top salary as a percentage of that department's total payroll (round 2). Columns: dept_id, top_share_pct.

Answer in `answers/ic07.sql` → `python3 practice.py check ic07`

### ic04 · Consecutive non-completed orders  _(Level 4)_
Order ids where this order AND the next order_id (id+1) are both not 'completed' (LeetCode 'consecutive seats' style). Column: order_id.

Answer in `answers/ic04.sql` → `python3 practice.py check ic04`

### ic05 · 2nd highest revenue product per category  _(Level 4)_
Second-highest completed-revenue product in every category. Columns: category, product_id, revenue (round 2).

Answer in `answers/ic05.sql` → `python3 practice.py check ic05`

### ic06 · Cumulative new customers  _(Level 4)_
Per month of first order: new customers and the cumulative total. Columns: month, new_customers, cumulative.

Answer in `answers/ic06.sql` → `python3 practice.py check ic06`

### a10 · Employees earning more than their manager  _(Level 5)_
Return employee names who earn more than their manager.

Answer in `answers/a10.sql` → `python3 practice.py check a10`

### a11 · Nth highest salary without window  _(Level 5)_
3rd highest DISTINCT salary using only subqueries/LIMIT-OFFSET. Column: salary.

Answer in `answers/a11.sql` → `python3 practice.py check a11`

### a12 · Customers ordering every month Jan-Mar 2024  _(Level 5)_
Customers with at least one order in each of 2024-01, 2024-02, 2024-03. Column: customer_id.

Answer in `answers/a12.sql` → `python3 practice.py check a12`

<!-- PRACTICE:END -->

### Extra drills (write your own SQL, then check with `python3 practice.py run "..."`)
1. Department with the highest average salary.
2. Employees whose salary is the max in their department (use 3 different ways).
3. Customers whose latest order was `returned`.
4. Products never sold.

<!-- QA:START -->
## Interview Q&A

**[Basic] Second highest salary (no LIMIT/OFFSET)?**  
SELECT MAX(salary) FROM e WHERE salary < (SELECT MAX(salary) FROM e), or DENSE_RANK() = 2 for per-group and tie-safe.

**[Intermediate] Find employees earning more than their manager.**  
Self join e JOIN e m ON e.manager_id = m.emp_id WHERE e.salary > m.salary.

**[Intermediate] Swap values of a column / pair rows (seat swap) in one statement.**  
CASE WHEN id%2=1 THEN id+1 ELSE id-1 END with a guard for the last odd row, or UPDATE ... SET col = CASE ... END (single statement evaluates against the old values).

**[Senior] How do you approach an ambiguous SQL interview problem?**  
Restate grain and expected output, ask about NULLs/ties/duplicates/time zones, write a simple correct version first, test with edge cases (empty groups, ties, NULLs), then discuss performance and alternatives.

**[Senior] How do you validate your own query result?**  
Cross-check totals with an independent query, test on a tiny hand-built dataset, check row counts at each join (no unexpected fan-out), and confirm grain uniqueness with a GROUP BY key HAVING COUNT(*)>1 check.
<!-- QA:END -->
