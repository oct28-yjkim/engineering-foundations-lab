"""CS336 A1 축소판: 트랜스포머 LM을 직접 구현한 부품들.

과제 3~6절(Transformer LM, Training, Training loop, Generating text)의 부품을
torch.nn.Linear·nn.functional.scaled_dot_product_attention 같은 완성품 없이 만듭니다.
  Linear, Embedding, RMSNorm, SwiGLU, RoPE, softmax, 어텐션, 블록, LM,
  cross_entropy, AdamW, 코사인 학습률(warmup), 기울기 클리핑, get_batch, 생성(top-p)
"""
import math

import torch
import torch.nn as nn


class Linear(nn.Module):
    """y = x W^T. 편향 없음. 초기화: 표준편차 sqrt(2/(in+out))의 절단 정규분포(±3σ)."""

    def __init__(self, d_in, d_out):
        super().__init__()
        std = math.sqrt(2.0 / (d_in + d_out))
        self.weight = nn.Parameter(nn.init.trunc_normal_(torch.empty(d_out, d_in), std=std, a=-3 * std, b=3 * std))

    def forward(self, x):
        return x @ self.weight.T


class Embedding(nn.Module):
    def __init__(self, vocab, d):
        super().__init__()
        self.weight = nn.Parameter(nn.init.trunc_normal_(torch.empty(vocab, d), std=1.0, a=-3, b=3))

    def forward(self, ids):
        return self.weight[ids]


class RMSNorm(nn.Module):
    """평균을 빼지 않고 제곱평균제곱근으로만 나눔. 계산은 fp32로 올려서."""

    def __init__(self, d, eps=1e-5):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(d))

    def forward(self, x):
        dt = x.dtype
        x = x.float()
        x = x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps)
        return (x * self.weight).to(dt)


class SwiGLU(nn.Module):
    """FFN(x) = W2( SiLU(W1 x) ⊙ W3 x ). d_ff는 보통 8/3·d_model을 64의 배수로."""

    def __init__(self, d, d_ff):
        super().__init__()
        self.w1, self.w2, self.w3 = Linear(d, d_ff), Linear(d_ff, d), Linear(d, d_ff)

    def forward(self, x):
        a = self.w1(x)
        return self.w2(a * torch.sigmoid(a) * self.w3(x))


class RoPE(nn.Module):
    """좌표를 두 개씩 묶어 위치 i에 비례한 각도로 회전. 내적이 상대 위치에만 의존."""

    def __init__(self, head_dim, max_len, theta=10000.0):
        super().__init__()
        inv = theta ** (-torch.arange(0, head_dim, 2).float() / head_dim)
        ang = torch.arange(max_len).float()[:, None] * inv[None, :]
        self.register_buffer("cos", ang.cos(), persistent=False)
        self.register_buffer("sin", ang.sin(), persistent=False)

    def forward(self, x, pos):  # x: (..., T, hd), pos: (T,)
        c, s = self.cos[pos], self.sin[pos]
        x1, x2 = x[..., 0::2], x[..., 1::2]
        out = torch.empty_like(x)
        out[..., 0::2] = x1 * c - x2 * s
        out[..., 1::2] = x1 * s + x2 * c
        return out


def softmax(x, dim=-1):
    x = x - x.max(dim=dim, keepdim=True).values  # 최댓값을 빼서 exp 넘침 방지
    e = x.exp()
    return e / e.sum(dim=dim, keepdim=True)


def attention(q, k, v, mask=None):
    """softmax(QK^T/sqrt(d)) V. mask가 False인 곳은 -inf."""
    s = q @ k.transpose(-2, -1) / math.sqrt(q.shape[-1])
    if mask is not None:
        s = s.masked_fill(~mask, float("-inf"))
    return softmax(s, -1) @ v


class CausalSelfAttention(nn.Module):
    def __init__(self, d, n_heads, rope):
        super().__init__()
        self.h, self.hd = n_heads, d // n_heads
        self.q, self.k, self.v, self.o = (Linear(d, d) for _ in range(4))
        self.rope = rope

    def forward(self, x, cache=None, start=0):
        B, T, D = x.shape
        sh = lambda t: t.view(B, T, self.h, self.hd).transpose(1, 2)  # (B,h,T,hd)
        pos = torch.arange(start, start + T, device=x.device)
        q, k, v = self.rope(sh(self.q(x)), pos), self.rope(sh(self.k(x)), pos), sh(self.v(x))
        if cache is not None:  # KV 캐시: 이전 토큰의 K,V를 이어 붙임(09강)
            if "k" in cache:
                k, v = torch.cat([cache["k"], k], 2), torch.cat([cache["v"], v], 2)
            cache["k"], cache["v"] = k, v
        S = k.shape[2]
        mask = torch.ones(T, S, dtype=torch.bool, device=x.device).tril(S - T)
        y = attention(q, k, v, mask)
        return self.o(y.transpose(1, 2).reshape(B, T, D))


class Block(nn.Module):
    """pre-norm: x + Attn(Norm(x)), 그다음 x + FFN(Norm(x))."""

    def __init__(self, d, n_heads, d_ff, rope):
        super().__init__()
        self.ln1, self.attn, self.ln2, self.ffn = RMSNorm(d), CausalSelfAttention(d, n_heads, rope), RMSNorm(d), SwiGLU(d, d_ff)

    def forward(self, x, cache=None, start=0):
        x = x + self.attn(self.ln1(x), cache, start)
        return x + self.ffn(self.ln2(x))


