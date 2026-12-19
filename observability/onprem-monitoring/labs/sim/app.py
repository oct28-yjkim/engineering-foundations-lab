#!/usr/bin/env python3
"""가상 서비스 'shop': web(프런트) → api(백엔드) 두 단계 호출.

- 트레이스: OpenTelemetry SDK로 span을 만들고 OTLP/HTTP로 otel-collector에 보냅니다. web→api 호출에 traceparent 헤더를 붙입니다.
- 지표: /metrics 에 OpenMetrics 형식(요청 수, 지연 히스토그램 + trace_id exemplar)을 내놓습니다.
- 로그: /var/log/app/app.log 에 JSON 한 줄씩(trace_id 포함). 서버의 Alloy 에이전트가 이 파일을 읽어 Loki로 보냅니다.
- 장애 주입: /run/sim/app_fault 파일 내용이 slow 이면 지연, error 이면 30% 500 응답 (fault app slow|error|ok).
"""
import http.client, json, os, random, socket, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from opentelemetry import propagate, trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import SpanKind, Status, StatusCode

ROLE = os.environ.get("APP_ROLE", "web")
HOST = socket.gethostname()
API = os.environ.get("API_ADDR", "api-01:8080")
SERVICE = f"shop-{ROLE}"

provider = TracerProvider(resource=Resource.create({
    "service.name": SERVICE, "host.name": HOST, "deployment.environment": "dc1"}))
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(
    endpoint=os.environ.get("OTLP_ENDPOINT", "http://otel-collector:4318/v1/traces"))))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("shop")

BUCKETS = [0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5]
lock = threading.Lock()
requests = {}            # (path, code) -> count
hist = {}                # path -> {"b": [..], "sum": s, "count": n, "ex": {le: (trace_id, value, ts)}}
logf = open("/var/log/app/app.log", "a", buffering=1)


def fault():
    try:
        with open("/run/sim/app_fault") as f:
            return f.read().strip()
    except OSError:
        return "ok"


def observe(path, code, seconds, trace_id):
    with lock:
        requests[(path, code)] = requests.get((path, code), 0) + 1
        h = hist.setdefault(path, {"b": [0] * len(BUCKETS), "sum": 0.0, "count": 0, "ex": {}})
        h["sum"] += seconds
        h["count"] += 1
        for i, le in enumerate(BUCKETS):
            if seconds <= le:
                h["b"][i] += 1
                h["ex"].setdefault(le, None)
                h["ex"][le] = (trace_id, seconds, time.time())
                break
        else:
            h["ex"]["+Inf"] = (trace_id, seconds, time.time())


def metrics_text():
    out = ["# TYPE http_requests counter", "# HELP http_requests 처리한 HTTP 요청 수."]
    with lock:
        for (path, code), n in sorted(requests.items()):
            out.append(f'http_requests_total{{service="{SERVICE}",path="{path}",code="{code}"}} {n}')
        out += ["# TYPE http_request_duration_seconds histogram",
                "# HELP http_request_duration_seconds 요청 처리 시간."]
        for path, h in sorted(hist.items()):
            cum = 0
            for i, le in enumerate(BUCKETS + ["+Inf"]):
                cum = h["count"] if le == "+Inf" else cum + h["b"][i]
                line = f'http_request_duration_seconds_bucket{{service="{SERVICE}",path="{path}",le="{le}"}} {cum}'
                ex = h["ex"].get(le)
                if ex:
                    line += f' # {{trace_id="{ex[0]}"}} {ex[1]:.4f} {ex[2]:.3f}'
                out.append(line)
            out.append(f'http_request_duration_seconds_sum{{service="{SERVICE}",path="{path}"}} {h["sum"]:.4f}')
            out.append(f'http_request_duration_seconds_count{{service="{SERVICE}",path="{path}"}} {h["count"]}')
    out.append("# EOF")
    return "\n".join(out) + "\n"


def work():
    """api의 실제 일: 평소 20~60ms, slow면 0.6~1.5s, error면 30% 확률로 실패."""
    f = fault()
    with tracer.start_as_current_span("db.query", attributes={"db.system": "postgresql", "db.statement": "SELECT * FROM items LIMIT 20"}):
        time.sleep(random.uniform(0.6, 1.5) if f == "slow" else random.uniform(0.02, 0.06))
    if f == "error" and random.random() < 0.3:
        raise RuntimeError("upstream db connection reset")
    return [{"id": i, "name": f"item-{i}"} for i in range(3)]


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/metrics":
            return self.send(200, metrics_text(), "application/openmetrics-text; version=1.0.0; charset=utf-8")
        if path == "/health":
            return self.send(200, '{"status":"ok"}')
        if path not in ("/", "/items"):
            return self.send(404, '{"error":"not found"}')
        ctx = propagate.extract(dict(self.headers))
        t0 = time.time()
        with tracer.start_as_current_span(f"GET {path}", context=ctx, kind=SpanKind.SERVER,
                                          attributes={"http.request.method": "GET", "url.path": path}) as span:
            trace_id = format(span.get_span_context().trace_id, "032x")
            code, err = 200, None
            try:
                if ROLE == "web":
                    headers = {}
                    with tracer.start_as_current_span("GET api /items", kind=SpanKind.CLIENT):
                        propagate.inject(headers)
                        c = http.client.HTTPConnection(API, timeout=5)
                        c.request("GET", "/items", headers=headers)
                        r = c.getresponse()
                        body = r.read()
                        if r.status >= 500:
                            raise RuntimeError(f"api returned {r.status}")
                    result = {"from": HOST, "items": json.loads(body)}
                else:
                    result = work()
            except Exception as e:  # noqa: BLE001
                code, err = 500, str(e)
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, err))
            span.set_attribute("http.response.status_code", code)
        dur = time.time() - t0
        observe(path, code, dur, trace_id)
        logf.write(json.dumps({
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()), "level": "error" if err else "info",
            "service": SERVICE, "msg": err or "request done", "method": "GET", "path": path,
            "status": code, "duration_ms": round(dur * 1000, 1), "trace_id": trace_id}) + "\n")
        self.send(code, json.dumps(result if not err else {"error": err}))


if __name__ == "__main__":
    print(f"{SERVICE} listening on :8080", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()
