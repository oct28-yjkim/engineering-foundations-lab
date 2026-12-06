#!/usr/bin/env python3
"""Stanford CS25 V6 강연 LAB. python3 표준 라이브러리만 사용합니다.

저장소 루트에서:
    source ai-models/cs25/labs/env.sh
    cs25 list
"""
import argparse
import math
import random
import statistics

COMMANDS = {}


def command(name, lesson, help_text):
    def deco(fn):
        COMMANDS[name] = (lesson, help_text, fn)
        return fn
    return deco


# ---------------------------------------------------------------- 01
@command("halluworld", "01", "환각 = 참조 세계·뷰·충돌 규칙에 대한 판정")
def halluworld(args):
    world = {"harry_potter_gender": "boy", "button_submit_exists": True}
    cases = [
        {"name": "열린 질의응답", "claim": ("harry_potter_gender", "boy"),
         "user": {}, "kind": "belief"},
        {"name": "역할극(사용자 설정: 해리는 소녀)", "claim": ("harry_potter_gender", "boy"),
         "user": {"harry_potter_gender": "girl"}, "kind": "belief"},
        {"name": "요약(원문: 해리는 소녀)", "claim": ("harry_potter_gender", "boy"),
         "doc": {"harry_potter_gender": "girl"}, "kind": "belief"},
        {"name": "웹 에이전트: 없는 버튼 클릭", "claim": ("button_cancel_exists", True),
         "env": {"button_submit_exists": True, "button_cancel_exists": False}, "kind": "belief"},
        {"name": "웹 에이전트: 있는 버튼, 비효율 경로", "claim": ("button_submit_exists", True),
         "env": {"button_submit_exists": True}, "kind": "plan", "plan_ok": False},
    ]
    print(f"충돌 규칙: {args.policy} (user=사용자 설정 우선, world=실세계 우선)")
    print(f"{'사례':<34}{'참조 세계':<10}{'판정'}")
    for c in cases:
        key, val = c["claim"]
        if "doc" in c:
            ref, src = c["doc"], "원문"
        elif "env" in c:
            ref, src = c["env"], "환경"
        elif c["user"] and args.policy == "user":
            ref, src = {**world, **c["user"]}, "사용자"
        else:
            ref, src = world, "실세계"
        truth = ref.get(key)
        if truth != val:
            verdict = "환각(세계 모형 오류)"
        elif c["kind"] == "plan" and not c.get("plan_ok", True):
            verdict = "계획 오류(환각 아님)"
        else:
            verdict = "정상"
        print(f"{c['name']:<34}{src:<10}{verdict}")


# ---------------------------------------------------------------- 02
def normality_gap(values):
    """1차원 표본을 표준화했을 때 가우시안 모멘트(왜도 0, 첨도 3)에서 얼마나 먼가.
    분산이 0이면(붕괴) 큰 값을 돌려줍니다."""
    m = statistics.fmean(values)
    var = statistics.fmean((v - m) ** 2 for v in values)
    if var < 1e-12:
        return float("inf")
    sd = math.sqrt(var)
    z = [(v - m) / sd for v in values]
    skew = statistics.fmean(x ** 3 for x in z)
    kurt = statistics.fmean(x ** 4 for x in z)
    return abs(skew) + abs(kurt - 3) + abs(math.log(var))


def sigreg(embs, dirs):
    scores = []
    for d in dirs:
        proj = [sum(a * b for a, b in zip(e, d)) for e in embs]
        scores.append(normality_gap(proj))
    return statistics.fmean(scores)


