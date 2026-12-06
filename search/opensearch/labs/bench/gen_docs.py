#!/usr/bin/env python3
"""OpenSearch Benchmark 로컬 워크로드용 합성 웹 접근 로그를 만듭니다(공식 http_logs 워크로드와 비슷한 필드).
사용: python3 gen_docs.py 200000 > logs-lab/documents.json  → 출력 마지막 줄의 document-count/bytes를 workload.json에 반영
"""
import json
import random
import sys

n = int(sys.argv[1]) if len(sys.argv) > 1 else 200000
rnd = random.Random(42)
paths = [f"/api/v1/{r}/{i}" for r in ("orders", "users", "items", "search", "cart") for i in range(40)]
total = 0
for i in range(n):
    doc = {
        "@timestamp": 1764547200000 + i * 1000 + rnd.randrange(1000),  # 2025-12-01부터 초당 1건
        "clientip": f"10.{rnd.randrange(256)}.{rnd.randrange(256)}.{rnd.randrange(256)}",
        "request": f"GET {rnd.choice(paths)} HTTP/1.1",
        "status": rnd.choices([200, 201, 301, 404, 500, 503], weights=[80, 5, 3, 8, 3, 1])[0],
        "size": int(rnd.lognormvariate(8, 1.2)),
        "latency_ms": round(rnd.lognormvariate(3, 0.8), 2),
    }
    line = json.dumps(doc, separators=(",", ":")) + "\n"
    total += len(line.encode())
    sys.stdout.write(line)
print(f"document-count={n} uncompressed-bytes={total}", file=sys.stderr)
