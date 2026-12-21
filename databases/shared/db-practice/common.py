"""Isolated, locally published, disposable containers for the DB lessons."""

import http.client
import json
import math
import os
import re
import secrets
import subprocess
import time
from collections import Counter


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def until(fn, seconds=100):
    deadline = time.monotonic() + seconds
    last = None
    while time.monotonic() < deadline:
        try:
            last = fn()
            if last:
                return last
        except Exception as exc:  # noqa: BLE001 - record last startup error from any DB driver
            last = exc
        time.sleep(1)
    raise TimeoutError(f"{fn.__name__} did not become ready: {last}")


def docker(*args, stdin=None, timeout=180):
    result = subprocess.run(
        ["docker", *args],
        text=True,
        input=stdin,
        timeout=timeout,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            re.sub(
                r"\b[a-f0-9]{28}\b",
                "[redacted]",
                (result.stderr or result.stdout)[-1200:],
            )
        )
    return result.stdout.strip()


class Lab:
    def __init__(self):
        self.id = "efldb-" + secrets.token_hex(6)
        self.label = "efl.db.practice=" + self.id
        self.pw = secrets.token_hex(14)
        self.ids = {}
        self.ports = {}

    def __enter__(self):
        endpoint = os.getenv("DOCKER_HOST") or docker(
            "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"
        )
        check(endpoint.startswith(("unix://", "npipe://")), "local Docker required")
        docker("network", "create", "--label", self.label, self.id)
        print("network", self.id)
        return self

    def start(self, name, image, ports=(), env=None, cmd=(), opts=()):
        print("start", name, image)
        flags = []
        for p in ports:
            flags.extend(["-p", f"127.0.0.1::{p}"])
        for key, value in (env or {}).items():
            flags.extend(["-e", f"{key}={value}"])
        self.ids[name] = docker(
            "run",
            "-d",
            "--label",
            self.label,
            "--name",
            self.id + "-" + name,
            "--hostname",
            name,
            "--network",
            self.id,
            "--network-alias",
            name,
            *flags,
            *opts,
            image,
            *cmd,
            timeout=480,
        )
        for p in ports:
            published = docker("port", self.ids[name], str(p))
            check(published.startswith("127.0.0.1:"), published)
            self.ports[name, p] = int(published.split(":")[-1])

    def stop(self, name):
        docker("stop", "-t", "20", self.ids[name])
        print("stopped", name)

    def restart(self, name):
        docker("start", self.ids[name])
        for n, p in list(self.ports):
            if n == name:
                published = docker("port", self.ids[n], str(p))
                check(published.startswith("127.0.0.1:"), published)
                self.ports[n, p] = int(published.split(":")[-1])
        print("started", name)

    def execute(self, name, *args, stdin=None):
        return docker("exec", "-i", self.ids[name], *args, stdin=stdin)

    def api(self, name, port, path, body=None, method=None, expected=(200, 201)):
        c = http.client.HTTPConnection("127.0.0.1", self.ports[name, port], timeout=30)
        try:
            c.request(
                method or ("GET" if body is None else "POST"),
                path,
                body
                if isinstance(body, bytes)
                else json.dumps(body).encode()
                if body is not None
                else None,
                {
                    "Content-Type": "application/x-ndjson"
                    if isinstance(body, bytes)
                    else "application/json"
                },
            )
            r = c.getresponse()
            raw = r.read().decode()
            check(r.status in expected, f"{name} {path} {r.status} {raw[:500]}")
            return json.loads(raw) if raw else None
        finally:
            c.close()

    def proxy(self, routes):
        cfg = [
            "global",
            "  maxconn 200",
            "defaults",
            "  mode tcp",
            "  timeout connect 2s",
            "  timeout client 35s",
            "  timeout server 35s",
        ]
        for port, servers in routes.items():
            cfg.extend(
                [f"listen route{port}", f"  bind :{port}", "  balance roundrobin"]
            )
            for i, addr in enumerate(servers):
                cfg.append(f"  server n{i} {addr} check inter 500ms fall 2 rise 1")
        cfg.extend(
            [
                "listen statistics",
                "  bind :8404",
                "  mode http",
                "  stats enable",
                "  stats uri /stats",
            ]
        )
        self.start(
            "proxy",
            "haproxy:3.2-alpine",
            [*routes, 8404],
            cmd=[
                "sh",
                "-ec",
                "printf '%s\\n' \"$1\" >/tmp/lab.cfg; exec haproxy -W -db -f /tmp/lab.cfg",
                "sh",
                "\n".join(cfg),
            ],
        )

    def sessions(self, port):
        import csv

        c = http.client.HTTPConnection(
            "127.0.0.1", self.ports["proxy", 8404], timeout=5
        )
        try:
            c.request("GET", "/stats;csv")
            r = c.getresponse()
            assert r.status == 200
            rows = csv.DictReader(r.read().decode().removeprefix("# ").splitlines())
            return {
                row["svname"]: int(row["stot"])
                for row in rows
                if row["pxname"] == f"route{port}" and row["svname"].startswith("n")
            }
        finally:
            c.close()

    def __exit__(self, typ, value, tb):
        # Only IDs belonging to this invocation. -v also removes anonymous image volumes.
        ids = docker("ps", "-aq", "--filter", "label=" + self.label).split()
        volumes = set()
        for cid in ids:
            for mount in json.loads(
                docker("inspect", "--format", "{{json .Mounts}}", cid)
            ):
                if mount["Type"] == "volume":
                    volumes.add(mount["Name"])
        if ids:
            docker("rm", "-fv", *ids)
        assert not volumes.intersection(docker("volume", "ls", "-q").split())
        docker("network", "rm", self.id)
        for cmd in [("ps", "-aq"), ("network", "ls", "-q")]:
            check(not docker(*cmd, "--filter", "label=" + self.label), self.id)
        print("cleanup containers=0 networks=0 volumes=0", self.id)


