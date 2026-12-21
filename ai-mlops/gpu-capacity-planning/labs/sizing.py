#!/usr/bin/env python3
"""LLM GPU 메모리 계산기 (표준 라이브러리만 사용).

추론:  총 메모리 = 가중치 + KV cache + 오버헤드
학습:  전체 미세 조정(Adam, 혼합 정밀도) / LoRA

    python3 sizing.py infer --model llama-3.3-70b --ctx 8192 --batch 32
    python3 sizing.py infer --config path/to/config.json --params 8.2e9 --ctx 4096 --batch 16 --dtype fp8
    python3 sizing.py train --model qwen3-8b --mode full
    python3 sizing.py kv-capacity --model qwen3-8b --gpu-gb 48 --util 0.9

공식 출처: accelerated-compute-tutorials '가속기 선택 가이드' 4절(가중치·KV cache·인스턴스 수),
ZeRO 논문(Rajbhandari et al., 2020)의 혼합 정밀도 Adam 상태 16바이트/파라미터.
"""
import argparse, json, math, signal

# `| head -3`처럼 파이프가 먼저 닫혀도 BrokenPipeError 대신 조용히 끝냄
signal.signal(signal.SIGPIPE, signal.SIG_DFL)

# 공개 config.json 값 (num_hidden_layers, num_key_value_heads, head_dim) + 파라미터 수
PRESETS = {
    "qwen3-0.6b":    dict(params=0.6e9,  layers=28, kv_heads=8, head_dim=128),
    "qwen3-8b":      dict(params=8.2e9,  layers=36, kv_heads=8, head_dim=128),
    "llama-3.1-8b":  dict(params=8.0e9,  layers=32, kv_heads=8, head_dim=128),
    "llama-3.3-70b": dict(params=70.6e9, layers=80, kv_heads=8, head_dim=128),
}
DTYPE_BYTES = {"fp32": 4, "bf16": 2, "fp16": 2, "fp8": 1, "int8": 1, "int4": 0.5}
# (이름, GPU 수, GPU당 메모리 GB) — AWS 인스턴스 사양
INSTANCES = [
    ("g6.xlarge (L4)", 1, 24), ("g5.xlarge (A10G)", 1, 24), ("g6e.xlarge (L40S)", 1, 48),
    ("g6.12xlarge (L4x4)", 4, 24), ("g6e.12xlarge (L40Sx4)", 4, 48),
    ("p4d.24xlarge (A100 40GBx8)", 8, 40), ("p5.48xlarge (H100x8)", 8, 80),
    ("p5en.48xlarge (H200x8)", 8, 141), ("p6-b200.48xlarge (B200x8)", 8, 179),
]
GB = 1e9


