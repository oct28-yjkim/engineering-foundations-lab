#!/usr/bin/env python3
"""CS336 A2 축소판: FlashAttention-2를 PyTorch로 타일 단위 구현(CPU에서 실행).

과제 4절(flash_forward, flash_backward)의 알고리즘을 Triton 대신 PyTorch 루프로 옮겼습니다.
  - 순전파: Q 타일(Bq) x K/V 타일(Bk)을 돌며 온라인 softmax(행 최댓값 m, 합 l)를 갱신,
            T x T 점수 행렬을 통째로 만들지 않음. 역전파용으로 logsumexp L만 저장
  - 역전파: 저장한 L로 P를 타일마다 다시 계산(재계산), dQ·dK·dV를 누적
속도 이득은 GPU의 SRAM 재사용에서 나오므로 CPU에서는 '정확도와 메모리'만 확인합니다.

  py ai-models/cs336/labs/a2/flash.py check            # 순전파·역전파가 일반 어텐션과 같은지
  py ai-models/cs336/labs/a2/flash.py memory --T 4096  # 점수 행렬 메모리 비교
"""
import argparse
import math
import time

import torch


def naive_attention(q, k, v, causal=True):
    s = q @ k.transpose(-2, -1) / math.sqrt(q.shape[-1])
    if causal:
        T = q.shape[-2]
        s = s.masked_fill(torch.ones(T, T, dtype=torch.bool).triu(1), float("-inf"))
    return torch.softmax(s, -1) @ v


def flash_forward(q, k, v, causal=True, Bq=64, Bk=64):
    """q,k,v: (B, T, d). 반환: O (B,T,d), L (B,T) = 행별 logsumexp."""
    B, T, d = q.shape
    scale = 1 / math.sqrt(d)
    O = torch.zeros_like(q)
    L = torch.zeros(B, T, dtype=q.dtype)
    for i in range(0, T, Bq):
        qi = q[:, i:i + Bq]
        m = torch.full((B, qi.shape[1]), float("-inf"), dtype=q.dtype)   # 지금까지의 행 최댓값
        l = torch.zeros(B, qi.shape[1], dtype=q.dtype)                    # 지금까지의 exp 합
        acc = torch.zeros_like(qi)                                        # 정규화 전 출력
        for j in range(0, (i + Bq) if causal else T, Bk):
            kj, vj = k[:, j:j + Bk], v[:, j:j + Bk]
            s = qi @ kj.transpose(-2, -1) * scale                         # (B, Bq, Bk) 타일만
            if causal:
                qpos = torch.arange(i, i + qi.shape[1])[:, None]
                kpos = torch.arange(j, j + kj.shape[1])[None, :]
                s = s.masked_fill(kpos > qpos, float("-inf"))
            m_new = torch.maximum(m, s.max(-1).values)
            p = torch.exp(s - m_new[..., None])
            corr = torch.exp(m - m_new)                                   # 옛 합을 새 최댓값 기준으로 보정
            l = corr * l + p.sum(-1)
            acc = corr[..., None] * acc + p @ vj
            m = m_new
        O[:, i:i + Bq] = acc / l[..., None]
        L[:, i:i + Bq] = m + torch.log(l)
    return O, L


