"""Small shop database in SQLite, built deterministically.

variant=0 is the DB the task is computed on. variant=1 has the same schema
but different rows: the verifier runs the model's query on both, so a query
that hardcodes the answer (SELECT 1234) or matches by luck fails.
"""
import random
import sqlite3

SCHEMA = """
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    signup_year INTEGER NOT NULL
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_date TEXT NOT NULL,          -- 'YYYY-MM-DD'
    status TEXT NOT NULL               -- 'paid' | 'pending' | 'cancelled'
);
CREATE TABLE order_items (
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL           -- price at the time of the order
);
""".strip()

CITIES = ["Ha Noi", "Hai Phong", "Da Nang", "Hue", "Can Tho", "TP HCM"]
CATEGORIES = ["sach", "do dien tu", "quan ao", "do gia dung", "do choi"]
YEARS = [2023, 2024, 2025]
STATUSES = ["paid"] * 6 + ["pending"] * 2 + ["cancelled"] * 2
FIRST = ["An", "Binh", "Chi", "Dung", "Giang", "Ha", "Khanh", "Linh", "Minh",
         "Nam", "Oanh", "Phuc", "Quan", "Son", "Trang", "Uyen", "Vinh", "Yen"]
LAST = ["Nguyen", "Tran", "Le", "Pham", "Hoang", "Vu", "Dang", "Bui"]


def build_db(variant: int = 0, dirty: bool = False) -> sqlite3.Connection:
    """dirty=True: same rows as the clean DB, but orders.status and
    orders.order_date are written inconsistently (see _make_dirty)."""
    rng = random.Random(1000 + variant)
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA)

    # every hidden variant has the same size, so row counts do not leak the seed
    n_cust = 30 if variant == 0 else 35
    n_orders = 160 if variant == 0 else 180
    names = set()
    while len(names) < n_cust:
        names.add(f"{rng.choice(LAST)} {rng.choice(FIRST)}")
    for i, name in enumerate(sorted(names), start=1):
        con.execute("INSERT INTO customers VALUES (?,?,?,?)",
                    (i, name, rng.choice(CITIES), rng.choice([2022] + YEARS)))

    pid = 0
    for cat in CATEGORIES:
        for j in range(rng.randint(3, 5)):
            pid += 1
            con.execute("INSERT INTO products VALUES (?,?,?,?)",
                        (pid, f"{cat} #{j + 1}", cat,
                         round(rng.uniform(20, 500), 2)))
    prices = dict(con.execute("SELECT id, price FROM products"))

    # about 1 in 6 customers never orders anything
    buyers = [c for c in range(1, n_cust + 1) if rng.random() > 0.17]
    for oid in range(1, n_orders + 1):
        date = f"{rng.choice(YEARS)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        con.execute("INSERT INTO orders VALUES (?,?,?,?)",
                    (oid, rng.choice(buyers), date, rng.choice(STATUSES)))
        for p in rng.sample(sorted(prices), rng.randint(1, 3)):
            # unit_price can differ from the list price (discounts)
            unit = round(prices[p] * rng.choice([1, 1, 1, 0.9, 0.8]), 2)
            con.execute("INSERT INTO order_items VALUES (?,?,?,?)",
                        (oid, p, rng.randint(1, 4), unit))
    if dirty:
        _make_dirty(con, random.Random(5000 + variant))
    con.commit()
    return con


def _make_dirty(con, rng):
    """status: 'paid' may become 'PAID', 'Paid', ' paid', 'paid ', ' PAID '.
    order_date: 'YYYY-MM-DD' may become 'YYYY/MM/DD' or 'YYYY-MM-DD HH:MM'."""
    rows = con.execute("SELECT id, status, order_date FROM orders ORDER BY id").fetchall()
    for oid, status, date in rows:
        r = rng.random()
        if r < 0.15:
            status = status.upper()
        elif r < 0.30:
            status = status.capitalize()
        elif r < 0.40:
            status = " " + status
        elif r < 0.50:
            status = status + " "
        elif r < 0.55:
            status = " " + status.upper() + " "
        r = rng.random()
        if r < 0.25:
            date = date.replace("-", "/")
        elif r < 0.45:
            date = f"{date} {rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}"
        con.execute("UPDATE orders SET status = ?, order_date = ? WHERE id = ?",
                    (status, date, oid))
