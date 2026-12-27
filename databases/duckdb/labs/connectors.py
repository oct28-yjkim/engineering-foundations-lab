"""DuckDB 2.0.1과 WASM의 6행 예제 대조. sqlite 실험만 공식 확장이 필요합니다."""
import argparse
import csv
import os
from pathlib import Path
import re
import sqlite3
import tempfile

import duckdb

ORDERS = [
    (1, 1, "seoul", 120), (2, 2, "busan", 80), (3, 1, "seoul", 200),
    (4, 3, "jeju", 40), (5, 2, "busan", 150), (6, 3, "seoul", 90),
]
PEOPLE = [(1, "gold"), (2, "basic"), (3, "gold")]
CSV = "read_csv('orders.csv', header=true)"


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected}, got {actual}")
    print(f"{label}={actual}")


def scalar(con, sql):
    return con.execute(sql).fetchone()[0]


def plans(con):
    con.execute("CREATE TABLE people(customer_id INTEGER, grade VARCHAR)")
    con.executemany("INSERT INTO people VALUES (?, ?)", PEOPLE)
    queries = [
        ("city", "SELECT city, sum(amount) FROM orders GROUP BY city ORDER BY city",
         "Hash Group By", [("busan", 230), ("jeju", 40), ("seoul", 410)]),
        ("customer", "SELECT customer_id, sum(amount) FROM orders GROUP BY customer_id ORDER BY customer_id",
         "Perfect Hash Group By", [(1, 320), (2, 230), (3, 130)]),
        ("gold", "SELECT o.id, o.amount FROM orders o JOIN people p USING (customer_id) "
         "WHERE p.grade = 'gold' ORDER BY o.id", "Hash Join", [(1, 120), (3, 200), (4, 40), (6, 90)]),
        ("top", "SELECT id, amount FROM orders ORDER BY amount DESC LIMIT 2", "Top N", [(3, 200), (5, 150)]),
    ]
    for name, sql, op, expected in queries:
        check(name, con.execute(sql).fetchall(), expected)
        plan = con.execute("EXPLAIN ANALYZE " + sql).fetchone()[1]
        # 2.0.1의 텍스트 계획에서 연산자 이름을 확인합니다. 실패하면 원문을 남깁니다.
        if not re.search(r"─ " + re.escape(op) + r"\s+─", plan):
            raise ValueError(f"{name}: inspect the plan for {op}\n{plan}")
        print("operator=" + op)


def writes(con):
    # 같은 데이터베이스의 독립된 연결. B의 SELECT마다 새 트랜잭션이 시작됩니다.
    b = con.cursor()
    query = "SELECT amount FROM orders WHERE id=1"
    try:
        for action, final in (("ROLLBACK", 120), ("COMMIT", 170)):
            con.execute("BEGIN")
            con.execute("UPDATE orders SET amount=amount+50 WHERE id=1")
            pair = scalar(con, query), scalar(b, query)
            con.execute(action)
            check(action, (*pair, scalar(b, query)), (170, 120, final))
        con.execute("CHECKPOINT")
    finally:
        b.close()


def files(con):
    con.execute("COPY orders TO 'before.parquet' (FORMAT PARQUET)")
    con.execute("UPDATE orders SET amount=amount+50 WHERE id=1")
    con.execute("COPY orders TO 'after.parquet' (FORMAT PARQUET)")
    # 테이블을 다시 읽지 않고 각 파일 리더를 통해 독립적으로 검산합니다.
    for source, relation, total in [
        ("csv", CSV, 680), ("table", "orders", 730),
        ("before", "read_parquet('before.parquet')", 680),
        ("after", "read_parquet('after.parquet')", 730),
    ]:
        check(source, con.execute(f"SELECT count(*), sum(amount) FROM {relation}").fetchone(), (6, total))
    con.execute("ATTACH 'archive.duckdb' AS archive")
    con.execute("CREATE TABLE archive.saved AS FROM orders")
    con.execute("DETACH archive")
    con.execute("ATTACH 'archive.duckdb' AS archive (READ_ONLY)")
    check("reopened", scalar(con, "SELECT sum(amount) FROM archive.saved"), 730)
    con.execute("DETACH archive")


def sqlite(con):
    # DB 파일은 이번 실행의 임시 폴더에만 만듭니다.
    src = sqlite3.connect("members.sqlite")
    try:
        src.execute("CREATE TABLE members(customer_id INTEGER PRIMARY KEY, grade TEXT)")
        src.executemany("INSERT INTO members VALUES (?, ?)", PEOPLE)
        src.commit()
    finally:
        src.close()
    con.execute("LOAD sqlite")
    con.execute("ATTACH 'members.sqlite' AS crm (TYPE sqlite, READ_ONLY)")
    sql = """SELECT grade, count(*), sum(amount)
             FROM orders JOIN crm.members USING (customer_id)
             GROUP BY grade ORDER BY grade"""
    con.execute("CREATE TABLE grade_sales AS " + sql)
    con.execute("DETACH crm")
    check("local_after_detach", con.execute("SELECT * FROM grade_sales ORDER BY grade").fetchall(),
          [("basic", 2, 230), ("gold", 4, 450)])


def main():
    cases = {"plans": plans, "writes": writes, "files": files, "sqlite": sqlite}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=cases)
    case = parser.parse_args().case
    old = Path.cwd()
    with tempfile.TemporaryDirectory(prefix="duck-connect-") as folder:
        try:
            os.chdir(folder)
            with open("orders.csv", "w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(["id", "customer_id", "city", "amount"])
                writer.writerows(ORDERS)
            with duckdb.connect("local.duckdb") as con:
                con.execute(f"CREATE TABLE orders AS FROM {CSV}")
                cases[case](con)
            if case == "writes":
                with duckdb.connect("local.duckdb", read_only=True) as con:
                    check("reopened", scalar(con, "SELECT sum(amount) FROM orders"), 730)
        finally:
            os.chdir(old)


if __name__ == "__main__":
    main()
