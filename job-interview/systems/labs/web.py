"""Bookstore labs 01, 02, 06 and 07. Run in a fresh, isolated Compose project."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import secrets
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, ProxyHandler, Request

ROOT = Path(__file__).resolve().parent
PROJECT = "efl-book-" + secrets.token_hex(6)


def compose(*args, data=None):
    result = subprocess.run(
        ["docker", "compose", "-p", PROJECT, "-f", "compose.yaml", "--profile", "sql", "--profile", "dns", *args],
        cwd=ROOT, input=data, stdout=subprocess.PIPE, encoding="utf-8", check=True)
    return result.stdout.strip()


def get(url, **headers):
    client = build_opener(ProxyHandler({}))
    req = Request(url, headers={"X-" + k: v for k, v in headers.items()})
    try:
        with client.open(req, timeout=8) as r:
            return r.status, r.read().decode()
    except HTTPError as err:
        err.close()
        return err.code, ""


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def gateway(url):
    for case, expected in (("normal", 200), ("refused", 502), ("slow", 504), ("recovered", 200)):
        codes = Counter()
        for _ in range(30):
            status, body = get(url + "/order", Case=case)
            codes[status] += 1
            if status == 200:
                check(body == "3 18000", "Unexpected quantity or total")
        print(case, dict(codes), flush=True)
        check(set(codes) == {200, expected}, "Inspect backend routing or timeout")
        if case == "slow":
            time.sleep(0.7)
    logs = compose("logs", "--no-color", "--no-log-prefix", "gateway")
    for code in [502, 504]:
        row = next((s for s in logs.splitlines() if s.startswith(f"status={code} ")), None)
        check(row, f"Missing {code} access log")
        print(row)
    tail = [s for s in logs.splitlines() if s.startswith("status=")][-30:]
    check(len(tail) == 30 and all("status=200 " in s for s in tail), "Incomplete recovery")
    check(all(any(f":{port} " in s for s in tail) for port in (8101, 8102, 8103)), "Backend missing")


def php(url):
    def status():
        code, payload = get(url + "/status?json")
        check(code == 200, "FPM status unavailable")
        state = json.loads(payload)
        return tuple(state[k] for k in ("active processes", "idle processes", "listen queue"))

    print("phase    active idle queue")
    print("before", *status())
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = [pool.submit(get, url + "/php", Wait="busy") for _ in range(6)]
        for _ in range(30):
            time.sleep(0.04)
            peak = status()
            if peak[0] == 2 and peak[2] > 0:
                break
        print("during", *peak)
        check(peak[0] == 2 and peak[1] == 0 and peak[2] > 0, "Queue was not observed")
        check(get(url + "/static") == (200, "ready"), "Static page failed")
        check(all(job.result() == (200, "3 18000") for job in jobs), "Order mismatch")
    for _ in range(30):
        time.sleep(0.04)
        final = status()
        if final == (0, 2, 0):
            break
    print("after", *final)
    check(final == (0, 2, 0) and get(url + "/php") == (200, "3 18000"), "Pool did not recover")


def dns():
    compose("up", "-d", "resolver")
    prefix = ("exec", "-T", "resolver", "getent")
    for source in ("dns", "files", "default"):
        selection = () if source == "default" else ("-s", source)
        try:
            answer = compose(*prefix, *selection, "ahostsv4", "gateway")
        except subprocess.CalledProcessError as exc:
            if source != "files" or exc.returncode != 2:
                raise
            answer = ""
        print(source, answer.split()[0] if answer else "no match")
        check(bool(answer) == (source != "files"), "Unexpected lookup result")
    print(compose("exec", "-T", "resolver", "python3", "-c",
                  "import http.client; c=http.client.HTTPConnection('gateway',8080,timeout=3); "
                  "c.request('GET','/order'); r=c.getresponse(); body=r.read(); "
                  "print(r.status,body); assert (r.status,body)==(200,b'3 18000')"))


def mysql():
    data = (ROOT / "orders.sql").read_text(encoding="utf-8")
    out = compose("exec", "-T", "db", "mysql", "-B", "-r", "-N", "-ulearner", "-plocal-only",
                  "practice", data=data)
    print(out)
    before, rest = out.split("AFTER")
    after, _ = rest.split("RARE")
    for segment in (before, after):
        ids = [int(line) for line in segment.splitlines() if line.isdigit()]
        check(ids == list(range(8000, 7980, -1)), "Changed order or missing ID")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["gateway", "dns", "php", "mysql", "all"])
    case = parser.parse_args().case
    print("Temporary project", PROJECT, flush=True)
    try:
        if case != "mysql":
            compose("up", "-d", "gateway")
            port = compose("port", "gateway", "8080").split(":")[-1]
            url = "http://127.0.0.1:" + str(int(port))
            for _ in range(60):
                try:
                    if get(url + "/php") == (200, "3 18000"):
                        break
                except (URLError, OSError):
                    pass
                time.sleep(0.2)
            else:
                raise RuntimeError("Gateway did not start")
            if case in ("gateway", "all"):
                gateway(url)
            if case in ("dns", "all"):
                dns()
            if case in ("php", "all"):
                php(url)
        if case in ("mysql", "all"):
            compose("up", "-d", "--wait", "--wait-timeout", "140", "db")
            mysql()
        print("PASS", case)
    finally:
        compose("down", "-v")


if __name__ == "__main__":
    main()
