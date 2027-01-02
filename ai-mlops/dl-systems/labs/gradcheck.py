#!/usr/bin/env python3
"""needle-mini 연산·모듈의 기울기를 수치 미분(중앙 차분)과 비교합니다.

저장소 루트에서: python3 ai-mlops/dl-systems/labs/gradcheck.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import needle as ndl  # noqa: E402
from needle import nn, ops  # noqa: E402

ndl.autograd.DTYPE = np.float64  # 수치 미분 오차를 줄이려고 검사 중엔 float64


def check(name, f, *shapes, positive=False):
    rng = np.random.default_rng(1)
    xs = [rng.uniform(0.5, 1.5, s) if positive else rng.normal(size=s) for s in shapes]
    ts = [ndl.Tensor(x, dtype=np.float64) for x in xs]
    out = f(*ts)
    w = rng.normal(size=out.shape)  # 임의 방향 투영: L = Σ w·f(x)
    (out * ndl.Tensor(w, requires_grad=False, dtype=np.float64)).sum().backward()
    worst = 0.0
    for t, x in zip(ts, xs):
        num = np.zeros_like(x)
        for i in np.ndindex(x.shape):
            for sgn in (1, -1):
                xp = [a.copy() for a in xs]
                k = [j for j, a in enumerate(xs) if a is x][0]
                xp[k][i] += sgn * 1e-6
                num[i] += sgn * float((f(*[ndl.Tensor(a, dtype=np.float64) for a in xp]).numpy() * w).sum())
        num /= 2e-6
        worst = max(worst, float(np.max(np.abs(num - t.grad.numpy()))))
    ok = worst < 1e-4
    print(f"{'OK  ' if ok else 'FAIL'} {name:<22} 최대 오차 {worst:.1e}")
    return ok


ndl.init.seed(0)
lin, bn, ln = nn.Linear(4, 3), nn.BatchNorm1d(4), nn.LayerNorm1d(4)
conv = nn.Conv(2, 3, 3)
rnn, lstm = nn.RNNCell(3, 4), nn.LSTMCell(3, 4)
att = nn.SelfAttention(4, causal=True)
for m in (lin, bn, ln, conv, rnn, lstm, att):  # 파라미터도 float64로
    for p in m.parameters():
        p.cached_data = p.cached_data.astype(np.float64)

cases = [
    ("add / mul", lambda a, b: a * b + a, (3, 4), (3, 4)),
    ("divide", lambda a, b: a / b, (3, 4), (3, 4)),
    ("power_scalar", lambda a: a ** 3, (5,)),
    ("matmul", lambda a, b: a @ b, (3, 4), (4, 2)),
    ("batch matmul", lambda a, b: a @ b, (2, 3, 4), (4, 2)),
    ("summation axes", lambda a: a.sum((1,)), (3, 4)),
    ("broadcast_to", lambda a: a.broadcast_to((3, 4)), (1, 4)),
    ("reshape / transpose", lambda a: a.reshape((4, 3)).transpose(), (3, 4)),
    ("logsumexp", lambda a: ops.logsumexp(a, (1,)), (3, 4)),
    ("exp / tanh / sigmoid", lambda a: ops.exp(a) + ops.tanh(a) + ops.sigmoid(a), (3, 4)),
    ("stack / split", lambda a: ops.stack(ops.split(a, 1)[::-1], 1), (3, 4)),
    ("Linear", lambda x: lin(x), (5, 4)),
    ("BatchNorm1d", lambda x: bn(x), (5, 4)),
    ("LayerNorm1d", lambda x: ln(x), (5, 4)),
    ("SoftmaxLoss", lambda z: nn.SoftmaxLoss()(z, np.array([0, 2, 1])), (3, 3)),
    ("Conv (3x3, pad 1)", lambda x: conv(x), (2, 2, 5, 5)),
    ("RNNCell", lambda x, h: rnn(x, h), (2, 3), (2, 4)),
    ("LSTMCell", lambda x, h, c: lstm(x, (h, c))[0], (2, 3), (2, 4), (2, 4)),
    ("SelfAttention causal", lambda x: att(x), (2, 3, 4)),
]
results = [check(n, f, *s, positive=(n == "divide")) for n, f, *s in cases]
results.append(check("log", lambda a: ops.log(a), (3, 4), positive=True))
print(f"통과 {sum(results)}/{len(results)}")
sys.exit(0 if all(results) else 1)
