"""Both readers see the same item before either writer commits."""
import argparse
import sqlite3


def reserve(db, snapshot, guarded):
    units, version = snapshot
    sql = "UPDATE book SET units=?, rev=rev+1 WHERE sku='A'"
    params = [units - 1]
    if guarded:
        sql += " AND rev=? AND units>=1"
        params.append(version)
    with db:
        return db.execute(sql, params).rowcount == 1


def trial(guarded, units=1):
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE book(sku TEXT PRIMARY KEY, units INTEGER, rev INTEGER)")
        db.execute("INSERT INTO book VALUES ('A', ?, 0)", (units,))
        db.commit()
        read = "SELECT units, rev FROM book WHERE sku='A'"
        a = db.execute(read).fetchone()
        b = db.execute(read).fetchone()
        accepted = [reserve(db, data, guarded) for data in (a, b)]
        left, rev = db.execute(read).fetchone()
        return sum(accepted), left, rev
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--guard", action="store_true")
    args = parser.parse_args()
    count, left, rev = trial(args.guard)
    print(f"accepted={count} left={left} version={rev} accounted={count + left}")
