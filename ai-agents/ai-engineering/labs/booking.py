"""One offline stock lookup, a human decision fixture and a SQLite reservation."""
import sqlite3
from contextlib import closing
from typing import NamedTuple


class Request(NamedTuple):
    key: str
    city: str
    sku: str
    qty: int


ORDER = Request("R42", "seoul", "widget-a", 5)
STOCK = {("seoul", "widget-a"): 7, ("busan", "widget-a"): 2}


def loop(request, actions, limit=2):
    """The canned actions stand in for a model. Only a lookup can run here."""
    calls = 0
    available = None
    for step, action in enumerate(actions):
        if step >= limit:
            return "limit", calls
        if action == "finish":
            if available is None:
                return "no-evidence", calls
            return ("enough" if available >= request.qty else "short"), calls
        if action != "lookup":
            return "blocked", calls
        calls += 1
        available = STOCK.get((request.city, request.sku))
        if available is None:
            return "unknown", calls
    return "incomplete", calls


def initialize(db):
    db.executescript("""
        CREATE TABLE stock(city TEXT, sku TEXT, qty INTEGER CHECK(qty >= 0),
                           PRIMARY KEY(city, sku));
        CREATE TABLE booking(id INTEGER PRIMARY KEY, request_key TEXT UNIQUE,
                             city TEXT, sku TEXT, qty INTEGER CHECK(qty > 0));
    """)
    with db:
        db.executemany("INSERT INTO stock VALUES (?, ?, ?)",
                       [(c, product, n) for (c, product), n in STOCK.items()])


def reserve(db, request, approved):
    # approved is a separate, immutable snapshot supplied by the exercise.
    if approved is None:
        return "pending"
    if request != approved:
        return "changed"
    if type(request.qty) is not int or request.qty < 1:
        return "invalid"
    with db:
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute("SELECT id, city, sku, qty FROM booking WHERE request_key=?",
                              (request.key,)).fetchone()
        if previous:
            if previous[1:] != request[1:]:
                return "conflict"
            return f"reused-{previous[0]}"
        changed = db.execute("UPDATE stock SET qty=qty-? WHERE city=? AND sku=? AND qty>=?",
                             (request.qty, request.city, request.sku, request.qty))
        if not changed.rowcount:
            return "unavailable"
        row = db.execute("INSERT INTO booking(request_key,city,sku,qty) VALUES(?,?,?,?)",
                         tuple(request))
        return f"created-{row.lastrowid}"


def state(db):
    count = db.execute("SELECT count(*) FROM booking").fetchone()[0]
    stock = db.execute("SELECT qty FROM stock WHERE city='seoul' AND sku='widget-a'").fetchone()[0]
    return f"bookings={count} stock={stock}"


def resume(path, same_key):
    """Commit, drop the reply, then open a new connection to the same file."""
    first = ORDER._replace(qty=2)
    with closing(sqlite3.connect(path)) as db:
        initialize(db)
        reserve(db, first, first)
        before = state(db)
    second = first if same_key else first._replace(key="R43")
    with closing(sqlite3.connect(path)) as db:
        # In the new-key case the operator has also approved a new proposal.
        result = reserve(db, second, second)
        return before, result, state(db)
