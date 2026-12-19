#!/usr/bin/env python3
"""CME295 강의 LAB. 표준 라이브러리만 사용(설치 불필요, CPU 1초 이내).
사용: python3 cme.py <명령> [옵션]   명령 목록: python3 cme.py list
"""
import argparse, math, random, re, collections, itertools, sys

def softmax(xs, T=1.0):
    m = max(x / T for x in xs)
    e = [math.exp(x / T - m) for x in xs]
    s = sum(e)
    return [v / s for v in e]

def dot(a, b): return sum(x * y for x, y in zip(a, b))
def fmt(v, n=3): return "[" + ", ".join(f"{x:.{n}f}" for x in v) + "]"

# ---------- 1강 ----------
def cmd_bpe(a):
    corpus = a.text.split()
    words = collections.Counter(tuple(w) + ("</w>",) for w in corpus)
    print(f"말뭉치 단어 {len(corpus)}개, 시작 어휘 = 글자 {len({c for w in words for c in w})}개")
    for step in range(1, a.merges + 1):
        pairs = collections.Counter()
        for w, n in words.items():
            for p in zip(w, w[1:]): pairs[p] += n
        if not pairs: break
        best, cnt = pairs.most_common(1)[0]
        new = {}
        for w, n in words.items():
            out, i = [], 0
            while i < len(w):
                if i + 1 < len(w) and (w[i], w[i + 1]) == best:
                    out.append(w[i] + w[i + 1]); i += 2
                else:
                    out.append(w[i]); i += 1
            new[tuple(out)] = n
        words = new
        print(f"병합 {step:2d}: {best[0]!r} + {best[1]!r} -> {best[0]+best[1]!r} (등장 {cnt}회)")
    toks = [t for w in corpus for t in next(k for k in words if ''.join(k).replace('</w>','') == w)]
    print(f"결과 토큰 수 {len(toks)} (글자 단위였다면 {sum(len(w)+1 for w in corpus)})")
    print("예:", " | ".join(" ".join(k) for k in list(words)[:4]))

def cmd_attention(a):
    toks = ["A", "cute", "teddy", "bear", "reads"]
    random.seed(a.seed)
    d = 4
    X = [[random.gauss(0, 1) for _ in range(d)] for _ in toks]
    W = lambda: [[random.gauss(0, 1) / math.sqrt(d) for _ in range(d)] for _ in range(d)]
    Wq, Wk, Wv = W(), W(), W()
    mm = lambda x, M: [sum(x[i] * M[i][j] for i in range(d)) for j in range(d)]
    Q = [mm(x, Wq) for x in X]; K = [mm(x, Wk) for x in X]; V = [mm(x, Wv) for x in X]
    print(f"토큰 {len(toks)}개, d_k={d}, causal={a.causal}")
    print("가중치 행렬 softmax(QK^T/sqrt(d_k)) (행=Query, 열=Key)")
    print("        " + " ".join(f"{t:>6}" for t in toks))
    for i, t in enumerate(toks):
        s = [dot(Q[i], K[j]) / math.sqrt(d) if (not a.causal or j <= i) else -1e9 for j in range(len(toks))]
        w = softmax(s)
        print(f"{t:>7} " + " ".join(f"{x:6.3f}" for x in w) + f"   합={sum(w):.3f}")
    print("각 행의 합은 1. causal이면 대각선 위쪽(미래 토큰)은 0")

