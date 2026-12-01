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
from qa import QA
from glossary import terms_for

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


MOCKS = [
    dict(id="screen", title="Round 1 · Screening", minutes=45, level="3-5 yrs",
         ids=["sf01", "ag02", "jn02", "sq02", "wf02", "dq02", "ic02"]),
    dict(id="mid", title="Round 2 · SQL deep-dive", minutes=60, level="5-8 yrs",
         ids=["wf04", "ct02", "sd03", "pc02", "rw02", "rw06", "rw15", "ic05"]),
    dict(id="senior", title="Round 3 · Senior onsite", minutes=90, level="8-10 yrs (target 50 LPA)",
         ids=["ss01", "gi02", "sc03", "rw04", "rw12", "pl03", "pl05", "pc05"]),
    dict(id="staff", title="Round 4 · Staff / 1 Cr bar", minutes=90, level="10+ yrs (target 1 Cr)",
         ids=["gi05", "pl04", "pl06", "rw14", "an03", "rw17", "wf07", "ct06"]),
]
LEVELS = {1: "Easy", 2: "Easy+", 3: "Medium", 4: "Hard", 5: "Expert"}
NEW_DESC = {
    "users_ride": "Ride-hailing users (clients 1-10, drivers 11-16); some banned.",
    "trips": "Ride trips with status completed / cancelled_by_driver / cancelled_by_client.",
    "friend_requests": "Social friend requests (accepted_date NULL = pending).",
    "friends": "Symmetric friendship edges (both directions stored).",
    "ads": "Ad campaigns.", "ad_events": "Ad impressions and clicks (some invalid clicks).",
    "titles": "Streaming catalogue with genre.", "watch_history": "Minutes watched per user/title/day.",
    "listings": "Rental listings.", "bookings": "Rental stays; includes deliberate double bookings.",
    "payments": "Payments for completed orders with missing/under/over/duplicate cases.",
    "product_reviews": "Star ratings per product.", "inventory_moves": "Signed stock movements per sku.",
    "cdc_log": "Change-data-capture log (I/U/D) with tie timestamps.",
    "daily_metrics": "Daily dau and revenue metrics with outliers.",
    "user_activity": "One row per active user per day (retention, DAU/MAU).",
    "categories": "Category tree (parent_id self reference).",
    "raw_orders_load": "Append-only order loads with late rows, restatements and exact duplicates.",
}
DESCRIPTIONS.update(NEW_DESC)
RELATIONS += [
    ("trips", "client_id", "users_ride", "user_id"), ("trips", "driver_id", "users_ride", "user_id"),
    ("ad_events", "ad_id", "ads", "ad_id"), ("watch_history", "title_id", "titles", "title_id"),
    ("bookings", "listing_id", "listings", "listing_id"), ("payments", "order_id", "orders", "order_id"),
    ("product_reviews", "product_id", "products", "product_id"), ("categories", "parent_id", "categories", "cat_id"),
]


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
        extra = re.sub(r"<!-- QA:START -->.*?<!-- QA:END -->", "", text[m.end():], flags=re.S).strip()
        qids = [x["id"] for x in sorted(Q, key=lambda x: (x["level"], x["id"])) if x["topic"] in keys]
        qa = [dict(level=a, q=b, a=c) for a, b, c in QA.get(f.name[:2], [])]
        topics.append(dict(id=f.stem, title=title, theory=theory, extra=extra, questions=qids, qa=qa))

    for x in Q:
        x["terms"] = [[t, f, e] for t, f, e in terms_for(x["title"] + " " + x["prompt"], x["solution"])]
    questions = {x["id"]: x for x in Q}
    (SITE / "data.json").write_text(json.dumps(dict(topics=topics, questions=questions, schema=schema,
                                                    relations=RELATIONS, mocks=MOCKS, levels=LEVELS), indent=1))
    print(f"site built: {len(topics)} topics, {len(Q)} questions, {len(schema)} tables")


if __name__ == "__main__":
    main()
