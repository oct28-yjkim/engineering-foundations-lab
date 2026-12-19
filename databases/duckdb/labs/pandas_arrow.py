#!/usr/bin/env python3
"""06강 LAB 6-1: pandas·Arrow 데이터를 복사 없이 SQL로 조회하고 결과를 다시 받습니다. 실행: cd ~/duckdb-lab && python3 pandas_arrow.py"""
import duckdb
import pandas as pd

con = duckdb.connect("shop.duckdb")

# 1) 파이썬 변수에 있는 DataFrame을 테이블 이름처럼 SQL에서 사용 (replacement scan)
targets = pd.DataFrame({"city": ["seoul", "busan", "incheon", "daegu"],
                        "target": [12_000_000_000, 12_600_000_000, 12_400_000_000, 12_500_000_000]})
result = con.sql("""
    SELECT o.city, sum(o.amount)::BIGINT AS revenue, any_value(t.target) AS target,
           round(sum(o.amount) / any_value(t.target) * 100, 1) AS pct
    FROM orders o JOIN targets t USING (city)
    GROUP BY o.city ORDER BY pct DESC
""").df()                                   # 결과를 pandas DataFrame으로
print(result, "\n")

# 2) Relational API: SQL 문자열 대신 메서드 체인
rel = con.table("orders").filter("amount > 99000").aggregate("city, count(*) AS big_orders").order("city")
print(rel.fetchall(), "\n")

# 3) Arrow 테이블로 받기 (다른 도구로 넘길 때)
arrow_tbl = con.sql("SELECT * FROM customers WHERE grade = 'gold'").to_arrow_table()
print("arrow rows:", arrow_tbl.num_rows, "schema:", arrow_tbl.schema.names, "\n")

# 4) 2.0 변경: relation에는 fetchone()이 없음 → execute() 결과에서 사용
print("execute().fetchone():", con.execute("SELECT count(*) FROM orders").fetchone())
try:
    con.sql("SELECT 1").fetchone()
except AttributeError as e:
    print("relation.fetchone():", str(e).split(":")[0])

# 5) Appender로 행 묶음 빠르게 넣기 (2.0)
con.execute("CREATE OR REPLACE TABLE events (id INT, kind VARCHAR)")
with con.appender("events") as app:
    app.append_row(1, "signup")
    app.append_rows([(2, "login"), (3, "purchase")])
print("events:", con.execute("SELECT * FROM events ORDER BY id").fetchall())
