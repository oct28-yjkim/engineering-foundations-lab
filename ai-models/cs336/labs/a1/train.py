#!/usr/bin/env python3
"""CS336 A1 축소판: 학습 루프 + 텍스트 생성 + 자원 계산.

  prepare  : BPE 학습 → 학습/검증 토큰 파일(.npy) 생성
  train    : AdamW + 코사인 학습률 + 기울기 클리핑으로 학습, 체크포인트 저장
  generate : 체크포인트로 이야기 생성(top-p)
  account  : 모델 설정의 파라미터 수·FLOPs·학습 메모리 계산(과제 transformer_accounting)

CPU 기본값(d_model 128, 4층, 문맥 128)은 약 10분이면 검증 손실이 2점대로 내려갑니다.
과제 원래 설정(d_model 512, 4층, 16헤드, d_ff 1344, 문맥 256, 3.3억 토큰)은 --preset a1 로 고르고 GPU에서 돌립니다.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bpe import Tokenizer, train_bpe  # noqa: E402
from model import (AdamW, TransformerLM, clip_grad, count_params, cross_entropy,  # noqa: E402
                   forward_flops, generate, get_batch, lr_cosine)

PRESETS = {
    "cpu": dict(context_length=128, d_model=128, num_layers=4, num_heads=4, d_ff=384),
    "a1": dict(context_length=256, d_model=512, num_layers=4, num_heads=16, d_ff=1344),
}
WORK = os.environ.get("CS336_WORK", ".")


def cmd_prepare(a):
    text = open(a.input, encoding="utf-8").read()
    docs = text.split("<|endoftext|>")
    cut = int(len(docs) * 0.95)
    os.makedirs(a.out, exist_ok=True)
    train_txt, val_txt = "<|endoftext|>".join(docs[:cut]), "<|endoftext|>".join(docs[cut:])
    t0 = time.time()
    vocab, merges = train_bpe(train_txt, a.vocab_size)
    tok = Tokenizer(vocab, merges)
    tok.save(f"{a.out}/tok.json")
    for name, t in (("train", train_txt), ("val", val_txt)):
        ids = np.array(tok.encode(t), dtype=np.uint16)
        np.save(f"{a.out}/{name}.npy", ids)
        print(f"{name}: {len(t.encode()):,} 바이트 → {len(ids):,} 토큰 ({len(t.encode())/len(ids):.2f} 바이트/토큰)")
    print(f"어휘 {len(vocab)}개, 준비 {time.time()-t0:.1f}초 → {a.out}")


@torch.no_grad()
def evaluate(model, data, a, gen):
    model.eval()
    losses = []
    for _ in range(a.eval_batches):
        x, y = get_batch(data, a.batch_size, model.cfg["context_length"], gen=gen)
        losses.append(cross_entropy(model(x), y).item())
    model.train()
    return sum(losses) / len(losses)


def cmd_train(a):
    torch.manual_seed(a.seed)
    if a.threads:
        torch.set_num_threads(a.threads)
    train = np.load(f"{a.data}/train.npy", mmap_mode="r")
    val = np.load(f"{a.data}/val.npy", mmap_mode="r")
    vocab = len(json.load(open(f"{a.data}/tok.json"))["vocab"])
    cfg = dict(PRESETS[a.preset], vocab_size=vocab)
    for k in ("d_model", "num_layers", "num_heads", "d_ff", "context_length"):
        if getattr(a, k) is not None:
            cfg[k] = getattr(a, k)
    model = TransformerLM(**cfg)
    opt = AdamW(model.parameters(), lr=a.lr, weight_decay=a.wd)
    n = count_params(cfg, embedding=False)
    tok_per_step = a.batch_size * cfg["context_length"]
    print(f"설정 {cfg}")
    print(f"비임베딩 파라미터 {n/1e6:.2f}M | 스텝당 {tok_per_step:,} 토큰 | 총 {a.steps*tok_per_step/1e6:.1f}M 토큰")
    gen = torch.Generator().manual_seed(a.seed)
    if a.overfit:  # 디버깅: 배치 하나만 반복 → 손실이 0 근처로 가야 구현이 맞음
        fixed = get_batch(train, a.batch_size, cfg["context_length"], gen=gen)
    t0, log = time.time(), []
    for step in range(1, a.steps + 1):
        lr = lr_cosine(step, a.lr, a.lr * 0.1, a.warmup, a.steps)
        for g in opt.param_groups:
            g["lr"] = lr
        x, y = fixed if a.overfit else get_batch(train, a.batch_size, cfg["context_length"], gen=gen)
        loss = cross_entropy(model(x), y)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        gnorm = clip_grad(list(model.parameters()), 1.0)
        opt.step()
        if step % a.log_every == 0 or step == a.steps:
            dt = time.time() - t0
            vl = evaluate(model, val, a, gen) if not a.overfit else float("nan")
            row = dict(step=step, train=round(loss.item(), 3), val=round(vl, 3), lr=round(lr, 6),
                       gnorm=round(gnorm, 2), tok_s=int(step * tok_per_step / dt), sec=round(dt, 1))
            log.append(row)
            print(f"step {step:5d} | train {row['train']:.3f} | val {row['val']:.3f} | lr {lr:.2e} | "
                  f"|g| {gnorm:5.2f} | {row['tok_s']:,} tok/s | {dt:6.1f}s", flush=True)
    os.makedirs(os.path.dirname(a.ckpt) or ".", exist_ok=True)
    torch.save({"cfg": cfg, "model": model.state_dict(), "log": log}, a.ckpt)
    flops = 6 * n * a.steps * tok_per_step
    print(f"저장 {a.ckpt} | 근사 학습 FLOPs 6ND = {flops:.2e}")


def load(ckpt):
    d = torch.load(ckpt)
    m = TransformerLM(**d["cfg"])
    m.load_state_dict(d["model"])
    return m


def cmd_generate(a):
    torch.manual_seed(a.seed)
    tok = Tokenizer.load(f"{a.data}/tok.json")
    model = load(a.ckpt)
    eos = tok.id_of.get(b"<|endoftext|>")
    t0 = time.time()
    out = generate(model, tok.encode(a.prompt), a.max_new, a.temperature, a.top_p, eos, use_cache=not a.no_cache)
    dt = time.time() - t0
    n_new = len(out) - len(tok.encode(a.prompt))
    print(tok.decode(out))
    print(f"--- {n_new}토큰 생성, {n_new/dt:.1f} 토큰/초 ({'KV 캐시 끔' if a.no_cache else 'KV 캐시 사용'})")


def cmd_account(a):
    cfg = dict(vocab_size=a.vocab, context_length=a.ctx, d_model=a.d_model, num_layers=a.layers,
               num_heads=a.heads, d_ff=a.d_ff)
    n_all = count_params(cfg)
    f = forward_flops(cfg, a.ctx)
    tot = sum(f.values())
    print(f"파라미터 {n_all/1e9:.3f}B (fp32 가중치만 {n_all*4/2**30:.1f} GiB)")
    print(f"시퀀스 1개({a.ctx}토큰) 순전파 {tot/1e12:.2f} TFLOPs")
    for k, v in f.items():
        print(f"  {k:12s} {v/tot*100:5.1f}%")
    mem = n_all * (4 + 4 + 8)  # 가중치 + 기울기 + AdamW m,v (모두 fp32)
    print(f"AdamW 학습 상태(가중치+기울기+m+v, fp32) = 파라미터당 16바이트 → {mem/2**30:.1f} GiB (활성값 제외)")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("prepare"); pr.add_argument("--input", required=True); pr.add_argument("--vocab-size", type=int, default=2000); pr.add_argument("--out", default=f"{WORK}/ts")
    t = sub.add_parser("train")
    t.add_argument("--data", default=f"{WORK}/ts"); t.add_argument("--preset", choices=PRESETS, default="cpu")
    for k in ("d_model", "num_layers", "num_heads", "d_ff", "context_length"):
        t.add_argument(f"--{k.replace('_', '-')}", dest=k, type=int)
    t.add_argument("--steps", type=int, default=1500); t.add_argument("--batch-size", type=int, default=32)
    t.add_argument("--lr", type=float, default=3e-3); t.add_argument("--wd", type=float, default=0.1)
    t.add_argument("--warmup", type=int, default=100); t.add_argument("--log-every", type=int, default=100)
    t.add_argument("--eval-batches", type=int, default=10); t.add_argument("--seed", type=int, default=0)
    t.add_argument("--threads", type=int, default=0); t.add_argument("--overfit", action="store_true")
    t.add_argument("--ckpt", default=f"{WORK}/ckpt/a1.pt")
    g = sub.add_parser("generate")
    g.add_argument("--data", default=f"{WORK}/ts"); g.add_argument("--ckpt", default=f"{WORK}/ckpt/a1.pt")
    g.add_argument("--prompt", default="Once upon a time"); g.add_argument("--max-new", type=int, default=100)
    g.add_argument("--temperature", type=float, default=0.8); g.add_argument("--top-p", type=float, default=0.9)
    g.add_argument("--seed", type=int, default=0); g.add_argument("--no-cache", action="store_true")
    c = sub.add_parser("account")
    c.add_argument("--vocab", type=int, default=50257); c.add_argument("--ctx", type=int, default=1024)
    c.add_argument("--d-model", type=int, default=1600); c.add_argument("--layers", type=int, default=48)
    c.add_argument("--heads", type=int, default=25); c.add_argument("--d-ff", type=int, default=6400)
    a = p.parse_args()
    {"prepare": cmd_prepare, "train": cmd_train, "generate": cmd_generate, "account": cmd_account}[a.cmd](a)
