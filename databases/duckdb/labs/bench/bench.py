#!/usr/bin/env python3
"""DuckDB 벤치마크 재현 LAB 실행기.

  python3 bench.py h2o  --rows 10000000 --k 100      # db-benchmark(h2o) groupby 데이터 생성 + 질문 10개
  python3 bench.py ssb  --parquet lineorder_flat.parquet   # ClickHouse와 같은 SSB 데이터로 13개 쿼리
  python3 bench.py tpch --sf 1                        # 공식 tpch 확장(dbgen) + 22개 쿼리 (확장 다운로드 필요)

각 쿼리를 3회 실행해 1회차(cold)와 2·3회차(hot)의 벽시계 시간을 ms로 출력합니다.
--threads로 PRAGMA threads를 바꿔 스레드 수에 따른 변화를 봅니다.
"""
import argparse
import time

import duckdb

# db-benchmark groupby 질문 10개. 문항 정의: https://github.com/duckdblabs/db-benchmark (groupby, q1~q10)
H2O = [
    ("q1", "SELECT id1, sum(v1) AS v1 FROM x GROUP BY id1"),
    ("q2", "SELECT id1, id2, sum(v1) AS v1 FROM x GROUP BY id1, id2"),
    ("q3", "SELECT id3, sum(v1) AS v1, avg(v3) AS v3 FROM x GROUP BY id3"),
    ("q4", "SELECT id4, avg(v1) AS v1, avg(v2) AS v2, avg(v3) AS v3 FROM x GROUP BY id4"),
    ("q5", "SELECT id6, sum(v1) AS v1, sum(v2) AS v2, sum(v3) AS v3 FROM x GROUP BY id6"),
    ("q6", "SELECT id4, id5, quantile_cont(v3, 0.5) AS median_v3, stddev(v3) AS sd_v3 FROM x GROUP BY id4, id5"),
    ("q7", "SELECT id3, max(v1) - min(v2) AS range_v1_v2 FROM x GROUP BY id3"),
    ("q8", "SELECT id6, v3 AS largest2_v3 FROM (SELECT id6, v3, row_number() OVER (PARTITION BY id6 ORDER BY v3 DESC) AS rn FROM x WHERE v3 IS NOT NULL) WHERE rn <= 2"),
    ("q9", "SELECT id2, id4, pow(corr(v1, v2), 2) AS r2 FROM x GROUP BY id2, id4"),
    ("q10", "SELECT id1, id2, id3, id4, id5, id6, sum(v3) AS v3, count(*) AS cnt FROM x GROUP BY id1, id2, id3, id4, id5, id6"),
]

# h2o 데이터 생성 규칙(원본은 R 스크립트 _data/groupby-datagen.R)을 SQL로 옮김:
# id1·id2 = 'id001'..'id{K}', id3 = 'id0000000001'..'id{N/K}', id4·id5 = 1..K, id6 = 1..N/K,
# v1 = 1..5, v2 = 1..15, v3 = 0~100 실수(소수 6자리)
H2O_GEN = """
CREATE OR REPLACE TABLE x AS
SELECT
  'id' || lpad((1 + floor(random() * {k}))::INT::VARCHAR, 3, '0') AS id1,
  'id' || lpad((1 + floor(random() * {k}))::INT::VARCHAR, 3, '0') AS id2,
  'id' || lpad((1 + floor(random() * {nk}))::INT::VARCHAR, 10, '0') AS id3,
  (1 + floor(random() * {k}))::INT AS id4,
  (1 + floor(random() * {k}))::INT AS id5,
  (1 + floor(random() * {nk}))::INT AS id6,
  (1 + floor(random() * 5))::INT AS v1,
  (1 + floor(random() * 15))::INT AS v2,
  round(random() * 100, 6) AS v3
FROM range({n})
"""

