"""Closed-loop HTTP load for a local vLLM or TEI server; stdlib only."""
import argparse
import concurrent.futures
import hashlib
import http.client
import json
import math
import threading
import time
from urllib.parse import urlsplit
from common import bounded, percentile, save, utc

MAX_BODY = 8 * 1024 * 1024


def endpoint(value):
    url = urlsplit(value)
    if (url.scheme != "http" or url.hostname not in ("127.0.0.1", "localhost", "::1")
            or url.username or url.password or url.query or url.fragment
            or url.path not in ("", "/")):
        raise ValueError("use a loopback HTTP base URL, e.g. http://127.0.0.1:18351")
    return url


def payload(args):
    if args.kind == "tei":
        return {"inputs": [f"Document {i}. " + "A cat sleeps. " * args.repeat
                           for i in range(args.batch)], "truncate": False, "normalize": True}
    body = {"model": args.model, "messages": [{"role": "user", "content":
            "Name one color. " * args.repeat}], "max_tokens": args.max_tokens,
            "temperature": 0, "stream": args.stream}
    if args.stream:
        body["stream_options"] = {"include_usage": True}
    return body


def validate_response(kind, body, batch, dimension):
    if kind == "tei":
        if not isinstance(body, list) or len(body) != batch:
            raise ValueError("wrong embedding count")
        for vector in body:
            if (not isinstance(vector, list) or len(vector) != dimension
                    or not all(isinstance(x, (float, int)) and not isinstance(x, bool)
                               and math.isfinite(x) for x in vector)):
                raise ValueError("wrong embedding dimension or nonfinite value")
            if abs(math.sqrt(sum(x*x for x in vector)) - 1) > .01:
                raise ValueError("embedding norm differs from requested normalization")
        return {"texts": batch}
    text = body["choices"][0]["message"]["content"]
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty generated content")
    usage = body.get("usage") or {}
    return {"response_excerpt": text[:256], "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens")}


def request(args, data):
    url = endpoint(args.url)
    path = "/embed" if args.kind == "tei" else "/v1/chat/completions"
    started = time.monotonic()
    row = {"utc": utc(), "ok": False, "status": None}
    conn = http.client.HTTPConnection(url.hostname, url.port or 80, timeout=args.timeout)
    try:
        conn.request("POST", path, body=data, headers={"Content-Type": "application/json"})
        sock = conn.sock
        response = conn.getresponse()
        row["status"] = response.status
        if response.status != 200:
            row["error"] = response.read(4096).decode("utf-8", errors="replace")
            return row
        if args.kind == "vllm" and args.stream:
            first, last, gaps, count, total, done, usage = None, None, [], 0, 0, False, {}
            contents = []
            while True:
                remaining = args.timeout - (time.monotonic() - started)
                if remaining <= 0:
                    raise TimeoutError("total stream deadline exceeded")
                if sock is not None:
                    sock.settimeout(remaining)
                line = response.readline(65537)
                total += len(line)
                if len(line) > 65536 or total > MAX_BODY:
                    raise ValueError("response exceeds lab byte limit")
                if not line:
                    break
                if not line.startswith(b"data:"):
                    continue
                value = line[5:].strip()
                if value == b"[DONE]":
                    done = True
                    break
                event = json.loads(value)
                usage = event.get("usage") or usage
                choices = event.get("choices") or []
                text = choices[0].get("delta", {}).get("content") if choices else None
                if text:
                    contents.append(text)
                    now = time.monotonic()
                    first = first if first is not None else now
                    if last is not None:
                        gaps.append(now - last)
                    last = now
                    count += 1
            if not done or first is None:
                raise ValueError("incomplete stream or no content chunks")
            row.update(response_excerpt="".join(contents)[:256], first_content_seconds=first-started, content_chunks=count,
                       content_chunk_gap_p95_seconds=percentile(gaps, .95),
                       prompt_tokens=usage.get("prompt_tokens"),
                       completion_tokens=usage.get("completion_tokens"))
        else:
            chunks, total = [], 0
            while True:
                remaining = args.timeout - (time.monotonic() - started)
                if remaining <= 0:
                    raise TimeoutError("total response deadline exceeded")
                if sock is not None:
                    sock.settimeout(remaining)
                chunk = response.read1(min(65536, MAX_BODY + 1 - total))
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_BODY:
                    raise ValueError("response exceeds lab byte limit")
                chunks.append(chunk)
            body = b"".join(chunks)
            row.update(validate_response(args.kind, json.loads(body), args.batch, args.dimension))
        row["ok"] = True
    except (OSError, ValueError, KeyError, IndexError, TypeError, http.client.HTTPException) as error:
        row["error"] = f"{type(error).__name__}: {error}"
    finally:
        conn.close()
        row["e2e_seconds"] = time.monotonic() - started
    return row


