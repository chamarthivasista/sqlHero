#!/usr/bin/env python3
"""SQL practice runner.

  python practice.py list [level]     list questions (✓ = solved)
  python practice.py show b01         show a question
  python practice.py check b01        run answers/b01.sql and compare with the reference result
  python practice.py hint b01         show topic + approach keywords
  python practice.py solution b01     reveal reference solution
  python practice.py run "SELECT ..." ad-hoc query
  python practice.py schema           print tables and columns
  python practice.py next             first unsolved question
"""
import json
import sqlite3
import sys
from pathlib import Path

from questions import Q

ROOT = Path(__file__).parent
DB = ROOT / "practice.db"
ANS = ROOT / "answers"
PROGRESS = ROOT / ".progress.json"
LEVELS = {1: "Basics", 2: "Joins & Subqueries", 3: "Window Functions & CTEs",
          4: "Intermediate DE Patterns", 5: "Advanced"}


def con():
    if not DB.exists():
        import setup_db
        setup_db.build()
    return sqlite3.connect(DB)


def get(id_):
    for x in Q:
        if x["id"] == id_:
            return x
    sys.exit(f"Unknown question id: {id_}")


def solved():
    return set(json.loads(PROGRESS.read_text())) if PROGRESS.exists() else set()


def norm(rows, ordered):
    rows = [tuple(round(v, 2) if isinstance(v, float) else v for v in r) for r in rows]
    return rows if ordered else sorted(rows, key=lambda r: tuple(str(v) for v in r))


def table(cols, rows, limit=15):
    print(" | ".join(cols))
    for r in rows[:limit]:
        print(" | ".join(map(str, r)))
    if len(rows) > limit:
        print(f"... ({len(rows)} rows)")


def main():
    a = sys.argv[1:]
    if not a:
        return print(__doc__)
    cmd = a[0]
    if cmd == "list":
        done = solved()
        lv = int(a[1]) if len(a) > 1 else None
        for n, name in LEVELS.items():
            if lv and n != lv:
                continue
            print(f"\n== Level {n}: {name} ==")
            for x in Q:
                if x["level"] == n:
                    print(f" {'✓' if x['id'] in done else ' '} {x['id']:4} [{x['topic']}] {x['title']}")
        print(f"\nSolved {len(done)}/{len(Q)}")
    elif cmd == "next":
        done = solved()
        for x in Q:
            if x["id"] not in done:
                return show(x)
        print("All solved!")
    elif cmd == "show":
        show(get(a[1]))
    elif cmd == "hint":
        x = get(a[1])
        print(f"Topic: {x['topic']}  | ordered result required: {x['ordered']}")
    elif cmd == "solution":
        print(get(a[1])["solution"])
    elif cmd == "schema":
        c = con()
        for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY 1"):
            cols = [f"{r[1]} {r[2]}" for r in c.execute(f"PRAGMA table_info({t})")]
            n = c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            print(f"{t} ({n} rows): {', '.join(cols)}")
    elif cmd == "run":
        cur = con().execute(a[1])
        table([d[0] for d in cur.description], cur.fetchall(), 50)
    elif cmd == "check":
        check(get(a[1]))
    else:
        print(__doc__)


def show(x):
    print(f"[{x['id']}] L{x['level']} · {x['topic']} · {x['title']}\n\n{x['prompt']}\n")
    print(f"Write your answer in answers/{x['id']}.sql then: python practice.py check {x['id']}")


def check(x):
    f = ANS / f"{x['id']}.sql"
    if not f.exists():
        return print(f"Create {f} first.")
    c = con()
    exp_cur = c.execute(x["solution"])
    exp = norm(exp_cur.fetchall(), x["ordered"])
    try:
        cur = c.execute(f.read_text())
    except sqlite3.Error as e:
        return print(f"❌ SQL error: {e}")
    got_cols = [d[0].lower() for d in cur.description]
    exp_cols = [d[0].lower() for d in exp_cur.description]
    got = norm(cur.fetchall(), x["ordered"])
    if len(got_cols) != len(exp_cols):
        print(f"❌ Expected {len(exp_cols)} columns {exp_cols}, got {got_cols}")
    elif got == exp:
        print("✅ Correct!" + ("" if got_cols == exp_cols else f" (column names differ: expected {exp_cols})"))
        PROGRESS.write_text(json.dumps(sorted(solved() | {x["id"]})))
        return
    else:
        print(f"❌ Mismatch: expected {len(exp)} rows, got {len(got)}.")
        print("Expected (first rows):"); table(exp_cols, exp, 5)
        print("Yours (first rows):"); table(got_cols, got, 5)


if __name__ == "__main__":
    main()
