#!/usr/bin/env python3
"""장애 훈련용 데이터 생성 (07강).

  python3 gen_big.py chain 2000  > /tmp/ont-lab/chain.ttl     # 지역 2000단 사슬 (경로식 비용)
  python3 gen_big.py dup 40      > /tmp/ont-lab/dup.ttl       # 주문 하나에 고객 40명 (sameAs 폭증)
"""
import sys

HEAD = "@prefix shop: <https://example.org/shop#> .\n@prefix ex: <https://example.org/data/> .\n"


def chain(n):
    out = [HEAD]
    for i in range(n):
        out.append(f"ex:r{i} a shop:Region ; shop:locatedIn ex:r{i + 1} .")
    out.append(f"ex:r{n} a shop:Region ; shop:name \"지구\" .")
    return "\n".join(out)


def dup(n):
    out = [HEAD, "ex:o-dup a shop:Order ; shop:status \"PLACED\" ."]
    for i in range(n):
        out.append(f"ex:cx{i} a shop:Customer ; shop:name \"고객{i}\" ; shop:email \"c{i}@example.org\" .")
        out.append(f"ex:o-dup shop:placedBy ex:cx{i} .")
    return "\n".join(out)


if __name__ == "__main__":
    kind, n = sys.argv[1], int(sys.argv[2])
    print({"chain": chain, "dup": dup}[kind](n))
