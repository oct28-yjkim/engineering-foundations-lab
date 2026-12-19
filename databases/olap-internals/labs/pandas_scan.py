"""13강 LAB: DuckDB가 같은 프로세스의 pandas DataFrame을 적재 없이 바로 쿼리하는 것 보기.

사용법: python3 -I pandas_scan.py   (필요: pip install duckdb pandas numpy)
"""
import time

import duckdb
import numpy as np
import pandas as pd

n = 5_000_000
rng = np.random.default_rng(0)
df = pd.DataFrame({"store_id": rng.integers(1, 201, n, dtype=np.int32),
                   "price": rng.random(n) * 1000})


def t(label, f):
    s = time.perf_counter()
    r = f()
    print(f"{label:<34}{time.perf_counter() - s:7.3f}초  {r}")


Q = "SELECT max(s) FROM (SELECT sum(price) AS s FROM {} GROUP BY store_id)"
t("pandas groupby", lambda: round(df.groupby("store_id")["price"].sum().max(), 2))
t("DuckDB가 df를 바로 쿼리(복사 없음)", lambda: round(duckdb.sql(Q.format("df")).fetchall()[0][0], 2))
con = duckdb.connect()
t("DuckDB 테이블로 복사(적재)", lambda: con.execute("CREATE TABLE t AS SELECT * FROM df").fetchone())
t("복사한 테이블에서 쿼리", lambda: round(con.execute(Q.format("t")).fetchone()[0], 2))
res = duckdb.sql("SELECT store_id, sum(price) AS s FROM df GROUP BY store_id")
t("결과를 다시 DataFrame으로", lambda: res.df().shape)
