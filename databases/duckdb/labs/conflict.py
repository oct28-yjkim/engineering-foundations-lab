#!/usr/bin/env python3
"""03강 LAB 3-3: 스냅샷 격리와 쓰기 충돌을 두 연결(cursor)로 재현합니다. 실행: cd ~/duckdb-lab && python3 conflict.py"""
import duckdb

con = duckdb.connect("shop.duckdb")
con.execute("CREATE OR REPLACE TABLE acct(id INT PRIMARY KEY, owner VARCHAR, bal INT)")
con.execute("INSERT INTO acct VALUES (1, 'kim', 100), (2, 'lee', 100)")

a = con.cursor()   # 세션 A
b = con.cursor()   # 세션 B (같은 프로세스 안의 다른 연결)

# 1) 스냅샷: A가 연 트랜잭션은 시작 시점의 데이터를 계속 봄
a.execute("BEGIN")
print("A 시작 시 잔액:", a.execute("SELECT bal FROM acct WHERE id = 1").fetchone())
b.execute("UPDATE acct SET bal = 0 WHERE id = 1")          # B는 자동 커밋
print("B 변경 후 A가 본 잔액:", a.execute("SELECT bal FROM acct WHERE id = 1").fetchone())
a.execute("COMMIT")
print("A 커밋 후 다시 읽기:", a.execute("SELECT bal FROM acct WHERE id = 1").fetchone())

# 2) 충돌: 같은 행을 두 트랜잭션이 동시에 수정
con.execute("UPDATE acct SET bal = 100 WHERE id = 1")
a.execute("BEGIN"); b.execute("BEGIN")
a.execute("UPDATE acct SET bal = bal - 10 WHERE id = 1")
try:
    b.execute("UPDATE acct SET bal = bal - 20 WHERE id = 1")
except duckdb.TransactionException as e:
    print("B 실패:", e)
    b.execute("ROLLBACK")
a.execute("COMMIT")
print("최종:", con.execute("SELECT * FROM acct ORDER BY id").fetchall())

# 3) 다른 행은 동시에 수정 가능
a.execute("BEGIN"); b.execute("BEGIN")
a.execute("UPDATE acct SET bal = bal + 1 WHERE id = 1")
b.execute("UPDATE acct SET bal = bal + 1 WHERE id = 2")
a.execute("COMMIT"); b.execute("COMMIT")
print("서로 다른 행:", con.execute("SELECT * FROM acct ORDER BY id").fetchall())
