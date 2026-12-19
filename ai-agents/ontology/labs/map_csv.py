#!/usr/bin/env python3
"""업무 시스템 CSV(표)를 온톨로지 개체로 바꿉니다. 열 → 속성 대응표(MAPPING)가 곧 '매핑 계층'입니다.

  python3 map_csv.py data/csv > /tmp/ont-lab/imported.ttl

실제 서비스에서는 같은 역할을 W3C R2RML·RML 매핑 파일이나 Palantir 파이프라인이 맡습니다.
"""
import csv
import pathlib
import sys

from rdflib import Graph, Literal
from rdflib.namespace import RDF, XSD

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ont import EX, PREFIXES, SHOP  # noqa: E402

# 표 이름 → (기본 키 열, 클래스 결정 함수, {열: (속성, 값 종류)})
MAPPING = {
    "customers.csv": ("customer_id", lambda r: SHOP.VipCustomer if r["tier"] == "VIP" else SHOP.Customer, {
        "name": (SHOP.name, "string"), "email": (SHOP.email, "string")}),
    "orders.csv": ("order_id", lambda r: SHOP.Order, {
        "customer_id": (SHOP.placedBy, "ref"), "product_ids": (SHOP.contains, "refs"),
        "ordered_at": (SHOP.orderedAt, "date"), "status": (SHOP.status, "string")}),
}


def main(folder):
    g = Graph()
    for k, v in PREFIXES.items():
        g.bind(k, v)
    for fname, (key, cls, cols) in MAPPING.items():
        for row in csv.DictReader(open(pathlib.Path(folder) / fname, encoding="utf-8")):
            s = EX[row[key]]
            g.add((s, RDF.type, cls(row)))
            for col, (prop, kind) in cols.items():
                v = row[col].strip()
                if not v:
                    continue            # 빈 칸은 트리플을 만들지 않는다 → SHACL minCount가 잡아낸다
                if kind == "ref":
                    g.add((s, prop, EX[v]))
                elif kind == "refs":
                    for x in v.split(";"):
                        g.add((s, prop, EX[x]))
                elif kind == "date":
                    g.add((s, prop, Literal(v, datatype=XSD.date)))
                else:
                    g.add((s, prop, Literal(v)))
            if fname == "orders.csv" and row["promised_date"]:   # 한 행이 두 개체(주문, 배송)가 되는 경우
                ship = EX["s-" + row[key].split("-")[1]]
                g.add((s, SHOP.shippedAs, ship))
                g.add((ship, RDF.type, SHOP.Shipment))
                g.add((ship, SHOP.promisedDate, Literal(row["promised_date"], datatype=XSD.date)))
                g.add((ship, SHOP.shipsFrom, EX[row["warehouse"]]))
    sys.stdout.write(g.serialize(format="turtle"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/csv")
