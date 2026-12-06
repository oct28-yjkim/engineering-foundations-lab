"""09강 LAB: 같은 계산을 Python UDF(행 단위), Arrow UDF(벡터 단위), SQL 매크로(인라인)로 실행해 비교.

사용법: python3 -I udf.py        (OLAP_WORK의 olap.duckdb, 필요: pip install duckdb pyarrow)
"""
import os
import time

import duckdb
import pyarrow.compute as pc

db = os.path.join(os.environ.get("OLAP_WORK", os.path.expanduser("~/olap-lab")), "olap.duckdb")
con = duckdb.connect(db, read_only=True)


# 1) 세금 계산: 분기 없는 산술식
def tax_py(p):
    return round(p * 1.1, 2)


def tax_arrow(p):
    return pc.round(pc.multiply(p, 1.1), 2)


con.create_function("tax_py", tax_py, ["DOUBLE"], "DOUBLE")
con.create_function("tax_arrow", tax_arrow, ["DOUBLE"], "DOUBLE", type="arrow")
con.execute("CREATE TEMP MACRO tax_sql(p) AS round(p * 1.1, 2)")


# 2) 할인 규칙: 절차형 IF/ELSE (Froid가 CASE WHEN으로 바꾸는 모양)
def discount_py(qty, price):
    if qty >= 5:
        rate = 0.9
    elif price > 500:
        rate = 0.95
    else:
        rate = 1.0
    return qty * price * rate


con.create_function("discount_py", discount_py, ["INTEGER", "DOUBLE"], "DOUBLE")
con.execute("""CREATE TEMP MACRO discount_sql(qty, price) AS
  qty * price * CASE WHEN qty >= 5 THEN 0.9 WHEN price > 500 THEN 0.95 ELSE 1.0 END""")


def run(label, sql):
    t = time.perf_counter()
    r = con.execute(sql).fetchone()[0]
    print(f"  {label:<22} 결과 {r:>18,.2f}  {time.perf_counter() - t:6.3f}초")


print("세금 sum(round(price*1.1, 2)), sales 500만 행")
run("Python UDF(행 단위)", "SELECT sum(tax_py(price)) FROM sales")
run("Arrow UDF(벡터 단위)", "SELECT sum(tax_arrow(price)) FROM sales")
run("SQL 매크로(인라인)", "SELECT sum(tax_sql(price)) FROM sales")
print("할인 규칙(IF/ELSE), sales 500만 행")
run("Python UDF(행 단위)", "SELECT sum(discount_py(qty, price)) FROM sales")
run("CASE WHEN 매크로", "SELECT sum(discount_sql(qty, price)) FROM sales")
