"""한 PC에서 두 개의 HTTP 작업자 프로세스를 띄워 병렬 주문을 실측한다."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from contextlib import contextmanager
from multiprocessing import Pipe, Process
import json
import secrets
import time

# (재고 조회, DB 연결 대기, SQL 실행)을 밀리초 단위로 모사한다.
CASES = {"base": (40, 80, 20), "stock": (10, 80, 20), "pool": (40, 10, 20),
         "both": (10, 10, 20), "sql": (40, 10, 90)}


def worker(pipe, role):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            case = self.path[1:]
            if case not in CASES:
                return self.send_error(404)
            stock, wait, sql = CASES[case]
            if role == "stock":
                time.sleep(stock / 1000)
                value = 3
            else:
                time.sleep(wait / 1000)
                time.sleep(sql / 1000)
                value = sum([3000, 5000, 10000])
            body = json.dumps({"value": value, "header": self.headers.get("traceparent"),
                               "span_id": secrets.token_hex(8)}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.timeout = .1
        pipe.send(server.server_port)
        while not pipe.poll():
            server.handle_request()


@contextmanager
def workers():
    running, ports = [], {}
    try:
        for role in ("stock", "payment"):
            control, remote = Pipe()
            child = Process(target=worker, args=(remote, role), daemon=True)
            child.start()
            remote.close()
            running.append((child, control))
            if not control.poll(5):
                raise TimeoutError(role)
            ports[role] = control.recv()
        with ThreadPoolExecutor(max_workers=2) as executor:
            yield executor, ports
    finally:
        for child, control in running:
            if child.is_alive():
                try:
                    control.send("stop")
                except BrokenPipeError:
                    pass
            control.close()
            child.join(1)
            if child.is_alive():
                child.terminate()
                child.join(2)


def fetch(port, case, parent):
    client = HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        client.request("GET", "/" + case, headers={"traceparent": parent})
        response = client.getresponse()
        if response.status != 200:
            raise RuntimeError(response.status)
        return json.loads(response.read()), time.perf_counter_ns()
    finally:
        client.close()


def request(runtime, case, parallel=True):
    executor, ports = runtime
    tid = secrets.token_hex(16)
    headers = {role: f"00-{tid}-{secrets.token_hex(8)}-01" for role in ports}
    start = time.perf_counter_ns()
    time.sleep(.010)
    if parallel:
        jobs = {r: executor.submit(fetch, port, case, headers[r]) for r, port in ports.items()}
        rows = {r: job.result() for r, job in jobs.items()}
    else:
        rows = {r: fetch(port, case, headers[r]) for r, port in ports.items()}
    time.sleep(.010)
    elapsed = (time.perf_counter_ns() - start) / 1e6
    if [rows[r][0]["value"] for r in ("stock", "payment")] != [3, 18000]:
        raise ValueError("order mismatch")
    if any(rows[r][0]["header"] != h for r, h in headers.items()):
        raise ValueError("traceparent mismatch")
    return elapsed, max(rows, key=lambda r: rows[r][1]), rows


def measure(mode):
    with workers() as runtime:
        request(runtime, "base")
        if mode == "trace":
            _, _, rows = request(runtime, "base")
            for role, (r, _) in rows.items():
                print(role, "traceparent=" + r["header"], "server_span=" + r["span_id"])
            print("matched=2/2 stock=3 total=18000")
            return
        runs = ([("base", False), ("base", True)] if mode == "start" else
                [(k, True) for k in ("base", "stock", "pool", "both", "base")])
        for case, parallel in runs:
            timings = [request(runtime, case, parallel) for _ in range(5)]
            wall, last, _ = sorted(timings, key=lambda x: x[0])[2]
            print("parallel" if parallel else "serial", case, "ok=5/5",
                  f"median_ms={wall:.2f} last={last}")