SSB = [
    ("Q1.1", "SELECT sum(LO_EXTENDEDPRICE * LO_DISCOUNT) AS revenue FROM lineorder_flat WHERE year(LO_ORDERDATE) = 1993 AND LO_DISCOUNT BETWEEN 1 AND 3 AND LO_QUANTITY < 25"),
    ("Q1.2", "SELECT sum(LO_EXTENDEDPRICE * LO_DISCOUNT) AS revenue FROM lineorder_flat WHERE year(LO_ORDERDATE) * 100 + month(LO_ORDERDATE) = 199401 AND LO_DISCOUNT BETWEEN 4 AND 6 AND LO_QUANTITY BETWEEN 26 AND 35"),
    ("Q1.3", "SELECT sum(LO_EXTENDEDPRICE * LO_DISCOUNT) AS revenue FROM lineorder_flat WHERE weekofyear(LO_ORDERDATE) = 6 AND year(LO_ORDERDATE) = 1994 AND LO_DISCOUNT BETWEEN 5 AND 7 AND LO_QUANTITY BETWEEN 26 AND 35"),
    ("Q2.1", "SELECT sum(LO_REVENUE), year(LO_ORDERDATE) AS y, P_BRAND FROM lineorder_flat WHERE P_CATEGORY = 'MFGR#12' AND S_REGION = 'AMERICA' GROUP BY y, P_BRAND ORDER BY y, P_BRAND"),
    ("Q2.2", "SELECT sum(LO_REVENUE), year(LO_ORDERDATE) AS y, P_BRAND FROM lineorder_flat WHERE P_BRAND >= 'MFGR#2221' AND P_BRAND <= 'MFGR#2228' AND S_REGION = 'ASIA' GROUP BY y, P_BRAND ORDER BY y, P_BRAND"),
    ("Q2.3", "SELECT sum(LO_REVENUE), year(LO_ORDERDATE) AS y, P_BRAND FROM lineorder_flat WHERE P_BRAND = 'MFGR#2239' AND S_REGION = 'EUROPE' GROUP BY y, P_BRAND ORDER BY y, P_BRAND"),
    ("Q3.1", "SELECT C_NATION, S_NATION, year(LO_ORDERDATE) AS y, sum(LO_REVENUE) AS revenue FROM lineorder_flat WHERE C_REGION = 'ASIA' AND S_REGION = 'ASIA' AND year(LO_ORDERDATE) BETWEEN 1992 AND 1997 GROUP BY C_NATION, S_NATION, y ORDER BY y, revenue DESC"),
    ("Q3.2", "SELECT C_CITY, S_CITY, year(LO_ORDERDATE) AS y, sum(LO_REVENUE) AS revenue FROM lineorder_flat WHERE C_NATION = 'UNITED STATES' AND S_NATION = 'UNITED STATES' AND year(LO_ORDERDATE) BETWEEN 1992 AND 1997 GROUP BY C_CITY, S_CITY, y ORDER BY y, revenue DESC"),
    ("Q3.3", "SELECT C_CITY, S_CITY, year(LO_ORDERDATE) AS y, sum(LO_REVENUE) AS revenue FROM lineorder_flat WHERE C_CITY IN ('UNITED KI1', 'UNITED KI5') AND S_CITY IN ('UNITED KI1', 'UNITED KI5') AND year(LO_ORDERDATE) BETWEEN 1992 AND 1997 GROUP BY C_CITY, S_CITY, y ORDER BY y, revenue DESC"),
    ("Q3.4", "SELECT C_CITY, S_CITY, year(LO_ORDERDATE) AS y, sum(LO_REVENUE) AS revenue FROM lineorder_flat WHERE C_CITY IN ('UNITED KI1', 'UNITED KI5') AND S_CITY IN ('UNITED KI1', 'UNITED KI5') AND year(LO_ORDERDATE) * 100 + month(LO_ORDERDATE) = 199712 GROUP BY C_CITY, S_CITY, y ORDER BY y, revenue DESC"),
    ("Q4.1", "SELECT year(LO_ORDERDATE) AS y, C_NATION, sum(LO_REVENUE - LO_SUPPLYCOST) AS profit FROM lineorder_flat WHERE C_REGION = 'AMERICA' AND S_REGION = 'AMERICA' AND P_MFGR IN ('MFGR#1', 'MFGR#2') GROUP BY y, C_NATION ORDER BY y, C_NATION"),
    ("Q4.2", "SELECT year(LO_ORDERDATE) AS y, S_NATION, P_CATEGORY, sum(LO_REVENUE - LO_SUPPLYCOST) AS profit FROM lineorder_flat WHERE C_REGION = 'AMERICA' AND S_REGION = 'AMERICA' AND year(LO_ORDERDATE) IN (1997, 1998) AND P_MFGR IN ('MFGR#1', 'MFGR#2') GROUP BY y, S_NATION, P_CATEGORY ORDER BY y, S_NATION, P_CATEGORY"),
    ("Q4.3", "SELECT year(LO_ORDERDATE) AS y, S_CITY, P_BRAND, sum(LO_REVENUE - LO_SUPPLYCOST) AS profit FROM lineorder_flat WHERE S_NATION = 'UNITED STATES' AND year(LO_ORDERDATE) IN (1997, 1998) AND P_CATEGORY = 'MFGR#14' GROUP BY y, S_CITY, P_BRAND ORDER BY y, S_CITY, P_BRAND"),
]


