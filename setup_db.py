"""Builds practice.db (SQLite) with deterministic synthetic data. Re-run any time to reset."""
import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

DB = Path(__file__).parent / "practice.db"
random.seed(42)

SCHEMA = """
CREATE TABLE departments(dept_id INTEGER PRIMARY KEY, dept_name TEXT);
CREATE TABLE employees(emp_id INTEGER PRIMARY KEY, name TEXT, dept_id INTEGER, manager_id INTEGER,
                       salary INTEGER, hire_date TEXT);
CREATE TABLE customers(customer_id INTEGER PRIMARY KEY, name TEXT, email TEXT, country TEXT,
                       segment TEXT, signup_date TEXT);
CREATE TABLE products(product_id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL);
CREATE TABLE orders(order_id INTEGER PRIMARY KEY, customer_id INTEGER, order_date TEXT, status TEXT);
CREATE TABLE order_items(order_id INTEGER, product_id INTEGER, quantity INTEGER, unit_price REAL);
CREATE TABLE events(event_id INTEGER PRIMARY KEY, user_id INTEGER, event_type TEXT, event_ts TEXT);
CREATE TABLE subscriptions(sub_id INTEGER PRIMARY KEY, customer_id INTEGER, plan TEXT,
                           start_date TEXT, end_date TEXT);
CREATE TABLE stock_prices(ticker TEXT, dt TEXT, close REAL);
CREATE TABLE raw_users(id INTEGER PRIMARY KEY, email TEXT, name TEXT, updated_at TEXT);
CREATE TABLE customer_dim(sk INTEGER PRIMARY KEY, customer_id INTEGER, city TEXT,
                          valid_from TEXT, valid_to TEXT, is_current INTEGER);
CREATE TABLE logins(user_id INTEGER, login_date TEXT);
"""


