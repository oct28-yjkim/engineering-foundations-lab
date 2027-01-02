#!/usr/bin/env python3
"""GPU 없이 vLLM의 '포화' 동작과 Prometheus 지표를 흉내 내는 서버 (표준 라이브러리만 사용).

- 동시에 처리할 수 있는 요청 수(--slots, vLLM의 배치 자리)를 넘으면 나머지는 대기열에 쌓입니다.
- 요청 하나는 prefill(--prefill-ms) 후 출력 토큰마다 --tpot-ms 씩 걸립니다.
- /metrics 에 vLLM과 같은 이름의 지표를 냅니다:
    vllm:num_requests_running, vllm:num_requests_waiting,
    vllm:time_to_first_token_seconds, vllm:e2e_request_latency_seconds (histogram)
- POST /v1/completions 는 OpenAI 형식의 짧은 응답을 돌려줍니다.

    python3 fake_vllm.py --port 8000 --slots 8 --prefill-ms 80 --tpot-ms 20
"""
import argparse, json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BUCKETS = [0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 20, 40, float("inf")]


class Hist:
    def __init__(self):
        self.counts = [0] * len(BUCKETS)
        self.total = 0.0
        self.n = 0

    def observe(self, v):
        for i, b in enumerate(BUCKETS):
            if v <= b:
                self.counts[i] += 1
        self.total += v
        self.n += 1

    def render(self, name, model):
        out = [f"# TYPE {name} histogram"]
        for b, c in zip(BUCKETS, self.counts):
            le = "+Inf" if b == float("inf") else repr(b)
            out.append(f'{name}_bucket{{model_name="{model}",le="{le}"}} {c}')
        out.append(f'{name}_sum{{model_name="{model}"}} {self.total}')
        out.append(f'{name}_count{{model_name="{model}"}} {self.n}')
        return out


class State:
    def __init__(self, slots):
        self.lock = threading.Lock()
        self.slots = threading.Semaphore(slots)
        self.running = 0
        self.waiting = 0
        self.ttft = Hist()
        self.e2e = Hist()
        self.done = 0


def make_handler(st, a):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, body, ctype="application/json"):
            data = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/health":
                return self._send(200, "{}")
            if self.path == "/v1/models":
                return self._send(200, json.dumps({"data": [{"id": a.model}]}))
            if self.path == "/metrics":
                with st.lock:
                    lines = [
                        "# TYPE vllm:num_requests_running gauge",
                        f'vllm:num_requests_running{{model_name="{a.model}"}} {st.running}',
                        "# TYPE vllm:num_requests_waiting gauge",
                        f'vllm:num_requests_waiting{{model_name="{a.model}"}} {st.waiting}',
                        "# TYPE vllm:request_success_total counter",
                        f'vllm:request_success_total{{model_name="{a.model}"}} {st.done}',
                    ]
                    lines += st.ttft.render("vllm:time_to_first_token_seconds", a.model)
                    lines += st.e2e.render("vllm:e2e_request_latency_seconds", a.model)
                return self._send(200, "\n".join(lines) + "\n", "text/plain; version=0.0.4")
            self._send(404, "{}")

        def do_POST(self):
            if self.path not in ("/v1/completions", "/v1/chat/completions"):
                return self._send(404, "{}")
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            max_tokens = int(body.get("max_tokens", a.max_tokens))
            t0 = time.monotonic()
            with st.lock:
                st.waiting += 1
            st.slots.acquire()                       # 배치 자리가 날 때까지 대기열에서 기다림
            with st.lock:
                st.waiting -= 1
                st.running += 1
            try:
                time.sleep(a.prefill_ms / 1000)      # prefill
                ttft = time.monotonic() - t0
                time.sleep(max_tokens * a.tpot_ms / 1000)   # decode
            finally:
                st.slots.release()
            e2e = time.monotonic() - t0
            with st.lock:
                st.running -= 1
                st.done += 1
                st.ttft.observe(ttft)
                st.e2e.observe(e2e)
            self._send(200, json.dumps({
                "object": "text_completion", "model": a.model,
                "choices": [{"index": 0, "text": " ok" * max_tokens, "finish_reason": "length"}],
                "usage": {"completion_tokens": max_tokens},
            }))
    return H


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--slots", type=int, default=8, help="동시에 처리하는 요청 수 (vLLM 배치 자리)")
    p.add_argument("--prefill-ms", type=float, default=80)
    p.add_argument("--tpot-ms", type=float, default=20, help="출력 토큰 하나당 시간")
    p.add_argument("--max-tokens", type=int, default=32)
    p.add_argument("--model", default="fake-llm")
    a = p.parse_args()
    st = State(a.slots)
    srv = ThreadingHTTPServer(("0.0.0.0", a.port), make_handler(st, a))
    srv.daemon_threads = True
    print(f"fake vLLM on :{a.port} slots={a.slots} prefill={a.prefill_ms}ms tpot={a.tpot_ms}ms", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