FETCH = False


def timed(con, sql, runs=3):
    """db-benchmark처럼 결과를 DB 안의 테이블(ans)로 만들 때까지를 잽니다.
    --fetch를 주면 결과를 Python 리스트로 가져오는 시간까지 포함합니다(결과 전송 비용 비교용)."""
    out = []
    for _ in range(runs):
        t = time.perf_counter()
        if FETCH:
            n = len(con.execute(sql).fetchall())
        else:
            con.execute(f"CREATE OR REPLACE TEMP TABLE ans AS {sql}")
            n = None
        out.append((time.perf_counter() - t) * 1000)
    if n is None:
        n = con.execute("SELECT count(*) FROM ans").fetchone()[0]
    return out, n


def report(con, queries):
    print(f"{'query':<6}{'cold_ms':>9}{'hot1_ms':>9}{'hot2_ms':>9}{'rows':>10}")
    total = 0.0
    for name, sql in queries:
        ms, n = timed(con, sql)
        total += min(ms[1:])
        print(f"{name:<6}{ms[0]:>9.1f}{ms[1]:>9.1f}{ms[2]:>9.1f}{n:>10}")
    print(f"hot 합계 {total:.0f} ms")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("suite", choices=["h2o", "ssb", "tpch"])
    ap.add_argument("--db", default=":memory:", help="DuckDB 파일 경로 (기본: 메모리)")
    ap.add_argument("--threads", type=int)
    ap.add_argument("--rows", type=int, default=10_000_000)
    ap.add_argument("--k", type=int, default=100)
    ap.add_argument("--parquet", default="lineorder_flat.parquet")
    ap.add_argument("--load", action="store_true", help="ssb: Parquet을 DuckDB 테이블로 적재한 뒤 실행 (기본은 Parquet 직접 조회)")
    ap.add_argument("--sf", type=float, default=1)
    ap.add_argument("--fetch", action="store_true", help="결과를 Python으로 가져오는 시간까지 측정")
    a = ap.parse_args()
    global FETCH
    FETCH = a.fetch

    con = duckdb.connect(a.db)
    if a.threads:
        con.execute(f"PRAGMA threads={a.threads}")
    print("DuckDB", duckdb.__version__, "threads =", con.execute("SELECT current_setting('threads')").fetchone()[0])

    if a.suite == "h2o":
        t = time.perf_counter()
        con.execute(H2O_GEN.format(n=a.rows, k=a.k, nk=max(a.rows // a.k, 1)))
        print(f"데이터 생성 {a.rows:,}행, K={a.k}: {time.perf_counter() - t:.1f}s")
        report(con, H2O)
    elif a.suite == "ssb":
        if a.load:
            con.execute(f"CREATE OR REPLACE TABLE lineorder_flat AS SELECT * FROM read_parquet('{a.parquet}')")
        else:
            con.execute(f"CREATE OR REPLACE VIEW lineorder_flat AS SELECT * FROM read_parquet('{a.parquet}')")
        print("행 수", con.execute("SELECT count(*) FROM lineorder_flat").fetchone()[0])
        report(con, SSB)
    else:
        con.execute("INSTALL tpch")
        con.execute("LOAD tpch")
        t = time.perf_counter()
        con.execute(f"CALL dbgen(sf = {a.sf})")
        print(f"dbgen sf={a.sf}: {time.perf_counter() - t:.1f}s")
        queries = [(f"Q{n:02d}", con.execute(f"SELECT query FROM tpch_queries() WHERE query_nr = {n}").fetchone()[0]) for n in range(1, 23)]
        report(con, queries)


if __name__ == "__main__":
    main()