def build():
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)

    con.executemany("INSERT INTO departments VALUES(?,?)",
                    [(1, "Engineering"), (2, "Sales"), (3, "Marketing"), (4, "Finance"), (5, "HR")])

    emps = [(1, "Asha", 1, None, 250000, "2015-03-01"), (2, "Ben", 2, 1, 200000, "2016-06-15"),
            (3, "Chen", 1, 1, 180000, "2017-01-10"), (4, "Divya", 1, 3, 150000, "2018-09-01"),
            (5, "Eli", 1, 3, 150000, "2019-02-11"), (6, "Fatima", 2, 2, 120000, "2018-04-20"),
            (7, "Gus", 2, 2, 110000, "2020-08-05"), (8, "Hana", 3, 1, 140000, "2019-11-30"),
            (9, "Ivan", 3, 8, 90000, "2021-05-17"), (10, "Jo", 4, 1, 160000, "2016-12-01"),
            (11, "Kim", 4, 10, 170000, "2022-03-03"), (12, "Liam", 1, 4, 120000, "2022-07-19"),
            (13, "Mia", 1, 4, 120000, "2023-01-09"), (14, "Noah", 2, 6, 80000, "2023-04-25")]
    con.executemany("INSERT INTO employees VALUES(?,?,?,?,?,?)", emps)  # dept 5 has no employees (on purpose)

    countries = ["US", "IN", "UK", "DE", "BR"]
    segs = ["consumer", "smb", "enterprise"]
    start = date(2023, 1, 1)
    custs = []
    for i in range(1, 61):
        custs.append((i, f"Customer {i}", f"c{i}@mail.com", random.choice(countries),
                      random.choice(segs), (start + timedelta(days=random.randint(0, 300))).isoformat()))
    con.executemany("INSERT INTO customers VALUES(?,?,?,?,?,?)", custs)

    cats = {"Laptop": 1200, "Phone": 800, "Tablet": 500, "Headphones": 150, "Cable": 15, "Monitor": 300}
    prods = []
    pid = 1
    for cat, base in cats.items():
        for k in range(1, 4):
            prods.append((pid, f"{cat} {k}", cat, round(base * (0.8 + 0.2 * k), 2)))
            pid += 1
    con.executemany("INSERT INTO products VALUES(?,?,?,?)", prods)

    orders, items = [], []
    oid = 1
    # customers 55-60 never order (anti-join practice)
    for _ in range(400):
        cid = random.randint(1, 54)
        d = date(2024, 1, 1) + timedelta(days=random.randint(0, 364))
        status = random.choices(["completed", "returned", "cancelled"], [8, 1, 1])[0]
        orders.append((oid, cid, d.isoformat(), status))
        for p in random.sample(prods, random.randint(1, 3)):
            items.append((oid, p[0], random.randint(1, 3), p[3]))
        oid += 1
    con.executemany("INSERT INTO orders VALUES(?,?,?,?)", orders)
    con.executemany("INSERT INTO order_items VALUES(?,?,?,?)", items)

    # events: sessionization (30-min gap) and funnel
    ev, eid = [], 1
    for u in range(1, 21):
        t = datetime(2024, 5, 1, 9, 0) + timedelta(minutes=random.randint(0, 600))
        for _ in range(random.randint(1, 4)):  # sessions
            for _ in range(random.randint(2, 6)):
                ev.append((eid, u, random.choices(["view", "add_to_cart", "checkout", "purchase"],
                                                  [6, 3, 2, 1])[0], t.isoformat(sep=" ")))
                eid += 1
                t += timedelta(minutes=random.randint(1, 10))
            t += timedelta(minutes=random.randint(45, 300))
    con.executemany("INSERT INTO events VALUES(?,?,?,?)", ev)

    subs = [(1, 1, "basic", "2024-01-01", "2024-03-31"), (2, 1, "pro", "2024-04-01", None),
            (3, 2, "basic", "2024-01-15", "2024-02-14"), (4, 2, "basic", "2024-03-01", "2024-05-31"),
            (5, 3, "pro", "2024-02-01", "2024-02-28"), (6, 3, "pro", "2024-02-20", "2024-04-30"),
            (7, 4, "basic", "2024-01-01", None)]
    con.executemany("INSERT INTO subscriptions VALUES(?,?,?,?,?)", subs)  # sub 5/6 overlap, cust 2 has gap

    stock = []
    for tk, p in (("AAA", 100.0), ("BBB", 50.0)):
        for i in range(30):
            if (date(2024, 6, 1) + timedelta(days=i)).weekday() >= 5:
                continue
            p = round(p * (1 + random.uniform(-0.04, 0.045)), 2)
            stock.append((tk, (date(2024, 6, 1) + timedelta(days=i)).isoformat(), p))
    con.executemany("INSERT INTO stock_prices VALUES(?,?,?)", stock)

    raw = [(1, "a@x.com", "Alice", "2024-01-01"), (2, "a@x.com", "Alice B", "2024-03-01"),
           (3, "b@x.com", "Bob", "2024-02-01"), (4, "c@x.com", "Cara", "2024-01-05"),
           (5, "c@x.com", "Cara S", "2024-01-05"), (6, "c@x.com", "Cara T", "2023-12-01"),
           (7, "d@x.com", "Dan", "2024-04-01")]
    con.executemany("INSERT INTO raw_users VALUES(?,?,?,?)", raw)

    dim = [(1, 1, "Pune", "2023-01-01", "2023-06-30", 0), (2, 1, "Mumbai", "2023-07-01", "2024-02-29", 0),
           (3, 1, "Delhi", "2024-03-01", "9999-12-31", 1), (4, 2, "Berlin", "2023-01-01", "9999-12-31", 1),
           (5, 3, "Austin", "2023-02-01", "2023-12-31", 0), (6, 3, "Denver", "2024-01-01", "9999-12-31", 1)]
    con.executemany("INSERT INTO customer_dim VALUES(?,?,?,?,?,?)", dim)

    logins = []
    for u in range(1, 8):
        d0 = date(2024, 7, 1) + timedelta(days=u)
        for i in range(random.randint(2, 9)):
            if random.random() < 0.85:
                logins.append((u, (d0 + timedelta(days=i)).isoformat()))
    con.executemany("INSERT INTO logins VALUES(?,?)", logins)

    con.commit()
    con.close()
    print(f"Built {DB}")


if __name__ == "__main__":
    build()
