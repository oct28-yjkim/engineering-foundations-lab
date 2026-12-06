#!/usr/bin/env python3
"""CMU 10-414 DL 시스템 코스 LAB 명령 모음. numpy와 needle-mini만 씁니다.

source ai-mlops/dl-systems/labs/env.sh 후 `dls <명령>` 으로 실행. `dls list`로 목록.
"""
import argparse
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import needle as ndl  # noqa: E402
from needle import nn, ops, optim, data  # noqa: E402
from needle.ndarray import NDArray  # noqa: E402

CMDS = {}


def cmd(name, lesson, help_):
    def deco(f):
        CMDS[name] = (lesson, help_, f)
        return f
    return deco


def accuracy(logits, y):
    return float((logits.argmax(1) == y).mean())


# ---------------- 01 소프트맥스 회귀 ----------------
@cmd("softmax", "01", "numpy만으로 소프트맥스 회귀(선형 분류기) 학습")
def softmax(a):
    X, y = data.spirals(classes=3)
    Xb = np.c_[X, np.ones(len(X))]  # 편향을 상수 1 열로
    k = 3
    th = np.zeros((Xb.shape[1], k))
    for ep in range(a.epochs + 1):
        if ep % max(1, a.epochs // 5) == 0:
            z = Xb @ th
            loss = np.mean(np.log(np.exp(z).sum(1)) - z[np.arange(len(y)), y])
            print(f"epoch {ep:3d}  loss {loss:.3f}  정확도 {accuracy(z, y):.2f}")
        for i in range(0, len(y), a.batch):
            xb, yb = Xb[i:i + a.batch], y[i:i + a.batch]
            h = xb @ th
            z = np.exp(h - h.max(1, keepdims=True))  # 최댓값을 빼도 softmax 값은 같고 exp 오버플로가 없다
            Z = z / z.sum(1, keepdims=True)
            Iy = np.eye(k)[yb]
            th -= a.lr * xb.T @ (Z - Iy) / len(yb)  # ∇θ = Xᵀ(Z − I_y)/B
    print("→ 나선은 직선으로 나눌 수 없어 정확도가 0.5 안팎에서 멈춥니다. 02강의 은닉층이 필요한 이유.")


# ---------------- 02 수동 역전파 ----------------
@cmd("backprop", "02", "2층 신경망을 손으로 쓴 역전파로 학습 + 수치 미분 검증")
def backprop(a):
    X, y = data.spirals(classes=3)
    X = np.c_[X, np.ones(len(X))]  # 편향을 상수 1 열로 흡수
    rng = np.random.default_rng(0)
    n, d, h, k = len(y), 3, a.hidden, 3
    W1 = rng.normal(0, math.sqrt(2 / d), (d, h))
    W2 = rng.normal(0, math.sqrt(2 / h), (h, k))
    Iy = np.eye(k)[y]

    def loss_fn(W1, W2):
        z = np.maximum(X @ W1, 0) @ W2
        return np.mean(np.log(np.exp(z).sum(1)) - z[np.arange(n), y])

    def grads(W1, W2):
        Z1 = np.maximum(X @ W1, 0)
        S = np.exp(Z1 @ W2)
        S /= S.sum(1, keepdims=True)
        G2 = S - Iy                      # 출력층 역전파 항
        G1 = (Z1 > 0) * (G2 @ W2.T)      # ReLU 미분을 원소곱으로
        return X.T @ G1 / n, Z1.T @ G2 / n

    g1, g2 = grads(W1, W2)
    i, j = np.unravel_index(np.abs(g1).argmax(), g1.shape)  # 기울기가 가장 큰 칸으로 검사
    e = np.zeros_like(W1)
    e[i, j] = 1e-5
    num = (loss_fn(W1 + e, W2) - loss_fn(W1 - e, W2)) / 2e-5
    print(f"수치 미분 ∂L/∂W1[{i},{j}] = {num:.6f}, 역전파 = {g1[i, j]:.6f}")
    for ep in range(a.epochs + 1):
        if ep % max(1, a.epochs // 5) == 0:
            print(f"epoch {ep:4d}  loss {loss_fn(W1, W2):.3f}  정확도 {accuracy(np.maximum(X @ W1, 0) @ W2, y):.2f}")
        g1, g2 = grads(W1, W2)
        W1 -= a.lr * g1
        W2 -= a.lr * g2


# ---------------- 03 자동미분 이론 ----------------
@cmd("trace", "03", "y = ln(x1) + x1·x2 − sin(x2)의 순방향 값과 역방향 adjoint 추적")
def trace(a):
    x1, x2 = ndl.Tensor([a.x1]), ndl.Tensor([a.x2])
    v3 = ops.log(x1)
    v4 = x1 * x2
    v5 = ops.sin(x2)
    v6 = v3 + v4
    y = v6 - v5
    names = {id(x1): "v1=x1", id(x2): "v2=x2", id(v3): "v3=ln v1", id(v4): "v4=v1·v2",
             id(v5): "v5=sin v2", id(v6): "v6=v3+v4", id(y): "v7=v6−v5"}
    order = ndl.autograd.find_topo_sort([y])
    print("위상 정렬(순방향 계산 순서):")
    for nd in order:
        if id(nd) in names:
            print(f"  {names[id(nd)]:<11} = {float(nd.numpy()[0]):8.4f}")
    y.backward()
    print("역방향(adjoint v̄ = ∂y/∂v, 역순):")
    for nd in reversed(order):
        if id(nd) in names:
            print(f"  {names[id(nd)].split('=')[0]:<4} v̄ = {float(nd.grad.numpy()[0]):8.4f}")
    print(f"검산: ∂y/∂x1 = 1/x1 + x2 = {1 / a.x1 + a.x2:.4f}, ∂y/∂x2 = x1 − cos x2 = {a.x1 - math.cos(a.x2):.4f}")


# ---------------- 04 자동미분 구현 ----------------
@cmd("autodiff", "04", "그래프 확장: 기울기도 그래프이므로 2차 미분까지 계산")
def autodiff(a):
    x = ndl.Tensor([a.x])
    y = x ** 3 + ops.exp(x)
    y.backward()
    g = x.grad
    print(f"y = x³ + eˣ, x = {a.x}")
    print(f"  dy/dx  = {float(g.numpy()[0]):.4f}  (식: 3x² + eˣ = {3 * a.x ** 2 + math.exp(a.x):.4f})")
    print(f"  grad 노드의 op = {type(g.op).__name__}, 입력 {len(g.inputs)}개 → 기울기 자체가 그래프")
    x2 = ndl.Tensor([a.x])
    y2 = x2 ** 3 + ops.exp(x2)
    ndl.autograd.compute_gradient_of_variables(y2, ndl.Tensor([1.0], requires_grad=False))
    gx = x2.grad
    x2.grad = None
    gx.backward()
    print(f"  d²y/dx² = {float(x2.grad.numpy()[0]):.4f}  (식: 6x + eˣ = {6 * a.x + math.exp(a.x):.4f})")


@cmd("leak", "04", "그래프 누수: 손실을 그냥 누적하면 그래프가 계속 자람 vs .data/detach")
def leak(a):
    x = ndl.Tensor(np.ones((4, 4)))
    for name, use_data in (("total = total + loss", False), ("total = total + loss.data", True)):
        total = ndl.Tensor(np.zeros(()), requires_grad=False)
        for step in range(1, a.steps + 1):
            w = ndl.Tensor(np.full((4, 4), 0.1))
            loss = (x * w).sum()
            total = total + (loss.data if use_data else loss)
            if step in (1, 10, a.steps):
                n = len(ndl.autograd.find_topo_sort([total]))
                print(f"  {name:<26} {step:4d}번째  total이 붙잡은 노드 {n:5d}개")
    print("→ 첫 방식은 반복마다 노드가 4개(w, 곱, 합, 덧셈)씩 늘어 이전 반복의 텐서가 해제되지 않습니다(PyTorch '몇 epoch 뒤 OOM'의 흔한 원인).")
    w = ndl.Tensor(np.ones(3))
    for _ in range(5):
        g = ndl.Tensor(np.ones(3), requires_grad=False)
        w = w - 0.1 * g  # 갱신을 그래프 연산으로 하면 w가 사슬을 만든다
    print(f"  w = w - lr*g 5번 → w의 그래프 노드 {len(ndl.autograd.find_topo_sort([w]))}개")
    w2 = ndl.Tensor(np.ones(3))
    for _ in range(5):
        w2.data = w2.data - 0.1 * np.ones(3, dtype=np.float32)
    print(f"  w.data = w.data - lr*g 5번 → 노드 {len(ndl.autograd.find_topo_sort([w2]))}개 (옵티마이저가 쓰는 방식)")


# ---------------- 05 초기화·최적화 ----------------
@cmd("init", "05", "50층 ReLU 망에서 초기화 분산에 따른 활성값 크기 변화")
def init_cmd(a):
    rng = np.random.default_rng(0)
    x0 = rng.normal(size=(100, a.width))
    cols = sorted({1, max(1, a.depth // 5), max(1, a.depth // 2), a.depth})
    print(f"폭 {a.width}, 깊이 {a.depth}. 표: 층별 활성값 L2 노름 평균")
    print(f"{'가중치 분산':<14}" + "".join(f"{f'층{d}':>10}" for d in cols))
    for scale_name, var in (("1/n", 1 / a.width), ("2/n (Kaiming)", 2 / a.width), ("3/n", 3 / a.width)):
        x, row = x0, {}
        for d in range(1, a.depth + 1):
            x = np.maximum(x @ rng.normal(0, math.sqrt(var), (a.width, a.width)), 0)
            row[d] = np.linalg.norm(x, axis=1).mean()
        print(f"{scale_name:<14}" + "".join(f"{row[d]:10.2e}" for d in cols))
    print("→ 2/n만 크기가 유지됩니다. 1/n은 0으로 사라지고 3/n은 폭발합니다.")


@cmd("optim", "05", "GD·모멘텀·Adam이 길쭉한 2차 함수 골짜기를 내려가는 모습")
def optim_cmd(a):
    A = np.diag([1.0, a.kappa])  # f(θ) = ½ θᵀAθ, 조건수 kappa

    def run(name, step):
        th, state = np.array([1.0, 1.0]), {}
        for t in range(1, a.steps + 1):
            th = step(th, A @ th, state, t)
        f = 0.5 * th @ A @ th
        print(f"  {name:<20} {a.steps}스텝 후 f = {f:.2e}  θ = [{th[0]:+.3f}, {th[1]:+.3f}]")

    lr = 1.0 / a.kappa  # 가장 가파른 축에 맞춘 안전한 학습률
    print(f"조건수 κ = {a.kappa}, 학습률 = 1/κ = {lr:.3f}")
    run("경사하강", lambda th, g, s, t: th - lr * g)

    def mom(th, g, s, t, b=0.9):
        s["u"] = b * s.get("u", 0) + (1 - b) * g
        return th - lr * 10 * s["u"]
    run("모멘텀 β=0.9", mom)

    def nest(th, g_unused, s, t, b=0.9):
        u = s.get("u", np.zeros(2))
        g = A @ (th - lr * 10 * b * u)
        s["u"] = b * u + (1 - b) * g
        return th - lr * 10 * s["u"]
    run("Nesterov", nest)

    def adam(th, g, s, t, b1=0.9, b2=0.999):
        s["m"] = b1 * s.get("m", 0) + (1 - b1) * g
        s["v"] = b2 * s.get("v", 0) + (1 - b2) * g * g
        mh, vh = s["m"] / (1 - b1 ** t), s["v"] / (1 - b2 ** t)
        return th - 0.05 * mh / (np.sqrt(vh) + 1e-8)
    run("Adam lr=0.05", adam)
    print("→ 경사하강은 완만한 축(θ[0])에서 거의 못 움직입니다. 모멘텀은 그 축에서 속도를 모읍니다.")


# ---------------- 06 NN 라이브러리 ----------------
def make_mlp(norm, dropout, hidden=64):
    Norm = {"none": lambda d: nn.Identity(), "batch": nn.BatchNorm1d, "layer": nn.LayerNorm1d}[norm]
    block = lambda: nn.Residual(nn.Sequential(nn.Linear(hidden, hidden), Norm(hidden), nn.ReLU(),
                                              nn.Dropout(dropout), nn.Linear(hidden, hidden), Norm(hidden)))
    return nn.Sequential(nn.Linear(2, hidden), nn.ReLU(), block(), nn.ReLU(), block(), nn.ReLU(), nn.Linear(hidden, 3))


def train_epochs(model, loader, opt, epochs, X_eval=None, y_eval=None, log_every=None):
    loss_fn = nn.SoftmaxLoss()
    for ep in range(1, epochs + 1):
        model.train()
        tot, cnt = 0.0, 0
        for xb, yb in loader:
            opt.reset_grad()
            loss = loss_fn(model(ndl.Tensor(xb, requires_grad=False)), yb)
            loss.backward()
            opt.step()
            tot, cnt = tot + float(loss.numpy()) * len(yb), cnt + len(yb)
        if log_every and (ep % log_every == 0 or ep == epochs):
            msg = f"epoch {ep:3d}  train loss {tot / cnt:.3f}"
            if X_eval is not None:
                model.eval()
                with ndl.no_grad():
                    msg += f"  eval 정확도 {accuracy(model(ndl.Tensor(X_eval)).numpy(), y_eval):.3f}"
            print(msg)
    return tot / cnt


@cmd("mlp", "06", "needle 모듈(Residual·Norm·Dropout)과 옵티마이저로 MLP 학습")
def mlp(a):
    ndl.init.seed(0)
    X, y = data.spirals(classes=3)
    Xt, yt = data.spirals(classes=3, seed=1)
    model = make_mlp(a.norm, a.dropout)
    print(f"파라미터 텐서 {len(model.parameters())}개, 원소 {sum(p.cached_data.size for p in model.parameters())}개")
    Opt = {"sgd": lambda p: optim.SGD(p, lr=0.1, momentum=0.9, weight_decay=a.wd),
           "adam": lambda p: optim.Adam(p, lr=0.01, weight_decay=a.wd)}[a.opt]
    train_epochs(model, data.DataLoader(X, y, 64), Opt(model.parameters()), a.epochs, Xt, yt, max(1, a.epochs // 5))


@cmd("norm", "06", "30층 망: 초기화 1/n·2/n·3/n에서 LayerNorm 유무에 따른 활성값·기울기 크기")
def norm_cmd(a):
    rng = np.random.default_rng(0)
    X = rng.normal(size=(64, a.width)).astype(np.float32)
    y = rng.integers(0, 10, 64)
    print(f"폭 {a.width}, 깊이 {a.depth}. 마지막 층 활성값 노름 / 첫 층 가중치 기울기 노름")
    print(f"{'초기화':<8}{'정규화 없음':>26}{'LayerNorm':>26}")
    for c in (1.0, 2.0, 3.0):
        cells = []
        for use_ln in (False, True):
            ndl.init.seed(0)
            layers = []
            for _ in range(a.depth):
                lin = nn.Linear(a.width, a.width, bias=False)
                lin.weight.data = rng.normal(0, math.sqrt(c / a.width), (a.width, a.width))
                layers += [lin] + ([nn.LayerNorm1d(a.width)] if use_ln else []) + [nn.ReLU()]
            body, head = nn.Sequential(*layers), nn.Linear(a.width, 10)
            h = body(ndl.Tensor(X, requires_grad=False))
            nn.SoftmaxLoss()(head(h), y).backward()
            act = float(np.linalg.norm(h.numpy(), axis=1).mean())
            g = float(np.linalg.norm(layers[0].weight.grad.numpy()))
            cells.append(f"{act:9.2e} / {g:9.2e}")
        print(f"{f'{c:.0f}/n':<8}{cells[0]:>26}{cells[1]:>26}")
    print("→ 정규화가 없으면 상수배 차이가 깊이만큼 거듭제곱됩니다. LayerNorm은 층마다 크기를 다시 맞춰 초기화와 무관하게 비슷해집니다.")


@cmd("modes", "06", "BatchNorm·Dropout이 train()과 eval()에서 다르게 동작함을 확인")
def modes(a):
    ndl.init.seed(0)
    x = ndl.Tensor(np.random.default_rng(0).normal(3, 2, (8, 4)), requires_grad=False)
    bn, dp = nn.BatchNorm1d(4), nn.Dropout(0.5)
    out = bn(x).numpy()
    print(f"BatchNorm train: 배치 평균 {out.mean():+.3f}, 표준편차 {out.std():.3f}  (배치 통계로 정규화)")
    bn.eval()
    out = bn(x).numpy()
    print(f"BatchNorm eval : 평균 {out.mean():+.3f}, 표준편차 {out.std():.3f}  (이동 평균이 1스텝만 쌓여 아직 0·1 근처 → 입력 분포가 거의 그대로 나옴)")
    ones = ndl.Tensor(np.ones((1, 10)), requires_grad=False)
    print("Dropout train :", dp(ones).numpy().round(1).tolist()[0])
    dp.eval()
    print("Dropout eval  :", dp(ones).numpy().round(1).tolist()[0])


# ---------------- 07 하드웨어 가속 ----------------
@cmd("strides", "07", "strides로 transpose·broadcast·slice를 복사 없이 표현")
def strides(a):
    x = NDArray.arange(3, 4)
    print(f"x            {x}\n  {x.tolist()}")
    t = x.permute((1, 0))
    print(f"x.T          {t}  is_compact={t.is_compact()}")
    s = x[::2, 1:]
    print(f"x[::2, 1:]   {s}\n  {s.tolist()}")
    b = NDArray.arange(1, 4).broadcast_to((3, 4))
    print(f"broadcast    {b}  ← stride 0이 '같은 값을 반복'")
    NDArray.COPIES = 0
    _ = t.compact()
    print(f"compact() 호출로 실제 복사 {NDArray.COPIES}번. 뷰 연산 자체는 복사 0번.")
    try:
        t.reshape((12,))
    except ValueError as e:
        print("x.T.reshape:", e)


@cmd("matmul", "07", "순진한 3중 루프·타일링·numpy(BLAS) 행렬곱 속도 비교")
def matmul(a):
    n, T = a.n, a.tile
    rng = np.random.default_rng(0)
    A, B = rng.random((n, n), dtype=np.float32), rng.random((n, n), dtype=np.float32)

    def naive():
        C = np.zeros((n, n), np.float32)
        for i in range(n):
            for j in range(n):
                C[i, j] = sum(A[i, k] * B[k, j] for k in range(n))
        return C

    def tiled():  # 타일(T×T)을 레지스터·캐시에 올려 두고 재사용한다고 보고 블록 단위로 곱함
        C = np.zeros((n, n), np.float32)
        for i in range(0, n, T):
            for j in range(0, n, T):
                for k in range(0, n, T):
                    C[i:i + T, j:j + T] += A[i:i + T, k:k + T] @ B[k:k + T, j:j + T]
        return C

    ref = A @ B
    for name, f in (("3중 루프(파이썬)", naive), (f"타일 {T}x{T}", tiled), ("numpy @ (BLAS)", lambda: A @ B)):
        t0 = time.perf_counter()
        C = f()
        dt = time.perf_counter() - t0
        print(f"  {name:<18} {dt * 1e3:9.2f} ms  {2 * n ** 3 / dt / 1e9:8.3f} GFLOP/s  최대 오차 {np.abs(C - ref).max():.1e}")
    loads_naive = 2 * n ** 3
    loads_tiled = 2 * n ** 3 // T
    print(f"메모리 읽기 횟수(원소): 순진 {loads_naive:,} vs 타일 {loads_tiled:,} → 타일 크기 {T}배 감소")


@cmd("gpu", "07", "CUDA 실행 모델 흉내: 스레드 인덱스 계산, 창 합(window sum)의 전역 메모리 읽기 수 naive vs 공유 메모리")
def gpu_cmd(a):
    n, block, R = a.n, a.block, 2  # 창 크기 2R+1 = 5
    grid = (n + block - 1) // block
    print(f"원소 {n}개, blockDim {block} → gridDim = ceil({n}/{block}) = {grid}")
    print("  첫 블록 스레드의 전역 인덱스 i = blockIdx*blockDim + threadIdx:",
          [0 * block + t for t in range(min(block, 8))], "...")
    x = np.arange(n + 2 * R, dtype=np.float32)  # 양 끝 패딩 포함 입력
    out_naive, out_shared = np.zeros(n, np.float32), np.zeros(n, np.float32)
    loads_naive = loads_shared = 0
    for b in range(grid):  # 블록은 서로 독립(SM에 흩어져 실행)
        # naive: 스레드마다 전역 메모리에서 5개를 직접 읽음
        for t in range(block):
            i = b * block + t
            if i < n:
                out_naive[i] = x[i:i + 2 * R + 1].sum()
                loads_naive += 2 * R + 1
        # shared: 블록이 필요한 구간(block + 2R)을 한 번만 협력해 읽고 __syncthreads() 후 공유 메모리에서 계산
        lo, hi = b * block, min(b * block + block, n) + 2 * R
        smem = x[lo:hi].copy()
        loads_shared += hi - lo
        for t in range(block):
            i = b * block + t
            if i < n:
                out_shared[i] = smem[t:t + 2 * R + 1].sum()
    assert np.allclose(out_naive, out_shared)
    print(f"전역 메모리 읽기: naive {loads_naive:,}회, 공유 메모리 {loads_shared:,}회 "
          f"(스레드당 {loads_naive / n:.2f} → {loads_shared / n:.2f}), 결과 동일")
    print("→ 이웃 스레드가 같은 입력을 겹쳐 읽는 만큼을 공유 메모리로 재사용합니다. 블록이 클수록 스레드당 읽기가 1에 가까워집니다.")


# ---------------- 08 CNN ----------------
@cmd("conv", "08", "im2col 합성곱 = 순진한 7중 루프 합성곱 확인, 파라미터 수 비교")
def conv_cmd(a):
    rng = np.random.default_rng(0)
    x = rng.normal(size=(2, 6, 6, 3)).astype(np.float32)
    w = rng.normal(size=(3, 3, 3, 4)).astype(np.float32)
    out = ops.conv(ndl.Tensor(x), ndl.Tensor(w)).numpy()
    ref = np.zeros((2, 4, 4, 4), np.float32)
    for n in range(2):
        for i in range(4):
            for j in range(4):
                for co in range(4):
                    ref[n, i, j, co] = np.sum(x[n, i:i + 3, j:j + 3, :] * w[:, :, :, co])
    cols, ho, wo = ops.Conv.im2col(x, 3, 1)
    print(f"출력 {out.shape}, 순진한 루프와 최대 오차 {np.abs(out - ref).max():.1e}")
    print(f"im2col 뷰 shape {cols.shape}, 실제 메모리 {x.nbytes} B, 펼치면 {cols.size * 4} B ({cols.size / x.size:.1f}배)")
    print(f"파라미터: 32x32x3 → 32x32x16 완전연결 {(32 * 32 * 3) * (32 * 32 * 16):,}개 vs 3x3 합성곱 {3 * 3 * 3 * 16:,}개")
    # 합성곱의 전치 = 뒤집은 필터로 합성곱: ∂L/∂x = conv(pad(G, k-1), flip(W) 입출력 채널 교환)
    xt = ndl.Tensor(x)
    G = rng.normal(size=(2, 4, 4, 4)).astype(np.float32)
    (ops.conv(xt, ndl.Tensor(w)) * ndl.Tensor(G, requires_grad=False)).sum().backward()
    w_flip = w[::-1, ::-1].transpose(0, 1, 3, 2)
    gx = ops.conv(ndl.Tensor(G), ndl.Tensor(w_flip), padding=2).numpy()
    print(f"역방향 ∂L/∂x vs '뒤집은 필터로 합성곱' 최대 오차 {np.abs(gx - xt.grad.numpy()).max():.1e}  ← 전치 = 필터 뒤집기")


@cmd("cnn", "08", "위쪽에만 막대가 있는 이미지로 학습하고 아래쪽 막대로 평가: CNN vs MLP")
def cnn(a):
    X, y = data.bars(n=400, positions=(0, 4))           # 가로·세로줄이 0~3행/열에만
    Xt, yt = data.bars(n=400, seed=1, positions=(4, 8))  # 평가는 4~7행/열: 처음 보는 위치
    Xc, Xtc = X.transpose(0, 3, 1, 2), Xt.transpose(0, 3, 1, 2)  # NCHW
    for name in ("CNN", "MLP"):
        ndl.init.seed(0)
        if name == "CNN":  # 같은 3x3 필터를 모든 위치에 적용하고 위치 평균
            model = nn.Sequential(nn.Conv(1, 8, 3), nn.ReLU(), nn.Conv(8, 8, 3), nn.ReLU(),
                                  nn.GlobalAvgPool(), nn.Linear(8, 4))
        else:
            model = nn.Sequential(nn.Flatten(), nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 4))
        n_params = sum(p.cached_data.size for p in model.parameters())
        t0 = time.perf_counter()
        train_epochs(model, data.DataLoader(Xc, y, 32), optim.Adam(model.parameters(), lr=0.01), a.epochs)
        model.eval()
        with ndl.no_grad():
            acc_tr = accuracy(model(ndl.Tensor(Xc)).numpy(), y)
            acc = accuracy(model(ndl.Tensor(Xtc)).numpy(), yt)
        print(f"{name}: 파라미터 {n_params:5d}개, {time.perf_counter() - t0:4.1f}s, "
              f"학습 위치 정확도 {acc_tr:.3f}, 처음 보는 위치 정확도 {acc:.3f}")
    print("→ MLP는 픽셀 자리마다 따로 배운 가중치라 새 위치에서 무너집니다(대각선 두 종류만 맞힘 ≈ 0.5).")


# ---------------- 09 RNN·LSTM ----------------
@cmd("rnn", "09", "맨 처음 비트 기억하기 과제를 RNN과 LSTM으로 학습(길이를 늘려 비교)")
def rnn(a):
    X, y = data.first_bit(n=1000, length=a.length)
    Xt, yt = data.first_bit(n=500, length=a.length, seed=1)  # 처음 보는 수열로 평가(학습 수열은 외울 수 있음)
    for name, Cell in (("RNN", nn.RNNCell), ("LSTM", nn.LSTMCell)):
        ndl.init.seed(0)
        cell, head = Cell(1, a.hidden), nn.Linear(a.hidden, 2)
        params = cell.parameters() + head.parameters()
        opt = optim.Adam(params, lr=0.01)
        loss_fn = nn.SoftmaxLoss()
        t0 = time.perf_counter()
        for ep in range(a.epochs):
            for xb, yb in data.DataLoader(X, y, 50, seed=ep):
                n = len(xb)
                h = ndl.Tensor(np.zeros((n, a.hidden)), requires_grad=False)
                state = (h, h) if name == "LSTM" else h
                for t in range(a.length):  # 시간 축으로 펼친 그래프(BPTT)
                    xt = ndl.Tensor(xb[:, t:t + 1], requires_grad=False)
                    state = cell(xt, state)
                out = state[0] if name == "LSTM" else state
                loss = loss_fn(head(out), yb)  # 정답은 마지막에 한 번: 기울기가 첫 입력까지 거슬러 가야 함
                opt.reset_grad()
                loss.backward()
                opt.step()
        accs = []
        with ndl.no_grad():
            for XX, yy in ((X, y), (Xt, yt)):
                h = ndl.Tensor(np.zeros((len(XX), a.hidden)))
                state = (h, h) if name == "LSTM" else h
                for t in range(a.length):
                    state = cell(ndl.Tensor(XX[:, t:t + 1]), state)
                out = state[0] if name == "LSTM" else state
                accs.append(accuracy(head(out).numpy(), yy))
        print(f"{name:<5} 길이 {a.length}, {a.epochs} epoch {time.perf_counter() - t0:5.1f}s, "
              f"학습 수열 정확도 {accs[0]:.3f}, 처음 보는 수열 정확도 {accs[1]:.3f}")
    print("→ 0.5 = 찍기. 길이를 늘리면(60 이상) 둘 다 찍기 수준이 됩니다. 이유는 `dls vanish`로 확인.")


@cmd("vanish", "09", "첫 입력까지 돌아오는 기울기 크기: 길이별 RNN vs LSTM(초기 상태)")
def vanish(a):
    rng = np.random.default_rng(0)
    print(f"{'길이':>6} {'RNN |∂L/∂x0|':>16} {'LSTM |∂L/∂x0|':>16}")
    for T in (5, 10, 20, 40, 80):
        row = []
        for Cell in (nn.RNNCell, nn.LSTMCell):
            ndl.init.seed(0)
            cell = Cell(1, a.hidden)
            xs = [ndl.Tensor(rng.normal(size=(1, 1)), requires_grad=True) for _ in range(T)]
            h = ndl.Tensor(np.zeros((1, a.hidden)), requires_grad=False)
            state = (h, h) if Cell is nn.LSTMCell else h
            for x in xs:
                state = cell(x, state)
            out = state[0] if Cell is nn.LSTMCell else state
            out.sum().backward()
            row.append(float(np.abs(xs[0].grad.numpy()).sum()))
        print(f"{T:6d} {row[0]:16.2e} {row[1]:16.2e}")
    print("→ RNN은 tanh 미분(≤1)과 W_hh를 T번 곱해 지수적으로 줄어듭니다. LSTM은 셀 상태가 forget 게이트(≈0.7)만 곱해져 더 천천히 줄어듭니다.")


@cmd("tbptt", "09", "긴 시퀀스 학습: 전체 BPTT 그래프 크기 vs 잘린 BPTT, 은닉 상태 넘기기(repackaging) 효과")
def tbptt(a):
    rng = np.random.default_rng(0)
    T = a.length
    t = np.arange(T + 1)
    s = (np.sin(0.15 * t) + 0.1 * rng.normal(size=T + 1)).astype(np.float32)
    X, Y = s[:-1].reshape(T, 1, 1), s[1:].reshape(T, 1, 1)  # 다음 값 예측
    H = a.hidden
    ndl.init.seed(0)
    cell = nn.RNNCell(1, H)
    xs, h = [], ndl.Tensor(np.zeros((1, H)), requires_grad=False)
    for i in range(T):
        h = cell(ndl.Tensor(X[i], requires_grad=False), h)
        xs.append(h)
    full = len(ndl.autograd.find_topo_sort([xs[-1]]))
    print(f"시퀀스 {T}스텝을 한 그래프로 펼치면 노드 {full:,}개, 블록 {a.block}스텝이면 약 {full * a.block // T:,}개만 메모리에 둡니다.")
    for mode in ("reset", "carry"):
        ndl.init.seed(0)
        cell, head = nn.RNNCell(1, H), nn.Linear(H, 1)
        opt = optim.Adam(cell.parameters() + head.parameters(), lr=0.01)
        for ep in range(a.epochs):
            h = ndl.Tensor(np.zeros((1, H)), requires_grad=False)
            first, rest = [], []
            for b0 in range(0, T, a.block):
                if mode == "reset":
                    h = ndl.Tensor(np.zeros((1, H)), requires_grad=False)
                losses = []
                for i in range(b0, min(b0 + a.block, T)):
                    h = cell(ndl.Tensor(X[i], requires_grad=False), h)
                    d = head(h) - ndl.Tensor(Y[i], requires_grad=False)
                    losses.append(d * d)
                    (first if i - b0 < 3 else rest).append(float((d * d).numpy().sum()))
                loss = losses[0]
                for l in losses[1:]:
                    loss = loss + l
                loss = loss.sum() / len(losses)
                opt.reset_grad()
                loss.backward()
                opt.step()
                h = h.detach()  # 값만 다음 블록으로, 그래프는 끊는다(stop-gradient)
        label = "블록마다 h=0 (reset)" if mode == "reset" else "이전 h를 detach해서 넘김 (carry)"
        print(f"  {label:<30} 블록 앞 3스텝 MSE {np.mean(first):.4f}, 나머지 MSE {np.mean(rest):.4f}")
    print("→ reset은 블록이 시작될 때마다 문맥이 사라져 앞쪽 오차가 큽니다. carry는 기울기는 끊어도 값은 이어져 그 손해가 없습니다.")


# ---------------- 10 트랜스포머 ----------------
@cmd("attention", "10", "뒤집기 과제를 셀프 어텐션 1층으로 학습하고 어텐션 가중치 출력")
def attention(a):
    ndl.init.seed(0)
    V, T, D = 8, 6, 32
    X, Y = data.reverse_task(n=1500, length=T, vocab=V)
    emb = nn.Embedding(V, D)
    pos = nn.Parameter(ndl.init.randn(1, T, D).numpy() * 0.5)
    att, head = nn.SelfAttention(D, causal=bool(a.causal)), nn.Linear(D, V)
    params = emb.parameters() + [pos] + att.parameters() + head.parameters()
    opt = optim.Adam(params, lr=0.01)
    loss_fn = nn.SoftmaxLoss()

    def forward(xb):
        h = emb(xb)
        if a.pos:
            h = h + ops.broadcast_to(pos, h.shape)  # 위치 정보가 없으면 '몇 번째'를 알 수 없다
        return head(att(h))

    for ep in range(1, a.epochs + 1):
        for xb, yb in data.DataLoader(X, Y, 100, seed=ep):
            logits = forward(xb)
            loss = loss_fn(ops.reshape(logits, (len(xb) * T, V)), yb.reshape(-1))
            opt.reset_grad()
            loss.backward()
            opt.step()
        if ep % max(1, a.epochs // 4) == 0 or ep == a.epochs:
            with ndl.no_grad():
                acc = float((forward(X[:300]).numpy().argmax(-1) == Y[:300]).mean())
            print(f"epoch {ep:3d}  loss {float(loss.numpy()):.3f}  토큰 정확도 {acc:.3f}")
    with ndl.no_grad():
        forward(X[:1])
    print(f"(위치 임베딩 {'켬' if a.pos else '끔'}, 인과 마스크 {'켬' if a.causal else '끔'})")
    print("첫 샘플 어텐션 가중치(행=출력 위치, 열=입력 위치). 반대 대각선이 진하면 성공:")
    for row in att.last_weights[0]:
        print("  " + " ".join(f"{v:4.2f}" for v in row))


@cmd("mha", "10", "멀티헤드 어텐션: reshape·swapaxes 한 번 = 헤드별 루프, 그리고 T×T 메모리")
def mha(a):
    rng = np.random.default_rng(0)
    B, T, D, h = 2, 5, 16, a.heads
    X = rng.normal(size=(B, T, D))
    W_kqv, W_out = rng.normal(size=(D, 3 * D)) / np.sqrt(D), rng.normal(size=(D, D)) / np.sqrt(D)
    mask = np.triu(np.full((T, T), -np.inf), 1)

    def softmax(z):
        z = np.exp(z - z.max(-1, keepdims=True))
        return z / z.sum(-1, keepdims=True)

    K, Q, V = np.split(X @ W_kqv, 3, axis=-1)                      # 큰 행렬곱 한 번
    K, Q, V = [m.reshape(B, T, h, D // h).swapaxes(1, 2) for m in (K, Q, V)]  # (B, h, T, D/h)
    A = softmax(K @ Q.swapaxes(-1, -2) / np.sqrt(D // h) + mask)   # 배치 행렬곱(bmm)
    out = (A @ V).swapaxes(1, 2).reshape(B, T, D) @ W_out
    print(f"X {X.shape} → K,Q,V {K.shape} (B, heads, T, D/heads) → A {A.shape} → 출력 {out.shape}")
    K2, Q2, V2 = np.split(X @ W_kqv, 3, axis=-1)
    heads = []
    for i in range(h):  # 헤드마다 열을 잘라 따로 계산
        sl = slice(i * D // h, (i + 1) * D // h)
        for_b = [softmax(K2[b][:, sl] @ Q2[b][:, sl].T / np.sqrt(D // h) + mask) @ V2[b][:, sl] for b in range(B)]
        heads.append(np.stack(for_b))
    ref = np.concatenate(heads, axis=-1) @ W_out
    print(f"헤드·배치 이중 루프 결과와 최대 오차 {np.abs(out - ref).max():.1e}")
    print(f"인과 마스크: 첫 배치·첫 헤드 A의 위 삼각 합 = {np.triu(A[0, 0], 1).sum():.1f}")
    print("어텐션 행렬 A 메모리(배치 1, 헤드 32, FP16, 층 하나):")
    for t in (1024, 8192, 32768):
        print(f"  T={t:>6,}: {t * t * 32 * 2 / 2**30:8.2f} GiB")


# ---------------- 11 대규모 모델 학습 ----------------
@cmd("memory", "11", "활성값 메모리: 전체 저장 vs 체크포인팅(√N 구간) 실측과 계산")
def memory(a):
    L, width, batch = a.layers, a.width, a.batch
    rng = np.random.default_rng(0)
    Ws = [ndl.Tensor(rng.normal(0, math.sqrt(2 / width), (width, width)), requires_grad=True) for _ in range(L)]
    x0 = rng.normal(size=(batch, width)).astype(np.float32)

    def run(segment):
        ndl.autograd.STATS["nodes"] = 0
        peak = 0
        if segment == 0:  # 전부 저장
            h = ndl.Tensor(x0, requires_grad=False)
            for W in Ws:
                h = ops.relu(h @ W)
            peak = ndl.autograd.STATS["nodes"]
            h.sum().backward()
            return peak, [W.grad.numpy().copy() for W in Ws]
        # 체크포인팅: 구간 경계 값만 저장하고, 역방향 때 구간을 다시 계산
        bounds = list(range(0, L, segment)) + [L]
        ckpt = [x0]
        with ndl.no_grad():
            h = ndl.Tensor(x0)
            for s, e in zip(bounds, bounds[1:]):
                for W in Ws[s:e]:
                    h = ops.relu(h @ W)
                ckpt.append(h.numpy())
        g_out = np.ones_like(ckpt[-1])
        grads = [None] * L
        for si in reversed(range(len(bounds) - 1)):
            s, e = bounds[si], bounds[si + 1]
            ndl.autograd.STATS["nodes"] = 0
            hin = ndl.Tensor(ckpt[si], requires_grad=True)
            h = hin
            for W in Ws[s:e]:
                W.grad = None
                h = ops.relu(h @ W)
            peak = max(peak, ndl.autograd.STATS["nodes"] + len(ckpt))
            (h * ndl.Tensor(g_out, requires_grad=False)).sum().backward()
            for k, W in enumerate(Ws[s:e]):
                grads[s + k] = W.grad.numpy().copy()
            g_out = hin.grad.numpy()
        return peak, grads

    base_peak, g0 = run(0)
    seg = max(1, round(math.sqrt(L)))
    ck_peak, g1 = run(seg)
    diff = max(float(np.abs(x - y).max()) for x, y in zip(g0, g1))
    print(f"층 {L}개: 전부 저장 시 동시에 살아 있는 노드 {base_peak}개")
    print(f"체크포인팅(구간 {seg}층): 최대 {ck_peak}개, 순방향 계산 약 2배, 기울기 차이 {diff:.1e}")
    p = a.params_b * 1e9
    print(f"\n{a.params_b:.0f}B 모델 혼합 정밀도 Adam 학습의 상태 메모리(활성값 제외):")
    for name, b in (("가중치 FP16", 2), ("기울기 FP16", 2), ("FP32 마스터 가중치", 4), ("Adam m·v FP32", 8)):
        print(f"  {name:<18} {p * b / 1e9:8.1f} GB")
    print(f"  합계 {p * 16 / 1e9:.1f} GB → 80GB GPU {math.ceil(p * 16 / 80e9)}장 이상(ZeRO-3로 나눌 때 최소치)")


@cmd("allreduce", "11", "데이터 병렬: 작업자 기울기 평균 = 큰 배치 기울기, ring 통신량")
def allreduce(a):
    ndl.init.seed(0)
    X, y = data.spirals(classes=3)
    model = make_mlp("none", 0.0, hidden=16)
    loss_fn = nn.SoftmaxLoss()

    def grads(xb, yb):
        for p in model.parameters():
            p.grad = None
        loss_fn(model(ndl.Tensor(xb, requires_grad=False)), yb).backward()
        return [p.grad.numpy().copy() for p in model.parameters()]

    B = 256
    full = grads(X[:B], y[:B])
    shards = [grads(X[i:i + B // a.workers], y[i:i + B // a.workers]) for i in range(0, B, B // a.workers)]
    avg = [sum(s[k] for s in shards) / a.workers for k in range(len(full))]
    print(f"작업자 {a.workers}명 기울기 평균 vs 배치 {B} 한 번: 최대 차이 {max(np.abs(x - y).max() for x, y in zip(full, avg)):.1e}")
    n_bytes = sum(g.size for g in full) * 4
    N = a.workers
    print(f"기울기 크기 {n_bytes:,} B, 작업자 {N}명일 때 한 스텝 통신량:")
    print(f"  파라미터 서버: 작업자마다 {n_bytes:,} B 송신, 서버 한 대가 {n_bytes * N:,} B 수신(작업자 수에 비례 → 병목)")
    print(f"  ring all-reduce: 작업자마다 {2 * (N - 1) / N * n_bytes:,.0f} B 송신 = 2(N−1)/N × 크기 (N이 커져도 2배 이하)")


# ---------------- 12 생성 모델 ----------------
@cmd("gan", "12", "1차원 GAN: 생성기가 N(3, 0.5) 분포를 흉내 내도록 학습")
def gan(a):
    ndl.init.seed(0)
    rng = np.random.default_rng(0)
    G = nn.Sequential(nn.Linear(2, 16), nn.ReLU(), nn.Linear(16, 1))
    D = nn.Sequential(nn.Linear(1, 32), nn.Tanh(), nn.Linear(32, 32), nn.Tanh(), nn.Linear(32, 2))
    og, od = optim.Adam(G.parameters(), lr=a.lr), optim.Adam(D.parameters(), lr=2 * a.lr)  # 판별기를 조금 더 빨리
    loss_fn = nn.SoftmaxLoss()
    bs = 128
    for step in range(1, a.steps + 1):
        real = rng.normal(3, 0.5, (bs, 1)).astype(np.float32)
        z = ndl.Tensor(rng.normal(size=(bs, 2)), requires_grad=False)
        fake = G(z).detach()
        # 판별기: 진짜=1, 가짜=0
        od.reset_grad()
        loss_d = loss_fn(D(ndl.Tensor(np.r_[real, fake.numpy()], requires_grad=False)), np.r_[np.ones(bs), np.zeros(bs)])
        loss_d.backward()
        od.step()
        # 생성기: 판별기가 가짜를 1로 보도록(non-saturating 손실)
        og.reset_grad()
        if a.saturating:  # 원래 minimax 식: log(1 − D(G(z)))를 최소화 = 가짜 라벨 0의 NLL을 최대화
            loss_g = loss_fn(D(G(z)), np.zeros(bs)) * -1.0
        else:
            loss_g = loss_fn(D(G(z)), np.ones(bs))
        loss_g.backward()
        og.step()
        if step % max(1, a.steps // 5) == 0:
            with ndl.no_grad():
                s = G(ndl.Tensor(rng.normal(size=(2000, 2)))).numpy()
            print(f"step {step:5d}  D loss {float(loss_d.numpy()):.3f}  G loss {float(loss_g.numpy()):.3f}  "
                  f"생성 평균 {s.mean():.2f} 표준편차 {s.std():.2f}  (목표 3.00 / 0.50)")


# ---------------- 13 사전학습 모델·배포 ----------------
@cmd("finetune", "13", "몸통 고정 + 머리만 학습 vs 전체 학습 vs LoRA, 학습 파라미터 수 비교")
def finetune(a):
    ndl.init.seed(0)
    X, y = data.spirals(classes=3)
    base = make_mlp("layer", 0.0)
    train_epochs(base, data.DataLoader(X, y, 64), optim.Adam(base.parameters(), lr=0.01), 30)
    # 새 과제: 같은 입력 분포, 라벨을 한 칸 회전
    y2 = (y + 1) % 3
    Xt, yt = data.spirals(classes=3, seed=1)
    yt2 = (yt + 1) % 3
    body, head = base.modules_list[:-1], base.modules_list[-1]
    import copy
    for mode in ("head", "lora", "full"):
        b, h = copy.deepcopy(body), copy.deepcopy(head)
        model = nn.Sequential(*b, h)
        if mode == "head":
            params = h.parameters()
        elif mode == "full":
            params = model.parameters()
        else:  # LoRA: W + A·B (랭크 r)만 학습, 원래 W는 고정
            r = a.rank
            A = nn.Parameter(np.random.default_rng(0).normal(0, 0.01, (h.weight.shape[0], r)))
            Bm = nn.Parameter(np.zeros((r, h.weight.shape[1])))
            W0, b0 = h.weight.detach(), h.bias.detach()

            class LoRAHead(nn.Module):
                def forward(self, x):
                    out = x @ W0 + (x @ A) @ Bm
                    return out + ops.broadcast_to(b0, out.shape)
            model = nn.Sequential(*b, LoRAHead())
            params = [A, Bm]
        train_epochs(model, data.DataLoader(X, y2, 64), optim.Adam(params, lr=0.02), a.epochs)
        model.eval()
        with ndl.no_grad():
            acc = accuracy(model(ndl.Tensor(Xt)).numpy(), yt2)
        print(f"{mode:<5} 학습 파라미터 {sum(p.cached_data.size for p in params):6d}개 → 새 과제 정확도 {acc:.3f}")


@cmd("quantize", "13", "학습된 MLP 가중치를 int8로 양자화: 크기·정확도 변화")
def quantize(a):
    ndl.init.seed(0)
    X, y = data.spirals(classes=3)
    Xt, yt = data.spirals(classes=3, seed=1)
    model = make_mlp("none", 0.0)
    train_epochs(model, data.DataLoader(X, y, 64), optim.Adam(model.parameters(), lr=0.01), 40)
    model.eval()
    with ndl.no_grad():
        acc_fp = accuracy(model(ndl.Tensor(Xt)).numpy(), yt)
    size_fp = sum(p.cached_data.nbytes for p in model.parameters())
    max_err = 0.0
    for p in model.parameters():
        w = p.cached_data
        if w.ndim == 2 and min(w.shape) > 1:  # 가중치 행렬만, 열(출력 채널)마다 scale 하나
            levels = 2 ** (a.bits - 1) - 1
            scale = np.abs(w).max(0, keepdims=True) / levels
            q = np.clip(np.round(w / scale), -levels, levels)
            max_err = max(max_err, float(np.abs(q * scale - w).max()))
            p.cached_data = (q * scale).astype(np.float32)
    with ndl.no_grad():
        acc_q = accuracy(model(ndl.Tensor(Xt)).numpy(), yt)
    print(f"FP32 {size_fp:,} B, 정확도 {acc_fp:.3f}")
    print(f"int{a.bits} 약 {size_fp * a.bits // 32:,} B(스케일 제외), 정확도 {acc_q:.3f}, 가중치 최대 오차 {max_err:.4f}")


@cmd("list", "-", "명령 목록")
def list_cmd(a):
    for name, (lesson, help_, _) in CMDS.items():
        print(f"  {lesson:>2}  dls {name:<10} {help_}")


ARGS = {
    "softmax": [("--epochs", int, 50), ("--lr", float, 0.5), ("--batch", int, 100)],
    "backprop": [("--epochs", int, 2000), ("--lr", float, 1.0), ("--hidden", int, 100)],
    "trace": [("--x1", float, 2.0), ("--x2", float, 5.0)],
    "autodiff": [("--x", float, 1.0)],
    "leak": [("--steps", int, 100)],
    "init": [("--width", int, 100), ("--depth", int, 50)],
    "optim": [("--kappa", float, 50.0), ("--steps", int, 100)],
    "mlp": [("--epochs", int, 30), ("--norm", str, "layer"), ("--dropout", float, 0.0), ("--opt", str, "adam"), ("--wd", float, 0.0)],
    "norm": [("--width", int, 100), ("--depth", int, 30)],
    "modes": [], "strides": [],
    "matmul": [("--n", int, 64), ("--tile", int, 16)],
    "gpu": [("--n", int, 1024), ("--block", int, 4)],
    "conv": [], "cnn": [("--epochs", int, 15)],
    "rnn": [("--length", int, 10), ("--hidden", int, 16), ("--epochs", int, 15)],
    "vanish": [("--hidden", int, 16)],
    "tbptt": [("--length", int, 400), ("--block", int, 20), ("--hidden", int, 16), ("--epochs", int, 5)],
    "attention": [("--epochs", int, 20), ("--pos", int, 1), ("--causal", int, 0)],
    "mha": [("--heads", int, 4)],
    "memory": [("--layers", int, 16), ("--width", int, 64), ("--batch", int, 32), ("--params-b", float, 7.0)],
    "allreduce": [("--workers", int, 4)],
    "gan": [("--steps", int, 3000), ("--lr", float, 0.001), ("--saturating", int, 0)],
    "finetune": [("--epochs", int, 30), ("--rank", int, 2)],
    "quantize": [("--bits", int, 8)],
    "list": [],
}


def main():
    p = argparse.ArgumentParser(description="CMU 10-414 DL 시스템 코스 LAB")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, (lesson, help_, _) in CMDS.items():
        sp = sub.add_parser(name, help=help_, description=f"[{lesson}강] {help_}")
        for flag, typ, default in ARGS.get(name, []):
            sp.add_argument(flag, type=typ, default=default, help=f"기본 {default}")
    a = p.parse_args()
    CMDS[a.cmd][2](a)


if __name__ == "__main__":
    main()