def compare_keys(execute):
    """Two independent sessions, one transient table per server, autocommit."""
    for peer in range(2):
        execute(peer, "CREATE TEMPORARY TABLE skew (id INT PRIMARY KEY, tenant INT)")
    for policy in ("tenant", "event"):
        samples = [[], []]
        started = time.perf_counter()
        for event in range(100):
            tenant = int(event >= 90)
            peer = (tenant if policy == "tenant" else event) % 2
            t = time.perf_counter()
            execute(peer, f"INSERT INTO skew VALUES ({event},{tenant})")
            samples[peer].append(1000 * (time.perf_counter() - t))
        seconds = time.perf_counter() - started
        counts = [int(execute(i, "SELECT count(*) FROM skew")) for i in range(2)]
        assert counts == ([90, 10] if policy == "tenant" else [50, 50])
        assert sum(execute(i, "SELECT sum(id) FROM skew") for i in range(2)) == 4950
        for i, x in enumerate(samples):
            print(
                policy,
                "server",
                i,
                "rows",
                counts[i],
                "ops/s",
                round(counts[i] / seconds, 1),
                "client p95_ms",
                round(sorted(x)[math.ceil(0.95 * len(x)) - 1], 3),
            )
            execute(i, "DELETE FROM skew")
    for peer in range(2):
        execute(peer, "DROP TABLE skew")


def measure(label, request, n=30):
    samples, hits = [], Counter()
    for i in range(n):
        t = time.perf_counter_ns()
        peer = request(i)
        samples.append((time.perf_counter_ns() - t) / 1e6)
        hits[peer] += 1
    samples.sort()
    print(
        label,
        "n",
        n,
        "hits",
        dict(hits),
        "p50/p95/p99_ms",
        [round(samples[math.ceil(n * q) - 1], 3) for q in (0.50, 0.95, 0.99)],
    )
    return hits
