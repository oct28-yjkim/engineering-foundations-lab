"""Optional Qdrant 07 REST routing lab. Python 3.9+ and local Docker Compose v2."""
import argparse
import csv
import http.client
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
PEERS = {"qdrant1": 16343, "qdrant2": 16344, "qdrant3": 16345}
COMMON, READ, WRITE, STATS, ROUTED = 16346, 16347, 16348, 16349, 16350
A, B = "/collections/lab_a", "/collections/lab_b"
QUERY = {"query": [1, 0], "limit": 3, "params": {"exact": True}}
PROJECT = "efl-qd-proxy-" + secrets.token_hex(6)


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def compose(*args):
    command = ["docker", "compose", "-p", PROJECT, "-f", "compose.cluster.yaml",
               "-f", "labs/proxy/compose.yaml", *args]
    subprocess.run(command, cwd=ROOT, check=True, timeout=240)


def preflight():
    endpoint = os.environ.get("DOCKER_HOST") or subprocess.check_output(
        ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
        text=True, timeout=10).strip()
    require(endpoint.startswith(("unix://", "npipe://")), "Use a local Docker engine.")
    for port in [*PEERS.values(), COMMON, READ, WRITE, STATS, ROUTED]:
        with socket.socket() as probe:
            if sys.platform.startswith("linux"):
                # A just-finished lab can leave closed TCP sockets in TIME_WAIT.
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind(("127.0.0.1", port))
                probe.listen(1)
            except OSError as exc:
                raise RuntimeError(f"Port {port} unavailable. Check existing labs.") from exc
    compose("config", "--quiet")


def request(port, method, path, body=None, timeout=85):
    # Each call uses one local connection. No HTTP redirects, retries or env proxies.
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.request(method, path, None if body is None else json.dumps(body),
                     {"Content-Type": "application/json", "Connection": "close"})
        res = conn.getresponse()
        peer = res.getheader("X-Lab-Peer")
        if peer and port in (READ, WRITE, ROUTED):
            write = method == "PUT" or path.split("?")[0].endswith("/delete")
            role = "writer" if write else "reader"
            require(res.getheader("X-Lab-Route") == role, f"Wrong route for {method} {path}")
        return res.status, peer, res.read().decode()
    finally:
        conn.close()


def api(port, method, path, body=None):
    code, peer, raw = request(port, method, path, body)
    require(code == 200, f"{port} {method} {path}: HTTP {code} {raw[:300]}")
    data = json.loads(raw)
    require(data.get("status") == "ok", raw[:300])
    if port in (COMMON, READ, WRITE, ROUTED):
        require(peer in PEERS, f"Missing coordinator on port {port}")
    else:
        peer = next(name for name, p in PEERS.items() if p == port)
    return data["result"], peer


def wait(label, test, seconds=90):
    deadline = time.monotonic() + seconds
    last = "not ready"
    while time.monotonic() < deadline:
        try:
            value = test()
            if value:
                return value
        except (OSError, http.client.HTTPException, RuntimeError, ValueError) as exc:
            last = str(exc)
        time.sleep(0.5)
    raise RuntimeError(f"{label}: timeout ({last})")


def cluster_ready():
    states = [api(p, "GET", "/cluster")[0] for p in PEERS.values()]
    leaders = {s.get("raft_info", {}).get("leader") for s in states}
    return len(leaders) == 1 and None not in leaders and all(
        len(s.get("peers", {})) == 3 for s in states)


def health(expected, reader=True, writer=True):
    status, _, raw = request(STATS, "GET", "/stats;csv", timeout=3)
    require(status == 200, f"HAProxy stats: HTTP {status}")
    rows = csv.DictReader(raw.lstrip("# ").splitlines())
    found = {row["svname"]: row["status"] for row in rows
             if row["svname"] in (*PEERS, "reader", "writer")}
    goal = {name: ("UP" if name in expected else "DOWN") for name in PEERS}
    goal.update(reader="UP" if reader else "DOWN", writer="UP" if writer else "DOWN")
    require(found == goal, f"HAProxy: {found} expected {goal}")
    for port, enabled in [(READ, reader), (WRITE, writer)]:
        if not enabled:
            continue
        code, _, count = request(port, "GET", "/_lab/ready", timeout=3)
        require(code == 200 and count.strip() == str(len(expected)), f"Port {port}: {count}")
    return found