def cmd_sincos(a):
    d = 16
    pe = lambda m: [f(m / 10000 ** (2 * (i // 2) / d)) for i, f in zip(range(d), itertools.cycle([math.sin, math.cos]))]
    base = pe(a.pos)
    print(f"위치 {a.pos}와 다른 위치의 sin/cos 임베딩 내적 (d={d})")
    for n in [a.pos, a.pos + 1, a.pos + 2, a.pos + 5, a.pos + 10, a.pos + 30]:
        print(f"  위치 {n:3d}: {dot(base, pe(n)):6.3f}")
    print("같은 위치에서 최대(d/2=8), 멀어질수록 대체로 작아짐")

# ---------- 2강 ----------
def rot(v, m, theta=0.5):
    out = []
    for i in range(0, len(v), 2):
        ang = m * theta / (10 ** (i / len(v)))
        c, s = math.cos(ang), math.sin(ang)
        out += [v[i] * c - v[i + 1] * s, v[i] * s + v[i + 1] * c]
    return out

def cmd_rope(a):
    q, k = [1.0, 0.2, -0.5, 0.8], [0.9, -0.1, -0.4, 1.0]
    print("RoPE: q를 위치 m만큼, k를 위치 n만큼 회전한 뒤 내적")
    for m, n in [(3, 1), (10, 8), (102, 100), (5, 5), (50, 50), (1, 4)]:
        print(f"  m={m:3d} n={n:3d} m-n={m-n:3d}  q.k = {dot(rot(q, m), rot(k, n)):.6f}")
    print("m-n이 같으면 절대 위치가 달라도 내적이 같음 = 상대 위치만 반영")

def cmd_sample(a):
    words = ["day", "class", "evening", "teddy", "banana"]
    logits = [3.0, 2.2, 1.8, 0.5, -1.0]
    for T in a.temps:
        p = softmax(logits, T)
        print(f"T={T:<4} " + "  ".join(f"{w}={x:.3f}" for w, x in zip(words, p)))
    p = softmax(logits)
    order = sorted(range(len(p)), key=lambda i: -p[i])
    cum, keep = 0, []
    for i in order:
        keep.append(words[i]); cum += p[i]
        if cum >= a.top_p: break
    print(f"top-p={a.top_p}: 후보 {keep} (누적 {cum:.3f})   top-k=2: 후보 {[words[i] for i in order[:2]]}")

def cmd_moe(a):
    random.seed(a.seed)
    E, k, N = a.experts, a.k, a.tokens
    counts = [0] * E
    probsum = [0.0] * E
    for _ in range(N):
        logits = [random.gauss(0, 1) + (2.5 if a.collapse and e < 2 else 0) for e in range(E)]
        p = softmax(logits)
        top = sorted(range(E), key=lambda e: -p[e])[:k]
        for e in top: counts[e] += 1
        for e in range(E): probsum[e] += p[e]
    f = [c / (N * k) for c in counts]; P = [s / N for s in probsum]
    aux = E * sum(fi * pi for fi, pi in zip(f, P))
    print(f"전문가 {E}개, 토큰당 top-{k}, 토큰 {N}개, 붕괴 시뮬레이션={a.collapse}")
    for e in range(E):
        print(f"  전문가 {e}: 토큰 {counts[e]:4d}개 ({f[e]*100:5.1f}%) " + "#" * int(f[e] * 100 / 2))
    print(f"부하 균형 보조 손실 E*sum(f_i*P_i) = {aux:.3f}  (완전 균등이면 1.0, 쏠릴수록 커짐)")

def cmd_kvcache(a):
    L, h, dh, n, b = a.layers, a.heads, a.head_dim, a.seq, 2
    def size(kv_heads): return 2 * L * kv_heads * dh * n * b
    mha, gqa, mqa = size(h), size(a.groups), size(1)
    mla = L * a.latent * n * b
    print(f"층 {L}, 쿼리 헤드 {h}, 헤드 차원 {dh}, 시퀀스 {n}토큰, FP16 기준 요청 1건의 KV 캐시")
    for name, s in [("MHA", mha), (f"GQA(g={a.groups})", gqa), ("MQA", mqa), (f"MLA(잠재 {a.latent})", mla)]:
        print(f"  {name:14s} {s/2**30:7.2f} GiB  (MHA 대비 {s/mha*100:5.1f}%)")

# ---------- 3강 ----------
def cmd_loss(a):
    p = a.probs
    ce = -sum(math.log(x) for x in p) / len(p)
    print(f"정답 토큰 확률 {p}")
    print(f"교차 엔트로피 = -(1/T) sum log p = {ce:.4f} nats,  perplexity = exp(CE) = {math.exp(ce):.2f}")
    bpb = ce * len(p) / a.bytes / math.log(2)
    print(f"이 {len(p)}토큰이 {a.bytes}바이트라면 BPB = CE*T/B/ln2 = {bpb:.4f}")

def cmd_preference(a):
    sig = lambda x: 1 / (1 + math.exp(-x))
    print("보상 모델 (Bradley-Terry): P(이긴 답 > 진 답) = sigmoid(r_w - r_l), 손실 = -log sigmoid(r_w - r_l)")
    for rw, rl in [(2.0, -1.0), (0.5, 0.0), (0.0, 0.0), (-1.0, 1.0)]:
        print(f"  r_w={rw:5.1f} r_l={rl:5.1f}  P={sig(rw-rl):.3f}  손실={-math.log(sig(rw-rl)):.3f}")
    print(f"DPO: r = beta*log(pi/pi_ref), beta={a.beta}")
    for lw, lw0, ll, ll0 in [(-10, -12, -15, -13), (-12, -12, -13, -13), (-13, -12, -12, -13)]:
        z = a.beta * ((lw - lw0) - (ll - ll0))
        print(f"  log pi(y_w)={lw} (ref {lw0}), log pi(y_l)={ll} (ref {ll0})  ->  DPO 손실={-math.log(sig(z)):.3f}")
    print("이긴 답 확률을 기준보다 올리고 진 답 확률을 내릴수록 손실이 작아짐")

def cmd_lora(a):
    d, k, r = a.d, a.k, a.r
    full, lora = d * k, r * (d + k)
    print(f"행렬 {d}x{k}: 전체 미세조정 {full:,}개, LoRA(r={r}) B({d}x{r})+A({r}x{k}) = {lora:,}개 ({lora/full*100:.2f}%)")

def cmd_passk(a):
    n, c, k = a.n, a.c, a.k
    est = 1 - math.comb(n - c, k) / math.comb(n, k) if n - c >= k else 1.0
    naive = 1 - (1 - c / n) ** k
    random.seed(0)
    pool = [1] * c + [0] * (n - c)
    sim = sum(any(random.sample(pool, k)) for _ in range(20000)) / 20000
    print(f"n={n}개 생성, 정답 c={c}개, k={k}")
    print(f"  비편향 추정 1 - C(n-c,k)/C(n,k) = {est:.4f}")
    print(f"  비복원 추출 시뮬레이션        = {sim:.4f}")
    print(f"  (복원 가정 1-(1-c/n)^k         = {naive:.4f}  <- 강의에서 쓰지 않는 근사)")
    print(f"  pass@1 = c/n = {c/n:.3f}")

# ---------- 4강 ----------
def cmd_baseline(a):
    random.seed(a.seed)
    # 두 행동, 보상 101(좋음)/100(나쁨). 정책 경사 추정량의 분산을 비교
    p = 0.5
    def grads(b):
        g = []
        for _ in range(5000):
            act = random.random() < p
            r = 101 if act else 100
            dlogp = (1 - p) if act else -p   # d/dlogit log pi
            g.append((r - b) * dlogp)
        mu = sum(g) / len(g)
        return mu, sum((x - mu) ** 2 for x in g) / len(g)
    print("두 행동(보상 101 vs 100), 정책 50:50, 정책 경사 추정량 5000개 표본. 참값 = 0.25")
    for b in [0, 100.5]:
        mu, var = grads(b)
        print(f"  baseline={b:6.1f}  추정 평균={mu:7.3f}  분산={var:10.3f}")
    print("기준선이 없으면 분산이 커서 5000개 평균도 참값에서 크게 빗나감(부호까지 틀릴 수 있음)")
    print("기준선(평균 보상)을 빼면 기댓값은 그대로, 분산만 줄어듦 = 어드밴티지(r - baseline)를 쓰는 이유")

def cmd_clip(a):
    eps = a.eps
    print(f"PPO 클리핑 목적 min(rho*A, clip(rho,1-eps,1+eps)*A), eps={eps}")
    for A in [1.0, -1.0]:
        row = []
        for rho in [0.6, 0.8, 1.0, 1.2, 1.4]:
            row.append(f"rho={rho}:{min(rho*A, max(min(rho,1+eps),1-eps)*A):+.2f}")
        print(f"  A={A:+.0f}  " + "  ".join(row))
    print("A>0이면 rho>1+eps에서, A<0이면 rho<1-eps에서 값이 더 이상 안 변함 = 기울기 0")

def cmd_grpo(a):
    rewards = a.rewards
    lens = a.lengths
    mu = sum(rewards) / len(rewards)
    sd = (sum((r - mu) ** 2 for r in rewards) / len(rewards)) ** 0.5 or 1
    print(f"한 프롬프트의 응답 {len(rewards)}개: 보상 {rewards}, 길이 {lens}")
    print(f"그룹 평균 {mu:.2f}, 표준편차 {sd:.2f}")
    tot = sum(lens)
    print(f"{'응답':>4} {'보상':>4} {'길이':>4} {'A=(r-mu)/sd':>11} {'GRPO 토큰가중':>12} {'DAPO 토큰가중':>12} {'Dr.GRPO':>8}")
    for i, (r, L) in enumerate(zip(rewards, lens)):
        A = (r - mu) / sd
        print(f"{i:>4} {r:>4} {L:>4} {A:>11.3f} {A/L:>12.4f} {A/tot*len(rewards):>12.4f} {r-mu:>8.3f}")
    print("GRPO는 A/|o|: 같은 오답이라도 길면 토큰당 벌점이 작아짐 -> 길게 틀리는 쪽 선호(길이 편향)")

def cmd_kl(a):
    xs = [i / 10 for i in range(-60, 61)]
    def gauss(m, s): return [math.exp(-(x - m) ** 2 / (2 * s * s)) for x in xs]
    def norm(v): s = sum(v); return [max(x / s, 1e-12) for x in v]
    teacher = norm([u + w for u, w in zip(gauss(-3, 0.7), gauss(3, 0.7))])
    print("교사 = 봉우리 2개(-3, +3). 학생 = 봉우리 1개, 중심 위치를 바꿔 가며 KL 계산")
    print(f"{'학생 중심':>8} {'정 KL(T||S)':>12} {'역 KL(S||T)':>12}")
    for m in [-3, -1.5, 0, 1.5, 3]:
        s = norm(gauss(m, 1.2 if m == 0 else 0.7) if m != 0 else gauss(0, 3.2))
        fwd = sum(t * math.log(t / q) for t, q in zip(teacher, s))
        rev = sum(q * math.log(q / t) for t, q in zip(teacher, s))
        print(f"{m:>8} {fwd:>12.3f} {rev:>12.3f}")
    print("(중심 0은 넓게 퍼진 학생) 역 KL은 한 봉우리에 붙을 때 최소 = mode-seeking, 정 KL은 넓게 덮는 쪽을 선호")

# ---------- 5강 ----------
def cmd_online_softmax(a):
    random.seed(a.seed)
    s = [random.uniform(-3, 3) * a.scale for _ in range(6)]
    v = [random.uniform(-1, 1) for _ in range(6)]
    w = softmax(s)
    exact = sum(wi * vi for wi, vi in zip(w, v))
    m, n, d = -math.inf, 0.0, 0.0
    print(f"점수 s={fmt(s,2)}")
    for t, (si, vi) in enumerate(zip(s, v), 1):
        m_new = max(m, si)
        scale = math.exp(m - m_new) if m != -math.inf else 0.0
        n = n * scale + math.exp(si - m_new) * vi
        d = d * scale + math.exp(si - m_new)
        m = m_new
        print(f"  t={t}: 최댓값 m={m:7.3f}  분자 n={n:9.5f}  분모 d={d:9.5f}  중간결과 n/d={n/d:+.6f}")
    print(f"온라인 결과 n/d = {n/d:+.10f}")
    print(f"정확한 softmax(s)·v = {exact:+.10f}  (차이 {abs(n/d-exact):.1e})")
    try:
        naive = sum(math.exp(x) * vi for x, vi in zip(s, v)) / sum(math.exp(x) for x in s)
        print(f"최댓값을 빼지 않은 순진한 계산 = {naive:+.10f}")
    except OverflowError:
        print("최댓값을 빼지 않은 순진한 계산 = OverflowError (exp가 float 범위를 넘음)")

def cmd_roofline(a):
    peak, bw = a.tflops * 1e12, a.tbps * 1e12
    ridge = peak / bw
    print(f"GPU 가정: {a.tflops} TFLOPS, {a.tbps} TB/s -> ridge point = {ridge:.0f} FLOP/byte")
    P = a.params * 1e9
    for name, tokens in [("decode(토큰 1개)", 1), ("배치 decode(64)", 64), ("prefill(2048토큰)", 2048)]:
        flops = 2 * P * tokens
        bytes_ = 2 * P   # FP16 가중치를 한 번 읽음
        ai = flops / bytes_
        t = max(flops / peak, bytes_ / bw)
        bound = "메모리 병목" if ai < ridge else "연산 병목"
        print(f"  {name:18s} 산술 강도 {ai:7.0f}  -> {bound:6s}, 이론 최소 {t*1e3:7.2f} ms")
    print("decode는 가중치 전체를 읽고 토큰 하나만 계산하므로 메모리 병목")

def cmd_specdec(a):
    random.seed(a.seed)
    V = ["bear", "cat", "dog", "toy"]
    T = [0.5, 0.2, 0.2, 0.1]   # 타깃
    D = [0.3, 0.4, 0.1, 0.2]   # 드래프트
    resid = [max(0, t - d) for t, d in zip(T, D)]; rs = sum(resid); resid = [r / rs for r in resid]
    cnt = collections.Counter(); acc = 0
    for _ in range(a.n):
        x = random.choices(range(4), D)[0]
        if random.random() < min(1, T[x] / D[x]):
            cnt[x] += 1; acc += 1
        else:
            cnt[random.choices(range(4), resid)[0]] += 1
    print(f"드래프트 D={D}, 타깃 T={T}, 시행 {a.n}회, 수락률 {acc/a.n:.3f} (이론 sum min(D,T) = {sum(min(t,d) for t,d in zip(T,D)):.3f})")
    for i, w in enumerate(V):
        print(f"  {w:5s} 결과 빈도 {cnt[i]/a.n:.3f}   타깃 {T[i]:.3f}")
    print("거부 시 잔차 분포 max(0,T-D)에서 다시 뽑으면 최종 분포 = 타깃 분포")

# ---------- 6강 ----------
DOCS = ["Huggy likes to work downstairs.", "Where is Paris located?",
        "He was in a cuddly mood.", "Cuddly spends most days surrounded by books."]
def toks(s): return re.findall(r"[a-z]+", s.lower())
def cmd_rag(a):
    q = a.query
    N = len(DOCS); avg = sum(len(toks(d)) for d in DOCS) / N
    STOP = {"where", "is", "a", "to", "by", "he", "was", "in", "most", "the"}
    df = collections.Counter(t for d in DOCS for t in set(toks(d)))
    def bm25(d, k1=1.2, b=0.75):
        tf = collections.Counter(toks(d)); L = len(toks(d)); s = 0
        for t in toks(q):
            if t in tf and t not in STOP:
                idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * L / avg))
        return s
    # 의미 임베딩 흉내: 강의 예처럼 'cuddly~huggy', 'where~located'를 가깝게 둔 작은 사전
    syn = {"cuddly": "hug", "huggy": "hug", "hug": "hug", "where": "loc", "located": "loc", "downstairs": "loc"}
    def emb(s):
        c = collections.Counter(syn.get(t, t) for t in toks(s) if t not in {"is", "a", "to", "by", "he", "was", "in", "most"})
        return c
    def cos(c1, c2):
        num = sum(c1[k] * c2[k] for k in c1); den = math.sqrt(sum(v*v for v in c1.values()) * sum(v*v for v in c2.values()))
        return num / den if den else 0
    sem = [cos(emb(q), emb(d)) for d in DOCS]; kw = [bm25(d) for d in DOCS]
    rank = lambda sc: {i: r for r, i in enumerate(sorted(range(N), key=lambda i: -sc[i]), 1)}
    rs, rk = rank(sem), rank(kw)
    rrf = [1 / (60 + rs[i]) + 1 / (60 + rk[i]) for i in range(N)]
    print(f"질문: {q!r}")
    print(f"{'문서':44s} {'의미':>6} {'BM25':>6} {'RRF':>7}")
    for i in sorted(range(N), key=lambda i: -rrf[i]):
        print(f"{DOCS[i]:44s} {sem[i]:6.3f} {kw[i]:6.3f} {rrf[i]:7.4f}")
    relevant = {3}   # 답이 들어 있는 문서: "Cuddly spends most days surrounded by books."
    for name, sc in [("의미만", sem), ("BM25만", kw), ("하이브리드", rrf)]:
        o = sorted(range(N), key=lambda i: -sc[i])
        dcg = sum((1 if o[r] in relevant else 0) / math.log2(r + 2) for r in range(2))
        rec = len(relevant & set(o[:2])) / len(relevant)
        print(f"  {name:6s} top-2={[o[0], o[1]]}  Recall@2={rec:.1f}  NDCG@2={dcg:.3f}")
    print("의미 검색은 'Huggy'(cuddly와 비슷한 뜻)와 'where' 질문을 끌어오고, BM25는 단어 Cuddly가 있는 문서를 찾음")

# ---------- 7강 ----------
def cmd_kappa(a):
    random.seed(a.seed)
    pairs = []
    for _ in range(a.n):
        truth = random.random() < 0.7
        A = truth if random.random() < a.skill else random.random() < 0.7
        B = truth if random.random() < a.skill else random.random() < 0.7
        pairs.append((A, B))
    po = sum(x == y for x, y in pairs) / a.n
    pa = sum(x for x, _ in pairs) / a.n; pb = sum(y for _, y in pairs) / a.n
    pe = pa * pb + (1 - pa) * (1 - pb)
    print(f"평가자 2명, 항목 {a.n}개, 실력(정답을 볼 확률)={a.skill}")
    print(f"  관측 일치율 Po={po:.3f}, 우연 기대 일치율 Pe={pe:.3f}, Cohen's kappa=(Po-Pe)/(1-Pe)={(po-pe)/(1-pe):.3f}")

# ---------- 8강 ----------
def cmd_diffusion(a):
    random.seed(a.seed)
    x0 = "A cute teddy bear is reading a short poem tonight".split()
    L = len(x0)
    print("정방향(마스킹): 선형 스케줄, 시각 t에서 각 토큰이 가려질 확률 = t, 한 번 가려지면 계속 가려짐")
    u = [random.random() for _ in x0]   # 각 토큰이 가려지는 시각
    for t in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
        print(f"  t={t:.1f}: " + " ".join("[M]" if u[i] < t else w for i, w in enumerate(x0)))
    print(f"역방향(생성): 전부 [M]에서 시작, {a.steps}단계, 단계마다 일부만 확정(commit)")
    cur = ["[M]"] * L
    for s in range(a.steps, 0, -1):
        t, t_prev = s / a.steps, (s - 1) / a.steps
        r = (t - t_prev) / t   # 가려진 토큰이 이번 단계에 드러날 확률 = (alpha_{t-1}-alpha_t)/(1-alpha_t)
        for i in range(L):
            if cur[i] == "[M]" and random.random() < r:
                cur[i] = x0[i] if random.random() < a.acc else random.choice(["bears", "is", "the", "book"])
        print(f"  단계 {a.steps-s+1}: " + " ".join(cur))
    print("(모델 대신 '정답을 확률 acc로 맞히는 가상 모델'을 사용. acc<1이면 틀린 토큰이 섞임 -> 리마스킹 필요)")

def cmd_parallel(a):
    random.seed(a.seed)
    joint = {("bears", "are"): 0.5, ("bear", "is"): 0.5}
    m1 = collections.Counter(); m2 = collections.Counter()
    for (x, y), p in joint.items(): m1[x] += p; m2[y] += p
    out = collections.Counter()
    for _ in range(a.n):
        x = random.choices(list(m1), list(m1.values()))[0]
        y = random.choices(list(m2), list(m2.values()))[0]
        out[(x, y)] += 1
    print('"The teddy ___ ___ reading": 두 자리를 각자의 주변분포에서 독립으로 뽑으면')
    for k, v in out.most_common():
        ok = "문법 OK" if k in joint else "문법 오류"
        print(f"  The teddy {k[0]} {k[1]} reading   {v/a.n:.3f}  {ok}")
    print("약 50%가 'bears is'·'bear are' -> 병렬 디코딩의 일관성 문제, 리마스킹으로 다시 예측")

CMDS = {
    "bpe": (cmd_bpe, "1강 BPE 병합 과정", [("--text", dict(default="low lower lowest newer newest wider widest low low")), ("--merges", dict(type=int, default=8))]),
    "attention": (cmd_attention, "1강 셀프 어텐션 가중치", [("--causal", dict(action="store_true")), ("--seed", dict(type=int, default=0))]),
    "sincos": (cmd_sincos, "1강 sin/cos 위치 임베딩 유사도", [("--pos", dict(type=int, default=10))]),
    "rope": (cmd_rope, "2강 RoPE 상대 위치", []),
    "sample": (cmd_sample, "2강 온도·top-k·top-p", [("--temps", dict(type=float, nargs="+", default=[0.2, 1.0, 2.0])), ("--top-p", dict(type=float, default=0.9))]),
    "moe": (cmd_moe, "2강 MoE 라우팅·붕괴", [("--experts", dict(type=int, default=8)), ("--k", dict(type=int, default=2)), ("--tokens", dict(type=int, default=1000)), ("--collapse", dict(action="store_true")), ("--seed", dict(type=int, default=0))]),
    "kvcache": (cmd_kvcache, "2·5강 KV 캐시 크기 MHA/GQA/MQA/MLA", [("--layers", dict(type=int, default=32)), ("--heads", dict(type=int, default=32)), ("--head-dim", dict(type=int, default=128)), ("--seq", dict(type=int, default=32768)), ("--groups", dict(type=int, default=8)), ("--latent", dict(type=int, default=576))]),
    "loss": (cmd_loss, "3강 교차 엔트로피·BPB", [("--probs", dict(type=float, nargs="+", default=[0.9, 0.5, 0.2, 0.7])), ("--bytes", dict(type=int, default=14))]),
    "preference": (cmd_preference, "3강 Bradley-Terry·DPO", [("--beta", dict(type=float, default=0.1))]),
    "lora": (cmd_lora, "3강 LoRA 파라미터 수", [("--d", dict(type=int, default=4096)), ("--k", dict(type=int, default=4096)), ("--r", dict(type=int, default=16))]),
    "baseline": (cmd_baseline, "4강 기준선과 기울기 분산", [("--seed", dict(type=int, default=0))]),
    "clip": (cmd_clip, "4강 PPO 클리핑", [("--eps", dict(type=float, default=0.2))]),
    "grpo": (cmd_grpo, "4강 GRPO 어드밴티지·길이 편향", [("--rewards", dict(type=float, nargs="+", default=[1, 0, 0, 1])), ("--lengths", dict(type=int, nargs="+", default=[120, 40, 400, 200]))]),
    "kl": (cmd_kl, "4강 정 KL vs 역 KL", []),
    "online-softmax": (cmd_online_softmax, "5강 FlashAttention의 온라인 softmax", [("--seed", dict(type=int, default=1)), ("--scale", dict(type=float, default=1.0))]),
    "roofline": (cmd_roofline, "5강 루프라인", [("--tflops", dict(type=float, default=989)), ("--tbps", dict(type=float, default=4.8)), ("--params", dict(type=float, default=8))]),
    "specdec": (cmd_specdec, "5강 추측 디코딩 분포 검증", [("--n", dict(type=int, default=100000)), ("--seed", dict(type=int, default=0))]),
    "rag": (cmd_rag, "6강 의미·BM25·하이브리드 검색과 NDCG", [("--query", dict(default="Where is Cuddly?"))]),
    "passk": (cmd_passk, "7강 pass@k 추정", [("--n", dict(type=int, default=20)), ("--c", dict(type=int, default=3)), ("--k", dict(type=int, default=5))]),
    "kappa": (cmd_kappa, "7강 Cohen's kappa", [("--n", dict(type=int, default=500)), ("--skill", dict(type=float, default=0.8)), ("--seed", dict(type=int, default=0))]),
    "diffusion": (cmd_diffusion, "8강 마스크드 디퓨전 정방향·역방향", [("--steps", dict(type=int, default=5)), ("--acc", dict(type=float, default=1.0)), ("--seed", dict(type=int, default=3))]),
    "parallel": (cmd_parallel, "8강 병렬 디코딩 불일치", [("--n", dict(type=int, default=10000)), ("--seed", dict(type=int, default=0))]),
}

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("list", "-h", "--help"):
        for k, (_, h, _) in CMDS.items(): print(f"  {k:15s} {h}")
        return
    name = sys.argv[1]
    if name not in CMDS: sys.exit(f"알 수 없는 명령: {name} (python3 cme.py list)")
    fn, h, opts = CMDS[name]
    p = argparse.ArgumentParser(prog=f"cme.py {name}", description=h)
    for flag, kw in opts: p.add_argument(flag, **kw)
    fn(p.parse_args(sys.argv[2:]))

if __name__ == "__main__":
    main()