class TransformerLM(nn.Module):
    def __init__(self, vocab_size, context_length, d_model, num_layers, num_heads, d_ff, rope_theta=10000.0):
        super().__init__()
        self.cfg = dict(vocab_size=vocab_size, context_length=context_length, d_model=d_model,
                        num_layers=num_layers, num_heads=num_heads, d_ff=d_ff, rope_theta=rope_theta)
        rope = RoPE(d_model // num_heads, context_length, rope_theta)
        self.emb = Embedding(vocab_size, d_model)
        self.blocks = nn.ModuleList(Block(d_model, num_heads, d_ff, rope) for _ in range(num_layers))
        self.ln_f = RMSNorm(d_model)
        self.head = Linear(d_model, vocab_size)

    def forward(self, ids, caches=None, start=0):
        x = self.emb(ids)
        for i, b in enumerate(self.blocks):
            x = b(x, None if caches is None else caches[i], start)
        return self.head(self.ln_f(x))


def cross_entropy(logits, targets):
    """평균 -log softmax(logits)[target]. logsumexp를 직접 안정적으로 계산."""
    logits = logits.float()
    m = logits.max(-1, keepdim=True).values
    lse = (logits - m).exp().sum(-1).log() + m.squeeze(-1)
    return (lse - logits.gather(-1, targets.unsqueeze(-1)).squeeze(-1)).mean()


class AdamW(torch.optim.Optimizer):
    """Loshchilov & Hutter 2019. 1·2차 모멘트(m, v)를 fp32로 보관 → 파라미터당 8바이트."""

    def __init__(self, params, lr=1e-3, betas=(0.9, 0.95), eps=1e-8, weight_decay=0.1):
        super().__init__(params, dict(lr=lr, betas=betas, eps=eps, weight_decay=weight_decay))

    @torch.no_grad()
    def step(self):
        for g in self.param_groups:
            b1, b2 = g["betas"]
            for p in g["params"]:
                if p.grad is None:
                    continue
                st = self.state[p]
                if not st:
                    st["t"], st["m"], st["v"] = 0, torch.zeros_like(p), torch.zeros_like(p)
                st["t"] += 1
                t, m, v = st["t"], st["m"], st["v"]
                m.mul_(b1).add_(p.grad, alpha=1 - b1)
                v.mul_(b2).addcmul_(p.grad, p.grad, value=1 - b2)
                lr_t = g["lr"] * math.sqrt(1 - b2 ** t) / (1 - b1 ** t)
                p.addcdiv_(m, v.sqrt().add_(g["eps"]), value=-lr_t)
                p.add_(p, alpha=-g["lr"] * g["weight_decay"])


def lr_cosine(t, lr_max, lr_min, warmup, total):
    if t < warmup:
        return lr_max * t / warmup
    if t > total:
        return lr_min
    return lr_min + 0.5 * (1 + math.cos(math.pi * (t - warmup) / (total - warmup))) * (lr_max - lr_min)


def clip_grad(params, max_norm, eps=1e-6):
    grads = [p.grad for p in params if p.grad is not None]
    norm = torch.sqrt(sum((g.float() ** 2).sum() for g in grads))
    if norm > max_norm:
        for g in grads:
            g.mul_(max_norm / (norm + eps))
    return norm.item()


def get_batch(data, batch_size, context_length, device="cpu", gen=None):
    """토큰 배열에서 무작위 시작점 batch_size개를 골라 (입력, 한 칸 민 정답)을 만듭니다."""
    ix = torch.randint(0, len(data) - context_length - 1, (batch_size,), generator=gen)
    x = torch.stack([torch.from_numpy(data[i:i + context_length].astype("int64")) for i in ix.tolist()])
    y = torch.stack([torch.from_numpy(data[i + 1:i + 1 + context_length].astype("int64")) for i in ix.tolist()])
    return x.to(device), y.to(device)


@torch.no_grad()
def generate(model, ids, max_new, temperature=1.0, top_p=0.9, eos_id=None, use_cache=True):
    model.eval()
    ctx = model.cfg["context_length"]
    caches = [dict() for _ in model.blocks] if use_cache else None
    x = torch.tensor([ids])
    out = list(ids)
    logits = model(x[:, -ctx:], caches, 0)[:, -1]
    for _ in range(max_new):
        p = softmax(logits / max(temperature, 1e-6))
        sp, si = p.sort(descending=True)
        keep = sp.cumsum(-1) - sp < top_p          # 누적 확률이 top_p에 닿을 때까지
        sp = sp * keep
        nxt = si.gather(-1, torch.multinomial(sp / sp.sum(), 1)).item()
        out.append(nxt)
        if nxt == eos_id or len(out) >= ctx:
            break
        if use_cache:
            logits = model(torch.tensor([[nxt]]), caches, len(out) - 1)[:, -1]
        else:
            logits = model(torch.tensor([out[-ctx:]]))[:, -1]
    return out


def count_params(cfg, embedding=True):
    V, d, L, f = cfg["vocab_size"], cfg["d_model"], cfg["num_layers"], cfg["d_ff"]
    per_layer = 4 * d * d + 3 * d * f + 2 * d
    n = L * per_layer + d + (2 * V * d if embedding else 0)
    return n


def forward_flops(cfg, T):
    """시퀀스 1개(T토큰) 순전파 행렬곱 FLOPs (과제 transformer_accounting과 같은 방식)."""
    V, d, L, f = cfg["vocab_size"], cfg["d_model"], cfg["num_layers"], cfg["d_ff"]
    qkvo = 4 * 2 * T * d * d
    attn = 2 * 2 * T * T * d          # QK^T, AV
    ffn = 3 * 2 * T * d * f
    head = 2 * T * d * V
    return {"attn_proj": L * qkvo, "attn_scores": L * attn, "ffn": L * ffn, "lm_head": head}