def placement(path, count):
    owners = {i: [] for i in range(count)}
    for name, port in PEERS.items():
        info, _ = api(port, "GET", path + "/cluster")
        if info["shard_transfers"] or any(
                s["state"] != "Active" for s in info["local_shards"] + info["remote_shards"]):
            return None
        for shard in info["local_shards"]:
            owners[shard["shard_id"]].append(name)
    return owners if all(len(set(nodes)) == 2 for nodes in owners.values()) else None


def point(i):
    return {"id": i, "vector": [float(i), 1.0], "payload": {"seq": i}}


def put(port, path, *ids):
    data, peer = api(port, "PUT", path + "/points?wait=true&timeout=10",
                     {"points": [point(i) for i in ids]})
    require(data["status"] == "completed", f"Unconfirmed write: {data}")
    return peer


def query(port, path, expected):
    data, peer = api(port, "POST", path + "/points/query", QUERY)
    actual = [(p["id"], p["score"]) for p in data["points"]]
    require(actual == [(i, float(i)) for i in expected], f"Unexpected ranking: {actual}")
    return peer


def verify_all(path, ids):
    found, _ = api(READ, "POST", path + "/points?consistency=all",
                   {"ids": ids, "with_vector": True, "with_payload": True})
    require(len(found) == len(ids) and
            {p["id"]: (p["vector"], p["payload"]) for p in found} ==
            {i: (point(i)["vector"], point(i)["payload"]) for i in ids},
            f"Wrong data in {path}: {found}")
    return True


def traffic(label, read_port, write_port, expected, top=(3, 2, 1)):
    # Same deterministic upsert for every trial. Counts measure ingress only.
    writes = Counter(put(write_port, A, 1) for _ in range(12))
    reads = Counter(query(read_port, A, top) for _ in range(12))
    print(f"{label}  READ={dict(sorted(reads.items()))} WRITE={dict(sorted(writes.items()))}")
    require(set(reads) == set(writes) == set(expected), f"Unexpected ingress: {label}")