def load_model(a):
    if a.config:
        with open(a.config) as f:
            c = json.load(f)
        heads = c["num_attention_heads"]
        m = dict(params=a.params, layers=c["num_hidden_layers"],
                 kv_heads=c.get("num_key_value_heads", heads),
                 head_dim=c.get("head_dim", c["hidden_size"] // heads))
        if not m["params"]:
            raise SystemExit("--config를 쓸 때는 --params(파라미터 수)도 주세요")
        return a.config, m
    return a.model, PRESETS[a.model]


def kv_bytes_per_token(m, dtype):
    # 2(K,V) × 층 × KV head × head 차원 × 바이트
    return 2 * m["layers"] * m["kv_heads"] * m["head_dim"] * DTYPE_BYTES[dtype]


def fit(total_gb):
    rows = []
    for name, n, per in INSTANCES:
        need = math.ceil(total_gb / per)
        ok = need <= n
        rows.append((name, n * per, need, "들어감" if ok else f"부족 (GPU {need}장 필요)"))
    return rows


def cmd_infer(a):
    name, m = load_model(a)
    w = m["params"] * DTYPE_BYTES[a.dtype] / GB
    per_tok = kv_bytes_per_token(m, a.kv_dtype)
    kv = per_tok * a.ctx * a.batch / GB
    over = (w + kv) * a.overhead
    total = w + kv + over
    print(f"모델 {name}: 파라미터 {m['params']/1e9:.1f}B, 층 {m['layers']}, KV head {m['kv_heads']}, head_dim {m['head_dim']}")
    print(f"  가중치 ({a.dtype})                 {w:8.1f} GB")
    print(f"  KV cache ({a.kv_dtype}, {a.ctx} 토큰 × 동시 {a.batch})  {kv:8.1f} GB   (요청 1건 {per_tok*a.ctx/GB:.2f} GB, 토큰당 {per_tok/1024:.0f} KiB)")
    print(f"  오버헤드 ({a.overhead:.0%})               {over:8.1f} GB")
    print(f"  합계                              {total:8.1f} GB")
    print("\n인스턴스별 (텐서 병렬로 나눈다고 가정):")
    for r in fit(total):
        print(f"  {r[0]:28s} 총 {r[1]:5d} GB  → {r[3]}")


def cmd_train(a):
    name, m = load_model(a)
    p = m["params"]
    if a.mode == "full":
        # bf16 가중치 2 + bf16 gradient 2 + fp32 마스터 가중치 4 + Adam m 4 + v 4 = 16 바이트/파라미터
        state = p * 16 / GB
        print(f"모델 {name} 전체 미세 조정 (혼합 정밀도 Adam): 16 B/param × {p/1e9:.1f}B = {state:.0f} GB + activation")
        total = state * (1 + a.overhead)
    else:
        # 얼린 bf16 가중치 + 학습 파라미터(LoRA)만 16 B/param
        lora = a.lora_params
        state = p * 2 / GB + lora * 16 / GB
        print(f"모델 {name} LoRA: 가중치 bf16 {p*2/GB:.1f} GB + LoRA {lora/1e6:.1f}M × 16 B = {lora*16/GB:.2f} GB")
        total = state * (1 + a.overhead)
    print(f"  activation 여유 {a.overhead:.0%} 포함 약 {total:.0f} GB (GPU 1장 기준, 데이터 병렬이면 GPU마다 이만큼)")
    print(f"  ZeRO-3/FSDP로 상태를 N장에 나누면 GPU당 약 {total:.0f}/N GB")
    for r in fit(total):
        print(f"  {r[0]:28s} 총 {r[1]:5d} GB  → {r[3]}")


def cmd_kv_capacity(a):
    name, m = load_model(a)
    w = m["params"] * DTYPE_BYTES[a.dtype] / GB
    free = a.gpu_gb * a.util - w
    per_tok = kv_bytes_per_token(m, a.kv_dtype)
    toks = free * GB / per_tok
    print(f"{name}: GPU {a.gpu_gb} GB × 사용률 {a.util} − 가중치 {w:.1f} GB = KV용 {free:.1f} GB")
    print(f"  토큰당 KV {per_tok/1024:.0f} KiB → 약 {toks/1000:.0f}K 토큰 (블록 16토큰이면 약 {toks/16:,.0f} 블록)")
    print(f"  4K 컨텍스트 요청이면 동시 약 {toks/4096:.0f}건")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("infer", "train", "kv-capacity"):
        s = sub.add_parser(n)
        s.add_argument("--model", choices=sorted(PRESETS), default="qwen3-8b")
        s.add_argument("--config", help="Hugging Face config.json 경로 (프리셋 대신)")
        s.add_argument("--params", type=float, help="--config와 함께: 파라미터 수 (예: 8.2e9)")
        s.add_argument("--dtype", choices=sorted(DTYPE_BYTES), default="bf16")
        s.add_argument("--kv-dtype", choices=sorted(DTYPE_BYTES), default="bf16")
        s.add_argument("--overhead", type=float, default=0.05 if n == "infer" else 0.2)
    sub.choices["infer"].add_argument("--ctx", type=int, default=4096)
    sub.choices["infer"].add_argument("--batch", type=int, default=16)
    sub.choices["train"].add_argument("--mode", choices=["full", "lora"], default="lora")
    sub.choices["train"].add_argument("--lora-params", type=float, default=5.3e6)
    sub.choices["kv-capacity"].add_argument("--gpu-gb", type=float, default=48)
    sub.choices["kv-capacity"].add_argument("--util", type=float, default=0.9)
    a = ap.parse_args()
    {"infer": cmd_infer, "train": cmd_train, "kv-capacity": cmd_kv_capacity}[a.cmd](a)


if __name__ == "__main__":
    main()