@command("collapse", "02", "붕괴: 상수 인코더의 예측 손실은 0, SIGReg 점수로 잡아내기")
def collapse(args):
    rnd = random.Random(0)
    dim, n = 8, 400
    states = [[rnd.gauss(0, 1) for _ in range(dim)] for _ in range(n)]
    actions = [[rnd.gauss(0, 0.3) for _ in range(dim)] for _ in range(n)]
    nxt = [[s + a for s, a in zip(st, ac)] for st, ac in zip(states, actions)]
    dirs = []
    for _ in range(32):
        v = [rnd.gauss(0, 1) for _ in range(dim)]
        norm = math.sqrt(sum(x * x for x in v))
        dirs.append([x / norm for x in v])

    encoders = {
        "좋은 인코더(상태 그대로)": lambda x: x,
        "붕괴한 인코더(항상 0)": lambda x: [0.0] * dim,
        "절반만 쓰는 인코더": lambda x: x[:4] + [0.0] * 4,
    }
    print(f"{'인코더':<26}{'예측 손실(MSE)':>16}{'SIGReg 점수':>14}")
    for name, enc in encoders.items():
        z = [enc(s) for s in states]
        zn = [enc(s) for s in nxt]
        pred = [[a + b for a, b in zip(zi, enc(ac))] for zi, ac in zip(z, actions)]
        mse = statistics.fmean(sum((p - t) ** 2 for p, t in zip(pi, ti)) / dim
                               for pi, ti in zip(pred, zn))
        score = sigreg(z, dirs)
        shown = "무한대" if math.isinf(score) else f"{score:.2f}"
        print(f"{name:<26}{mse:>16.4f}{shown:>14}")
    print("손실만 보면 붕괴 인코더도 0이라 최고처럼 보입니다. 투영 정규성 점수는 붕괴를 드러냅니다.")


