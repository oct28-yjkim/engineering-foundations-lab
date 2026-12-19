"""Bounded OpenAI completions probe; no external Python dependencies.

Reports client first-nonempty-text latency, not server TTFT or token-level ITL.
Only synthetic prompts should be used: responses are saved in the result file.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import time
import urllib.error
import urllib.request


def sse_events(lines):
    data = []
    for raw in lines:
        line = raw.decode("utf-8").rstrip("\r\n")
        if not line:
            if data:
                yield "\n".join(data)
                data = []
        elif line.startswith("data:"):
            data.append(line[5:].lstrip(" "))
    if data:
        yield "\n".join(data)


def completion(base_url, model, prompt, max_tokens=16, stream=False, timeout=60):
    body = {"model": model, "prompt": prompt, "max_tokens": max_tokens,
            "temperature": 0, "stream": stream, "seed": 42}
    if stream:
        body["stream_options"] = {"include_usage": True}
    headers = {"Content-Type": "application/json"}
    if os.getenv("LAB_API_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["LAB_API_KEY"]
    req = urllib.request.Request(base_url.rstrip("/") + "/v1/completions",
                                 json.dumps(body).encode(), headers)
    start = time.perf_counter()
    result = {"status": None, "ok": False, "text": "", "usage": None,
              "first_text_ms": None, "text_events": 0, "stream_done": False}
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            result["status"] = response.status
            if stream:
                for event in sse_events(response):
                    if event == "[DONE]":
                        result["stream_done"] = True
                        break
                    item = json.loads(event)
                    if item.get("error"):
                        raise ValueError(str(item["error"]))
                    if item.get("usage"):
                        result["usage"] = item["usage"]
                    for choice in item.get("choices", []):
                        chunk = choice.get("text", "")
                        if chunk:
                            if result["first_text_ms"] is None:
                                result["first_text_ms"] = (time.perf_counter()-start)*1000
                            result["text_events"] += 1
                            result["text"] += chunk
                if not result["stream_done"]:
                    raise ValueError("stream ended without [DONE]")
            else:
                item = json.load(response)
                result["text"] = item["choices"][0]["text"]
                result["usage"] = item.get("usage")
            result["ok"] = True
    except urllib.error.HTTPError as exc:
        result.update(status=exc.code, error=exc.read(8192).decode("utf-8", "replace"))
    except (OSError, ValueError, KeyError, IndexError) as exc:
        result["error"] = str(exc)
    result["e2e_ms"] = (time.perf_counter()-start)*1000
    return result


def percentile(values, q):
    if not values:
        return None
    return sorted(values)[max(0, math.ceil(q*len(values))-1)]


def summarize(results, elapsed):
    good = [r for r in results if r["ok"]]
    counted = [r for r in good if r.get("usage") and "completion_tokens" in r["usage"]]
    return {"requests": len(results), "successes": len(good),
            "errors": len(results)-len(good), "elapsed_s": elapsed,
            "success_rps": len(good)/elapsed,
            "e2e_p50_ms": percentile([r["e2e_ms"] for r in good], .5),
            "e2e_p95_ms": percentile([r["e2e_ms"] for r in good], .95),
            "first_text_p95_ms": percentile([r["first_text_ms"] for r in good
                                             if r["first_text_ms"] is not None], .95),
            "usage_observed_requests": len(counted),
            "output_tokens_per_s": (sum(r["usage"]["completion_tokens"] for r in counted)
                                     /elapsed if len(counted)==len(good) and good else None)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", default="http://127.0.0.1:8000")
    p.add_argument("--model", default="lab-model")
    p.add_argument("--prompt", default="The purpose of this lab is")
    p.add_argument("--prompt-file", type=Path)
    p.add_argument("--requests", type=int, default=1)
    p.add_argument("--concurrency", type=int, default=1)
    p.add_argument("--max-tokens", type=int, default=16)
    p.add_argument("--stream", action="store_true")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if not (1 <= a.requests <= 1000 and 1 <= a.concurrency <= 16 and 1 <= a.max_tokens <= 512):
        p.error("limits: 1..1000 requests, 1..16 concurrency, 1..512 output tokens")
    prompt = a.prompt_file.read_text(encoding="utf-8") if a.prompt_file else a.prompt
    if len(prompt.encode()) > 65536:
        p.error("prompt limit is 64 KiB")
    if a.out.exists():
        p.error("result already exists; choose another --out")
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=a.concurrency) as pool:
        rows = list(pool.map(lambda _: completion(a.url, a.model, prompt, a.max_tokens, a.stream),
                             range(a.requests)))
    summary = summarize(rows, time.perf_counter()-start)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    report = {"target": a.url, "model": a.model, "stream": a.stream,
              "concurrency": a.concurrency, "summary": summary, "results": rows}
    a.out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["errors"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