def flash_backward(q, k, v, O, L, dO, causal=True, Bq=64, Bk=64):
    B, T, d = q.shape
    scale = 1 / math.sqrt(d)
    D = (dO * O).sum(-1)                                                  # rowsum(dO ∘ O)
    dq, dk, dv = torch.zeros_like(q), torch.zeros_like(k), torch.zeros_like(v)
    for j in range(0, T, Bk):
        kj, vj = k[:, j:j + Bk], v[:, j:j + Bk]
        for i in range((j // Bq) * Bq if causal else 0, T, Bq):
            qi, dOi = q[:, i:i + Bq], dO[:, i:i + Bq]
            s = qi @ kj.transpose(-2, -1) * scale
            if causal:
                qpos = torch.arange(i, i + qi.shape[1])[:, None]
                kpos = torch.arange(j, j + kj.shape[1])[None, :]
                s = s.masked_fill(kpos > qpos, float("-inf"))
            p = torch.exp(s - L[:, i:i + Bq, None])                       # 저장한 L로 P 재계산
            dv[:, j:j + Bk] += p.transpose(-2, -1) @ dOi
            dp = dOi @ vj.transpose(-2, -1)
            ds = p * (dp - D[:, i:i + Bq, None])
            dq[:, i:i + Bq] += ds @ kj * scale
            dk[:, j:j + Bk] += ds.transpose(-2, -1) @ qi * scale
    return dq, dk, dv


class FlashAttention(torch.autograd.Function):
    @staticmethod
    def forward(ctx, q, k, v, causal=True):
        O, L = flash_forward(q, k, v, causal)
        ctx.save_for_backward(q, k, v, O, L)
        ctx.causal = causal
        return O

    @staticmethod
    def backward(ctx, dO):
        q, k, v, O, L = ctx.saved_tensors
        return (*flash_backward(q, k, v, O, L, dO, ctx.causal), None)


def cmd_check(a):
    torch.manual_seed(0)
    B, T, d = 2, a.T, 64
    q, k, v = (torch.randn(B, T, d, dtype=torch.float64, requires_grad=True) for _ in range(3))
    dO = torch.randn(B, T, d, dtype=torch.float64)
    ref = naive_attention(q, k, v)
    ref.backward(dO)
    g_ref = [t.grad.clone() for t in (q, k, v)]
    for t in (q, k, v):
        t.grad = None
    out = FlashAttention.apply(q, k, v, True)
    out.backward(dO)
    g = [t.grad for t in (q, k, v)]
    print(f"T={T}, d={d}, 타일 64x64, float64")
    print(f"순전파 최대 오차   {(out - ref).abs().max().item():.2e}")
    for n, x, y in zip("QKV", g, g_ref):
        print(f"d{n} 최대 오차      {(x - y).abs().max().item():.2e}")
    ok = torch.allclose(out, ref, atol=1e-10) and all(torch.allclose(x, y, atol=1e-10) for x, y in zip(g, g_ref))
    print("결과:", "일반 어텐션과 같음" if ok else "다름")


def cmd_memory(a):
    T, B, H = a.T, a.batch, a.heads
    full = B * H * T * T * 4
    tile = B * H * 64 * 64 * 4
    print(f"B={B}, 헤드={H}, T={T}, fp32")
    print(f"일반 어텐션: 점수 행렬 T x T  = {full/2**20:10.1f} MiB (softmax 결과까지 저장하면 2배)")
    print(f"Flash      : 타일 64 x 64     = {tile/2**20:10.3f} MiB + L(T) {B*H*T*4/2**20:.3f} MiB")
    torch.manual_seed(0)
    q, k, v = (torch.randn(1, min(T, 1024), 64) for _ in range(3))
    for name, f in (("일반", lambda: naive_attention(q, k, v)), ("타일(파이썬 루프)", lambda: flash_forward(q, k, v)[0])):
        f(); t0 = time.time(); f(); print(f"CPU 실측 T={q.shape[1]} {name:16s} {1000*(time.time()-t0):7.1f} ms")
    print("CPU에서는 파이썬 루프 때문에 타일 버전이 느립니다. 속도 이득은 GPU에서 타일을 SRAM에 올려 HBM 왕복을 줄일 때 생깁니다.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("--T", type=int, default=200)
    m = sub.add_parser("memory"); m.add_argument("--T", type=int, default=4096); m.add_argument("--batch", type=int, default=4); m.add_argument("--heads", type=int, default=16)
    a = p.parse_args()
    {"check": cmd_check, "memory": cmd_memory}[a.cmd](a)
