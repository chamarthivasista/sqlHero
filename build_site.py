#!/usr/bin/env python3
"""Generates site/seed.sql (schema + data) and site/data.json (topics, questions, schema).

The browser executes seed.sql on every page load, so tables are re-created and re-loaded fresh each time.
Run automatically by serve.py; run manually after editing questions.py / topics/*.md / setup_db.py.
"""
import json
import re
import sqlite3
from pathlib import Path

import setup_db
from questions import Q

ROOT = Path(__file__).parent
SITE = ROOT / "site"

RELATIONS = [  # (from_table, from_col, to_table, to_col)
    ("employees", "dept_id", "departments", "dept_id"),
    ("employees", "manager_id", "employees", "emp_id"),
    ("orders", "customer_id", "customers", "customer_id"),
    ("order_items", "order_id", "orders", "order_id"),
    ("order_items", "product_id", "products", "product_id"),
    ("events", "user_id", "customers", "customer_id"),
    ("subscriptions", "customer_id", "customers", "customer_id"),
    ("customer_dim", "customer_id", "customers", "customer_id"),
    ("logins", "user_id", "customers", "customer_id"),
]
DESCRIPTIONS = {
    "departments": "Company departments (HR has no employees on purpose).",
    "employees": "Employees with salary and a self-referencing manager_id (org chart).",
    "customers": "Customers with country/segment; customers 55-60 never order.",
    "products": "Products in 6 categories.",
    "orders": "Order headers for 2024; status = completed/returned/cancelled.",
    "order_items": "Order lines (grain: order x product).",
    "events": "Clickstream: view/add_to_cart/checkout/purchase (sessionization, funnels).",
    "subscriptions": "Subscription periods; NULL end_date = active; has gaps and overlaps.",
    "stock_prices": "Weekday closing prices for tickers AAA and BBB.",
    "raw_users": "Messy users with duplicate emails (dedup practice).",
    "customer_dim": "SCD Type 2 dimension (valid_from/valid_to/is_current).",
    "logins": "Login dates per user (streaks / gaps and islands).",
}


def main():
    setup_db.build()
    con = sqlite3.connect(setup_db.DB)
    (SITE / "seed.sql").write_text("\n".join(con.iterdump()))

    schema = []
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY 1"):
        cols = [dict(name=r[1], type=r[2], pk=bool(r[5])) for r in con.execute(f"PRAGMA table_info({t})")]
        n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        schema.append(dict(name=t, columns=cols, rows=n, description=DESCRIPTIONS.get(t, "")))

    topics = []
    for f in sorted((ROOT / "topics").glob("*.md")):
        text = f.read_text()
        title = text.splitlines()[0].lstrip("# ").strip()
        m = re.search(r"<!-- PRACTICE:START topics=([^>]*?) -->.*?<!-- PRACTICE:END -->", text, re.S)
        keys = [k.strip() for k in m.group(1).split(",")]
        theory = text[:m.start()].split("\n---\n## Practice Questions")[0]
        theory = theory.split("\n", 1)[1].strip()
        extra = text[m.end():].strip()
        qids = [x["id"] for x in sorted(Q, key=lambda x: (x["level"], x["id"])) if x["topic"] in keys]
        topics.append(dict(id=f.stem, title=title, theory=theory, extra=extra, questions=qids))

    questions = {x["id"]: x for x in Q}
    (SITE / "data.json").write_text(json.dumps(dict(topics=topics, questions=questions, schema=schema,
                                                    relations=RELATIONS), indent=1))
    print(f"site built: {len(topics)} topics, {len(Q)} questions, {len(schema)} tables")


if __name__ == "__main__":
    main()
