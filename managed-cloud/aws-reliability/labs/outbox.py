"""Exercise actual SQLite commits and rollbacks with a separate in-memory queue."""
import argparse
import sqlite3
from contextlib import closing


def setup(db):
    db.executescript("""
        CREATE TABLE orders(id INTEGER PRIMARY KEY, state TEXT NOT NULL);
        CREATE TABLE outbox(event_id TEXT PRIMARY KEY, order_id INT, kind TEXT, sent INT DEFAULT 0);
        CREATE TABLE seen(event_id TEXT PRIMARY KEY);
        CREATE TABLE shipping_actions(order_id INT, kind TEXT);
    """)


def save(db, use_outbox):
    with db:
        db.execute("INSERT INTO orders VALUES(42, 'open')")
        if use_outbox:
            db.execute("INSERT INTO outbox(event_id,order_id,kind) VALUES('E1',42,'create')")


def relay(db, queue, lose_ack=False):
    for event in db.execute("SELECT event_id,order_id,kind FROM outbox WHERE sent=0 ORDER BY rowid").fetchall():
        queue.append(event)
        if lose_ack:
            return  # The message reached the broker but sent=1 was never recorded.
        with db:
            db.execute("UPDATE outbox SET sent=1 WHERE event_id=?", (event[0],))


def consume(db, event, deduplicate=True):
    event_id, order_id, kind = event
    with db:
        if deduplicate:
            result = db.execute("INSERT INTO seen VALUES(?) ON CONFLICT(event_id) DO NOTHING", (event_id,))
            if not result.rowcount:
                return
        db.execute("INSERT INTO shipping_actions VALUES(?,?)", (order_id, kind))


def run(case):
    queue = []
    with closing(sqlite3.connect(":memory:")) as db:
        setup(db)
        save(db, case != "gap")
        # Simulate a stop at commit. On restart the relay reads only persisted work.
        if case in ("unprotected", "replay"):
            relay(db, queue, lose_ack=True)
        pending = db.execute("SELECT count(*) FROM outbox WHERE sent=0").fetchone()[0]
        relay(db, queue)
        if case == "replay":
            with db:
                db.execute("UPDATE orders SET state='cancelled' WHERE id=42")
                db.execute("INSERT INTO outbox(event_id,order_id,kind) VALUES('E2',42,'cancel')")
            relay(db, queue)
        for event in queue:
            consume(db, event, case != "unprotected")
        orders = db.execute("SELECT count(*) FROM orders").fetchone()[0]
        actions = [r[0] for r in db.execute("SELECT kind FROM shipping_actions ORDER BY rowid")]
        return orders, pending, [e[0] for e in queue], actions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["gap", "resume", "unprotected", "replay"])
    orders, pending, ids, actions = run(parser.parse_args().case)
    print(f"orders={orders} pending_at_restart={pending} deliveries={','.join(ids) or '-'}")
    print(f"create={actions.count('create')} cancel={actions.count('cancel')}")
