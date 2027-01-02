"""Independent educational GPT-2-style decoder: explicit causal attention.

Linear weights are [out, in]. Hugging Face GPT-2 Conv1D uses [in, out].
No pretrained parameters, fused attention, or Transformers model in this file.
"""
from dataclasses import asdict, dataclass
import math
import torch
from torch import nn
from torch.nn import functional as F


@dataclass
class Config:
    vocab_size: int = 300
    n_positions: int = 128
    n_layer: int = 2
    n_head: int = 2
    n_embd: int = 128
    layer_norm_epsilon: float = 1e-5

    def __post_init__(self):
        if min(self.vocab_size, self.n_positions, self.n_layer, self.n_head, self.n_embd) <= 0:
            raise ValueError("dimensions must be positive")
        if self.n_embd % self.n_head:
            raise ValueError("embedding dimension must be divisible by heads")


class Attention(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.heads = c.n_head
        self.c_attn = nn.Linear(c.n_embd, 3*c.n_embd)
        self.c_proj = nn.Linear(c.n_embd, c.n_embd)

    def forward(self, x):
        b, t, width = x.shape
        q, k, v = self.c_attn(x).split(width, dim=2)
        q, k, v = [z.view(b, t, self.heads, width//self.heads).transpose(1, 2)
                   for z in (q, k, v)]
        scores = q @ k.transpose(-2, -1) / math.sqrt(width//self.heads)
        future = torch.ones(t, t, dtype=torch.bool, device=x.device).triu(1)
        weights = scores.masked_fill(future, float("-inf")).softmax(dim=-1)
        return self.c_proj((weights @ v).transpose(1, 2).contiguous().view(b, t, width))


class MLP(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.c_fc = nn.Linear(c.n_embd, 4*c.n_embd)
        self.c_proj = nn.Linear(4*c.n_embd, c.n_embd)

    def forward(self, x):
        x = self.c_fc(x)
        # GPT-2 gelu_new, explicitly matching the reference formula.
        x = .5*x*(1+torch.tanh(math.sqrt(2/math.pi)*(x+.044715*x.pow(3))))
        return self.c_proj(x)


class Block(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.ln_1 = nn.LayerNorm(c.n_embd, eps=c.layer_norm_epsilon)
        self.attn = Attention(c)
        self.ln_2 = nn.LayerNorm(c.n_embd, eps=c.layer_norm_epsilon)
        self.mlp = MLP(c)

    def forward(self, x):
        x = x+self.attn(self.ln_1(x))
        return x+self.mlp(self.ln_2(x))


class GPT(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.config = c
        self.transformer = nn.ModuleDict({
            "wte": nn.Embedding(c.vocab_size, c.n_embd),
            "wpe": nn.Embedding(c.n_positions, c.n_embd),
            "h": nn.ModuleList([Block(c) for _ in range(c.n_layer)]),
            "ln_f": nn.LayerNorm(c.n_embd, eps=c.layer_norm_epsilon)})
        self.lm_head = nn.Linear(c.n_embd, c.vocab_size, bias=False)
        self.apply(self._init)
        self.lm_head.weight = self.transformer.wte.weight

    @staticmethod
    def _init(m):
        if isinstance(m, (nn.Linear, nn.Embedding)):
            nn.init.normal_(m.weight, mean=0, std=.02)
            if isinstance(m, nn.Linear) and m.bias is not None:
                nn.init.zeros_(m.bias)

    def forward(self, ids, targets=None):
        if ids.ndim != 2 or not 0 < ids.size(1) <= self.config.n_positions:
            raise ValueError("expected (batch, time) with 1 <= time <= context")
        pos = torch.arange(ids.size(1), device=ids.device)
        x = self.transformer.wte(ids)+self.transformer.wpe(pos)
        for block in self.transformer.h:
            x = block(x)
        logits = self.lm_head(self.transformer.ln_f(x))
        loss = None if targets is None else F.cross_entropy(
            logits.reshape(-1, logits.size(-1)), targets.reshape(-1))
        return logits, loss

    def checkpoint(self):
        return {"config": asdict(self.config), "model": self.state_dict()}
