"""Bounded nvidia-smi snapshots and optional raw metrics on one UTC timeline."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import time
import http.client
from urllib.parse import urlsplit
from common import bounded, utc
from http_load import endpoint


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seconds", type=bounded(float, 1, 600), default=90)
    p.add_argument("--interval", type=bounded(float, .5, 60), default=1)
    p.add_argument("--metrics-url", help="loopback HTTP /metrics endpoint")
    p.add_argument("--output", required=True, help="new output directory")
    args = p.parse_args()
    smi = shutil.which("nvidia-smi")
    if not smi and Path("/usr/lib/wsl/lib/nvidia-smi").is_file():
        smi = "/usr/lib/wsl/lib/nvidia-smi"
    if not smi:
        raise SystemExit("nvidia-smi not found")
    target = Path(args.output)
    target.mkdir(parents=True, exist_ok=False)
    url = urlsplit(args.metrics_url) if args.metrics_url else None
    if url:
        endpoint(f"{url.scheme}://{url.netloc}")
        if url.path != "/metrics" or url.query or url.fragment:
            raise SystemExit("metrics URL must end with /metrics")
    fields = "timestamp,index,uuid,utilization.gpu,utilization.memory,memory.used,memory.total,temperature.gpu,power.draw"
    start, sequence = time.monotonic(), 0
    with (target / "samples.jsonl").open("w", encoding="utf-8") as log:
        while time.monotonic() - start < args.seconds:
            tick = time.monotonic()
            row = {"utc": utc(), "sequence": sequence}
            try:
                result = subprocess.run([smi, f"--query-gpu={fields}", "--format=csv"],
                                        capture_output=True, text=True, timeout=5)
                row.update(smi_exit=result.returncode, gpu_csv=result.stdout, smi_error=result.stderr)
            except (OSError, subprocess.TimeoutExpired) as error:
                row["smi_error"] = str(error)
            if url:
                conn = http.client.HTTPConnection(url.hostname, url.port or 80, timeout=3)
                try:
                    conn.request("GET", "/metrics")
                    result = conn.getresponse()
                    row["metrics_status"] = result.status
                    body = result.read(8 * 1024 * 1024 + 1)
                    if len(body) > 8 * 1024 * 1024:
                        raise ValueError("metrics response exceeds lab limit")
                    name = f"metrics-{sequence:04d}.txt"
                    (target / name).write_bytes(body)
                    row["metrics_file"] = name
                except (OSError, ValueError, http.client.HTTPException) as error:
                    row["metrics_error"] = str(error)
                finally:
                    conn.close()
            log.write(json.dumps(row, ensure_ascii=False) + "\n")
            log.flush()
            sequence += 1
            time.sleep(max(0, min(args.interval - (time.monotonic()-tick), args.seconds-(time.monotonic()-start))))
    print(json.dumps({"samples": sequence, "output": str(target), "note": "N/A preserved, never replaced by zero"}))


if __name__ == "__main__":
    main()
