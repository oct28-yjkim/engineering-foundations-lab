#!/usr/bin/env python3
"""MIT 6.5940 효율적 AI 코스 LAB 도구 (CPU 전용, PyTorch).

저장소 루트에서:  source ai-inference/efficient-ai/labs/env.sh && eff list

작은 GPT(바이트 단위, 약 0.8M 파라미터)를 이 저장소의 마크다운 문서로 CPU에서 학습한 뒤,
프루닝·양자화·KV 캐시·장문맥·증류·LoRA·분산 통신을 직접 재 보는 명령 모음입니다.
품질 지표는 bpb(bits per byte, 바이트당 비트, 낮을수록 좋음)입니다.
"""
import argparse
import copy
import math
import os
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = pathlib.Path(os.environ.get("EFF_WORK", ROOT / "lab-workspaces" / "efficient-ai"))
CKPT = WORK / "tiny.pt"

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
except ImportError:  # 계산만 하는 명령(kv-size, tinyml, zero 등)은 torch 없이 동작
    torch = None
    nn = None


# ---------------------------------------------------------------- 데이터
def corpus(min_bytes=0):
    """저장소의 *.md를 정렬해 이어 붙인 바이트열. lab-workspaces와 숨김 폴더는 제외."""
    parts = []
    for p in sorted(ROOT.rglob("*.md")):
        rel = p.relative_to(ROOT).parts
        if rel[0] in ("lab-workspaces", ".site-src", "site") or rel[:2] == ("ai-inference", "efficient-ai") or any(r.startswith(".") for r in rel):
            continue
        parts.append(p.read_bytes())
    data = b"\n".join(parts)
    if len(data) < min_bytes:
        sys.exit(f"말뭉치가 {len(data)} 바이트뿐입니다. 저장소 루트에서 실행하세요.")
    return data


def split(data):
    t = torch.frombuffer(bytearray(data), dtype=torch.uint8).long()
    n = int(len(t) * 0.95)
    return t[:n], t[n:]


BOS = 256  # 모든 학습 창 맨 앞에 붙이는 시작 토큰(실제 LLM의 <s>처럼). 바이트는 0~255


def batch(t, bs, ctx, gen):
    """x = [BOS] + 바이트 ctx-1개, y = 다음 바이트 ctx개."""
    ix = torch.randint(len(t) - ctx - 1, (bs,), generator=gen)
    y = torch.stack([t[i:i + ctx] for i in ix])
    x = torch.cat([torch.full((bs, 1), BOS), y[:, :-1]], 1)
    return x, y


# ---------------------------------------------------------------- 모델
def rope(x, pos):
    """x: (B, H, T, D), pos: (T,) 정수 위치. 회전 위치 임베딩."""
    d = x.shape[-1]
    inv = 1.0 / (10000 ** (torch.arange(0, d, 2, dtype=torch.float32) / d))
    ang = pos.float()[:, None] * inv[None, :]
    cos, sin = ang.cos(), ang.sin()
    x1, x2 = x[..., 0::2], x[..., 1::2]
    out = torch.empty_like(x)
    out[..., 0::2] = x1 * cos - x2 * sin
    out[..., 1::2] = x1 * sin + x2 * cos
    return out


