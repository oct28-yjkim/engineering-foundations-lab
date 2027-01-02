#!/usr/bin/env python3
"""CS336 A3 축소판: IsoFLOP 방식으로 계산 최적 모델 크기·토큰 수 맞추기.

  fit   : 공식 과제 데이터(isoflops_curves.json, 합성 학습 기록)로 Chinchilla 방법 2 재현
  sweep : 이 리포의 A1 모델로 CPU에서 작은 IsoFLOP 실험을 직접 돌려 같은 형식의 JSON 생성

  py ai-models/cs336/labs/a3/isoflops.py fit
  py ai-models/cs336/labs/a3/isoflops.py sweep --budgets 1e12 3e12 1e13 --out $CS336_WORK/my_isoflops.json
  py ai-models/cs336/labs/a3/isoflops.py fit --data $CS336_WORK/my_isoflops.json --targets 1e14 1e15

방법: 예산 C마다 최종 손실이 가장 낮은 실행의 N을 N_opt(C)로 잡고, log N_opt = a·log C + b 를 최소제곱으로 맞춥니다.
D_opt = C / (6 N_opt)  (학습 FLOPs ≈ 6ND)
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np


def fit_power(xs, ys):
    a, b = np.polyfit(np.log(xs), np.log(ys), 1)
    return a, math.exp(b)


def cmd_fit(a):
    runs = json.load(open(a.data))
    budgets = sorted({r["compute_budget"] for r in runs})
    print(f"실행 {len(runs)}개, 예산 {len(budgets)}개: {', '.join(f'{c:.0e}' for c in budgets)}")
    print(f"{'예산 C':>9} | {'N_opt':>12} | {'D_opt=C/6N':>12} | {'토큰/파라미터':>8} | 최저 손실")
    Cs, Ns, Ds = [], [], []
    for c in budgets:
        best = min((r for r in runs if r["compute_budget"] == c), key=lambda r: r["final_loss"])
        n = best["parameters"]; d = c / (6 * n)
        Cs.append(c); Ns.append(n); Ds.append(d)
        print(f"{c:9.1e} | {n:12,.0f} | {d:12.3e} | {d/n:8.1f} | {best['final_loss']:.3f}")
    an, kn = fit_power(Cs, Ns)
    ad, kd = fit_power(Cs, Ds)
    print(f"\n맞춘 법칙: N_opt = {kn:.3g} · C^{an:.3f},  D_opt = {kd:.3g} · C^{ad:.3f}")
    print("(Chinchilla 논문은 두 지수 모두 약 0.5 → 예산을 늘리면 모델과 데이터를 비슷한 비율로 키움)")
    for t in a.targets:
        n, d = kn * t ** an, kd * t ** ad
        print(f"예측 C={t:.0e}: N_opt ≈ {n/1e9:.2f}B 파라미터, D_opt ≈ {d/1e9:.1f}B 토큰 (토큰/파라미터 {d/n:.1f})")


def cmd_sweep(a):
    import torch
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "a1"))
    from model import AdamW, TransformerLM, count_params, cross_entropy, get_batch, lr_cosine
    torch.set_num_threads(a.threads) if a.threads else None
    data = os.environ.get("CS336_WORK", ".") + "/ts"
    train = np.load(f"{data}/train.npy", mmap_mode="r"); val = np.load(f"{data}/val.npy", mmap_mode="r")
    vocab = len(json.load(open(f"{data}/tok.json"))["vocab"])
    ctx, bsz = 64, 16
    runs = []
    for C in a.budgets:
        for d in a.widths:
            cfg = dict(vocab_size=vocab, context_length=ctx, d_model=d, num_layers=a.layers,
                       num_heads=max(1, d // 32), d_ff=int(8 / 3 * d) // 16 * 16)
            n = count_params(cfg, embedding=False)
            steps = int(C / (6 * n * bsz * ctx))
            if steps < 30:
                print(f"C={C:.0e} d={d}: 스텝 {steps}개라 건너뜀"); continue
            torch.manual_seed(0); g = torch.Generator().manual_seed(0)
            m = TransformerLM(**cfg); opt = AdamW(m.parameters(), lr=a.lr, weight_decay=0.1)
            t0 = time.time()
            for s in range(1, steps + 1):
                for gr in opt.param_groups:
                    gr["lr"] = lr_cosine(s, a.lr, a.lr * 0.1, max(1, steps // 20), steps)
                x, y = get_batch(train, bsz, ctx, gen=g)
                loss = cross_entropy(m(x), y); opt.zero_grad(); loss.backward(); opt.step()
            with torch.no_grad():
                m.eval()
                vl = float(np.mean([cross_entropy(m(x), y).item() for x, y in (get_batch(val, 32, ctx, gen=g) for _ in range(8))]))
            runs.append({"parameters": n, "compute_budget": C, "final_loss": vl})
            print(f"C={C:.0e} d_model={d:4d} N={n:9,} 스텝 {steps:5d} → 검증 손실 {vl:.3f} ({time.time()-t0:.0f}s)", flush=True)
            json.dump(runs, open(a.out, "w"), indent=1)  # 실행마다 저장(중간에 멈춰도 fit 가능)
    print("저장:", a.out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit")
    f.add_argument("--data", default=os.environ.get("CS336_DATA", ".") + "/a3/isoflops_curves.json")
    f.add_argument("--targets", type=float, nargs="+", default=[1e23, 1e24])
    s = sub.add_parser("sweep")
    s.add_argument("--budgets", type=float, nargs="+", default=[1e12, 3e12])
    s.add_argument("--widths", type=int, nargs="+", default=[32, 64, 96, 128, 192])
    s.add_argument("--layers", type=int, default=2); s.add_argument("--lr", type=float, default=3e-3)
    s.add_argument("--threads", type=int, default=0)
    s.add_argument("--out", default=os.environ.get("CS336_WORK", ".") + "/my_isoflops.json")
    a = p.parse_args()
    {"fit": cmd_fit, "sweep": cmd_sweep}[a.cmd](a)
