"""Repeated real embedding inference with bounded batch/length/duration."""
import argparse
import hashlib
import time
from common import bounded, emit, percentile

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
TEXTS = ["A cat sleeps on a warm chair.", "A dog runs through the park.",
         "The database stores a small vector.", "A GPU multiplies two matrices."]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    p.add_argument("--batch", type=bounded(int, 1, 32), default=2)
    p.add_argument("--repeat", type=bounded(int, 1, 16), default=1)
    p.add_argument("--seconds", type=bounded(float, 1, 300), default=30)
    p.add_argument("--revision", required=True, help="resolved model commit SHA")
    args = p.parse_args()
    import numpy as np
    import torch
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(4)
    if args.device == "cuda":
        if not torch.cuda.is_available():
            raise SystemExit("CUDA unavailable")
        torch.cuda.set_per_process_memory_fraction(0.35)
    model = SentenceTransformer(MODEL, revision=args.revision, device=args.device)
    texts = [" ".join([TEXTS[i % len(TEXTS)]] * args.repeat) for i in range(args.batch)]
    lengths = [len(model.tokenizer.encode(t)) for t in texts]
    if max(lengths) > model.max_seq_length:
        raise SystemExit(f"would truncate input: {max(lengths)} > {model.max_seq_length}")
    def encode():
        result = model.encode(texts, batch_size=args.batch, normalize_embeddings=True,
                              convert_to_numpy=True, show_progress_bar=False)
        if result.shape != (args.batch, 384) or not np.isfinite(result).all():
            raise RuntimeError("embedding shape/finite check failed")
        if not np.allclose(np.linalg.norm(result, axis=1), 1, atol=1e-4):
            raise RuntimeError("normalized embedding norm check failed")
        return result
    # Separate calls establish the input-order oracle; excludes them from throughput.
    singles = model.encode(texts, batch_size=1, normalize_embeddings=True, show_progress_bar=False)
    np.testing.assert_allclose(encode(), singles, rtol=2e-3, atol=2e-4)
    for _ in range(3):
        encode()
    emit({"event": "start", "args": vars(args), "model": MODEL,
          "fixture_sha256": hashlib.sha256("\n".join(texts).encode()).hexdigest(),
          "tokens_per_batch": sum(lengths), "max_seq_length": model.max_seq_length,
          "correctness": "shape,finite,norm,input-order PASS", "warmup_batches": 3})
    if args.device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    start = last = time.monotonic()
    latencies = []
    while time.monotonic() - start < args.seconds:
        tick = time.monotonic()
        encode()  # Conversion to CPU numpy completes GPU work before returning.
        latencies.append(time.monotonic() - tick)
        if time.monotonic() - last >= 1:
            emit({"event": "sample", "batches": len(latencies)})
            last = time.monotonic()
    elapsed = time.monotonic() - start
    emit({"event": "summary", "elapsed_seconds": elapsed, "batches": len(latencies),
          "texts_per_second": len(latencies) * args.batch / elapsed,
          "input_tokens_per_second": len(latencies) * sum(lengths) / elapsed,
          "batch_p50_seconds": percentile(latencies, .5),
          "batch_p95_seconds": percentile(latencies, .95),
          "peak_allocated_bytes": torch.cuda.max_memory_allocated() if args.device == "cuda" else None,
          "note": "repeated synthetic texts; throughput includes output validation and CPU transfer"})


if __name__ == "__main__":
    main()
