# SQL Data Engineer Interview Prep

## 🦸 SQL Hero website (recommended)
```bash
python3 serve.py        # rebuilds seed data + opens http://localhost:8000
```
Topic tabs with explanations, practice questions with a SQL console (Run / Validate / Show answer), ER diagram of table relations, and a free Playground. SQLite runs in your browser (sql.js); **tables are re-created and data reloaded on every page load** (↺ Reset DB button too). Progress and drafts are saved in the browser. **Question bank: 171 SQL questions** (Easy → Expert in every topic; Amazon/Google/Meta/Uber/Netflix/Airbnb-style scenarios; CDC/late-data/reconciliation pipeline problems), **~100 written Q&A**, and 4 timed **Mock interview** rounds (screening → staff / 1 Cr bar). Extra questions live in `questions_extra.py` / `questions_extra2.py`, Q&A in `qa.py`; run `python3 build_topics.py` to refresh topic files. After editing `questions.py`, `topics/*.md` or `setup_db.py`, restart `serve.py`.

## CLI practice (alternative, zero installs – Python + SQLite)
```bash
python3 setup_db.py              # (re)build practice.db with synthetic data
python3 practice.py schema       # see tables
python3 practice.py list         # 50 questions, 5 levels
python3 practice.py next         # next unsolved question
# write your answer in answers/<id>.sql, then:
python3 practice.py check b01    # ✅/❌ vs reference result
python3 practice.py solution b01 # reveal after trying
python3 practice.py run "select * from employees limit 5"
```
Tip: `sqlite3 practice.db` (if installed) or DBeaver/VS Code SQLite extension for interactive work.
Dialect notes: SQLite is used for portability. In interviews expect Postgres/Snowflake/BigQuery/Spark — see `dialects.md`.

## Study by topic (`topics/`)
Each file = detailed explanation on top, practice questions at the bottom (auto-filled from `questions.py`; re-run `python3 build_topics.py` after editing questions).
01 select/filter · 02 aggregation · 03 NULLs/CASE · 04 strings/dates · 05 joins · 06 subqueries/set ops · 07 window functions · 08 CTEs/recursive · 09 dedup/data quality · 10 sessionization/funnels · 11 gaps-islands/overlaps · 12 pivot/cohorts · 13 dimensional modeling/SCD · 14 analytics patterns · 15 classics · 16 performance/architecture · 17 DDL/DML/MERGE.

## 4-Week Plan (≈1–1.5 h/day)
| Week | Level | Topics | Question IDs | Goal |
|---|---|---|---|---|
| 1 | 1–2 | SELECT/WHERE, GROUP BY/HAVING, NULLs, CASE, dates/strings, all JOINs, anti-join, self-join, subqueries, set ops | b01–b09, j01–j08 | Write these in <5 min each, no looking up syntax |
| 2 | 3 | Window functions (ROW_NUMBER/RANK/DENSE_RANK, LAG/LEAD, running totals, frames, NTILE), CTEs, top-N per group, median | w01–w10 | Explain frame clauses & rank differences verbally |
| 3 | 4 | Dedup, sessionization, funnels, gaps & islands, overlaps, pivots, retention, SCD2 | d01–d11 | Recognise the pattern within 1 minute |
| 4 | 5 + mock | Recursive CTEs, date spines, forward-fill, cohorts, Pareto, market basket, classics; then timed mocks + theory | a01–a12 | 3 mocks of 45 min (2–3 questions each) |

Daily routine: 1) read prompt, state grain & expected columns out loud, 2) write the query, 3) `check`, 4) compare to `solution`, 5) note mistakes in `notes.md`, 6) re-do failed ones after 3 days (spaced repetition).

## Interview checklist (say these out loud)
- Clarify **grain** (one row per what?), NULL handling, ties, duplicates, time zones, inclusive/exclusive ranges.
- Join explosion: aggregate before joining, or `COUNT(DISTINCT)`.
- `WHERE` vs `HAVING`; filter on right table of LEFT JOIN belongs in `ON`.
- `NOT IN` + NULL trap → prefer `NOT EXISTS`.
- `ROW_NUMBER` vs `RANK` vs `DENSE_RANK`; default frame with `ORDER BY` is `RANGE ... CURRENT ROW` (affects ties).
- Idempotent/incremental loads: `MERGE`/upsert, watermark, dedup keys, late-arriving data.

## Theory topics to cover (data-engineering flavour)
1. Normalization vs dimensional modelling (star/snowflake, facts/dims, grain, surrogate keys)
2. SCD types 1/2/3, how to implement SCD2 with MERGE
3. Indexes, query plans (`EXPLAIN`), partitioning, clustering, predicate pushdown, skew
4. OLTP vs OLAP, columnar storage, ACID, isolation levels
5. Incremental models, CDC, idempotency, data quality tests (nulls, uniqueness, referential)
6. Performance: avoid `SELECT *`, sargable predicates, avoid functions on indexed columns, broadcast joins, approximate distinct

## Scoring
`python3 practice.py list` shows ✓ for solved. Target: 100% L1–2, ≥90% L3–4, ≥70% L5 solved unaided before interviews.

## Extend it
Add your own questions in `questions.py` using `q(id, level, topic, title, prompt, solution, ordered)`.
Create extra data in `setup_db.py`. Good next steps: practice the same problems on Postgres (Docker `postgres:16`) or DuckDB (`pip install duckdb`).