def run(args):
    endpoint(args.url)
    data = json.dumps(payload(args)).encode()
    warmup = request(args, data)
    if not warmup["ok"]:
        save(args.output, {"phase": "warmup_failed", "response": warmup})
        return 1
    start = time.monotonic()
    deadline = start + args.seconds
    rows, lock, stop = [], threading.Lock(), threading.Event()
    submitted = 0
    def worker():
        nonlocal submitted
        while not stop.is_set():
            with lock:
                if time.monotonic() >= deadline or submitted >= args.max_requests:
                    return
                submitted += 1
                number = submitted
            row = request(args, data)
            row["request_id"] = number
            with lock:
                rows.append(row)
            if not row["ok"] or row["e2e_seconds"] > args.stop_latency:
                stop.set()  # At most concurrency-1 other requests are already in flight.
    interrupted = False
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [pool.submit(worker) for _ in range(args.concurrency)]
        try:
            for future in futures:
                future.result()
        except KeyboardInterrupt:
            interrupted = True
            stop.set()  # Stop new requests; allow bounded in-flight calls to drain.
    elapsed = time.monotonic() - start  # Includes draining in-flight requests.
    ok = [r for r in rows if r["ok"]]
    latencies = [r["e2e_seconds"] for r in ok]
    firsts = [r["first_content_seconds"] for r in ok if "first_content_seconds" in r]
    tokens = [r.get("completion_tokens") for r in ok]
    summary = {"args": vars(args), "fixture_sha256": hashlib.sha256(data).hexdigest(),
               "warmup_excluded": warmup, "mode": "closed_loop", "elapsed_seconds": elapsed,
               "attempted": len(rows), "successful": len(ok), "failed": len(rows)-len(ok),
               "stopped_by_threshold": stop.is_set() and not interrupted,
               "interrupted": interrupted, "success_requests_per_second": len(ok)/elapsed,
               "success_texts_per_second": sum(r.get("texts", 0) for r in ok)/elapsed if args.kind == "tei" else None,
               "output_tokens_per_second": sum(tokens)/elapsed if tokens and all(isinstance(t, int) for t in tokens) else None,
               "success_e2e_p50_seconds": percentile(latencies, .5),
               "success_e2e_p95_seconds": percentile(latencies, .95),
               "first_content_p95_seconds": percentile(firsts, .95),
               "note": "First content chunk is a client-visible TTFT proxy; chunk gaps are not token ITL.",
               "requests": sorted(rows, key=lambda r: r["request_id"])}
    save(args.output, summary)
    print(json.dumps({k: v for k, v in summary.items() if k not in ("requests", "warmup_excluded")}, indent=2))
    return 1 if stop.is_set() else 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kind", choices=["vllm", "tei"], required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--model", default="lab-model")
    p.add_argument("--batch", type=bounded(int, 1, 32), default=2)
    p.add_argument("--dimension", type=bounded(int, 1, 4096), default=384)
    p.add_argument("--repeat", type=bounded(int, 1, 16), default=1)
    p.add_argument("--max-tokens", type=bounded(int, 1, 64), default=16)
    p.add_argument("--stream", action="store_true")
    p.add_argument("--concurrency", type=bounded(int, 1, 8), default=1)
    p.add_argument("--seconds", type=bounded(float, 1, 300), default=30)
    p.add_argument("--max-requests", type=bounded(int, 1, 10000), default=1000)
    p.add_argument("--timeout", type=bounded(float, 1, 60), default=20)
    p.add_argument("--stop-latency", type=bounded(float, .1, 60), default=10)
    p.add_argument("--output", required=True)
    args = p.parse_args()
    if args.kind == "tei" and args.stream:
        p.error("TEI streaming is not supported by this lab client")
    raise SystemExit(run(args))


if __name__ == "__main__":
    main()
