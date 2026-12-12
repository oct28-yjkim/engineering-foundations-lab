"""From the disposable observer only. No caller-supplied network destinations."""
from collections import Counter
import http.client
import math
import sys
import time

phase = sys.argv[1]
window = {"baseline": 3, "unsafe": 32, "gated": 32, "rollback": 3}[phase]
expected = {"baseline": "v1:42", "unsafe": "v2:42", "gated": "v2:42", "rollback": "v1:42"}[phase]
start = time.monotonic()
counts = Counter()
latencies = []
while time.monotonic() - start < window:
    before = time.monotonic()
    conn = http.client.HTTPConnection("orders", 80, timeout=1)
    try:
        conn.request("GET", "/orders/42")
        response = conn.getresponse()
        body = response.read().decode()
        result = str(response.status) + " " + body
    except (OSError, http.client.HTTPException) as exc:
        result = type(exc).__name__
    finally:
        conn.close()
    counts[result] += 1
    latencies.append((time.monotonic() - before) * 1000)
    time.sleep(0.2)
total = len(latencies)
errors = total - sum(counts["200 " + v + ":42"] for v in ("v1", "v2"))
print(phase, dict(counts), "requests", total, "errors", errors,
      "p95_ms", round(sorted(latencies)[math.ceil(0.95 * total)-1], 1), flush=True)
if not counts["200 " + expected]:
    sys.exit("Candidate not observed. Check rollout duration and endpoint readiness.")
if phase in ("unsafe", "gated") and not counts["200 v1:42"]:
    sys.exit("No v1 baseline in the rollout window.")
if phase != "unsafe" and errors:
    sys.exit("Unexpected failed requests. Inspect endpoints and server logs.")