if nn is not None:
    class Block(nn.Module):
        def __init__(s, d, h, kvh, ff):
            super().__init__()
            s.h, s.kvh, s.hd = h, kvh, d // h
            s.ln1, s.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
            s.q = nn.Linear(d, d, bias=False)
            s.k = nn.Linear(d, kvh * s.hd, bias=False)
            s.v = nn.Linear(d, kvh * s.hd, bias=False)
            s.o = nn.Linear(d, d, bias=False)
            s.up = nn.Linear(d, ff, bias=False)
            s.down = nn.Linear(ff, d, bias=False)
            s.attn_hook = None

        def forward(s, x, cache=None, keep=None):
            """cache: dict(k, v) 회전 전 K·V 저장(StreamingLLM 방식). keep: 캐시에서 남길 인덱스 함수."""
            B, T, _ = x.shape
            a = s.ln1(x)
            q = s.q(a).view(B, T, s.h, s.hd).transpose(1, 2)
            k = s.k(a).view(B, T, s.kvh, s.hd).transpose(1, 2)
            v = s.v(a).view(B, T, s.kvh, s.hd).transpose(1, 2)
            if cache is not None:
                if "k" in cache:
                    k = torch.cat([cache["k"], k], 2)
                    v = torch.cat([cache["v"], v], 2)
                if keep is not None:
                    k, v = keep(k), keep(v)
                cache["k"], cache["v"] = k, v
            S = k.shape[2]
            # 위치는 "캐시 안의 자리"로 매김: 잘려 나간 토큰이 있어도 0..S-1
            kpos = torch.arange(S)
            qpos = kpos[S - T:]
            q, k = rope(q, qpos), rope(k, kpos)
            if s.kvh != s.h:
                k = k.repeat_interleave(s.h // s.kvh, 1)
                v = v.repeat_interleave(s.h // s.kvh, 1)
            att = (q @ k.transpose(-1, -2)) / math.sqrt(s.hd)
            mask = kpos[None, :] > qpos[:, None]
            att = att.masked_fill(mask, float("-inf")).softmax(-1)
            if s.attn_hook is not None:
                s.attn_hook(att)
            y = (att @ v).transpose(1, 2).reshape(B, T, -1)
            x = x + s.o(y)
            return x + s.down(F.gelu(s.up(s.ln2(x))))

    class GPT(nn.Module):
        def __init__(s, cfg):
            super().__init__()
            s.cfg = dict(cfg)
            d = cfg["d"]
            s.emb = nn.Embedding(257, d)  # 바이트 256개 + BOS
            s.blocks = nn.ModuleList(Block(d, cfg["h"], cfg["kvh"], cfg["ff"]) for _ in range(cfg["layers"]))
            s.ln = nn.LayerNorm(d)
            s.head = nn.Linear(d, 256, bias=False)

        def forward(s, idx, caches=None, keep=None):
            x = s.emb(idx)
            for i, b in enumerate(s.blocks):
                x = b(x, None if caches is None else caches[i], keep)
            return s.head(s.ln(x))

    def linears(model):
        """양자화·프루닝 대상: 블록 안의 Linear(임베딩·출력층 제외)."""
        return [(n, m) for n, m in model.named_modules() if isinstance(m, nn.Linear) and n.startswith("blocks")]


DEFAULT = dict(layers=4, d=128, h=4, kvh=4, ff=512, ctx=256)


def n_params(model, only_blocks=False):
    if only_blocks:
        return sum(m.weight.numel() for _, m in linears(model))
    return sum(p.numel() for p in model.parameters())


def need_torch():
    if torch is None:
        sys.exit("PyTorch가 필요합니다: pip install torch --index-url https://download.pytorch.org/whl/cpu")
    torch.manual_seed(0)
    torch.set_num_threads(int(os.environ.get("EFF_THREADS", min(4, os.cpu_count() or 1))))


def load():
    need_torch()
    if not CKPT.exists():
        sys.exit(f"{CKPT} 이 없습니다. 먼저 `eff train` 을 실행하세요(약 3~6분).")
    ck = torch.load(CKPT, weights_only=False)
    m = GPT(ck["cfg"])
    m.load_state_dict(ck["state"])
    return m.eval()


@torch.no_grad() if torch is not None else (lambda f: f)
def bpb(model, val, ctx=None, n=48, bs=16):
    """검증 구간에서 고정된 n개 창의 평균 손실을 bits per byte로."""
    ctx = ctx or model.cfg["ctx"]
    g = torch.Generator().manual_seed(1234)
    tot = 0.0
    for _ in range(n // bs):
        x, y = batch(val, bs, ctx, g)
        tot += F.cross_entropy(model(x).flatten(0, 1), y.flatten()).item()
    return tot / (n // bs) / math.log(2)


def train_loop(model, tr, steps, bs, lr, log_every=100, teacher=None, kd_alpha=0.0, params=None, seed=0):
    g = torch.Generator().manual_seed(seed)
    opt = torch.optim.AdamW(params if params is not None else model.parameters(), lr=lr, weight_decay=0.01)
    ctx = model.cfg["ctx"]
    model.train()
    t0 = time.time()
    for step in range(1, steps + 1):
        lr_now = lr * 0.5 * (1 + math.cos(math.pi * step / steps))
        for pg in opt.param_groups:
            pg["lr"] = lr_now
        x, y = batch(tr, bs, ctx, g)
        logits = model(x)
        loss = F.cross_entropy(logits.flatten(0, 1), y.flatten())
        if teacher is not None and kd_alpha > 0:
            with torch.no_grad():
                tl = teacher(x)
            kd = F.kl_div(F.log_softmax(logits, -1), F.softmax(tl, -1), reduction="batchmean") / x.shape[1]
            loss = (1 - kd_alpha) * loss + kd_alpha * kd
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if hasattr(model, "_masks"):
            apply_masks(model)
        if log_every and (step % log_every == 0 or step == steps):
            print(f"  step {step:5d}  loss {loss.item():.3f}  ({time.time() - t0:5.1f}s)")
    model.eval()
    return model


# ---------------------------------------------------------------- 명령: 학습·프로파일
def cmd_train(a):
    need_torch()
    tr, val = split(corpus(200_000))
    cfg = dict(DEFAULT)
    m = GPT(cfg)
    print(f"말뭉치 {len(tr) + len(val):,} 바이트(저장소 *.md), 파라미터 {n_params(m):,}개, 스레드 {torch.get_num_threads()}")
    train_loop(m, tr, a.steps, a.batch, a.lr, log_every=max(1, a.steps // 8))
    WORK.mkdir(parents=True, exist_ok=True)
    torch.save({"cfg": cfg, "state": m.state_dict()}, CKPT)
    print(f"검증 bpb {bpb(m, val):.3f}  -> 저장 {CKPT.relative_to(ROOT) if CKPT.is_relative_to(ROOT) else CKPT}")


@torch.no_grad() if torch is not None else (lambda f: f)
def cmd_profile(a):
    m = load()
    c = m.cfg
    P, Pb = n_params(m), n_params(m, True)
    print(f"구성 layers={c['layers']} d={c['d']} heads={c['h']} ff={c['ff']} ctx={c['ctx']}")
    print(f"파라미터 {P:,}개 (블록 Linear {Pb:,}개 = {Pb / P:.0%})")
    for name, b in (("FP32", 4), ("FP16/BF16", 2), ("INT8", 1), ("INT4", 0.5)):
        print(f"  가중치 메모리 {name:9s} {P * b / 1e6:7.2f} MB")
    print(f"토큰 1개당 MAC ≈ 2·파라미터 기준 {2 * P / 1e6:.2f} MFLOP (어텐션 제외)")
    x = torch.randint(0, 256, (1, c["ctx"]))
    for _ in range(3):
        m(x)
    t0 = time.perf_counter(); r = 10
    for _ in range(r):
        m(x)
    pre = (time.perf_counter() - t0) / r
    print(f"\nprefill {c['ctx']}토큰 한 번  {pre * 1e3:7.2f} ms  -> {c['ctx'] / pre:9,.0f} 토큰/s")
    for bs in a.batch:
        caches = [dict() for _ in m.blocks]
        m(torch.randint(0, 256, (bs, 16)), caches)
        tok = torch.randint(0, 256, (bs, 1))
        t0 = time.perf_counter(); r = 64
        for _ in range(r):
            m(tok, caches)
        dt = (time.perf_counter() - t0) / r
        print(f"decode 배치 {bs:3d}       {dt * 1e3:7.2f} ms/스텝 -> {bs / dt:9,.0f} 토큰/s")
    print("\n읽는 법: decode는 스텝마다 가중치를 전부 읽지만 토큰은 배치 수만큼만 만든다. 배치를 키우면 같은 읽기로 더 많은 토큰.")


# ---------------------------------------------------------------- 명령: 프루닝
def apply_masks(model):
    for mod, mask in model._masks:
        mod.weight.data.mul_(mask)


def magnitude_prune(model, sparsity, scope="layer"):
    """가중치 절댓값이 작은 순서로 sparsity 비율을 0으로. scope=layer(층별 동일 비율)|global."""
    mods = [m for _, m in linears(model)]
    masks = []
    if scope == "global":
        allw = torch.cat([m.weight.detach().abs().flatten() for m in mods])
        th = allw.kthvalue(max(1, int(sparsity * allw.numel()))).values
        for m in mods:
            masks.append((m, (m.weight.detach().abs() > th).float()))
    else:
        for m in mods:
            w = m.weight.detach().abs().flatten()
            k = max(1, int(sparsity * w.numel()))
            th = w.kthvalue(k).values
            masks.append((m, (m.weight.detach().abs() > th).float()))
    model._masks = masks
    apply_masks(model)
    return model


def prune_24(model):
    """2:4 반구조적 희소성: 연속 4개 중 큰 2개만 남김(입력 차원 방향)."""
    masks = []
    for _, m in linears(model):
        w = m.weight.detach()
        g = w.abs().reshape(w.shape[0], -1, 4)
        idx = g.topk(2, -1).indices
        mask = torch.zeros_like(g).scatter_(-1, idx, 1.0).reshape_as(w)
        masks.append((m, mask))
    model._masks = masks
    apply_masks(model)
    return model


def cmd_prune(a):
    base = load()
    tr, val = split(corpus())
    b0 = bpb(base, val)
    print(f"원본 bpb {b0:.3f}   (블록 Linear만 대상, 임베딩·출력층 제외)")
    print(f"{'방식':<16}{'희소율':>8}{'bpb':>8}{'증가':>8}" + (f"{'미세조정 후':>12}" if a.finetune else ""))
    rows = [("layer", s) for s in a.sparsity] + [("global", s) for s in a.sparsity if a.global_] + ([("2:4", 0.5)] if a.two_four else [])
    for scope, s in rows:
        m = copy.deepcopy(base)
        if scope == "2:4":
            prune_24(m)
        else:
            magnitude_prune(m, s, scope)
        real = sum((mm.weight == 0).sum().item() for _, mm in linears(m)) / n_params(m, True)
        b = bpb(m, val)
        line = f"{scope:<16}{real:>8.0%}{b:>8.3f}{b - b0:>+8.3f}"
        if a.finetune:
            train_loop(m, tr, a.finetune, 16, 1e-3, log_every=0, seed=7)
            line += f"{bpb(m, val):>12.3f}"
        print(line)


@torch.no_grad() if torch is not None else (lambda f: f)
def cmd_prune_speed(a):
    """비정형 희소성(0을 많이 만듦)과 구조적 프루닝(행렬을 실제로 작게)의 CPU 속도 차이."""
    need_torch()
    n = a.dim
    x = torch.randn(a.tokens, n)
    w = torch.randn(n * 4, n)

    import warnings
    warnings.filterwarnings("ignore")

    def bench(f, r=10):
        for _ in range(5):
            f()
        ts = []
        for _ in range(5):
            t0 = time.perf_counter()
            for _ in range(r):
                f()
            ts.append((time.perf_counter() - t0) / r * 1e3)
        return sorted(ts)[2]  # 5회 중앙값

    dense = bench(lambda: x @ w.T)
    print(f"행렬 {a.tokens}x{n} @ {n}x{n * 4}")
    print(f"  밀집(dense)                      {dense:7.2f} ms")
    for s in (0.5, 0.9):
        ws = w * (torch.rand_like(w) > s)
        t_zero = bench(lambda: x @ ws.T)
        sp = ws.to_sparse_csr()
        t_csr = bench(lambda: (sp @ x.T).T)
        print(f"  비정형 {s:.0%} 0 채움, 밀집 커널     {t_zero:7.2f} ms  (0이어도 곱셈은 그대로)")
        print(f"  비정형 {s:.0%} CSR 희소 커널      {t_csr:7.2f} ms")
    for keep in (0.5, 0.25):
        wk = w[: int(n * 4 * keep)]
        print(f"  구조적: 출력 채널 {keep:.0%}만 남김     {bench(lambda: x @ wk.T):7.2f} ms")


# ---------------------------------------------------------------- 명령: 양자화
def quantize(w, bits, group=0, sym=True, axis=1):
    """선형 양자화 후 바로 역양자화(가짜 양자화). group>0이면 입력 차원을 group 단위로 묶어 스케일."""
    shape = w.shape
    if group:
        w = w.reshape(-1, group)
    elif axis is None:
        w = w.reshape(1, -1)
    qmax = 2 ** (bits - 1) - 1
    if sym:
        s = w.abs().amax(1, keepdim=True).clamp(min=1e-8) / qmax
        q = (w / s).round().clamp(-qmax - 1, qmax)
        out = q * s
    else:
        lo, hi = w.amin(1, keepdim=True), w.amax(1, keepdim=True)
        s = ((hi - lo) / (2 ** bits - 1)).clamp(min=1e-8)
        z = (-lo / s).round()
        q = (w / s + z).round().clamp(0, 2 ** bits - 1)
        out = (q - z) * s
    return out.reshape(shape)


@torch.no_grad() if torch is not None else (lambda f: f)
def calib_inputs(model, val, n=8):
    """각 Linear의 입력 활성값을 모읍니다(AWQ·SmoothQuant 보정용)."""
    store, hooks = {}, []
    for name, m in linears(model):
        hooks.append(m.register_forward_hook(lambda mod, i, o, name=name: store.setdefault(name, []).append(i[0].reshape(-1, i[0].shape[-1]))))
    g = torch.Generator().manual_seed(99)
    x, _ = batch(val, n, model.cfg["ctx"], g)
    model(x)
    for h in hooks:
        h.remove()
    return {k: torch.cat(v) for k, v in store.items()}


@torch.no_grad() if torch is not None else (lambda f: f)
def awq_layer(m, x, bits, group, grid=20):
    """AWQ 아이디어: 활성값이 큰 입력 채널의 가중치를 s배 키워 양자화하고, 입력을 1/s로 줄여 상쇄.
    s = mean|x|^alpha 에서 출력 오차가 가장 작은 alpha를 격자 탐색."""
    w = m.weight.data.clone()
    ref = x @ w.T
    xm = x.abs().mean(0).clamp(min=1e-5)
    best, best_err = w, float("inf")
    for i in range(grid + 1):
        al = i / grid
        s = xm ** al
        s = s / (s.max() * s.min()).sqrt()
        wq = quantize(w * s, bits, group) / s
        err = ((x @ wq.T - ref) ** 2).mean().item()
        if err < best_err:
            best, best_err = wq, err
    m.weight.data.copy_(best)


def cmd_quant(a):
    base = load()
    _, val = split(corpus())
    b0 = bpb(base, val)
    print(f"원본 FP32 bpb {b0:.3f}  (가중치만 양자화, 블록 Linear 대상)")
    print(f"{'비트':>4} {'방식':<22}{'bpb':>8}{'증가':>8}")
    X = calib_inputs(base, val) if "awq" in a.method else None
    for bits in a.bits:
        for meth in a.method:
            m = copy.deepcopy(base)
            label = meth
            for name, mod in linears(m):
                w = mod.weight.data
                if meth == "tensor":
                    mod.weight.data = quantize(w, bits, axis=None)
                elif meth == "channel":
                    mod.weight.data = quantize(w, bits)
                elif meth == "group":
                    mod.weight.data = quantize(w, bits, a.group)
                    label = f"group{a.group}"
                elif meth == "group-asym":
                    mod.weight.data = quantize(w, bits, a.group, sym=False)
                    label = f"group{a.group}-asym"
                elif meth == "awq":
                    awq_layer(mod, X[name], bits, a.group)
                    label = f"awq-group{a.group}"
            b = bpb(m, val)
            print(f"{bits:>4} {label:<22}{b:>8.3f}{b - b0:>+8.3f}")


@torch.no_grad() if torch is not None else (lambda f: f)
def cmd_outlier(a):
    """LLM.int8()·SmoothQuant가 다루는 '활성값 이상치 채널' 재현.
    채널 몇 개만 값이 큰 활성값 X와 평범한 가중치 W로 X@W.T 를 W8A8로 계산할 때의 오차."""
    need_torch()
    g = torch.Generator().manual_seed(0)
    X = torch.randn(256, a.dim, generator=g)
    X[:, : a.outliers] *= a.scale
    W = torch.randn(a.dim, a.dim, generator=g) * 0.05
    ref = X @ W.T

    def err(Xq, Wq):
        return ((Xq @ Wq.T - ref).norm() / ref.norm()).item()

    print(f"X: {X.shape[0]}토큰 x {a.dim}채널, 이상치 채널 {a.outliers}개(값 x{a.scale})")
    print(f"  |X| 채널별 최대값: 이상치 {X[:, :a.outliers].abs().max():.1f}  /  나머지 {X[:, a.outliers:].abs().max():.1f}")
    print(f"{'방식':<34}{'상대 오차':>10}")
    print(f"{'W8 채널별 + A8 텐서 하나':<34}{err(quantize(X, 8, axis=None), quantize(W, 8)):>10.4f}")
    print(f"{'W8 채널별 + A8 토큰별':<34}{err(quantize(X, 8), quantize(W, 8)):>10.4f}")
    # LLM.int8(): 이상치 채널은 FP16(여기선 FP32)으로 분리
    keep = torch.zeros(a.dim, dtype=torch.bool); keep[: a.outliers] = True
    mixed = quantize(X[:, ~keep], 8) @ quantize(W[:, ~keep], 8).T + X[:, keep] @ W[:, keep].T
    print(f"{'LLM.int8 혼합(이상치만 FP)':<34}{((mixed - ref).norm() / ref.norm()).item():>10.4f}")
    for al in (0.5, 0.8):
        s = X.abs().amax(0).clamp(min=1e-5) ** al / W.abs().amax(0).clamp(min=1e-5) ** (1 - al)
        print(f"{f'SmoothQuant α={al} + A8 텐서 하나':<34}{err(quantize(X / s, 8, axis=None), quantize(W * s, 8)):>10.4f}")


@torch.no_grad() if torch is not None else (lambda f: f)
def cmd_int8_speed(a):
    """CPU에서 INT8이 실제로 빨라지는가: FP32 Linear vs torch 동적 INT8 양자화 Linear."""
    need_torch()
    from torch.ao.quantization import quantize_dynamic
    import warnings
    warnings.filterwarnings("ignore")
    net = nn.Sequential(nn.Linear(a.dim, a.dim * 4), nn.GELU(), nn.Linear(a.dim * 4, a.dim)).eval()
    q = quantize_dynamic(net, {nn.Linear}, dtype=torch.qint8)
    for tokens in a.tokens:
        x = torch.randn(tokens, a.dim)
        res = []
        for f in (net, q):
            for _ in range(3):
                f(x)
            t0 = time.perf_counter(); r = 20
            for _ in range(r):
                f(x)
            res.append((time.perf_counter() - t0) / r * 1e3)
        err = ((net(x) - q(x)).norm() / net(x).norm()).item()
        print(f"토큰 {tokens:5d}: FP32 {res[0]:7.2f} ms  INT8 동적 {res[1]:7.2f} ms  ({res[0] / res[1]:.2f}배)  상대 오차 {err:.4f}")
    fp = sum(p.numel() for p in net.parameters()) * 4
    print(f"가중치 크기: FP32 {fp / 1e6:.1f} MB -> INT8 약 {fp / 4 / 1e6:.1f} MB")


# ---------------------------------------------------------------- 명령: KV 캐시·장문맥
MODELS = {
    # 공개 config.json 값(레이어, 어텐션 헤드, KV 헤드, 헤드 차원)
    "llama-3.1-8b": (32, 32, 8, 128),
    "llama-3.1-70b": (80, 64, 8, 128),
    "qwen3-8b": (36, 32, 8, 128),
    "mistral-7b": (32, 32, 8, 128),
    "llama-2-7b": (32, 32, 32, 128),
}


def cmd_kv_size(a):
    names = a.model or list(MODELS)
    b = {"fp16": 2, "fp8": 1, "int4": 0.5}[a.dtype]
    print(f"KV 캐시 = 2(K,V) x 레이어 x KV헤드 x 헤드차원 x 토큰 x 배치 x {b}바이트({a.dtype})")
    print(f"{'모델':<16}{'L':>4}{'H':>4}{'KV':>4}{'토큰당 KB':>10}" + "".join(f"{f'{t // 1024}K토큰':>11}" for t in a.tokens))
    for n in names:
        L, H, KV, D = MODELS[n]
        per = 2 * L * KV * D * b
        cells = "".join(f"{per * t * a.batch / 2**30:>9.1f}GB" for t in a.tokens)
        print(f"{n:<16}{L:>4}{H:>4}{KV:>4}{per / 1024:>10.0f}{cells}")
    print(f"(배치 {a.batch}. GQA 없이 KV=H였다면 llama-3.1-8b는 {32 // 8}배)")


@torch.no_grad() if torch is not None else (lambda f: f)
def cmd_kv_decode(a):
    """KV 캐시 없이(매 스텝 전체 재계산) vs 캐시 사용, 토큰 생성 속도."""
    m = load()
    x = torch.randint(0, 256, (1, a.prompt))
    for use in (False, True):
        seq = x.clone()
        t0 = time.perf_counter()
        if use:
            caches = [dict() for _ in m.blocks]
            logits = m(seq, caches)
            for _ in range(a.new):
                nxt = logits[:, -1:].argmax(-1)
                logits = m(nxt, caches)
        else:
            for _ in range(a.new):
                nxt = m(seq)[:, -1:].argmax(-1)
                seq = torch.cat([seq, nxt], 1)
        dt = time.perf_counter() - t0
        print(f"{'KV 캐시 사용' if use else 'KV 캐시 없음'}: 프롬프트 {a.prompt} + 새 토큰 {a.new}개  {dt * 1e3:8.1f} ms  ({a.new / dt:7.1f} 토큰/s)")


def stream_eval(m, data, window, sinks, recompute=False):
    """StreamingLLM 실험. [BOS]+데이터를 한 토큰씩 넣으며 캐시를 앞 sinks개 + 최근 window개로 유지하고 손실을 잰다.
    window=0이면 캐시를 자르지 않음(전체 캐시). recompute면 매 토큰 [BOS]+최근 window개로 처음부터 다시 계산."""
    seq = torch.cat([torch.tensor([BOS]), data])
    caches = [dict() for _ in m.blocks]

    def keep(t):
        if not window or t.shape[2] <= sinks + window:
            return t
        return torch.cat([t[:, :, :sinks], t[:, :, -window:]], 2)

    nll = []
    for i in range(len(seq) - 1):
        if recompute:
            ctx = torch.cat([seq[:1], seq[max(1, i + 1 - window):i + 1]])
            logits = m(ctx[None])[:, -1]
        else:
            logits = m(seq[None, i:i + 1], caches, keep)[:, -1]
        nll.append(F.cross_entropy(logits, seq[None, i + 1]).item())
    t = torch.tensor(nll) / math.log(2)
    return t


@torch.no_grad() if torch is not None else (lambda f: f)
def cmd_stream(a):
    m = load()
    _, val = split(corpus())
    data = val[5000:5000 + a.tokens]
    print(f"검증 텍스트 {a.tokens}바이트를 한 토큰씩 흘려보냄. 학습 문맥 {m.cfg['ctx']}, 캐시 창 {a.window}")
    ctx = m.cfg["ctx"]
    print(f"{'방식':<30}{'앞 ' + str(ctx) + '토큰':>10}{'그 뒤':>9}{'시간':>8}   (bpb, 낮을수록 좋음)")
    rows = [("전체 캐시(dense, 자르지 않음)", 0, 0, False),
            ("창만(window attention)", a.window, 0, False),
            (f"싱크 {a.sinks} + 창(StreamingLLM)", a.window, a.sinks, False),
            ("창 재계산(sliding recompute)", a.window, 0, True)]
    for label, w, s, rc in rows:
        t0 = time.perf_counter()
        r = stream_eval(m, data, w, s, rc)
        print(f"  {label:<28}{r[:ctx].mean():>10.3f}{r[ctx:].mean():>9.3f}{time.perf_counter() - t0:>7.1f}s")


def uniform_share(start, T):
    return sum(1 / (q + 1) for q in range(start, T)) / (T - start)


@torch.no_grad() if torch is not None else (lambda f: f)
def cmd_sink(a):
    """각 층에서 '첫 토큰'이 받는 어텐션 비율. 내용과 무관하게 크면 attention sink."""
    m = load()
    _, val = split(corpus())
    x = torch.cat([torch.tensor([BOS]), val[7000:7000 + m.cfg["ctx"] - 1]])[None]
    got = []
    for b in m.blocks:
        b.attn_hook = lambda att, got=got: got.append(att)
    m(x)
    for b in m.blocks:
        b.attn_hook = None
    T = x.shape[1]
    print(f"쿼리 위치 {a.start}..{T - 1}이 각 키에 주는 평균 어텐션(헤드 평균). 고르게 나눈다면 한 토큰 몫 ≈ {uniform_share(a.start, T):.3f}")
    print(f"{'층':>4}{'첫 토큰(BOS)':>14}{'2~4번째':>10}{'자기 자신':>10}{'BOS 최대 헤드':>14}")
    for i, att in enumerate(got):
        q = att[0, :, a.start:, :]
        w = q.mean((0, 1))
        selfw = q.diagonal(a.start, -2, -1).mean()
        print(f"{i:>4}{w[0]:>14.3f}{w[1:4].mean():>10.3f}{selfw:>10.3f}{q[:, :, 0].mean(1).max():>14.3f}")


# ---------------------------------------------------------------- 명령: 증류·LoRA·NAS
def cmd_distill(a):
    teacher = load()
    tr, val = split(corpus())
    cfg = dict(DEFAULT, layers=2, d=64, h=2, kvh=2, ff=256)
    print(f"교사 파라미터 {n_params(teacher):,} / 학생 {n_params(GPT(cfg)):,}, 학습 {a.steps}스텝씩 같은 시드")
    for alpha in (0.0, a.alpha):
        torch.manual_seed(0)
        s = GPT(cfg)
        train_loop(s, tr, a.steps, 16, 3e-3, log_every=0, teacher=teacher, kd_alpha=alpha, seed=3)
        print(f"  {'정답만(KD 없음)' if alpha == 0 else f'KD α={alpha}':<18} 학생 bpb {bpb(s, val):.3f}")
    print(f"  (교사 bpb {bpb(teacher, val):.3f})")


if nn is not None:
    class LoRA(nn.Module):
        def __init__(s, base, r, alpha):
            super().__init__()
            s.base, s.scale = base, alpha / r
            s.A = nn.Parameter(torch.randn(r, base.in_features) * 0.01)
            s.B = nn.Parameter(torch.zeros(base.out_features, r))
            base.weight.requires_grad_(False)

        def forward(s, x):
            return s.base(x) + (x @ s.A.T @ s.B.T) * s.scale


def py_corpus():
    parts = [p.read_bytes() for p in sorted(ROOT.rglob("*.py")) if "lab-workspaces" not in p.parts and not any(x.startswith(".") for x in p.relative_to(ROOT).parts)]
    return b"\n".join(parts)


def cmd_lora(a):
    base = load()
    t = torch.frombuffer(bytearray(py_corpus()), dtype=torch.uint8).long()
    n = int(len(t) * 0.9)
    tr, val = t[:n], t[n:]
    print(f"새 도메인: 저장소의 *.py {len(t):,}바이트(원래 학습은 *.md). 미세조정 {a.steps}스텝")
    print(f"  원본 모델 bpb(파이썬) {bpb(base, val):.3f}")
    full = copy.deepcopy(base)
    train_loop(full, tr, a.steps, 16, 1e-3, log_every=0, seed=5)
    print(f"  전체 미세조정   학습 파라미터 {n_params(full):>9,}개  bpb {bpb(full, val):.3f}")
    for r in a.rank:
        m = copy.deepcopy(base)
        for p in m.parameters():
            p.requires_grad_(False)
        for b in m.blocks:
            for nm in ("q", "k", "v", "o", "up", "down"):
                setattr(b, nm, LoRA(getattr(b, nm), r, 2 * r))
        ps = [p for p in m.parameters() if p.requires_grad]
        train_loop(m, tr, a.steps, 16, 3e-3, log_every=0, params=ps, seed=5)
        cnt = sum(p.numel() for p in ps)
        print(f"  LoRA r={r:<3}       학습 파라미터 {cnt:>9,}개({cnt / n_params(base):.1%})  bpb {bpb(m, val):.3f}")


@torch.no_grad() if torch is not None else (lambda f: f)
def cmd_nas(a):
    """학습 없이 후보 구조의 CPU 지연·파라미터를 재고, 예산 안에서 가장 큰(용량 높은) 구조를 고르는 단순 탐색."""
    need_torch()
    import itertools
    import random
    random.seed(0)
    space = list(itertools.product([2, 4, 6, 8], [64, 128, 192, 256], [2, 4]))
    cands = random.sample(space, a.samples)
    x = torch.randint(0, 256, (1, 128))
    rows = []
    for L, d, ffm in cands:
        m = GPT(dict(DEFAULT, layers=L, d=d, h=4, kvh=4, ff=d * ffm)).eval()
        for _ in range(2):
            m(x)
        t0 = time.perf_counter()
        for _ in range(5):
            m(x)
        rows.append(((time.perf_counter() - t0) / 5 * 1e3, n_params(m), L, d, ffm))
    rows.sort()
    print(f"{'지연(ms)':>9}{'파라미터':>11}  구조")
    for ms, p, L, d, ffm in rows:
        mark = " <- 예산 안 최대" if ms <= a.budget and p == max(r[1] for r in rows if r[0] <= a.budget) else ""
        print(f"{ms:>9.2f}{p:>11,}  layers={L} d={d} ff={d * ffm}{mark}")
    print(f"예산 {a.budget} ms(128토큰 prefill, 이 CPU). 파라미터 수와 지연은 비례하지 않음: 같은 파라미터라도 얕고 넓은 쪽이 대개 빠름.")


# ---------------------------------------------------------------- 계산 명령: TinyML·ViT·분산
def cmd_tinyml(a):
    """MobileNetV2 앞부분(224 입력)의 층별 활성값 메모리와, MCUNetV2식 패치 단위 추론의 피크 메모리 비교(INT8)."""
    # (출력 채널, 확장 배수, stride) 축약 구성
    layers = [(32, 1, 2), (16, 1, 1), (24, 6, 2), (24, 6, 1), (32, 6, 2), (32, 6, 1), (64, 6, 2), (96, 6, 1), (160, 6, 2), (320, 6, 1)]
    r, c = a.res, 3
    peak, rows = 0, []
    for co, e, s in layers:
        ro = r // s
        # 인버티드 블록: 입력 + 확장 중간(r x r x c*e) + 출력이 동시에 존재한다고 보고 근사
        mid = ro * ro * c * e if e > 1 else 0
        mem = r * r * c + mid + ro * ro * co
        rows.append((r, c, ro, co, mem))
        peak = max(peak, mem)
        r, c = ro, co
    print(f"입력 {a.res}x{a.res}, INT8(1바이트). 층별 동시 활성값 메모리:")
    for r0, c0, r1, c1, mem in rows:
        print(f"  {r0:>3}x{r0:<3}x{c0:<4} -> {r1:>3}x{r1:<3}x{c1:<4} {mem / 1024:8.0f} KB" + ("  <- 피크" if mem == peak else ""))
    first = rows[0][4] + rows[1][4]
    patch = first / (a.patches ** 2) * 1.3  # 겹치는 가장자리(halo) 30% 가정
    print(f"피크 {peak / 1024:.0f} KB. 앞쪽 두 단계를 {a.patches}x{a.patches} 패치로 나눠 돌리면 그 구간 피크 ≈ {patch / 1024:.0f} KB")
    print(f"MCU 예: STM32F746 SRAM 320KB, 플래시 1MB. 피크가 SRAM보다 크면 아예 못 돌린다.")


def cmd_vit(a):
    print(f"ViT 패치 {a.patch}, 차원 {a.dim}, 층 {a.layers}. 토큰 수 = (해상도/패치)^2")
    print(f"{'해상도':>8}{'토큰':>8}{'어텐션 GFLOP':>14}{'MLP GFLOP':>12}{'어텐션 비중':>12}")
    for res in a.res:
        n = (res // a.patch) ** 2
        attn = a.layers * (4 * n * n * a.dim) / 1e9           # QK^T + AV
        lin = a.layers * (4 * n * a.dim * a.dim * 2 + 2 * n * a.dim * 4 * a.dim * 2) / 1e9 / 2
        print(f"{res:>8}{n:>8}{attn:>14.1f}{lin:>12.1f}{attn / (attn + lin):>12.0%}")
    print("해상도 2배 -> 토큰 4배 -> 어텐션 16배. 고해상도에서 선형 어텐션(EfficientViT)·윈도 어텐션이 필요한 이유.")


def cmd_zero(a):
    """혼합 정밀도 Adam 학습의 GPU당 메모리(ZeRO 논문 식): 파라미터 2 + 기울기 2 + 옵티마이저 12 바이트/파라미터."""
    P = a.params * 1e9
    N = a.gpus
    stages = [("DP(복제)", 2 + 2 + 12), ("ZeRO-1(옵티마이저 분할)", 2 + 2 + 12 / N),
              ("ZeRO-2(+기울기)", 2 + (2 + 12) / N), ("ZeRO-3/FSDP(+파라미터)", (2 + 2 + 12) / N)]
    print(f"{a.params}B 파라미터, GPU {N}장. 활성값 제외")
    for n, b in stages:
        print(f"  {n:<26} {P * b / 2**30:8.1f} GB/GPU")
    print(f"통신량(한 스텝, 파라미터 수 기준): DP all-reduce ≈ 2P, ZeRO-3 ≈ 3P (all-gather 2회 + reduce-scatter)")


def _ar_worker(rank, world, sizes, port, q):
    import torch.distributed as dist
    os.environ.setdefault("GLOO_SOCKET_IFNAME", "lo")  # 한 대 안에서만 통신
    torch.set_num_threads(1)
    dist.init_process_group("gloo", init_method=f"tcp://127.0.0.1:{port}", rank=rank, world_size=world)
    out = []
    for n in sizes:
        t = torch.ones(n)
        dist.all_reduce(t)
        dist.barrier()
        t0 = time.perf_counter(); r = 5
        for _ in range(r):
            dist.all_reduce(t)
        dt = (time.perf_counter() - t0) / r
        out.append((n, dt, t[0].item()))
    if rank == 0:
        q.put(out)
    dist.destroy_process_group()


def cmd_allreduce(a):
    need_torch()
    import torch.multiprocessing as mp
    import random
    os.environ.setdefault("TORCH_CPP_LOG_LEVEL", "ERROR")  # IPv6 없는 환경의 localhost 경고 숨김
    ctx = mp.get_context("spawn")
    q = ctx.Queue()
    sizes = [int(2 ** e) for e in a.sizes]
    port = random.randint(20000, 40000)
    procs = [ctx.Process(target=_ar_worker, args=(r, a.world, sizes, port, q)) for r in range(a.world)]
    for p in procs:
        p.start()
    out = q.get(timeout=300)
    for p in procs:
        p.join()
    print(f"gloo all-reduce, 프로세스 {a.world}개(한 대의 CPU 안). 값 검증: 각 원소 = {a.world ** 6:.0f} 이어야 함")
    for n, dt, v in out:
        mb = n * 4 / 1e6
        bus = 2 * (a.world - 1) / a.world * mb / dt / 1e3
        print(f"  {mb:9.2f} MB  {dt * 1e3:8.2f} ms  버스 대역폭 {bus:6.2f} GB/s  값 {v:.0f}")


# ---------------------------------------------------------------- main
def main():
    p = argparse.ArgumentParser(prog="eff", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd")

    def add(name, f, help_):
        s = sp.add_parser(name, help=help_)
        s.set_defaults(f=f)
        return s

    s = add("train", cmd_train, "작은 GPT를 저장소 마크다운으로 학습(CPU 약 3~6분)")
    s.add_argument("--steps", type=int, default=1200); s.add_argument("--batch", type=int, default=24); s.add_argument("--lr", type=float, default=3e-3)
    s = add("profile", cmd_profile, "파라미터·메모리·prefill/decode 속도")
    s.add_argument("--batch", type=int, nargs="+", default=[1, 8, 32])
    s = add("prune", cmd_prune, "크기 기반 프루닝 희소율별 bpb")
    s.add_argument("--sparsity", type=float, nargs="+", default=[0.3, 0.5, 0.7, 0.9])
    s.add_argument("--global", dest="global_", action="store_true"); s.add_argument("--two-four", action="store_true")
    s.add_argument("--finetune", type=int, default=0)
    s = add("prune-speed", cmd_prune_speed, "비정형 희소성 vs 구조적 프루닝 CPU 속도")
    s.add_argument("--dim", type=int, default=1024); s.add_argument("--tokens", type=int, default=256)
    s = add("quant", cmd_quant, "가중치 양자화 비트·세분도·AWQ별 bpb")
    s.add_argument("--bits", type=int, nargs="+", default=[8, 4, 3])
    s.add_argument("--method", nargs="+", default=["tensor", "channel", "group"], choices=["tensor", "channel", "group", "group-asym", "awq"])
    s.add_argument("--group", type=int, default=32)
    s = add("outlier", cmd_outlier, "활성값 이상치와 W8A8 오차(LLM.int8·SmoothQuant)")
    s.add_argument("--dim", type=int, default=512); s.add_argument("--outliers", type=int, default=4); s.add_argument("--scale", type=float, default=60)
    s = add("int8-speed", cmd_int8_speed, "CPU에서 FP32 vs INT8 동적 양자화 속도")
    s.add_argument("--dim", type=int, default=1024); s.add_argument("--tokens", type=int, nargs="+", default=[1, 32, 512])
    s = add("kv-size", cmd_kv_size, "공개 모델의 KV 캐시 크기 계산")
    s.add_argument("--model", nargs="*", choices=list(MODELS)); s.add_argument("--tokens", type=int, nargs="+", default=[8192, 32768, 131072])
    s.add_argument("--batch", type=int, default=1); s.add_argument("--dtype", default="fp16", choices=["fp16", "fp8", "int4"])
    s = add("kv-decode", cmd_kv_decode, "KV 캐시 유무에 따른 생성 속도")
    s.add_argument("--prompt", type=int, default=128); s.add_argument("--new", type=int, default=128)
    s = add("stream", cmd_stream, "StreamingLLM: 창 vs 싱크+창 vs 재계산")
    s.add_argument("--tokens", type=int, default=1200); s.add_argument("--window", type=int, default=64); s.add_argument("--sinks", type=int, default=4)
    s = add("sink", cmd_sink, "층별로 첫 토큰이 받는 어텐션 비율")
    s.add_argument("--start", type=int, default=32)
    s = add("distill", cmd_distill, "지식 증류: KD 유무로 작은 학생 학습")
    s.add_argument("--steps", type=int, default=400); s.add_argument("--alpha", type=float, default=0.5)
    s = add("lora", cmd_lora, "LoRA vs 전체 미세조정(새 도메인 = 저장소 *.py)")
    s.add_argument("--steps", type=int, default=200); s.add_argument("--rank", type=int, nargs="+", default=[2, 8])
    s = add("nas", cmd_nas, "지연 예산 안 구조 탐색(학습 없이 측정)")
    s.add_argument("--samples", type=int, default=10); s.add_argument("--budget", type=float, default=5.0)
    s = add("tinyml", cmd_tinyml, "MobileNetV2 층별 메모리와 패치 추론 피크(계산)")
    s.add_argument("--res", type=int, default=224); s.add_argument("--patches", type=int, default=4)
    s = add("vit", cmd_vit, "ViT 해상도별 어텐션 비용(계산)")
    s.add_argument("--res", type=int, nargs="+", default=[224, 512, 1024, 2048]); s.add_argument("--patch", type=int, default=16)
    s.add_argument("--dim", type=int, default=768); s.add_argument("--layers", type=int, default=12)
    s = add("zero", cmd_zero, "DP·ZeRO 단계별 GPU 메모리(계산)")
    s.add_argument("--params", type=float, default=7); s.add_argument("--gpus", type=int, default=8)
    s = add("allreduce", cmd_allreduce, "gloo all-reduce를 여러 프로세스로 실측")
    s.add_argument("--world", type=int, default=4); s.add_argument("--sizes", type=float, nargs="+", default=[10, 16, 20, 22])
    add("list", None, "명령 목록")
    a = p.parse_args()
    if a.cmd in (None, "list"):
        for act in sp._choices_actions:
            print(f"  {act.dest:<12} {act.help}")
        return
    a.f(a)


if __name__ == "__main__":
    main()
