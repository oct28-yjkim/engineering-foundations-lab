#!/usr/bin/env python3
"""CS336 강의별 계산기·소형 실험 모음. `cs336 list`로 명령을 봅니다.

모든 명령은 CPU에서 몇 초 안에 끝납니다. 하드웨어 수치(H100·B200)는 강의 자료의 값을 씁니다.
"""
import argparse
import math
import time

import torch

HW = {  # 강의 02·06강 표: dense bf16 FLOP/s, HBM 바이트/s, SM 수, HBM 용량
    "A100": dict(flops=312e12, bw=2.0e12, sms=108, mem=80e9),
    "H100": dict(flops=989e12, bw=3.35e12, sms=132, mem=80e9),
    "B200": dict(flops=2.25e15, bw=8e12, sms=148, mem=192e9),
}
CMDS = {}


def cmd(lesson, help_):
    def deco(f):
        CMDS[f.__name__[2:].replace("_", "-")] = (f, lesson, help_)
        return f
    return deco


def bench(f, n=5):
    f()
    t0 = time.perf_counter()
    for _ in range(n):
        f()
    return (time.perf_counter() - t0) / n


@cmd("02", "70B·15T 토큰 학습 일수, H100 8장에 들어가는 최대 모델")
def c_napkin(a):
    flops = 6 * 70e9 * 15e12
    per_day = HW["H100"]["flops"] * 0.5 * 1024 * 86400
    print(f"6·N·D = 6 x 70e9 x 15e12 = {flops:.2e} FLOPs")
    print(f"H100 1024장, MFU 50% → 하루 {per_day:.2e} FLOPs → {flops/per_day:.0f}일")
    n = 8 * 80e9 / (2 + 2 + 4 + 4)
    print(f"H100 8장(640GB), 파라미터당 bf16 가중치2+기울기2+AdamW 상태 4+4=12바이트 → 최대 {n/1e9:.0f}B 파라미터 (활성값 제외)")


@cmd("02", "fp32·fp16·bf16 범위와 정밀도 차이")
def c_dtype(a):
    for dt in (torch.float32, torch.float16, torch.bfloat16):
        fi = torch.finfo(dt)
        tiny = torch.tensor([1e-8], dtype=dt).item()
        one = (torch.tensor(1.0, dtype=dt) + torch.tensor(1e-3, dtype=dt)).item()
        print(f"{str(dt):15s} {fi.bits:2d}비트 | 최대 {fi.max:9.2e} | 1e-8 저장 → {tiny:.1e} | 1+0.001 → {one:.6f}")
    print("fp16은 1e-8이 0으로 사라짐(언더플로). bf16은 범위는 fp32와 같지만 1+0.001도 구분 못 함(정밀도 낮음).")


@cmd("02·05", "연산별 산술 강도와 병목(메모리 vs 계산)")
def c_intensity(a):
    hw = HW[a.hw]
    acc = hw["flops"] / hw["bw"]
    n = 1024
    rows = {
        "ReLU (n=1M)": (n * n, 4 * n * n),
        "GeLU (n=1M, 20 FLOP/원소)": (20 * n * n, 4 * n * n),
        "내적 (n=1M)": (2 * n * n, 4 * n * n),
        "행렬-벡터 (1024x1024)": (2 * n * n, 2 * n * n + 4 * n),
        "행렬곱 (1024^3)": (2 * n ** 3, 6 * n * n),
    }
    print(f"{a.hw}: 가속기 강도 = {hw['flops']/1e12:.0f} TFLOP/s ÷ {hw['bw']/1e12:.2f} TB/s = {acc:.0f} FLOP/바이트")
    for k, (f, b) in rows.items():
        ai = f / b
        print(f"  {k:28s} 강도 {ai:8.2f} → {'계산 병목' if ai > acc else '메모리 병목'} | 루프라인 MFU 상한 {min(1, ai/acc):.3f}")


