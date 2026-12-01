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

---
## Practice Questions
<!-- PRACTICE:START topics=interview classic -->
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