@command("plan", "02", "잠재 공간 계획: CEM + MPC로 2차원 목표에 도달")
def plan(args):
    rnd = random.Random(1)
    z, goal = [0.0, 0.0], [4.0, -3.0]
    predictor_calls = 0
    print(f"시작 {z}, 목표 {goal}, 지평 {args.horizon}, 샘플 {args.samples}")
    for step in range(1, args.steps + 1):
        mean = [[0.0, 0.0] for _ in range(args.horizon)]
        std = 1.0
        best = None
        for _ in range(3):
            cands = []
            for _ in range(args.samples):
                seq = [[min(1, max(-1, m[0] + rnd.gauss(0, std))),
                        min(1, max(-1, m[1] + rnd.gauss(0, std)))] for m in mean]
                pos = list(z)
                cost = 0.0
                for a in seq:
                    pos = [pos[0] + a[0], pos[1] + a[1]]
                    predictor_calls += 1
                    cost += math.dist(pos, goal)  # 경로 내내 목표에 가까울수록 좋음
                cands.append((cost, seq))
            cands.sort(key=lambda c: c[0])
            elite = [s for _, s in cands[: max(2, args.samples // 10)]]
            mean = [[statistics.fmean(e[t][i] for e in elite) for i in range(2)]
                    for t in range(args.horizon)]
            std *= 0.5
            best = cands[0]
        a0 = best[1][0]
        z = [z[0] + a0[0], z[1] + a0[1]]
        print(f"스텝 {step}: 첫 행동 ({a0[0]:+.2f}, {a0[1]:+.2f}) 실행 → 위치 ({z[0]:.2f}, {z[1]:.2f}),"
              f" 목표까지 {math.dist(z, goal):.2f}")
        if math.dist(z, goal) < 0.3:
            break
    print(f"예측기 호출 {predictor_calls:,}회. 상태가 토큰 하나면 호출당 비용이 작아 계획이 빨라집니다.")


# ---------------------------------------------------------------- 03
def fmt_bytes(b):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if b < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} PB"


@command("state", "03", "자기회귀 상태 크기: KV 캐시 vs SSM 상태")
def state(args):
    bpe = 2  # FP16
    ssm = args.layers * args.heads * args.head_dim * args.state * bpe
    print(f"가정: 층 {args.layers}, KV 헤드 {args.heads}, 헤드 차원 {args.head_dim}, FP16,"
          f" SSM 상태 차원 {args.state}")
    print(f"{'문맥 길이':>10}{'KV 캐시':>14}{'SSM 상태':>14}")
    for n in [1_000, 8_000, 32_000, 128_000, 1_000_000]:
        kv = 2 * args.layers * args.heads * args.head_dim * n * bpe
        print(f"{n:>10,}{fmt_bytes(kv):>14}{fmt_bytes(ssm):>14}")
    print("KV 캐시는 길이에 비례하고, SSM 상태는 길이와 무관합니다(요청 하나 기준).")


@command("recall", "03", "연상 회상: 전체 캐시 vs 고정 크기 상태")
def recall(args):
    rnd = random.Random(2)
    d = args.dim

    def unit():
        v = [rnd.gauss(0, 1) for _ in range(d)]
        n = math.sqrt(sum(x * x for x in v))
        return [x / n for x in v]

    print(f"상태 크기 {d}x{d} 행렬(선형 어텐션식 외적 누적) vs 모든 쌍을 보관하는 어텐션")
    print(f"{'저장한 쌍 n':>12}{'어텐션 정확도':>16}{'고정 상태 정확도':>18}")
    for n in [4, 8, 16, 32, 64, 128, 256]:
        if n > 4 * d and n > 64:
            break
        keys = [unit() for _ in range(n)]
        vals = list(range(n))
        val_vecs = [unit() for _ in range(n)]
        S = [[0.0] * d for _ in range(d)]
        for k, v in zip(keys, val_vecs):
            for i in range(d):
                vi = v[i]
                row = S[i]
                for j in range(d):
                    row[j] += vi * k[j]
        ok_attn = ok_state = 0
        for idx, k in enumerate(keys):
            scores = [sum(a * b for a, b in zip(k, kk)) for kk in keys]
            if max(range(n), key=lambda t: scores[t]) == idx:
                ok_attn += 1
            out = [sum(S[i][j] * k[j] for j in range(d)) for i in range(d)]
            sims = [sum(a * b for a, b in zip(out, vv)) for vv in val_vecs]
            if vals[max(range(n), key=lambda t: sims[t])] == idx:
                ok_state += 1
        print(f"{n:>12}{ok_attn / n:>16.0%}{ok_state / n:>18.0%}")
    print("n이 상태 차원을 넘기 시작하면 고정 크기 상태의 회상이 무너집니다.")


# ---------------------------------------------------------------- 04
@command("zero", "04", "ZeRO 단계별 GPU당 메모리(혼합 정밀도 Adam, 파라미터당 16바이트)")
def zero(args):
    p = args.params * 1e9
    g = args.gpus
    stages = {
        "DP": (2 * p, 2 * p, 12 * p),
        "ZeRO-1": (2 * p, 2 * p, 12 * p / g),
        "ZeRO-2": (2 * p, 2 * p / g, 12 * p / g),
        "ZeRO-3(FSDP)": (2 * p / g, 2 * p / g, 12 * p / g),
    }
    print(f"모델 {args.params:g}B 파라미터, GPU {g}장, 활성값 제외")
    print(f"{'단계':<14}{'파라미터':>11}{'기울기':>11}{'옵티마이저':>12}{'합계':>11}{'80GB에 들어감':>14}")
    for name, (a, b, c) in stages.items():
        tot = a + b + c
        print(f"{name:<14}{a / 1e9:>10.1f}G{b / 1e9:>10.1f}G{c / 1e9:>11.1f}G{tot / 1e9:>10.1f}G"
              f"{'예' if tot < 80e9 else '아니오':>14}")
    print("ZeRO-1로 충분하면 ZeRO-3를 쓰지 마세요. 층마다 all-gather가 늘어 느려집니다.")


@command("collectives", "04", "AllReduce = Reduce-Scatter + All-Gather (GPU 4개 흉내)")
def collectives(args):
    rnd = random.Random(3)
    n = 4
    grads = [[rnd.randint(-9, 9) for _ in range(8)] for _ in range(n)]
    allreduce = [sum(col) for col in zip(*grads)]
    chunk = 8 // n
    shards = [[sum(grads[r][i] for r in range(n)) for i in range(k * chunk, (k + 1) * chunk)]
              for k in range(n)]
    gathered = [x for s in shards for x in s]
    for r, gr in enumerate(grads):
        print(f"GPU {r} 기울기       {gr}")
    for k, s in enumerate(shards):
        print(f"reduce-scatter 후 GPU {k} 조각     {s}")
    print(f"all-gather 결과      {gathered}")
    print(f"AllReduce 결과       {allreduce}")
    print(f"같은가? {gathered == allreduce}. ZeRO-1은 이 사이에 자기 조각만 옵티마이저 스텝을 넣습니다.")


def matmul(a, b):
    return [[sum(x * y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


@command("tp", "04", "텐서 병렬 검산: 열 분할 → 행 분할 → 합 = 원래 MLP")
def tp(args):
    rnd = random.Random(4)
    x = [[rnd.uniform(-1, 1) for _ in range(4)] for _ in range(2)]
    A = [[rnd.uniform(-1, 1) for _ in range(8)] for _ in range(4)]
    B = [[rnd.uniform(-1, 1) for _ in range(4)] for _ in range(8)]
    relu = lambda m: [[max(0.0, v) for v in r] for r in m]
    full = matmul(relu(matmul(x, A)), B)
    parts = []
    for g in range(2):
        A_g = [row[g * 4:(g + 1) * 4] for row in A]   # 열 분할
        B_g = B[g * 4:(g + 1) * 4]                    # 행 분할
        parts.append(matmul(relu(matmul(x, A_g)), B_g))
    tp_out = [[a + b for a, b in zip(r1, r2)] for r1, r2 in zip(*parts)]  # AllReduce(합)
    diff = max(abs(a - b) for r1, r2 in zip(full, tp_out) for a, b in zip(r1, r2))
    print("MLP: Y = ReLU(X·A)·B, A는 GPU 2개에 열로, B는 행으로 나눔")
    print(f"원래 결과 첫 행  {[round(v, 4) for v in full[0]]}")
    print(f"TP 결과 첫 행    {[round(v, 4) for v in tp_out[0]]}")
    print(f"최대 차이 {diff:.1e} (forward에 AllReduce 1번)")


@command("bubble", "04", "파이프라인 버블 비율과 시간표(AFAB)")
def bubble(args):
    p, m = args.pp, args.micro
    frac = (p - 1) / (m + p - 1)
    print(f"PP {p}단계, 마이크로배치 {m}개 → 버블 비율 (p-1)/(m+p-1) = {frac:.1%}")
    if m <= 12:
        total = m + p - 1
        for s in range(p):
            line = "".join(str((t - s) % 10) if 0 <= t - s < m else "." for t in range(total))
            print(f"GPU {s} forward |{line}|")
        print("숫자 = 마이크로배치 번호, . = 노는 시간(backward도 대칭으로 같은 버블)")
    print("마이크로배치를 늘리면 버블은 줄지만 전역 배치가 커져야 합니다.")


# ---------------------------------------------------------------- 05
@command("blend", "05", "데이터 혼합: 자연 분포 vs 품질·반복 반영 2단계")
def blend(args):
    sources = [  # 이름, 보유 토큰(B), 품질(1~5), 반복 한도
        ("웹 크롤(저품질)", 4000, 1, 1),
        ("웹 크롤(중품질)", 1500, 3, 1),
        ("수학", 60, 5, 4),
        ("코드", 300, 4, 3),
        ("위키·책", 100, 5, 4),
    ]
    budget = args.budget
    total = sum(s[1] for s in sources)
    print(f"학습 예산 {budget}B 토큰. 소스 크기·품질·반복 한도는 예시값")
    print(f"{'소스':<16}{'보유':>7}{'자연 분포':>10}{'1단계':>8}{'2단계':>8}{'반복':>6}")
    p1, p2 = budget * 0.7, budget * 0.3
    w1 = {s[0]: s[1] * (0.5 + s[2] / 5) for s in sources}
    w1sum = sum(w1.values())
    hq = [s for s in sources if s[2] >= 4]
    for s in sources:
        name, have, q, ep = s
        natural = budget * have / total
        a = p1 * w1[name] / w1sum
        a = min(a, have * ep * 0.5) if q >= 4 else a
        b = 0.0
        if q >= 4:
            cap = have * ep - a
            b = min(cap, p2 * have / sum(h[1] for h in hq))
        reps = (a + b) / have
        print(f"{name:<16}{have:>6}B{natural:>9.0f}B{a:>7.0f}B{b:>7.0f}B{reps:>6.1f}")
    print("자연 분포는 큰 저품질 소스가 대부분. 2단계는 1단계 다양성, 2단계 고품질 반복(한도 이내).")


@command("rlp", "05", "RLP 정보 이득 보상과 그룹 이득")
def rlp(args):
    context = "광합성은 식물이 ___을 이용해 양분을 만드는 과정"
    target = "sunlight"
    p_nothink = 0.30
    thoughts = [
        ("광합성은 태양 에너지에 의존한다", 0.80),
        ("식물은 엽록소로 빛을 흡수한다", 0.65),
        ("오늘 날씨가 좋다", 0.31),
        ("식물은 뿌리로 물을 흡수한다", 0.12),
    ]
    print(f"문맥: {context}\n실제 다음 토큰: {target}, No-Think 기준선 p_φ = {p_nothink:.2f}")
    rewards = []
    print(f"{'생각':<24}{'p_θ':>6}{'보상 log p_θ - log p_φ':>24}")
    for t, p in thoughts:
        r = math.log(p) - math.log(p_nothink)
        rewards.append(r)
        print(f"{t:<24}{p:>6.2f}{r:>+24.3f}")
    mu = statistics.fmean(rewards)
    sd = statistics.pstdev(rewards) or 1.0
    print("그룹 이득(GRPO식 (r-평균)/표준편차):",
          ", ".join(f"{(r - mu) / sd:+.2f}" for r in rewards))
    print("오도하는 생각은 음의 보상. 0/1이 아닌 조밀한 값이라 모든 위치에 적용할 수 있습니다.")


# ---------------------------------------------------------------- 06
@command("reversal", "06", "역전의 저주: 파라미터 vs 문맥, 보강·검색 다리")
def reversal(args):
    rnd = random.Random(5)
    people = [f"인물{i}" for i in range(args.facts)]
    films = [f"영화{i}" for i in range(args.facts)]
    facts = list(zip(people, films))  # "인물i는 영화i의 감독이다"
    cats = [("zamp", "snaff"), ("snaff", "plusk")]  # 모든 zamp는 snaff, 모든 snaff는 plusk

    param = {("감독작", p): f for p, f in facts}  # 배운 방향의 조회표
    param.update({("상위", a): b for a, b in cats})
    context = [("감독", p, f) for p, f in facts] + [("포함", a, b) for a, b in cats]

    def ask_param(table, q):
        kind, x = q
        if kind == "감독작":
            return table.get(("감독작", x))
        if kind == "감독자":
            return table.get(("감독자", x))
        if kind == "삼단":
            return table.get(("상위2", x))  # 배운 적 없는 연결은 조회표에 없음
        return None

    def ask_context(ctx, q):
        kind, x = q
        for rel, a, b in ctx:
            if kind == "감독작" and rel == "감독" and a == x:
                return b
            if kind == "감독자" and rel == "감독" and b == x:
                return a
        if kind == "삼단":
            mid = next((b for rel, a, b in ctx if rel == "포함" and a == x), None)
            return next((b for rel, a, b in ctx if rel == "포함" and a == mid), None)
        return None

    sample = rnd.sample(facts, min(50, len(facts)))
    tests = {
        "정방향(인물→영화)": [(("감독작", p), f) for p, f in sample],
        "역방향(영화→인물)": [(("감독자", f), p) for p, f in sample],
        "삼단논법(zamp→plusk)": [(("삼단", "zamp"), "plusk")],
    }
    augmented = dict(param)
    aug_count = 0
    for p, f in facts:
        augmented[("감독자", f)] = p
        aug_count += 1
    augmented[("상위2", "zamp")] = "plusk"
    aug_count += 1

    def retrieve(q):
        _, x = q
        return [c for c in context if x in (c[1], c[2])] + \
               [c for c in context if c[0] == "포함"]

    print(f"사실 {len(facts):,}개를 학습. 각 방식의 정답률")
    print(f"{'질문':<22}{'파라미터':>9}{'문맥':>7}{'①보강':>8}{'②검색':>8}")
    retrieved_sizes = []
    for name, qs in tests.items():
        row = []
        for mode in ["param", "ctx", "aug", "ret"]:
            ok = 0
            for q, ans in qs:
                if mode == "param":
                    out = ask_param(param, q)
                elif mode == "ctx":
                    out = ask_context(context, q)
                elif mode == "aug":
                    out = ask_param(augmented, q)
                else:
                    r = retrieve(q)
                    retrieved_sizes.append(len(r))
                    out = ask_context(r, q)
                ok += out == ans
            row.append(ok / len(qs))
        print(f"{name:<22}" + "".join(f"{v:>8.0%}" for v in row))
    print(f"비용: ①보강은 학습 전에 문장 {aug_count:,}개를 생성(학습 때 비용),"
          f" ②검색은 질문마다 평균 {statistics.fmean(retrieved_sizes):.1f}문장을 문맥에 추가(테스트 때 비용).")
    print(f"문맥 학습은 전체 {len(context):,}문장을 문맥에 넣어야 합니다.")


# ---------------------------------------------------------------- 07
@command("tournament", "07", "가설 토론 토너먼트와 Elo, 진화 루프")
def tournament(args):
    rnd = random.Random(6)

    def debate(qa, qb):
        better = qa > qb
        if rnd.random() < args.noise:
            better = not better
        return better

    def run_elo(qualities, matches):
        elo = [1200.0] * len(qualities)
        for _ in range(matches):
            i, j = rnd.sample(range(len(qualities)), 2)
            ea = 1 / (1 + 10 ** ((elo[j] - elo[i]) / 400))
            sa = 1.0 if debate(qualities[i], qualities[j]) else 0.0
            elo[i] += 32 * (sa - ea)
            elo[j] += 32 * ((1 - sa) - (1 - ea))
        return elo

    def spearman(a, b):
        ra = {v: r for r, v in enumerate(sorted(range(len(a)), key=lambda t: a[t]))}
        rb = {v: r for r, v in enumerate(sorted(range(len(b)), key=lambda t: b[t]))}
        n = len(a)
        return 1 - 6 * sum((ra[i] - rb[i]) ** 2 for i in range(n)) / (n * (n * n - 1))

    if args.evolve:
        pool = [rnd.gauss(0, 1) for _ in range(args.hypotheses)]
        print(f"생성·검토·순위·진화 루프 {args.evolve}라운드 (판정 노이즈 {args.noise:.0%})")
        for rnd_i in range(1, args.evolve + 1):
            elo = run_elo(pool, args.matches)
            order = sorted(range(len(pool)), key=lambda t: -elo[t])
            keep = [pool[t] for t in order[: len(pool) // 2]]
            children = [q + rnd.gauss(0.2, 0.5) for q in keep]
            pool = keep + children
            print(f"라운드 {rnd_i}: Elo 1위의 실제 품질 {pool[0]:+.2f}, 풀 최고 품질 {max(pool):+.2f},"
                  f" 평균 {statistics.fmean(pool):+.2f}")
        return

    qualities = [rnd.gauss(0, 1) for _ in range(args.hypotheses)]
    true_top = set(sorted(range(len(qualities)), key=lambda t: -qualities[t])[:3])
    print(f"가설 {args.hypotheses}개, 판정 노이즈 {args.noise:.0%}")
    print(f"{'경기 수':>8}{'상위3 일치':>12}{'순위 상관':>12}")
    for m in [20, 60, args.matches]:
        elo = run_elo(qualities, m)
        top = set(sorted(range(len(elo)), key=lambda t: -elo[t])[:3])
        print(f"{m:>8}{len(top & true_top):>10}/3{spearman(elo, qualities):>12.2f}")
    print("과학자에게는 Elo 상위 몇 개와 불확실성만 보고합니다.")


# ---------------------------------------------------------------- 08
@command("patchify", "08", "이미지·비디오 토큰 수")
def patchify(args):
    per_img = (args.image // args.patch) ** 2
    frames = args.fps * args.seconds
    print(f"이미지 {args.image}x{args.image}, 패치 {args.patch}x{args.patch} → 이미지당 {per_img}토큰")
    print(f"비디오 {args.seconds}초 x {args.fps}fps = {frames}프레임 → {per_img * frames:,}토큰")
    words = per_img * frames * 0.75
    print(f"(비교: 영어 텍스트 토큰 {per_img * frames:,}개 ≈ 단어 {words:,.0f}개)")


@command("vq", "08", "벡터 양자화(코드북 크기별 복원 오차)")
def vq(args):
    rnd = random.Random(7)
    dim, n = 8, 1000
    data = [[rnd.gauss(0, 1) for _ in range(dim)] for _ in range(n)]
    var = statistics.fmean(sum(x * x for x in v) for v in data)
    print(f"8차원 패치 벡터 {n}개, 원래 분산(평균 제곱 크기) {var:.2f}")
    print(f"{'코드북 K':>9}{'토큰당 비트':>12}{'복원 오차':>11}{'남은 비율':>10}")
    for k in [4, 16, 64, 256]:
        cents = rnd.sample(data, k)
        for _ in range(4):
            buckets = [[] for _ in range(k)]
            for v in data:
                j = min(range(k), key=lambda c: sum((a - b) ** 2 for a, b in zip(v, cents[c])))
                buckets[j].append(v)
            cents = [[statistics.fmean(col) for col in zip(*b)] if b else cents[i]
                     for i, b in enumerate(buckets)]
        err = statistics.fmean(min(sum((a - b) ** 2 for a, b in zip(v, c)) for c in cents)
                               for v in data)
        print(f"{k:>9}{math.log2(k):>12.0f}{err:>11.3f}{err / var:>10.0%}")
    print("K를 키워도 오차가 0이 되지 않습니다. 이산 토큰은 연속 인코더보다 정보를 잃습니다.")


# ---------------------------------------------------------------- 09
@command("bench", "09", "레플리카 하나: 하나씩 vs 한꺼번에")
def bench(args):
    step_fixed_ms = 12.0   # 가중치 읽기(배치와 무관)
    per_seq_ms = 0.25      # 시퀀스당 추가 비용
    prefill_ms = 30.0
    n, out = args.requests, args.out
    one = prefill_ms + out * (step_fixed_ms + per_seq_ms)
    seq_total = n * one
    batch_total = n * prefill_ms + out * (step_fixed_ms + per_seq_ms * n)
    print(f"가정: decode 스텝 {step_fixed_ms}ms + 시퀀스당 {per_seq_ms}ms, prefill {prefill_ms}ms, 출력 {out}토큰")
    print(f"{'방식':<12}{'요청당 지연':>12}{'전체 시간':>11}{'처리량(토큰/초)':>16}{'TPOT':>9}")
    print(f"{'하나씩':<12}{one / 1000:>11.2f}s{seq_total / 1000:>10.1f}s"
          f"{n * out / (seq_total / 1000):>16.0f}{step_fixed_ms + per_seq_ms:>7.1f}ms")
    print(f"{'한꺼번에':<12}{batch_total / 1000:>11.2f}s{batch_total / 1000:>10.1f}s"
          f"{n * out / (batch_total / 1000):>16.0f}{step_fixed_ms + per_seq_ms * n:>7.1f}ms")
    print("한꺼번에 보내면 전체는 빨리 끝나지만 요청 하나의 지연은 길어집니다(최대 처리량 vs 최소 지연).")


@command("spec", "09", "추측 디코딩: 검증 1회당 기대 토큰 수")
def spec(args):
    print(f"드래프트 길이 k = 1..{args.draft}, 검증 1회당 기대 토큰 (1-a^(k+1))/(1-a)")
    head = "".join(f"{'k=' + str(k):>8}" for k in range(1, args.draft + 1))
    print(f"{'수락률 a':>9}{head}")
    for a in [0.5, 0.6, 0.7, 0.8, 0.9]:
        row = "".join(f"{(1 - a ** (k + 1)) / (1 - a):>8.2f}" for k in range(1, args.draft + 1))
        print(f"{a:>9.1f}{row}")
    print("드래프트를 앱 데이터로 학습해 수락률을 올리는 효과가 k를 늘리는 것보다 큽니다(드래프트 비용 제외).")


@command("replicas", "09", "레플리카 수와 상시 운영 이용률")
def replicas(args):
    peak = args.avg_qps * args.peak_ratio
    need_peak = math.ceil(peak / args.per_replica)
    need_avg = math.ceil(args.avg_qps / args.per_replica)
    util = args.avg_qps / (need_peak * args.per_replica)
    print(f"평균 {args.avg_qps} QPS, 피크 {peak:g} QPS, 레플리카당 {args.per_replica} QPS(지연 예산 내)")
    print(f"평균만 감당: {need_avg}개, 피크 감당: {need_peak}개")
    print(f"피크에 맞춰 상시 운영하면 평균 이용률 {util:.0%}. 빠른 기동으로 필요할 때만 늘리는 이유입니다.")


# ----------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(prog="cs25", description="Stanford CS25 V6 강연 LAB")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("list", help="명령 목록")
    p = sub.add_parser("halluworld", help=COMMANDS["halluworld"][1])
    p.add_argument("--policy", choices=["user", "world"], default="user")
    sub.add_parser("collapse", help=COMMANDS["collapse"][1])
    p = sub.add_parser("plan", help=COMMANDS["plan"][1])
    p.add_argument("--horizon", type=int, default=5)
    p.add_argument("--samples", type=int, default=300)
    p.add_argument("--steps", type=int, default=8)
    p = sub.add_parser("state", help=COMMANDS["state"][1])
    p.add_argument("--layers", type=int, default=32)
    p.add_argument("--heads", type=int, default=8)
    p.add_argument("--head-dim", type=int, default=128)
    p.add_argument("--state", type=int, default=128)
    p = sub.add_parser("recall", help=COMMANDS["recall"][1])
    p.add_argument("--dim", type=int, default=32)
    p = sub.add_parser("zero", help=COMMANDS["zero"][1])
    p.add_argument("--params", type=float, default=70)
    p.add_argument("--gpus", type=int, default=64)
    sub.add_parser("collectives", help=COMMANDS["collectives"][1])
    sub.add_parser("tp", help=COMMANDS["tp"][1])
    p = sub.add_parser("bubble", help=COMMANDS["bubble"][1])
    p.add_argument("--pp", type=int, default=4)
    p.add_argument("--micro", type=int, default=8)
    p = sub.add_parser("blend", help=COMMANDS["blend"][1])
    p.add_argument("--budget", type=float, default=1000)
    sub.add_parser("rlp", help=COMMANDS["rlp"][1])
    p = sub.add_parser("reversal", help=COMMANDS["reversal"][1])
    p.add_argument("--facts", type=int, default=200)
    p = sub.add_parser("tournament", help=COMMANDS["tournament"][1])
    p.add_argument("--hypotheses", type=int, default=12)
    p.add_argument("--matches", type=int, default=300)
    p.add_argument("--noise", type=float, default=0.25)
    p.add_argument("--evolve", type=int, default=0)
    p = sub.add_parser("patchify", help=COMMANDS["patchify"][1])
    p.add_argument("--image", type=int, default=224)
    p.add_argument("--patch", type=int, default=16)
    p.add_argument("--fps", type=int, default=2)
    p.add_argument("--seconds", type=int, default=60)
    sub.add_parser("vq", help=COMMANDS["vq"][1])
    p = sub.add_parser("bench", help=COMMANDS["bench"][1])
    p.add_argument("--requests", type=int, default=32)
    p.add_argument("--out", type=int, default=256)
    p = sub.add_parser("spec", help=COMMANDS["spec"][1])
    p.add_argument("--draft", type=int, default=4)
    p = sub.add_parser("replicas", help=COMMANDS["replicas"][1])
    p.add_argument("--avg-qps", type=float, default=20)
    p.add_argument("--peak-ratio", type=float, default=5)
    p.add_argument("--per-replica", type=float, default=4)
    args = ap.parse_args()
    if args.cmd in (None, "list"):
        print(f"{'강연':<6}{'명령':<13}설명")
        for name, (lesson, h, _) in COMMANDS.items():
            print(f"{lesson:<6}{name:<13}{h}")
        return
    COMMANDS[args.cmd][2](args)


if __name__ == "__main__":
    main()
