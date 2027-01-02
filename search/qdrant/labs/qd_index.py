#!/usr/bin/env python3
"""Qdrant 쓰기·인덱스 LAB 도우미(표준 라이브러리만). 강의 03·04에서 씁니다.

  qd_index.py load NAME [--n 20000] [--dim 64] [--spread 2.0] [--no-wait]
      합성 군집 벡터를 1,000개씩 넣습니다. --no-wait면 wait=false(WAL 기록만 확인).
  qd_index.py wait NAME [--timeout 120]
      컬렉션이 green이 되고 인덱스된 벡터가 포인트 수와 같아질 때까지 기다립니다.
  qd_index.py recall NAME --efs 10,40,100 [--queries 50] [--no-rescore]
      exact=true 정답 대비 HNSW 결과의 recall@10을 hnsw_ef별로 셉니다.

같은 --seed·--dim·--spread·--n이면 데이터와 쿼리가 항상 같습니다(random.Random).
쿼리는 적재한 n개 바로 뒤에 같은 생성기로 만든 점들이라 데이터에는 들어 있지 않습니다.
대상은 QDRANT_URL(기본 http://127.0.0.1:16333)입니다.
"""
import argparse
import json
import os
import random
import sys
import time
import urllib.request

BASE = os.environ.get("QDRANT_URL", "http://127.0.0.1:16333")
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # 로컬 호출은 프록시를 거치지 않음
CENTERS = 50


def api(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with OPENER.open(req, timeout=120) as r:
        return json.loads(r.read())


def vectors(count, dim, seed, spread):
    """중심 50개 주변에 정규분포로 흩뿌린 점. spread가 클수록 군집 경계가 흐려져 근사 검색이 어려워집니다."""
    rng = random.Random(seed)
    centers = [[rng.gauss(0, 1) for _ in range(dim)] for _ in range(CENTERS)]
    out = []
    for _ in range(count):
        c = centers[rng.randrange(CENTERS)]
        out.append([round(x + spread * rng.gauss(0, 1), 4) for x in c])
    return out


def cmd_load(a):
    vs = vectors(a.n, a.dim, a.seed, a.spread)
    wait = "false" if a.no_wait else "true"
    last = None
    for i in range(0, a.n, 1000):
        pts = [{"id": j + 1, "vector": vs[j]} for j in range(i, min(i + 1000, a.n))]
        last = api("PUT", f"/collections/{a.name}/points?wait={wait}", {"points": pts})["result"]
    print(f"적재 {a.n}개 dim={a.dim} 요청 {(a.n + 999) // 1000}번, 마지막 응답 status={last['status']}")


def cmd_wait(a):
    t0 = time.time()
    r = {}
    while time.time() - t0 < a.timeout:
        r = api("GET", f"/collections/{a.name}")["result"]
        if r["status"] == "green" and r.get("indexed_vectors_count", 0) >= r["points_count"]:
            print(f"status=green points={r['points_count']} indexed={r['indexed_vectors_count']}")
            return 0
        time.sleep(0.5)
    print(f"FAIL: {a.timeout}초 안에 끝나지 않음 status={r.get('status')} indexed={r.get('indexed_vectors_count')}")
    return 1


def cmd_recall(a):
    qs = vectors(a.n + a.queries, a.dim, a.seed, a.spread)[a.n:]
    exact = []
    for q in qs:
        r = api("POST", f"/collections/{a.name}/points/query",
                {"query": q, "limit": 10, "params": {"exact": True}})
        exact.append({p["id"] for p in r["result"]["points"]})
    print(f"{'search':<14}{'recall@10':>10}")
    for ef in [int(x) for x in a.efs.split(",")]:
        params = {"hnsw_ef": ef}
        if a.no_rescore:
            params["quantization"] = {"rescore": False}
        hit = 0
        for q, gt in zip(qs, exact):
            r = api("POST", f"/collections/{a.name}/points/query", {"query": q, "limit": 10, "params": params})
            hit += len(gt & {p["id"] for p in r["result"]["points"]})
        print(f"{'hnsw_ef=' + str(ef):<14}{hit / (10 * len(qs)):>10.3f}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("load", "recall"):
        p = sub.add_parser(name)
        p.add_argument("name")
        p.add_argument("--n", type=int, default=20000)
        p.add_argument("--dim", type=int, default=64)
        p.add_argument("--spread", type=float, default=2.0)
        p.add_argument("--seed", type=int, default=7)
    sub.choices["load"].add_argument("--no-wait", action="store_true")
    sub.choices["recall"].add_argument("--efs", default="10,40,100")
    sub.choices["recall"].add_argument("--queries", type=int, default=50)
    sub.choices["recall"].add_argument("--no-rescore", action="store_true")
    p = sub.add_parser("wait")
    p.add_argument("name")
    p.add_argument("--timeout", type=int, default=120)
    a = ap.parse_args(argv)
    return {"load": cmd_load, "wait": cmd_wait, "recall": cmd_recall}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
