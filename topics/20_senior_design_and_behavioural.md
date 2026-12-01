# 20 · Senior / Staff Design & Behavioural Round (written)

## What a 50 LPA – 1 Cr (10 yrs) loop looks like
| Round | Focus | Time |
|---|---|---|
| Screening | 3–4 SQL problems (joins, windows, dedup) | 45–60 min |
| SQL deep-dive | Scenario SQL: sessions, retention, SCD2, reconciliation + optimisation | 60 min |
| Data modelling | Design a star schema / data vault for a domain, justify grain | 60 min |
| Pipeline / system design | Batch + streaming architecture, idempotency, backfills, cost | 60 min |
| Behavioural / leadership | Incidents, trade-offs, mentoring, stakeholder management | 45 min |

## How to answer design questions (framework)
1. **Clarify**: volume, latency, consumers, SLAs, PII, budget.
2. **Model**: grain, keys, facts/dimensions, history (SCD).
3. **Architect**: ingest → store → transform → serve; batch vs streaming.
4. **Reliability**: idempotency, retries, late data, backfills, schema evolution, data quality.
5. **Operate**: monitoring, lineage, cost, ownership.
6. **Trade-offs**: say what you would *not* build and why.

## Senior signals interviewers listen for
- You ask about **grain** and **definitions** before writing code.
- You mention **failure modes** (duplicates, skew, late data) unprompted.
- You quantify (rows/day, cost, latency) and talk in **trade-offs**, not absolutes.

<!-- GLOSSARY:START -->
## Terminology for Hard & Expert questions

### Grain, keys and contracts
**Grain** = what one row means; **keys** = how rows are uniquely identified; a **data contract** is an agreed, versioned schema + semantics + SLAs between producer and consumers, enforced by tests.

### Batch vs streaming, lambda vs kappa
**Batch** processes bounded data on a schedule; **streaming** processes unbounded data continuously. **Lambda** = separate batch and speed layers; **Kappa** = one streaming engine, replay the log for reprocessing.

### Exactly-once, idempotency, watermark
See topic 17. A **watermark** says "all events with time <= T have arrived"; windows close once the watermark passes, and later events are dropped or routed to a **late-data** path.

### Lineage, catalog, observability
**Lineage** = which upstream sources/transformations produce a dataset (impact analysis). **Catalog** = searchable metadata/ownership. **Observability** = freshness, volume, schema and distribution monitoring with alerting.

### Governance and PII
Classify sensitive columns, **pseudonymise/tokenise**, restrict access (RBAC, row/column-level security), honour **right-to-erasure** (GDPR) through key-based deletes and partition rewrites.

### Cost and performance levers
Partition/column pruning, incremental models, materialised aggregates, right-sizing compute with auto-suspend, avoiding repeated full scans, file compaction (small-files problem).

### STAR answer format (behavioural)
**S**ituation, **T**ask, **A**ction, **R**esult - quantify the result (hours saved, $ cost, % latency) and name what you would do differently.


### Abbreviations & keywords used in this topic
| Term | Stands for | Meaning |
|---|---|---|
| `SCD2` | Slowly Changing Dimension Type 2 | A new row per change with valid_from / valid_to / is_current - keeps full history. Example: (cust 1, Pune, 2023-01-01, 2023-06-30, 0), (cust 1, Delhi, 2023-07-01, 9999-12-31, 1). |
| `DAU` | Daily Active Users | Distinct users with activity on a day. Example: COUNT(DISTINCT user_id) for one event_date. |
| `PII` | Personally Identifiable Information | Data identifying a person; needs masking and access control. Example: Email, phone, address -> hash or mask in analytics tables. |
| `GDPR` | General Data Protection Regulation | EU privacy law incl. the right to erasure. Example: On an erasure request delete or anonymise that user's rows everywhere. |
| `BI` | Business Intelligence | Dashboards and reporting tools reading the warehouse. Example: Tableau / Power BI / Looker dashboard reading a gold table. |
| `LEAD` | SQL keyword/function | Window function: value from the next row in the partition. Example: LEAD(event_time) OVER (PARTITION BY user_id ORDER BY event_time) = next event. |
| `PARTITION` | SQL keyword/function | PARTITION BY restarts a window calculation for each group without collapsing rows. Example: PARTITION BY region -> running total restarts in every region. |
| `ROWS` | SQL keyword/function | Frame unit counting physical rows (ROWS BETWEEN 2 PRECEDING AND CURRENT ROW). Example: AVG(x) OVER (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) = 3-row moving average. |
| `UNBOUNDED` | SQL keyword/function | UNBOUNDED PRECEDING = from the first row of the partition. Example: SUM(x) OVER (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) = running total. |
| `BETWEEN` | SQL keyword/function | Inclusive range test (both ends included) - avoid for timestamps. Example: x BETWEEN 1 AND 3 means 1, 2 and 3 (inclusive). |
<!-- GLOSSARY:END -->

---
## Practice Questions
<!-- PRACTICE:START topics=__none__ -->
_No runnable SQL exercises here; see the conceptual questions below._

<!-- PRACTICE:END -->

<!-- QA:START -->
## Interview Q&A

**[Senior] Design a clickstream analytics platform (1B events/day).**  
Collect -> Kafka -> stream processor (validation, enrichment, dedup by event_id with watermark) -> lake (Parquet/Iceberg partitioned by event_date) -> warehouse marts (sessions, funnels, DAU) with incremental models; serve BI from aggregates, raw for ad-hoc. Discuss PII, late data, cost, backfills.

**[Senior] Design a slowly changing customer dimension with GDPR delete.**  
SCD2 for analytics, tokenised/pseudonymised PII in a separate vault table, delete-by-key propagates via tombstones, retention rules, and rewrite of history partitions where required (Delta/Iceberg delete + vacuum).

**[Senior] How do you make a 6-hour pipeline run in 1 hour?**  
Profile stages first; prune partitions/columns, push filters, switch to incremental models, fix skew, parallelise independent tasks, right-size/cluster compute, cache/reuse intermediate tables and remove unneeded sorts/DISTINCTs.

**[Senior] Explain exactly-once, idempotency and watermarking to a junior.**  
Failures cause retries, so each write must be safe to repeat (idempotent) - then at-least-once delivery looks exactly-once. A watermark says 'events older than T are complete', letting streams close windows and drop/route late data.

**[Senior] Behavioural: tell me about a production data incident you owned.**  
Structure: impact -> detection -> mitigation -> root cause -> prevention (tests, alerts, runbook). Quantify (rows, dollars, hours) and own the follow-up actions.

**[Senior] How do you lead data modelling for a new domain?**  
Start from business questions and grain, agree on keys and metric definitions with stakeholders, prototype the star schema, define SLAs/owners/contracts, iterate with consumers, and document in a catalog.
<!-- QA:END -->
