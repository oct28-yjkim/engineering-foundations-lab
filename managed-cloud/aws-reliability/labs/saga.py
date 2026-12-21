"""A local order ledger with an idempotent compensation step."""
import argparse
import sqlite3


def start():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE inventory (sku TEXT PRIMARY KEY, qty INTEGER NOT NULL);
        INSERT INTO inventory VALUES ('A', 1);
        CREATE TABLE orders (id INTEGER PRIMARY KEY, sku TEXT, state TEXT);
    """)
    return db


def hold(db, order):
    with db:
        if db.execute("UPDATE inventory SET qty=qty-1 WHERE sku='A' AND qty>0").rowcount != 1:
            raise ValueError("sold out")
        db.execute("INSERT INTO orders VALUES (?, 'A', 'held')", (order,))


def settle(db, order, paid):
    """Only a confirmed decision can consume a pending reservation."""
    with db:
        changed = db.execute(
            "UPDATE orders SET state=? WHERE id=? AND state='held'",
            ("paid" if paid else "released", order)
        ).rowcount
        if changed and not paid:
            db.execute("UPDATE inventory SET qty=qty+1 WHERE sku="
                       "(SELECT sku FROM orders WHERE id=?)", (order,))
    return bool(changed)


def stock(db):
    return db.execute("SELECT qty FROM inventory WHERE sku='A'").fetchone()[0]


def run(paid):
    db = start()
    try:
        history = [stock(db)]
        hold(db, 42)
        history.append(stock(db))
        affected = []
        for _ in range(2):
            affected.append(int(settle(db, 42, paid)))
            history.append(stock(db))
        state = db.execute("SELECT state FROM orders WHERE id=42").fetchone()[0]
        return history, affected, state
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("decision", choices=["paid", "declined"])
    history, changed, state = run(parser.parse_args().decision == "paid")
    print("stock", *history)
    print("changed", *changed, "state", state)