@cmd("02", "CPU 행렬곱 실측 FLOP/s(크기별)")
def c_matmul(a):
    for n in (128, 256, 512, 1024, 2048):
        x, w = torch.randn(n, n), torch.randn(n, n)
        t = bench(lambda: x @ w)
        print(f"n={n:5d}: {t*1000:8.2f} ms, {2*n**3/t/1e9:8.1f} GFLOP/s")
    print("작은 행렬은 시간이 거의 일정(오버헤드), 커지면 n^3에 비례. GPU도 같은 모양이고 숫자만 1000배 큼.")


@cmd("02", "활성값 체크포인팅: 메모리 vs 재계산")
def c_checkpoint(a):
    B, D, L = 64, 1024, a.layers
    act = 2 * B * D
    print(f"B={B}, D={D}, 층 {L}, bf16 활성값 층당 {act/2**20:.2f} MiB")
    for name, mem, rec in (("전부 저장", L, 0), ("아무것도 저장 안 함", 1, L * (L - 1) // 2),
                           (f"sqrt(L)={int(math.sqrt(L))}층마다", 2 * int(math.sqrt(L)), L)):
        print(f"  {name:22s} 활성값 {mem*act/2**20:8.2f} MiB | 추가 순전파 약 {rec}층분")


@cmd("03", "GLU의 d_ff=8/3·d, 헤드·종횡비 관례 확인")
def c_arch(a):
    for name, d, L, h, ff in (("LLaMA-2 7B", 4096, 32, 32, 11008), ("LLaMA-2 70B", 8192, 80, 64, 28672),
                               ("GPT-3 175B", 12288, 96, 96, 49152), ("Qwen 3.5 27B(강의 표)", 5120, 0, 24, 0)):
        r = f"d_ff/d={ff/d:.2f}" if ff else "d_ff 미기재"
        asp = f"d/층={d/L:.0f}" if L else ""
        print(f"{name:20s} d={d:5d} {r:14s} 헤드x헤드차원/d={h*(256 if 'Qwen' in name else d//h)/d:.2f} {asp}")
    print("관례: ReLU·GeLU는 d_ff=4d, SwiGLU는 8/3d(≈2.67), 헤드 수 x 헤드 차원 = d, d/층 수 = 100~200")


@cmd("03", "출력 softmax의 z-loss: 로짓이 커져도 log Z를 0 근처로 붙잡기")
def c_zloss(a):
    torch.manual_seed(0)
    for shift in (0, 10, 50):
        logits = torch.randn(8, 1000) + shift
        logz = torch.logsumexp(logits, -1)
        print(f"로짓 평균 {shift:3d}: log Z 평균 {logz.mean():7.2f} → z-loss(1e-4·log²Z) {1e-4*(logz**2).mean():.4f}")
    print("교차 엔트로피는 로짓 전체를 같은 값만큼 옮겨도 변하지 않아 log Z가 표류할 수 있음 → z-loss가 이를 막음(PaLM, OLMo 2).")


@cmd("04", "선형 어텐션: 병렬형 Q(K^T V) == 순환형 S_t = S_{t-1} + k_t v_t^T")
def c_linear_attn(a):
    torch.manual_seed(0)
    T, d = a.T, 64
    q, k, v = (torch.randn(T, d) for _ in range(3))
    mask = torch.ones(T, T).tril()
    par = ((q @ k.T) * mask) @ v                       # 학습: 병렬(이차) 형태
    S, rec = torch.zeros(d, d), []
    for t in range(T):                                  # 추론: 상태 크기 d x d 고정
        S = S + torch.outer(k[t], v[t]); rec.append(q[t] @ S)
    rec = torch.stack(rec)
    print(f"T={T}: 두 형태 최대 차이 {(par-rec).abs().max():.1e}")
    print(f"KV 캐시 크기: 소프트맥스 어텐션 2·T·d = {2*T*d:,}개 값 | 선형 어텐션 상태 d·d = {d*d:,}개 (T와 무관)")


@cmd("04", "MoE top-k 라우팅과 Switch 부하 균형 손실 α·N·Σ f_i·P_i")
def c_moe(a):
    torch.manual_seed(0)
    N, T, k = a.experts, 4096, a.k
    for name, bias in (("고른 라우터", torch.zeros(N)), ("한쪽으로 쏠린 라우터", torch.linspace(3, -3, N))):
        logits = torch.randn(T, N) + bias
        p = torch.softmax(logits, -1)
        top = p.topk(k, -1).indices
        f = torch.bincount(top.flatten(), minlength=N).float() / (T * k)  # 실제 배정 비율
        P = p.mean(0)                                                      # 평균 라우터 확률
        aux = N * (f * P).sum()
        cap = int(1.25 * T * k / N)
        dropped = (torch.bincount(top.flatten(), minlength=N) - cap).clamp(min=0).sum().item()
        print(f"{name:14s} 전문가별 배정 {[round(x, 2) for x in f.tolist()]} | 균형 손실 {aux:.3f} (최소 1.0) | 용량 1.25배일 때 버려지는 토큰 {dropped}")
    print(f"총 파라미터는 전문가 {N}개분, 토큰당 계산은 {k}개분 → 같은 FLOPs로 파라미터를 늘림")


@cmd("05", "웨이브 양자화: 타일 수가 SM 수를 살짝 넘으면 생기는 손해")
def c_wave(a):
    sms = HW[a.hw]["sms"]
    for n in (1792, 1793, 2048):
        tiles = math.ceil(n / 256) * math.ceil(n / 128)
        waves = math.ceil(tiles / sms)
        print(f"{a.hw}({sms} SM) {n}x{n} 행렬, 타일 256x128: 타일 {tiles}개 → 웨이브 {waves}번, 마지막 웨이브 SM 사용률 {(tiles - (waves-1)*sms)/sms:.0%}")


@cmd("05", "타일링이 HBM 읽기를 1/T로 줄이는 이유")
def c_tiling(a):
    N = 4096
    for T in (1, 16, 32, 64, 128):
        reads = 2 * N * N * (N / T)
        print(f"타일 {T:4d}: 입력 원소당 HBM 읽기 {N/T:7.0f}번, 총 {reads*2/2**30:9.1f} GiB(bf16)")


@cmd("06", "GeLU: 직접 쓴 식 vs 내장 함수(합쳐진 커널) vs torch.compile, CPU 실측")
def c_gelu(a):
    x = torch.randn(a.n, a.n)
    naive = lambda t: 0.5 * t * (1 + torch.tanh(0.79788456 * (t + 0.044715 * t * t * t)))
    builtin = lambda t: torch.nn.functional.gelu(t, approximate="tanh")
    print(f"최대 차이 {(naive(x)-builtin(x)).abs().max():.1e}")
    fs = {"직접 식(연산 8개, 중간 텐서 여러 번 쓰기)": naive, "내장 gelu(커널 1개)": builtin}
    if a.compile:
        fs["torch.compile(직접 식)"] = torch.compile(naive)
    for k, f in fs.items():
        t = bench(lambda: f(x))
        print(f"  {k:36s} {t*1000:7.2f} ms  (메모리 {x.numel()*4*2/t/1e9:6.1f} GB/s 기준)")


@cmd("07", "파이프라인 버블 비율, ZeRO 단계별 GPU당 메모리")
def c_parallel(a):
    for s, m in ((4, 4), (4, 16), (8, 8), (8, 64)):
        print(f"파이프라인 단계 {s}, 마이크로배치 {m}: 버블/유효 = (s-1)/m = {(s-1)/m:.2f}")
    G, N = 8, a.params * 1e9
    K = 12
    print(f"\nGPU {G}장, 파라미터 {a.params}B, 혼합 정밀도 AdamW(bf16 가중치2 + 기울기2 + fp32 상태 K={K})")
    for name, b in (("DDP", 2 + 2 + K), ("ZeRO-1(상태 분할)", 2 + 2 + K / G), ("ZeRO-2(+기울기)", 2 + (2 + K) / G),
                    ("ZeRO-3/FSDP(+가중치)", (2 + 2 + K) / G)):
        print(f"  {name:22s} 파라미터당 {b:5.2f}바이트 → GPU당 {N*b/1e9:7.1f} GB")


@cmd("08", "muP: 폭을 키울 때 표준(SP) vs muP 학습률로 첫 갱신 후 출력 변화량")
def c_mup(a):
    torch.manual_seed(0)
    print("폭 | SP(Adam lr 고정) 출력 변화 | muP(lr ∝ 1/폭) 출력 변화")
    for n in (64, 256, 1024, 4096):
        x = torch.randn(32, n)
        res = []
        for lr in (1e-3, 1e-3 * 64 / n):
            w = (torch.randn(n, n) / math.sqrt(n)).requires_grad_()
            y0 = x @ w
            (y0 ** 2).mean().backward()
            dw = -lr * w.grad.sign()          # Adam 첫 스텝 ≈ 부호 갱신
            res.append(((x @ dw).abs().mean() / y0.abs().mean()).item())
        print(f"{n:5d} | {res[0]:10.4f} | {res[1]:10.4f}")
    print("SP는 폭이 커질수록 같은 lr에서 변화가 폭에 비례해 커짐 → 큰 모델에서 lr을 다시 찾아야 함. muP는 일정.")


@cmd("09", "KV 캐시 크기와 디코딩 지연·처리량(Llama 2 13B, 메모리 병목 가정)")
def c_kvcache(a):
    hw = HW[a.hw]
    S, D, F, N, H, L, V = a.seq, 5120, 13824, 40, 128, 40, 32000
    for K, B in ((40, 1), (40, 64), (40, 256), (8, 64), (8, 256)):
        params = 2 * V * D + 3 * D * F * L + (2 * D * N * H + 2 * D * K * H) * L
        kv = S * K * H * L * 2 * 2
        mem = 2 * params + B * kv
        lat = mem / hw["bw"]
        fit = "들어감" if mem < hw["mem"] else "안 들어감"
        print(f"KV헤드 {K:2d}, 배치 {B:3d}: 메모리 {mem/1e9:6.1f} GB({fit}) | 지연 {lat*1000:6.1f} ms/토큰 | 처리량 {B/lat:7.0f} 토큰/s")
    print("배치↑: 가중치 읽기를 나눠 써서 처리량↑, 대신 KV 캐시 읽기가 늘어 지연↑. GQA(K=8)는 KV를 1/5로.")


@cmd("09", "추측 디코딩이 목표 분포를 정확히 지키는지 몬테카를로 확인")
def c_specdec(a):
    torch.manual_seed(0)
    q = torch.tensor([0.6, 0.3, 0.1])   # 목표 모델
    p = torch.tensor([0.2, 0.5, 0.3])   # 초안 모델
    n, counts, acc = a.n, torch.zeros(3), 0
    for _ in range(n):
        x = torch.multinomial(p, 1).item()
        if torch.rand(()) < min(1, (q[x] / p[x]).item()):
            counts[x] += 1; acc += 1
        else:
            res = (q - p).clamp(min=0); counts[torch.multinomial(res / res.sum(), 1).item()] += 1
    print(f"목표 q = {[round(x, 2) for x in q.tolist()]} | 초안 p = {[round(x, 2) for x in p.tolist()]}")
    print(f"추측 샘플링 결과 분포 = {[round(c, 3) for c in (counts/n).tolist()]} (q와 같아야 함)")
    print(f"수락률 {acc/n:.2f} (이론값 Σ min(p,q) = {torch.minimum(p,q).sum():.2f})")


@cmd("09", "int8 absmax 양자화 오차와 메모리 절감")
def c_quant(a):
    torch.manual_seed(0)
    w = torch.randn(4096, 4096) * 0.02
    w[0, :8] = 1.0                      # 큰 이상값 몇 개
    for name, per_row in (("텐서 전체 스케일 1개", False), ("행마다 스케일", True)):
        s = (w.abs().amax(1, keepdim=True) if per_row else w.abs().max()) / 127
        q = (w / s).round().clamp(-127, 127)
        err = ((q * s - w).abs().mean() / w.abs().mean()).item()
        print(f"{name:20s} 평균 상대 오차 {err:.3f}")
    print(f"bf16 {w.numel()*2/2**20:.0f} MiB → int8 {w.numel()/2**20:.0f} MiB. 이상값 하나가 스케일을 키워 나머지 정밀도를 망침 → 세밀한 스케일·AWQ")


@cmd("10", "Chatbot Arena식 Elo(Bradley-Terry) 맞추기")
def c_elo(a):
    torch.manual_seed(0)
    true = torch.tensor([1200., 1100., 1000., 950.])
    games = []
    for _ in range(3000):
        i, j = torch.randperm(4)[:2].tolist()
        p = 1 / (1 + 10 ** ((true[j] - true[i]) / 400))
        games.append((i, j, float(torch.rand(()) < p)))
    r = torch.zeros(4, requires_grad=True)
    opt = torch.optim.Adam([r], lr=5)
    I = torch.tensor([g[0] for g in games]); J = torch.tensor([g[1] for g in games]); W = torch.tensor([g[2] for g in games])
    for _ in range(500):
        p = 1 / (1 + 10 ** ((r[J] - r[I]) / 400))
        loss = -(W * p.log() + (1 - W) * (1 - p).log()).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    est = (r - r.mean() + true.mean()).detach()
    print("실제 Elo  ", true.tolist()); print("추정 Elo  ", [round(x) for x in est.tolist()], f"(대결 {len(games)}회)")


@cmd("14", "CLIP(softmax) vs SigLIP(sigmoid) 대조 손실, 이미지 패치 토큰 수")
def c_clip(a):
    torch.manual_seed(0)
    B, d = 8, 32
    img = torch.nn.functional.normalize(torch.randn(B, d), dim=-1)
    for name, txt in (("짝이 맞는 경우", img + 0.1 * torch.randn(B, d)), ("무작위", torch.randn(B, d))):
        txt = torch.nn.functional.normalize(txt, dim=-1)
        logits = img @ txt.T * 10
        lbl = torch.arange(B)
        clip = (torch.nn.functional.cross_entropy(logits, lbl) + torch.nn.functional.cross_entropy(logits.T, lbl)) / 2
        z = 2 * torch.eye(B) - 1
        sig = -torch.nn.functional.logsigmoid(z * (logits - 10)).sum() / B
        print(f"{name:12s} CLIP 손실 {clip:.3f} | SigLIP 손실 {sig:.3f}")
    for side, patch in ((224, 14), (336, 14), (448, 14)):
        print(f"이미지 {side}x{side}, 패치 {patch}: 토큰 {(side//patch)**2}개 (Qwen2-VL처럼 2x2 병합하면 {(side//patch)**2//4}개)")


@cmd("-", "명령 목록")
def c_list(a):
    for k, (f, lesson, h) in CMDS.items():
        print(f"  {lesson:6s} cs336 {k:12s} {h}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cmd", choices=list(CMDS))
    p.add_argument("--hw", choices=HW, default="H100")
    p.add_argument("--layers", type=int, default=16)
    p.add_argument("--T", type=int, default=256)
    p.add_argument("--experts", type=int, default=8); p.add_argument("--k", type=int, default=2)
    p.add_argument("--n", type=int, default=2048)
    p.add_argument("--compile", action="store_true")
    p.add_argument("--params", type=float, default=7.0)
    p.add_argument("--seq", type=int, default=1024)
    a = p.parse_args()
    if a.cmd == "specdec" and a.n == 2048:
        a.n = 20000
    CMDS = dict(sorted(CMDS.items(), key=lambda kv: kv[1][1]))
    CMDS[a.cmd][0](a)