def exercise(pause):
    compose("up", "-d", "qdrant1")
    wait("bootstrap", lambda: request(16343, "GET", "/readyz", timeout=2)[0] == 200)
    compose("up", "-d", "qdrant2", "qdrant3")
    wait("3 peers and one leader", cluster_ready)
    compose("up", "-d", "edge")
    wait("proxy startup", lambda: health(PEERS))
    for path, shards, wcf in [(A, 3, 1), (B, 1, 2)]:
        api(16343, "PUT", path, {"vectors": {"size": 2, "distance": "Dot"},
            "shard_number": shards, "replication_factor": 2, "write_consistency_factor": wcf})
    a = wait("A replicas", lambda: placement(A, 3))
    b = wait("B replicas", lambda: placement(B, 1))
    print(f"A={a} B={b}")
    owner = b[0][0]
    other = next(name for name in PEERS if name not in b[0])
    direct = PEERS[owner]
    put(PEERS[other], B, 7)
    query(PEERS[other], B, [7])
    print(f"Non-owner {other}: B PUT + POST OK. Direct endpoint for trials: {owner}:{direct}")
    put(direct, A, 1, 2, 3)
    traffic("direct", direct, direct, [owner])
    traffic("common", COMMON, COMMON, PEERS)
    traffic("split ", READ, WRITE, PEERS)
    traffic("routed", ROUTED, ROUTED, PEERS)
    put(ROUTED, A, 55)
    query(ROUTED, A, [55, 3, 2])
    removed, _ = api(ROUTED, "POST", A + "/points/delete?wait=true", {"points": [55]})
    require(removed["status"] == "completed", "Unconfirmed deletion")
    result, _ = api(ROUTED, "POST", A + "/points", {"ids": [55]})
    require(result == [], "ID 55 still present")
    print("POST query/retrieve -> reader; PUT upsert and POST delete -> writer. ID 55 removed.")

    for port, method, suffix, body in [
        (READ, "PUT", "/points?wait=true", {"points": [point(88)]}),
        (READ, "POST", "/points/delete?wait=true", {"points": [1]}),
        (WRITE, "POST", "/points/query", QUERY),
        (ROUTED, "GET", "/cluster", None),
    ]:
        code, _, _ = request(port, method, A + suffix, body)
        require(code == 403, f"ACL failed: {port} {suffix} HTTP {code}")
    query(READ, A, [3, 2, 1])
    print("ACL: 4/4 forbidden requests returned HTTP 403; IDs unchanged.")
    if pause:
        input("정상 상태입니다. Enter를 누르면 B 사본 보유 피어 하나를 정지합니다. ")

    compose("stop", owner)
    live = set(PEERS) - {owner}
    print(wait("health exclusion", lambda: health(live)))
    try:
        request(direct, "GET", "/readyz", timeout=2)
    except (OSError, http.client.HTTPException):
        print(f"Direct {owner} unreachable as expected.")
    else:
        raise RuntimeError("Stopped endpoint still reachable")
    wait("remaining read path", lambda: query(COMMON, B, [7]))
    put(WRITE, A, 99)
    traffic("down  ", READ, WRITE, live, (99, 3, 2))
    code, peer, raw = request(WRITE, "PUT", B + "/points?wait=true&timeout=5",
                              {"points": [point(9)]})
    error = json.loads(raw)["status"]["error"] if peer in live and code >= 500 else ""
    require(500 <= code < 600 and peer in live and
            any(word in error.lower() for word in
                ["replica", "connect", "transport", "unavailable", "dns", "peer"]),
            f"Expected Qdrant WCF failure: HTTP {code} {peer} {raw[:300]}")
    print(f"A WCF=1: ID 99 OK. B WCF=2: HTTP {code} via {peer}, ID 9 unconfirmed.")
    if pause:
        input("피어 한 대가 내려갔습니다. Enter를 누르면 복구와 검산을 진행합니다. ")

    compose("start", owner)
    wait("peer rejoin", cluster_ready)
    wait("A recovery", lambda: placement(A, 3) == a, 150)
    wait("B recovery", lambda: placement(B, 1) == b, 150)
    print(wait("health return", lambda: health(PEERS)))
    # Explicit replay of the identical lab operation only, after peer recovery.
    put(WRITE, B, 9)
    verify_all(A, [1, 2, 3, 99])
    verify_all(B, [7, 9])
    traffic("return", COMMON, COMMON, PEERS, (99, 3, 2))
    print("Recovery: A 6/6, B 2/2 Active. consistency=all IDs, vectors, payloads OK.")

    # Separate proxy failure from replica failure. No fallback to the other role.
    compose("stop", "reader")
    wait("reader down", lambda: health(PEERS, reader=False))
    code, peer, _ = request(ROUTED, "POST", A + "/points/query", QUERY)
    require(code == 503 and not peer, f"Expected edge 503, got {code} via {peer}")
    put(ROUTED, A, 101)
    query(COMMON, A, [101, 99, 3])
    print("Reader stopped: routed READ=503, routed WRITE=200, common READ=200.")
    compose("start", "reader")
    wait("reader back", lambda: health(PEERS))
    query(ROUTED, A, [101, 99, 3])
    verify_all(A, [1, 2, 3, 99, 101])
    print("Reader restored: routed READ=200, top IDs 101,99,3.")

    compose("stop", "writer")
    wait("writer down", lambda: health(PEERS, writer=False))
    code, peer, _ = request(ROUTED, "PUT", A + "/points?wait=true", {"points": [point(102)]})
    require(code == 503 and not peer, f"Expected edge 503, got {code} via {peer}")
    query(ROUTED, A, [101, 99, 3])
    missing, _ = api(ROUTED, "POST", A + "/points?consistency=all", {"ids": [102]})
    require(missing == [], "A rejected request reached the cluster")
    print("Writer stopped: routed WRITE=503, routed READ=200. ID 102 absent.")
    compose("start", "writer")
    wait("writer back", lambda: health(PEERS))
    put(ROUTED, A, 102)
    verify_all(A, [1, 2, 3, 99, 101, 102])
    query(ROUTED, A, [102, 101, 99])
    print("Writer restored: routed WRITE=200, top IDs 102,101,99.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pause", action="store_true", help="pause before stopping and restarting a peer")
    args = parser.parse_args()
    preflight()
    print("Isolated Compose project:", PROJECT, flush=True)
    try:
        exercise(args.pause)
    except Exception:
        compose("ps", "-a")
        compose("logs", "--tail", "12")
        raise
    finally:
        compose("down", "--volumes")
    print("PASS: proxy lab and cleanup")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as error:
        sys.exit(f"FAIL: {error}")
