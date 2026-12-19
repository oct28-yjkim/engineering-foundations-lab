"""Track a custom shard across four peers. No shared volume or fixed host port."""

from common import measure, until


def run(lab):
    names = []

    def api(n, path, body=None, method=None):
        r = lab.api(n, 6333, path, body, method)
        assert r["status"] == "ok", r
        return r["result"]

    def peer(i):
        name = f"q{i}"
        cmd = ["./entrypoint.sh", "--uri", f"http://{name}:6335"]
        if i != 1:
            cmd += ["--bootstrap", "http://q1:6335"]
        lab.start(
            name,
            "qdrant/qdrant:v1.19.1",
            [6333],
            {"QDRANT__CLUSTER__ENABLED": "true", "QDRANT__TELEMETRY_DISABLED": "true"},
            cmd,
            ["--cpus", "1", "--memory", "1g"],
        )
        names.append(name)
        until(lambda: all(len(api(n, "/cluster")["peers"]) == i for n in names))
        return api(name, "/cluster")["peer_id"]

    ids = {peer(i): f"q{i}" for i in (1, 2, 3)}
    path = "/collections/shops"
    api(
        "q1",
        path,
        {
            "vectors": {"size": 4, "distance": "Dot"},
            "sharding_method": "custom",
            "replication_factor": 2,
            "write_consistency_factor": 2,
        },
        "PUT",
    )
    for key in ["vip", "small"]:
        api(
            "q1",
            path + "/shards",
            {"shard_key": key, "shards_number": 1, "replication_factor": 2},
            "PUT",
        )

    def copies():
        out = set()
        for p, n in ids.items():
            state = api(n, path + "/cluster")
            if state["shard_transfers"]:
                return set()
            for shard in state["local_shards"]:
                if shard["state"] != "Active":
                    return set()
                out.add((shard["shard_key"], shard["shard_id"], p))
        return out

    until(lambda: len(copies()) == 4)

    def put(key, start, n, version):
        body = {
            "shard_key": key,
            "points": [
                {
                    "id": i,
                    "vector": [1.0, 0.0, 0.0, 0.0],
                    "payload": {
                        "tenant": key,
                        "version": version,
                        "padding": "a" * 256,
                    },
                }
                for i in range(start, start + n)
            ],
        }
        assert (
            api("q2", path + "/points?wait=true", body, "PUT")["status"] == "completed"
        )

    for i in range(0, 1000, 100):
        put("vip", i, 100, 1)
    put("small", 1000, 100, 1)

    def query(i):
        b = {
            "query": [1.0, 0.0, 0.0, 0.0],
            "limit": 5,
            "with_payload": True,
            "params": {"exact": True},
        }
        if i % 2:
            b["shard_key"] = "vip"
        rows = api("q3", path + "/points/query", b)["points"]
        assert len(rows) == 5
        if i % 2:
            assert all(r["payload"]["tenant"] == "vip" for r in rows)
        return "vip" if i % 2 else "all"

    measure("scope", query)
    import http.client
    import json
    import time

    lab.proxy({6333: [n + ":6333" for n in names], 6334: [n + ":6334" for n in names]})

    def current(conn):
        conn.request("GET", "/cluster")
        r = conn.getresponse()
        assert r.status == 200
        return ids[json.loads(r.read())["result"]["peer_id"]]

    def fresh(_):
        conn = http.client.HTTPConnection(
            "127.0.0.1", lab.ports["proxy", 6333], timeout=10
        )
        try:
            return current(conn)
        finally:
            conn.close()

    until(lambda: fresh(0))
    assert len(measure("new connections", fresh, 12)) == 3
    conn = http.client.HTTPConnection("127.0.0.1", lab.ports["proxy", 6333], timeout=10)
    try:
        assert len(measure("reused connection", lambda _: current(conn), 12)) == 1
    finally:
        conn.close()

    import grpc

    with grpc.insecure_channel(f"127.0.0.1:{lab.ports['proxy', 6334]}") as channel:
        check = channel.unary_unary("/qdrant.Qdrant/HealthCheck")
        for _ in range(12):
            assert b"1.19.1" in check(b"", timeout=8)
    sessions = lab.sessions(6334)
    print("12 gRPC health calls, TCP sessions", sessions)
    assert sorted(sessions.values()) == [0, 0, 1]

    def cpu(n):
        stat = lab.execute(
            n, "sh", "-c", "grep -h ' (qdrant) ' /proc/[0-9]*/stat | head -1"
        )
        assert stat, "Qdrant process statistics missing"
        fields = stat.rsplit(")", 1)[1].split()
        return int(fields[11]) + int(fields[12])

    baseline = [cpu(n) for n in names]
    began = time.monotonic()
    for i in range(150):
        put("vip", i, 1, 1)
        query(1)
    print(
        "vip mixed 150 reads + 150 writes ops/s",
        round(300 / (time.monotonic() - began), 1),
    )
    for n, prev in zip(names, baseline, strict=True):
        print(
            n,
            "qdrant CPU ticks",
            cpu(n) - prev,
            "collection KiB",
            lab.execute(n, "du", "-sk", "/qdrant/storage/collections/shops").split()[0],
        )
    for n in names:
        state = api(n, path + "/cluster")
        print(
            n,
            "shard/key/points",
            [
                (s["shard_id"], s["shard_key"], s["points_count"])
                for s in state["local_shards"]
            ],
        )
    # Two independent builds expose a real optimizer time series without changing user data.

    for budget in (1, 2):
        idx = "/collections/index" + str(budget)
        api(
            "q1",
            idx,
            {
                "vectors": {"size": 32, "distance": "Dot"},
                "shard_number": 1,
                "optimizers_config": {
                    "indexing_threshold": 100,
                    "max_optimization_threads": budget,
                },
                "hnsw_config": {"max_indexing_threads": budget},
            },
            "PUT",
        )
        trend = []

        def sample(idx=idx, trend=trend):
            info = api("q1", idx)
            state = (
                info["status"],
                info["points_count"],
                info["indexed_vectors_count"],
                info["segments_count"],
            )
            if not trend or state != trend[-1]:
                trend.append(state)
            return state[0] == "green" and state[1] >= 4000 and state[2] > 0

        start = time.monotonic()
        searches = []
        for base in range(0, 4000, 500):
            batch = [
                {"id": i, "vector": [(i * (j + 1) % 71) / 71 for j in range(32)]}
                for i in range(base, base + 500)
            ]
            api("q1", idx + "/points?wait=true", {"points": batch}, "PUT")
            sample()
            for _ in range(15):
                t = time.perf_counter()
                assert api(
                    "q1", idx + "/points/query", {"query": [1.0] * 32, "limit": 1}
                )["points"]
                searches.append((time.perf_counter() - t) * 1000)
        print("queries 120 p99_ms", round(sorted(searches)[118], 3))
        until(sample, 120)
        assert api("q1", idx + "/points/count", {"exact": True})["count"] == 4000
        print(
            "index threads",
            budget,
            "s",
            round(time.monotonic() - start, 2),
            "samples",
            trend,
        )
    before = copies()
    assert len(before) == 4
    target = peer(4)
    ids[target] = "q4"
    until(lambda: copies() == before)
    key, sid, src = next(x for x in before if x[0] == "vip")

    def transfer(action, a, b):
        body = {action: {"shard_id": sid, "from_peer_id": a, "to_peer_id": b}}
        api("q1", path + "/cluster", body)

    transfer("move_shard", src, target)
    put("vip", 7, 1, 2)
    moved = before - {(key, sid, src)} | {(key, sid, target)}
    until(lambda: copies() == moved)
    transfer("replicate_shard", target, src)
    until(lambda: copies() == moved | {(key, sid, src)})

    def verify(n):
        records = api(
            n,
            path + "/points?consistency=all",
            {"ids": [7], "shard_key": "vip", "with_vector": True, "with_payload": True},
        )
        assert len(records) == 1 and records[0]["payload"]["version"] == 2
        assert records[0]["vector"] == [1.0, 0.0, 0.0, 0.0]

    for n in names:
        verify(n)
    for key, n in [("vip", 1000), ("small", 100)]:
        assert (
            api("q1", path + "/points/count", {"exact": True, "shard_key": key})[
                "count"
            ]
            == n
        )
    api("q1", path + "/cluster", {"drop_replica": {"shard_id": sid, "peer_id": target}})
    until(lambda: copies() == before)
    verify("q4")
    print("tenant sizes=1000/100 copies=4->4->5->4 ID 7 version=2 all peers verified")
