"""로컬 주문 견적 전용. 결제나 재고 차감은 하지 않는다."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from queue import Queue, Full
import sys
from threading import Event, Thread
import time

from opentelemetry import context, propagate, trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import generate_latest, Histogram, CONTENT_TYPE_LATEST

ROLE, INSTANCE = os.environ["ROLE"], os.environ["REPLICA"]
provider = TracerProvider(resource=Resource.create(
    {"service.name": ROLE, "service.instance.id": INSTANCE}))
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
    endpoint="http://collector:4318/v1/traces", timeout=3), schedule_delay_millis=250))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("order-lab")
latency = Histogram("shop_request_seconds", "Elapsed handler time", ["role", "code"],
                    buckets=(.01, .025, .05, .075, .1, .125, .15, .2, .3, .5, 1, 2, 5))
logs = Queue(maxsize=256)


def push_logs():
    while True:
        entry = logs.get()
        stream = {"stream": {"service": ROLE, "instance": INSTANCE},
                  "values": [[str(time.time_ns()), json.dumps(entry)]]}
        conn = HTTPConnection("loki", 3100, timeout=2)
        try:
            conn.request("POST", "/loki/api/v1/push", json.dumps({"streams": [stream]}),
                         {"Content-Type": "application/json"})
            resp = conn.getresponse()
            resp.read()
            if resp.status != 204:
                print("Loki status", resp.status, file=sys.stderr)
        except OSError as err:
            print("Loki unavailable", type(err).__name__, file=sys.stderr)
        finally:
            conn.close()


def since(start):
    return round((time.perf_counter() - start) * 1000, 2)


if ROLE == "stock":
    import redis
    cache = redis.Redis(host="cache", socket_timeout=2, socket_connect_timeout=2)
    cache.set("stock:demo", 3)
elif ROLE == "payment":
    from psycopg_pool import ConnectionPool
    pool = ConnectionPool("host=db dbname=shop user=postgres connect_timeout=3",
                          min_size=1, max_size=1, timeout=4, kwargs={"autocommit": True})
    pool.wait(timeout=15)
    with pool.connection() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS item (id int PRIMARY KEY, price int)")
        conn.execute("INSERT INTO item VALUES (1,3000),(2,5000),(3,10000) ON CONFLICT DO NOTHING")


@contextmanager
def checkout():
    with tracer.start_as_current_span("pool.acquire"):
        conn = pool.getconn()
    try:
        yield conn
    finally:
        pool.putconn(conn)


def reserve(locked):
    # 한 연결을 잠시 점유한다. 과부하 상태에서도 대기와 실행을 구별한다.
    with pool.connection():
        locked.set()
        time.sleep(.080)


def payment(case):
    if case in ("pool", "both"):
        locked = Event()
        worker = Thread(target=reserve, args=(locked,), daemon=True)
        worker.start()
        if not locked.wait(5):
            raise TimeoutError("reservation failed")
    start = time.perf_counter()
    with checkout() as conn:
        wait = since(start)
        start = time.perf_counter()
        with tracer.start_as_current_span("db.query"):
            row = conn.execute(
                "SELECT sum(price), pg_sleep(%s) FROM item", (.100 if case == "sql" else .020,)).fetchone()
        query = since(start)
    return {"total": row[0], "wait_ms": wait, "sql_ms": query}


def call_child(name, case, parent):
    token = context.attach(parent)
    conn = HTTPConnection(name, 8000, timeout=7)
    try:
        with tracer.start_as_current_span("GET " + name, kind=trace.SpanKind.CLIENT):
            headers = {"X-Case": case}
            propagate.inject(headers)
            conn.request("GET", "/order", headers=headers)
            res = conn.getresponse()
            data = json.loads(res.read())
            if res.status != 200:
                raise ValueError("upstream failed")
            return data
    finally:
        conn.close()
        context.detach(token)


def order(case):
    time.sleep(.010)
    parent = context.get_current()
    with ThreadPoolExecutor(max_workers=2) as workers:
        stock = workers.submit(call_child, "stock", case, parent)
        pay = workers.submit(call_child, "payment", case, parent)
        s, p = stock.result(), pay.result()
    if s["trace_id"] != p["trace_id"] or (s["stock"], p["total"]) != (3, 18000):
        raise ValueError("invalid child response")
    time.sleep(.010)
    return {"stock": s["stock"], "total": p["total"], "stock_ms": s["elapsed_ms"],
            "payment_ms": p["elapsed_ms"], "wait_ms": p["wait_ms"], "sql_ms": p["sql_ms"],
            "child_trace": s["trace_id"]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, code, body, content_type="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/metrics":
            return self.respond(200, generate_latest(), CONTENT_TYPE_LATEST)
        if self.path == "/health":
            return self.respond(200, b'{"ok":true}')
        case = self.headers.get("X-Case", "normal")
        if self.path != "/order" or case not in ("normal", "pool", "sql", "both"):
            return self.send_error(400)
        start = time.perf_counter()
        ctx = propagate.extract({k.lower(): v for k, v in self.headers.items()})
        with tracer.start_as_current_span("GET /order", context=ctx, kind=trace.SpanKind.SERVER,
                                          attributes={"lab.case": case}) as span:
            tid = format(span.get_span_context().trace_id, "032x")
            try:
                if ROLE == "stock":
                    with tracer.start_as_current_span("stock.read"):
                        time.sleep(.010 if case == "both" else .040)
                        result = {"stock": int(cache.get("stock:demo"))}
                elif ROLE == "payment":
                    result = payment(case)
                else:
                    result = order(case)
                    if result.pop("child_trace") != tid:
                        raise ValueError("trace propagation failed")
                code = 200
            except Exception as err:
                span.record_exception(err)
                span.set_status(trace.Status(trace.StatusCode.ERROR))
                code, result = 503, {"error": type(err).__name__}
            elapsed = since(start)
            result.update(instance=INSTANCE, trace_id=tid, elapsed_ms=elapsed)
            span.set_attribute("http.response.status_code", code)
            latency.labels(ROLE, str(code)).observe(time.perf_counter() - start)
            try:
                logs.put_nowait(dict(result, code=code, case=case))
            except Full:
                print("log queue full", file=sys.stderr)
            self.respond(code, json.dumps(result).encode())


if __name__ == "__main__":
    Thread(target=push_logs, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
