"""Bounded CUDA compute, VRAM hold, H2D copy, and input-delay experiments."""
import argparse
import os
import time
from common import bounded, emit, save


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["compute", "hold", "copy"], default="compute")
    parser.add_argument("--seconds", type=bounded(float, 1, 300), default=30)
    parser.add_argument("--size", type=bounded(int, 64, 2048), default=1024)
    parser.add_argument("--mib", type=bounded(int, 1, 256), default=128)
    parser.add_argument("--delay-ms", type=bounded(float, 0, 1000), default=0)
    parser.add_argument("--fraction", type=bounded(float, 0.05, 0.5), default=0.2)
    parser.add_argument("--trace", help="optional short PyTorch trace, captured after the timed run")
    args = parser.parse_args()
    import torch
    if not torch.cuda.is_available():
        raise SystemExit("CUDA unavailable; this program does not silently fall back to CPU")
    torch.set_num_threads(2)
    torch.cuda.set_per_process_memory_fraction(args.fraction)
    # Check real work against a separate CPU calculation before generating load.
    torch.manual_seed(7)
    cpu_a, cpu_b = torch.randn(32, 32), torch.randn(32, 32)
    actual = (cpu_a.cuda() @ cpu_b.cuda()).cpu()
    torch.testing.assert_close(actual, cpu_a @ cpu_b, rtol=1e-4, atol=1e-4)
    if args.mode == "compute":
        a = torch.ones((args.size, args.size), device="cuda")
        b, out = torch.ones_like(a), torch.empty_like(a)
        def step():
            torch.mm(a, b, out=out)
    elif args.mode == "copy":
        # Pageable host input is intentional: do not call this a pinned/overlap benchmark.
        host = torch.ones(args.mib * 1024 * 1024, dtype=torch.uint8)
        out = torch.empty_like(host, device="cuda")
        def step():
            out.copy_(host)
    else:
        out = torch.ones(args.mib * 1024 * 1024, dtype=torch.uint8, device="cuda")
        def step():
            time.sleep(0.05)
    for _ in range(5):
        step()
    torch.cuda.synchronize()
    if args.mode == "compute":
        assert torch.all(out == args.size).item(), "matrix result mismatch"
    else:
        assert out[0].item() == 1 and out[-1].item() == 1
    torch.cuda.reset_peak_memory_stats()
    emit({"event": "start", "pid": os.getpid(), "torch": torch.__version__,
          "runtime": torch.version.cuda, "device": torch.cuda.get_device_name(),
          "args": vars(args), "correctness": "PASS", "warmup_iterations": 5})
    start = last = time.monotonic()
    count = 0
    while time.monotonic() - start < args.seconds:
        if args.delay_ms:
            time.sleep(args.delay_ms / 1000)
        step()
        torch.cuda.synchronize()  # Wall time includes finished CUDA work, not just launch.
        count += 1
        now = time.monotonic()
        if now - last >= 1:
            emit({"event": "sample", "iterations": count, "elapsed_seconds": now - start,
                  "allocated_bytes": torch.cuda.memory_allocated(),
                  "reserved_bytes": torch.cuda.memory_reserved()})
            last = now
    elapsed = time.monotonic() - start
    emit({"event": "summary", "iterations": count, "elapsed_seconds": elapsed,
          "iterations_per_second": count / elapsed,
          "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
          "peak_reserved_bytes": torch.cuda.max_memory_reserved()})
    if args.trace:
        from pathlib import Path
        from torch.profiler import profile, record_function, ProfilerActivity
        Path(args.trace).parent.mkdir(parents=True, exist_ok=True)
        with profile(activities=[ProfilerActivity.CPU, ProfilerActivity.CUDA],
                     record_shapes=True, profile_memory=True) as prof:
            for _ in range(5):
                with record_function("lab_step"):
                    step()
                    torch.cuda.synchronize()
        prof.export_chrome_trace(args.trace)
        import json
        events = json.loads(Path(args.trace).read_text(encoding="utf-8"))["traceEvents"]
        kernels = sum(e.get("cat") == "kernel" for e in events)
        report = {"gpu_kernel_events": kernels,
                  "status": "kernel_trace_present" if kernels else "GPU_KERNEL_TRACE_MISSING",
                  "note": "Trace existence alone does not prove GPU kernel profiling works."}
        save(args.trace + ".summary.json", report)
        emit(report)


if __name__ == "__main__":
    main()
