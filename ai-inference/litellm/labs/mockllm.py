#!/usr/bin/env python3
"""OpenAI 호환 가짜 LLM 서버 (표준 라이브러리만 사용, API 키·GPU 불필요).

LiteLLM LAB에서 "공급자" 역할을 합니다. 실제 모델 대신 받은 질문을 되돌려 주고,
토큰 수는 글자 수로 어림합니다. 장애 훈련을 위해 실행 중에 오류·지연을 바꿀 수 있습니다.

환경 변수
  MOCK_NAME      응답에 찍힐 백엔드 이름 (기본 mock)
  MOCK_MODEL     /v1/models 에 보일 모델 이름 (기본 lab-model)
  MOCK_PORT      포트 (기본 8000)
  MOCK_CONTEXT   최대 입력 토큰 수, 넘으면 400 context_length_exceeded (기본 4096)

엔드포인트
  POST /v1/chat/completions   일반·스트리밍(stream=true) 응답
  POST /v1/embeddings         고정 길이(8) 가짜 벡터
  GET  /v1/models             모델 목록 (vLLM 과 같은 형식)
  GET  /health                200 OK (vLLM 과 같은 경로)
  GET  /admin/stats           받은 요청 수, 현재 모드
  POST /admin/mode            {"status":500, "latency_ms":2000, "fail_every":2, "context":100}
                              status 0 = 정상. fail_every N = N번째 요청마다 한 번 실패
  POST /admin/reset           모드와 통계 초기화
"""
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

NAME = os.environ.get("MOCK_NAME", "mock")
MODEL = os.environ.get("MOCK_MODEL", "lab-model")
PORT = int(os.environ.get("MOCK_PORT", "8000"))
DEFAULT_CONTEXT = int(os.environ.get("MOCK_CONTEXT", "4096"))

lock = threading.Lock()
state = {}


def reset():
    state.clear()
    state.update(status=0, latency_ms=0, fail_every=1, context=DEFAULT_CONTEXT,
                 requests=0, failures=0, served=0)


reset()


def tokens(text):
    # 실제 토크나이저 대신 "글자 4개 = 토큰 1개"로 어림 (최소 1)
    return max(1, len(text) // 4)


ERRORS = {
    400: ("invalid_request_error", "bad request"),
    401: ("authentication_error", "invalid api key"),
    429: ("rate_limit_error", "Rate limit reached for requests"),
    500: ("server_error", "internal server error"),
    503: ("server_error", "service unavailable: model is overloaded"),
}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # 접근 로그는 한 줄로
        print(f"[{NAME}] {self.command} {self.path} -> {args[1] if len(args) > 1 else ''}", flush=True)

    def send_json(self, code, body, headers=None):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        if self.path == "/health":
            return self.send_json(200, {"status": "ok", "backend": NAME})
        if self.path == "/v1/models":
            return self.send_json(200, {"object": "list", "data": [
                {"id": MODEL, "object": "model", "owned_by": NAME, "max_model_len": state["context"]}]})
        if self.path == "/admin/stats":
            with lock:
                return self.send_json(200, {"backend": NAME, **state})
        self.send_json(404, {"error": {"message": "not found"}})

    def do_POST(self):
        if self.path == "/admin/mode":
            body = self.read_json()
            with lock:
                for k in ("status", "latency_ms", "fail_every", "context"):
                    if k in body:
                        state[k] = int(body[k])
                return self.send_json(200, {"backend": NAME, **state})
        if self.path == "/admin/reset":
            with lock:
                reset()
            return self.send_json(200, {"backend": NAME, **state})
        if self.path == "/v1/embeddings":
            body = self.read_json()
            items = body.get("input") or [""]
            items = [items] if isinstance(items, str) else items
            data = [{"object": "embedding", "index": i,
                     "embedding": [((hash(t) >> s) % 100) / 100 for s in range(8)]} for i, t in enumerate(items)]
            n = sum(tokens(t) for t in items)
            return self.send_json(200, {"object": "list", "model": MODEL, "data": data,
                                        "usage": {"prompt_tokens": n, "total_tokens": n}})
        if self.path not in ("/v1/chat/completions", "/chat/completions"):
            return self.send_json(404, {"error": {"message": "not found"}})
        self.chat(self.read_json())

    def chat(self, body):
        with lock:
            state["requests"] += 1
            n = state["requests"]
            mode = dict(state)
        if mode["latency_ms"]:
            time.sleep(mode["latency_ms"] / 1000)
        messages = body.get("messages", [])
        prompt = " ".join(m.get("content", "") if isinstance(m.get("content"), str) else
                          " ".join(p.get("text", "") for p in m.get("content", []) if isinstance(p, dict))
                          for m in messages)
        p_tok = tokens(prompt)
        if mode["status"] and n % max(1, mode["fail_every"]) == 0:
            with lock:
                state["failures"] += 1
            kind, msg = ERRORS.get(mode["status"], ("server_error", "error"))
            headers = {"Retry-After": "1"} if mode["status"] == 429 else None
            return self.send_json(mode["status"], {"error": {"message": f"[{NAME}] {msg}", "type": kind,
                                                             "code": mode["status"]}}, headers)
        if p_tok > mode["context"]:
            with lock:
                state["failures"] += 1
            return self.send_json(400, {"error": {
                "message": f"This model's maximum context length is {mode['context']} tokens. "
                           f"However, you requested {p_tok} tokens. [{NAME}]",
                "type": "invalid_request_error", "code": "context_length_exceeded"}})
        last = messages[-1].get("content", "") if messages else ""
        last = last if isinstance(last, str) else prompt
        text = f"[{NAME} #{n}] {last}"
        max_tokens = body.get("max_tokens") or body.get("max_completion_tokens")
        words = text.split(" ")
        finish = "stop"
        if max_tokens and len(words) > int(max_tokens):
            words, finish = words[:int(max_tokens)], "length"
            text = " ".join(words)
        c_tok = tokens(text)
        rid = f"chatcmpl-{NAME}-{n}"
        created = int(time.time())
        model = body.get("model", MODEL)
        usage = {"prompt_tokens": p_tok, "completion_tokens": c_tok, "total_tokens": p_tok + c_tok}
        with lock:
            state["served"] += 1
        if not body.get("stream"):
            return self.send_json(200, {"id": rid, "object": "chat.completion", "created": created, "model": model,
                                        "choices": [{"index": 0, "finish_reason": finish,
                                                     "message": {"role": "assistant", "content": text}}],
                                        "usage": usage})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

        def emit(obj):
            self.wfile.write(f"data: {json.dumps(obj, ensure_ascii=False)}\n\n".encode())
            self.wfile.flush()

        base = {"id": rid, "object": "chat.completion.chunk", "created": created, "model": model}
        emit({**base, "choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}]})
        for i, w in enumerate(words):
            emit({**base, "choices": [{"index": 0, "delta": {"content": (" " if i else "") + w},
                                       "finish_reason": None}]})
            time.sleep(0.02)
        emit({**base, "choices": [{"index": 0, "delta": {}, "finish_reason": finish}]})
        if (body.get("stream_options") or {}).get("include_usage"):
            emit({**base, "choices": [], "usage": usage})
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()
        self.close_connection = True


if __name__ == "__main__":
    print(f"[{NAME}] model={MODEL} listening on :{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
