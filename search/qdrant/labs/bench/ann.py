#!/usr/bin/env python3
"""Qdrant ANN 벤치마크 LAB: recall@k와 QPS의 교환 관계를 hnsw_ef 값별로 잽니다.

  python3 ann.py --synthetic 100000 --dim 128                 # 군집 합성 데이터(정답은 numpy 전수 계산)
  python3 ann.py --hdf5 fashion-mnist-784-euclidean.hdf5      # ANN-Benchmarks 공식 데이터 파일(train/test/neighbors)
  python3 ann.py ... --m 32 --ef-construct 256                # 색인 파라미터 바꾸기
  python3 ann.py ... --quant int8                             # scalar quantization 켜기

ANN-Benchmarks와 같은 방식으로 질의를 하나씩 보내 recall@k와 QPS(1 클라이언트)를 셉니다.
"""
import argparse
import json
import time
import urllib.request

import numpy as np

BASE = "http://127.0.0.1:6333"
COL = "ann_bench"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # 로컬 호출은 프록시를 거치지 않음


def api(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    with OPENER.open(req, timeout=300) as r:
        return json.loads(r.read())


def synthetic(n, dim, nq, seed, spread):
    """실제 임베딩처럼 군집이 있는 데이터: 중심 1000개 주변에 정규분포로 흩뿌림. spread가 클수록 군집 경계가 흐려져 어려워짐."""
    rng = np.random.default_rng(seed)
    centers = rng.normal(size=(1000, dim)).astype(np.float32)
    pick = rng.integers(0, 1000, size=n + nq)
    x = centers[pick] + spread * rng.normal(size=(n + nq, dim)).astype(np.float32)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    return x[:n], x[n:], "Cosine"


def ground_truth(train, test, k, metric):
    out = np.empty((len(test), k), dtype=np.int64)
    for i in range(0, len(test), 100):
        q = test[i:i + 100]
        if metric == "Cosine":
            d = -(q @ train.T)
        else:  # Euclid
            d = (q * q).sum(1)[:, None] - 2 * q @ train.T + (train * train).sum(1)[None, :]
        out[i:i + 100] = np.argsort(d, axis=1)[:, :k]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", type=int, default=100000, help="합성 데이터 점 개수")
    ap.add_argument("--dim", type=int, default=128)
    ap.add_argument("--spread", type=float, default=1.0, help="합성 데이터 군집 퍼짐 정도(클수록 어려움)")
    ap.add_argument("--queries", type=int, default=1000)
    ap.add_argument("--hdf5", help="ANN-Benchmarks 형식 HDF5 파일 (pip install h5py 필요)")
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--m", type=int, default=16)
    ap.add_argument("--ef-construct", type=int, default=100)
    ap.add_argument("--quant", choices=["none", "int8"], default="none")
    ap.add_argument("--efs", default="8,16,32,64,128,256")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()

    if a.hdf5:
        import h5py
        with h5py.File(a.hdf5, "r") as f:
            train, test = np.asarray(f["train"], dtype=np.float32), np.asarray(f["test"], dtype=np.float32)[: a.queries]
            gt = np.asarray(f["neighbors"])[: a.queries, : a.k]
            metric = {"angular": "Cosine", "euclidean": "Euclid"}[f.attrs.get("distance", "euclidean")]
    else:
        train, test, metric = synthetic(a.synthetic, a.dim, a.queries, a.seed, a.spread)
        t = time.perf_counter()
        gt = ground_truth(train, test, a.k, metric)
        print(f"정답(전수 계산) {len(test)}개: {time.perf_counter() - t:.1f}s")
    print(f"train {train.shape}, test {test.shape}, metric {metric}, m={a.m}, ef_construct={a.ef_construct}, quant={a.quant}")

    api("DELETE", f"/collections/{COL}")
    body = {"vectors": {"size": train.shape[1], "distance": metric},
            "hnsw_config": {"m": a.m, "ef_construct": a.ef_construct}}
    if a.quant == "int8":
        body["quantization_config"] = {"scalar": {"type": "int8", "always_ram": True}}
    api("PUT", f"/collections/{COL}", body)

    t = time.perf_counter()
    for i in range(0, len(train), 1000):
        pts = [{"id": i + j, "vector": v.tolist()} for j, v in enumerate(train[i:i + 1000])]
        api("PUT", f"/collections/{COL}/points?wait=true", {"points": pts})
    up = time.perf_counter() - t
    time.sleep(2)
    while True:  # 최적화(HNSW 그래프 생성)가 끝나 상태가 green이 될 때까지 대기
        info = api("GET", f"/collections/{COL}")["result"]
        if info["status"] == "green":
            break
        time.sleep(1)
    print(f"업로드 {up:.1f}s, 색인 완료까지 {time.perf_counter() - t:.1f}s, indexed_vectors_count={info['indexed_vectors_count']}")
    if info["indexed_vectors_count"] < len(train) * 0.9:
        # 세그먼트가 indexing_threshold보다 작으면 HNSW를 만들지 않고 전수 검색합니다(hnsw_ef가 효과 없음)
        print("주의: 색인되지 않은 벡터가 많습니다. 작은 세그먼트는 전수 검색되므로 hnsw_ef를 바꿔도 결과가 같습니다.")

    print(f"{'search':<14}{'recall@' + str(a.k):>10}{'qps':>8}{'p50_ms':>9}{'p99_ms':>9}")
    configs = [("exact", {"exact": True})] + [(f"hnsw_ef={e}", {"hnsw_ef": int(e)}) for e in a.efs.split(",")]
    for name, params in configs:
        hits, lat = 0, []
        for qi, q in enumerate(test):
            t = time.perf_counter()
            res = api("POST", f"/collections/{COL}/points/query", {"query": q.tolist(), "limit": a.k, "params": params})
            lat.append(time.perf_counter() - t)
            hits += len({p["id"] for p in res["result"]["points"]} & set(gt[qi].tolist()))
        lat.sort()
        print(f"{name:<14}{hits / (len(test) * a.k):>10.3f}{len(lat) / sum(lat):>8.0f}"
              f"{lat[len(lat) // 2] * 1000:>9.2f}{lat[int(len(lat) * .99)] * 1000:>9.2f}")


if __name__ == "__main__":
    main()
