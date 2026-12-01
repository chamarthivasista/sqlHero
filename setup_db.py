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
CREATE TABLE users_ride(user_id INTEGER PRIMARY KEY, banned TEXT, role TEXT);
CREATE TABLE trips(trip_id INTEGER PRIMARY KEY, client_id INTEGER, driver_id INTEGER, city_id INTEGER,
                   status TEXT, request_date TEXT, fare REAL);
CREATE TABLE friend_requests(sender_id INTEGER, receiver_id INTEGER, request_date TEXT, accepted_date TEXT);
CREATE TABLE friends(user_id INTEGER, friend_id INTEGER);
CREATE TABLE ads(ad_id INTEGER PRIMARY KEY, campaign TEXT, budget INTEGER);
CREATE TABLE ad_events(event_id INTEGER PRIMARY KEY, ad_id INTEGER, user_id INTEGER, event_type TEXT, event_date TEXT);
CREATE TABLE titles(title_id INTEGER PRIMARY KEY, title TEXT, genre TEXT);
CREATE TABLE watch_history(user_id INTEGER, title_id INTEGER, watch_date TEXT, minutes INTEGER);
CREATE TABLE listings(listing_id INTEGER PRIMARY KEY, host_id INTEGER, city TEXT, nightly_price INTEGER);
CREATE TABLE bookings(booking_id INTEGER PRIMARY KEY, listing_id INTEGER, guest_id INTEGER, checkin TEXT, checkout TEXT);
CREATE TABLE payments(payment_id INTEGER PRIMARY KEY, order_id INTEGER, amount REAL, method TEXT, paid_at TEXT);
CREATE TABLE product_reviews(review_id INTEGER PRIMARY KEY, product_id INTEGER, user_id INTEGER, rating INTEGER, review_date TEXT);
CREATE TABLE inventory_moves(move_id INTEGER PRIMARY KEY, sku INTEGER, move_date TEXT, qty INTEGER);
CREATE TABLE cdc_log(change_id INTEGER PRIMARY KEY, entity_id INTEGER, op TEXT, email TEXT, changed_at TEXT);
CREATE TABLE daily_metrics(dt TEXT, metric TEXT, value REAL);
CREATE TABLE user_activity(user_id INTEGER, activity_date TEXT);
CREATE TABLE categories(cat_id INTEGER PRIMARY KEY, parent_id INTEGER, name TEXT);
CREATE TABLE raw_orders_load(order_id INTEGER, order_date TEXT, loaded_at TEXT, amount REAL);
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

    # ---- extended datasets: generated after the originals so earlier data never changes ----
    con.executemany("INSERT INTO users_ride VALUES(?,?,?)",
                    [(i, "Yes" if i in (4, 9) else "No", "client") for i in range(1, 11)]
                    + [(i, "Yes" if i == 14 else "No", "driver") for i in range(11, 17)])
    trips = []
    for tid in range(1, 81):
        d = date(2024, 10, 1) + timedelta(days=random.randint(0, 2) if tid <= 40 else random.randint(0, 30))
        trips.append((tid, random.randint(1, 10), random.randint(11, 16), random.randint(1, 3),
                      random.choices(["completed", "cancelled_by_driver", "cancelled_by_client"], [6, 2, 2])[0],
                      d.isoformat(), round(random.uniform(5, 60), 2)))
    con.executemany("INSERT INTO trips VALUES(?,?,?,?,?,?,?)", trips)

    pairs = set()
    while len(pairs) < 45:
        a, b = random.sample(range(1, 16), 2)
        pairs.add((min(a, b), max(a, b)))
    fr, fl = [], []
    for a, b in sorted(pairs):
        snd, rcv = (a, b) if random.random() < 0.5 else (b, a)
        rd = date(2024, 1, 1) + timedelta(days=random.randint(0, 60))
        acc = (rd + timedelta(days=random.randint(0, 5))).isoformat() if random.random() < 0.65 else None
        fr.append((snd, rcv, rd.isoformat(), acc))
        if acc:
            fl += [(snd, rcv), (rcv, snd)]
    con.executemany("INSERT INTO friend_requests VALUES(?,?,?,?)", fr)
    con.executemany("INSERT INTO friends VALUES(?,?)", fl)

    con.executemany("INSERT INTO ads VALUES(?,?,?)", [(1, "Summer Sale", 5000), (2, "Back to School", 8000),
                    (3, "Brand Awareness", 12000), (4, "Retargeting", 3000), (5, "New Launch", 9000)])
    ae, aid = [], 1
    for _ in range(700):
        ad, u = random.randint(1, 5), random.randint(1, 40)
        d = (date(2024, 7, 1) + timedelta(days=random.randint(0, 13))).isoformat()
        ae.append((aid, ad, u, "impression", d)); aid += 1
        if random.random() < [0.05, 0.08, 0.12, 0.03, 0.10][ad - 1]:
            ae.append((aid, ad, u, "click", d)); aid += 1
    for _ in range(12):
        ae.append((aid, random.randint(1, 5), random.randint(41, 60), "click", "2024-07-05")); aid += 1
    con.executemany("INSERT INTO ad_events VALUES(?,?,?,?,?)", ae)

    con.executemany("INSERT INTO titles VALUES(?,?,?)", [(1, "Dark Orbit", "scifi"), (2, "Laugh Track", "comedy"),
                    (3, "Last Heist", "action"), (4, "Deep Blue", "documentary"), (5, "Quiet Town", "drama"),
                    (6, "Turbo Run", "action"), (7, "Office Chaos", "comedy"), (8, "Cold Case", "drama")])
    wh = [(u, random.randint(1, 8), (date(2024, 9, 1) + timedelta(days=random.randint(0, 13))).isoformat(),
           random.randint(10, 120)) for u in range(1, 21) for _ in range(40)]
    con.executemany("INSERT INTO watch_history VALUES(?,?,?,?)", wh)

    cities = ["Paris", "Tokyo", "Austin"]
    con.executemany("INSERT INTO listings VALUES(?,?,?,?)",
                    [(i, (i - 1) % 4 + 1, cities[i % 3], random.randint(80, 300)) for i in range(1, 9)])
    bk, bid, first = [], 1, {}
    for lid in range(1, 9):
        d = date(2024, 10, 20) + timedelta(days=random.randint(0, 5))
        for _ in range(random.randint(4, 7)):
            ci = d + timedelta(days=random.randint(0, 3)); co = ci + timedelta(days=random.randint(1, 6))
            bk.append((bid, lid, random.randint(1, 54), ci.isoformat(), co.isoformat()))
            first.setdefault(lid, bk[-1]); bid += 1; d = co
    for lid in (1, 2):  # deliberate double bookings
        f = first[lid]
        bk.append((bid, lid, 55, (date.fromisoformat(f[3]) + timedelta(days=1)).isoformat(),
                   (date.fromisoformat(f[4]) + timedelta(days=1)).isoformat())); bid += 1
    con.executemany("INSERT INTO bookings VALUES(?,?,?,?,?)", bk)

    totals = {}
    for o_, _p, qty, price in items:
        totals[o_] = totals.get(o_, 0) + qty * price
    pays, pid2 = [], 1
    for o_, _c, d_, st_ in orders:
        if st_ != "completed":
            continue
        r, amt = random.random(), round(totals[o_], 2)
        if r < 0.03:
            continue
        if r < 0.06:
            amt = round(amt * 0.9, 2)
        elif r < 0.08:
            amt = round(amt * 1.1, 2)
        pays.append((pid2, o_, amt, random.choice(["card", "upi", "wallet"]), d_)); pid2 += 1
        if 0.08 <= r < 0.11:
            pays.append((pid2, o_, amt, "card", d_)); pid2 += 1
    con.executemany("INSERT INTO payments VALUES(?,?,?,?,?)", pays)

    con.executemany("INSERT INTO product_reviews VALUES(?,?,?,?,?)",
                    [(i, random.randint(1, 18), random.randint(1, 54), random.choices([1, 2, 3, 4, 5], [1, 1, 2, 4, 5])[0],
                      (date(2024, 1, 1) + timedelta(days=random.randint(0, 364))).isoformat()) for i in range(1, 301)])

    con.executemany("INSERT INTO inventory_moves VALUES(?,?,?,?)",
                    [(1, 1, "2024-01-01", 100), (2, 1, "2024-01-05", -60), (3, 1, "2024-01-09", -50),
                     (4, 1, "2024-01-12", 30), (5, 2, "2024-01-02", 50), (6, 2, "2024-01-08", -20),
                     (7, 2, "2024-01-15", -40), (8, 3, "2024-01-03", 20), (9, 3, "2024-01-10", -5)])

    con.executemany("INSERT INTO cdc_log VALUES(?,?,?,?,?)",
                    [(1, 1, "I", "a@x.com", "2024-01-01 10:00"), (2, 1, "U", "a2@x.com", "2024-01-05 09:00"),
                     (3, 2, "I", "b@x.com", "2024-01-02 11:00"), (4, 2, "D", None, "2024-01-06 08:00"),
                     (5, 3, "I", "c@x.com", "2024-01-03 12:00"), (6, 3, "U", "c2@x.com", "2024-01-04 12:00"),
                     (7, 3, "U", "c3@x.com", "2024-01-04 12:00"), (8, 4, "I", "d@x.com", "2024-01-07 00:00"),
                     (9, 4, "D", None, "2024-01-08 00:00"), (10, 4, "I", "d2@x.com", "2024-01-09 00:00")])

    dm = []
    for i in range(60):
        dt = (date(2024, 4, 1) + timedelta(days=i)).isoformat()
        rev = 5000 + i * 20 + random.uniform(-150, 150)
        rev = rev * 2 if i == 20 else rev * 0.4 if i == 45 else rev
        dm += [(dt, "dau", round(1000 + i * 5 + random.uniform(-30, 30), 2)), (dt, "revenue", round(rev, 2))]
    con.executemany("INSERT INTO daily_metrics VALUES(?,?,?)", dm)

    ua = []
    for u in range(1, 61):
        p = max(0.15, 0.9 - u * 0.012)
        for i in range(60):
            if random.random() < p:
                ua.append((u, (date(2024, 3, 1) + timedelta(days=i)).isoformat()))
    con.executemany("INSERT INTO user_activity VALUES(?,?)", ua)

    con.executemany("INSERT INTO categories VALUES(?,?,?)",
                    [(1, None, "Electronics"), (2, 1, "Computers"), (3, 2, "Laptops"), (4, 3, "Gaming Laptops"),
                     (5, 1, "Phones"), (6, None, "Home"), (7, 6, "Kitchen"), (8, 7, "Cookware")])

    rl = []
    for o_ in range(1, 31):
        od = date(2024, 2, 1) + timedelta(days=o_ % 20)
        ld = datetime.combine(od, datetime.min.time()) + timedelta(hours=random.choice([2, 10, 30, 50, 80]))
        rl.append((o_, od.isoformat(), ld.isoformat(sep=" "), round(random.uniform(20, 400), 2)))
    for o_ in (3, 7, 11, 15, 19, 23):  # restatements
        b = rl[o_ - 1]
        rl.append((o_, b[1], (datetime.fromisoformat(b[2]) + timedelta(days=1)).isoformat(sep=" "), round(b[3] * 1.1, 2)))
    for o_ in (2, 5, 9, 13):  # exact duplicate loads
        rl.append(rl[o_ - 1])
    con.executemany("INSERT INTO raw_orders_load VALUES(?,?,?,?)", rl)

    con.commit()
    con.close()
    print(f"Built {DB}")


if __name__ == "__main__":
    build()
