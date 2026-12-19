#!/usr/bin/env python3
"""15-721 OLAP 내부 구조 코스의 축소판 실험 모음 (표준 라이브러리만 사용).

강의에서 DuckDB·ClickHouse로 "결과"를 보고, 여기서는 그 안에서 일어나는 일을 수십 줄짜리
파이썬으로 직접 돌려 봅니다. 숫자는 파이썬이라 느리지만 "비율"과 "경향"은 강의 내용과 같습니다.

  python3 olap.py <명령> [옵션]      명령 목록: python3 olap.py --help
"""
import argparse
import bisect
import hashlib
import math
import random
import time
from collections import Counter, defaultdict


def timed(fn, *a):
    t = time.perf_counter()
    r = fn(*a)
    return r, time.perf_counter() - t


# ---------------------------------------------------------------- 03강: 처리 모델
def cmd_models(args):
    """SELECT sum(price) FROM t WHERE qty > 2 를 세 가지 처리 모델로 실행."""
    n = args.rows
    rnd = random.Random(1)
    qty = [rnd.randint(1, 5) for _ in range(n)]
    price = [rnd.randint(1, 1000) for _ in range(n)]
    calls = Counter()

    # 1) Iterator(Volcano): next()가 튜플 하나를 돌려줌
    class Scan:
        def __init__(self):
            self.i = 0
        def next(self):
            calls["iterator"] += 1
            if self.i >= n:
                return None
            self.i += 1
            return (qty[self.i - 1], price[self.i - 1])

    class Filter:
        def __init__(self, child):
            self.child = child
        def next(self):
            while True:
                calls["iterator"] += 1
                t = self.child.next()
                if t is None or t[0] > 2:
                    return t

    def iterator():
        op, s = Filter(Scan()), 0
        while (t := op.next()) is not None:
            s += t[1]
        return s

    # 2) Materialization: 연산자가 결과 전체를 한 번에 만들어 넘김
    def materialize():
        calls["materialize"] += 2
        rows = list(zip(qty, price))                 # scan 결과 전체
        kept = [r for r in rows if r[0] > 2]         # filter 결과 전체
        return sum(r[1] for r in kept)

    # 3) Vectorized: next()가 vector(기본 2048행)를 돌려줌, filter는 selection vector만 만듦
    def vectorized():
        s, v = 0, args.vector
        for start in range(0, n, v):
            calls["vectorized"] += 2
            q, p = qty[start:start + v], price[start:start + v]
            sel = [i for i, x in enumerate(q) if x > 2]          # selection vector(위치 목록)
            s += sum(p[i] for i in sel)
        return s

    print(f"{n:,}행, vector 크기 {args.vector}")
    print(f"{'모델':<14}{'결과':>14}{'시간(초)':>10}{'연산자 호출':>14}{'중간 결과 최대 행':>18}")
    for name, fn, peak in (("iterator", iterator, 1), ("materialize", materialize, n),
                           ("vectorized", vectorized, args.vector)):
        r, sec = timed(fn)
        print(f"{name:<14}{r:>14,}{sec:>10.3f}{calls[name]:>14,}{peak:>18,}")
    print("→ iterator는 행마다 함수 호출, materialize는 중간 결과가 테이블 전체, vectorized는 둘 다 작음")


# ---------------------------------------------------------------- 02강: 인코딩
def bits(v):
    return max(1, int(v).bit_length())


def encodings(col):
    n = len(col)
    plain = 8 * n                                            # int64 그대로
    distinct = sorted(set(col))
    dict_bytes = 8 * len(distinct) + math.ceil(n * bits(len(distinct) - 1) / 8)
    runs, prev = 0, object()
    for x in col:
        if x != prev:
            runs, prev = runs + 1, x
    rle = runs * (8 + 4)                                     # (값, 반복 수)
    lo, hi = min(col), max(col)
    bitpack = math.ceil(n * bits(hi) / 8) if lo >= 0 else plain
    frame = 8 + math.ceil(n * bits(hi - lo) / 8)             # FOR: 기준값 + (x-기준값)을 비트 패킹
    deltas = [b - a for a, b in zip(col, col[1:])]
    if deltas and min(deltas) >= 0:
        delta = 8 + math.ceil(len(deltas) * bits(max(deltas)) / 8)
    else:
        span = (max(deltas) - min(deltas)) if deltas else 0
        delta = 16 + math.ceil(len(deltas) * bits(span) / 8)
    return {"plain": plain, "dictionary": dict_bytes, "rle": rle, "bitpack": bitpack,
            "for": frame, "delta": delta}, len(distinct), runs


def cmd_encode(args):
    rnd = random.Random(7)
    n = args.rows
    datasets = {
        "sorted_dates": [19723 + i * 731 // n for i in range(n)],       # 날짜 순 정렬(sales.sale_date)
        "low_card": [rnd.choice([0, 0, 0, 0, 0, 0, 0, 0, 1, 2]) for _ in range(n)],  # status 같은 열
        "ids": list(range(10_000_000, 10_000_000 + n)),                 # 자동 증가 키
        "random": [rnd.randint(0, 99_999) for _ in range(n)],           # price*100 같은 값
    }
    pick = [args.data] if args.data != "all" else list(datasets)
    for name in pick:
        col = datasets[name]
        sizes, nd, runs = encodings(col)
        best = min(sizes, key=sizes.get)
        print(f"\n[{name}] {n:,}행, 고유값 {nd:,}, run {runs:,}")
        for k, v in sizes.items():
            mark = "  ← 가장 작음" if k == best else ""
            print(f"  {k:<11}{v:>12,} 바이트  ({v / sizes['plain']:6.1%}){mark}")


def cmd_shred(args):
    """Dremel 방식 record shredding: 경로별 컬럼 + repetition/definition level."""
    docs = [
        {"id": 1, "tags": ["db", "olap"], "owner": {"name": "kim"}},
        {"id": 2, "tags": [], "owner": None},
        {"id": 3, "tags": ["simd"], "owner": {"name": None}},
    ]
    cols = defaultdict(list)
    for d in docs:
        cols["id"].append((d["id"], 0, 0))
        # tags: repeated (최대 rep 1, def 1)
        if d["tags"]:
            for i, t in enumerate(d["tags"]):
                cols["tags"].append((t, 0 if i == 0 else 1, 1))
        else:
            cols["tags"].append((None, 0, 0))
        # owner.name: optional.optional (최대 def 2)
        o = d["owner"]
        if o is None:
            cols["owner.name"].append((None, 0, 0))
        elif o["name"] is None:
            cols["owner.name"].append((None, 0, 1))
        else:
            cols["owner.name"].append((o["name"], 0, 2))
    for path, vals in cols.items():
        print(f"\n컬럼 {path}")
        print(f"  {'value':<8}{'r':>3}{'d':>3}")
        for v, r, d in vals:
            print(f"  {str(v):<8}{r:>3}{d:>3}")
    print("\nr=0: 새 레코드 시작, r=1: 같은 레코드 안에서 tags 반복 / d: 경로가 몇 단계까지 실제로 있었나")


def cmd_bitslice(args):
    """bit-sliced 저장에서 SUM = Σ popcount(slice_i) × 2^i."""
    rnd = random.Random(3)
    vals = [rnd.randint(0, 2 ** args.width - 1) for _ in range(args.rows)]
    slices = []
    for b in range(args.width):                  # 비트 위치 b의 값만 모은 비트맵(정수 하나로 표현)
        bm = 0
        for i, v in enumerate(vals):
            if v >> b & 1:
                bm |= 1 << i
        slices.append(bm)
    s_slice = sum(bin(bm).count("1") << b for b, bm in enumerate(slices))
    print(f"{args.rows:,}개 값, {args.width}비트: 일반 합 {sum(vals):,} / bit-slice 합 {s_slice:,}")
    # WHERE v < c 도 슬라이스만으로: 상위 비트부터 비교
    c = 2 ** (args.width - 1)
    eq, lt = (1 << args.rows) - 1, 0
    for b in reversed(range(args.width)):
        cb = c >> b & 1
        if cb:
            lt |= eq & ~slices[b]
            eq &= slices[b]
        else:
            eq &= ~slices[b]
    lt &= (1 << args.rows) - 1
    print(f"v < {c} 인 값: 비트 연산 {bin(lt).count('1'):,}개 / 직접 셈 {sum(v < c for v in vals):,}개")


# ---------------------------------------------------------------- 05강: 코드 생성
def cmd_codegen(args):
    """WHERE (qty * price > 1000) AND (status = 'paid') 를 트리 해석 vs 생성 코드로."""
    rnd = random.Random(5)
    rows = [{"qty": rnd.randint(1, 5), "price": rnd.randint(1, 1000),
             "status": rnd.choice(["paid"] * 19 + ["refund"])} for _ in range(args.rows)]
    tree = ("and", (">", ("*", ("col", "qty"), ("col", "price")), ("const", 1000)),
                   ("=", ("col", "status"), ("const", "paid")))

    def ev(node, row):                                # 해석기: 노드마다 분기·재귀 호출
        op = node[0]
        if op == "col":
            return row[node[1]]
        if op == "const":
            return node[1]
        if op == "and":
            return ev(node[1], row) and ev(node[2], row)
        a, b = ev(node[1], row), ev(node[2], row)
        return {"*": lambda: a * b, ">": lambda: a > b, "=": lambda: a == b}[op]()

    def gen(node):                                    # 코드 생성: 트리를 파이썬 소스로 한 번만 변환
        op = node[0]
        if op == "col":
            return f"r[{node[1]!r}]"
        if op == "const":
            return repr(node[1])
        sym = {"and": "and", "*": "*", ">": ">", "=": "=="}[op]
        return f"({gen(node[1])} {sym} {gen(node[2])})"

    src = f"lambda rows: sum(1 for r in rows if {gen(tree)})"
    t0 = time.perf_counter()
    fn = eval(compile(src, "<generated>", "eval"))
    ct = time.perf_counter() - t0
    a, ta = timed(lambda: sum(1 for r in rows if ev(tree, r)))
    b, tb = timed(fn, rows)
    print("생성된 코드:", src)
    print(f"트리 해석   {a:>8,}행 일치  {ta:.3f}초")
    print(f"생성 코드   {b:>8,}행 일치  {tb:.3f}초  (+ 컴파일 {ct * 1000:.2f}ms)  → {ta / tb:.1f}배")


# ---------------------------------------------------------------- 06강: 스케줄링
def cmd_morsel(args):
    """정적 분할 vs morsel 단위 pull. 일부 구간이 느린(skew) 데이터에서 끝나는 시간 비교."""
    rnd = random.Random(11)
    n, w = args.rows, args.workers
    cost = [1.0] * n
    hot = rnd.randrange(n - n // 10)
    for i in range(hot, hot + n // 10):           # 10% 구간이 10배 느림(예: 긴 문자열, 많이 걸리는 필터)
        cost[i] = 10.0
    # 정적 분할: 워커마다 n/w 행씩 미리 배정
    chunk = n // w
    static = [sum(cost[k * chunk:(k + 1) * chunk]) for k in range(w)]
    # morsel: 전역 큐에서 morsel을 하나씩 가져감(가장 먼저 끝난 워커가 다음 것을 가져감)
    finish = [0.0] * w
    m = args.morsel
    for start in range(0, n, m):
        k = finish.index(min(finish))
        finish[k] += sum(cost[start:start + m])
    print(f"{n:,}행, 워커 {w}개, 느린 구간 10%(10배), morsel {m:,}행")
    print(f"정적 분할   워커별 일: {[round(x) for x in static]} → 끝나는 시간 {max(static):,.0f}")
    print(f"morsel pull 워커별 일: {[round(x) for x in finish]} → 끝나는 시간 {max(finish):,.0f}")
    print(f"이상적(총합/워커) {sum(cost) / w:,.0f}")


# ---------------------------------------------------------------- 07강: 해시 조인
def h64(x, seed=0):
    return int.from_bytes(hashlib.blake2b(f"{seed}:{x}".encode(), digest_size=8).digest(), "little")


def cmd_hashtable(args):
    rnd = random.Random(2)
    size = 1 << 14
    for lf in (0.5, 0.7, 0.9):
        keys = rnd.sample(range(10 ** 9), int(size * lf))
        hs = [h64(k) % size for k in keys]
        # linear probing
        slots = [None] * size
        lin = []
        for k, h in zip(keys, hs):
            d = 0
            while slots[(h + d) % size] is not None:
                d += 1
            slots[(h + d) % size] = k
            lin.append(d)
        # Robin Hood: 더 멀리서 온 키가 자리를 차지
        slots = [None] * size
        for k, h in zip(keys, hs):
            cur, dist, pos = (k, h), 0, h
            while True:
                s = slots[pos % size]
                if s is None:
                    slots[pos % size] = (cur, dist)
                    break
                (ok, oh), od = s
                if od < dist:                     # 지금 키가 더 가난(멀리 옴)하면 빼앗기
                    slots[pos % size] = (cur, dist)
                    cur, dist = (ok, oh), od
                pos += 1
                dist += 1
        rh = [s[1] for s in slots if s]
        # chaining: 버킷 리스트 길이
        buckets = Counter(hs)
        chain = [buckets[h] for h in hs]
        print(f"채움 비율 {lf:.0%}: 키 {len(keys):,}개")
        print(f"  linear probing  평균 거리 {sum(lin) / len(lin):5.2f}  최대 {max(lin):3d}")
        print(f"  robin hood      평균 거리 {sum(rh) / len(rh):5.2f}  최대 {max(rh):3d}")
        print(f"  chaining        평균 체인 {sum(chain) / len(chain):5.2f}  최대 {max(chain):3d}")


def cmd_radix(args):
    """radix 파티셔닝: 1) 히스토그램 2) prefix sum 3) 각 스레드가 자기 위치에 한 번만 쓰기."""
    rnd = random.Random(4)
    p_bits, threads = args.bits, 4
    parts = 1 << p_bits
    keys = [rnd.randrange(10 ** 9) for _ in range(args.rows)]
    chunks = [keys[i::threads] for i in range(threads)]
    hist = [[0] * parts for _ in range(threads)]
    for t, ch in enumerate(chunks):                        # 1단계: 스레드별 히스토그램
        for k in ch:
            hist[t][h64(k) & (parts - 1)] += 1
    offset, pos = 0, [[0] * parts for _ in range(threads)]
    for p in range(parts):                                 # 2단계: (파티션, 스레드) 순 prefix sum
        for t in range(threads):
            pos[t][p] = offset
            offset += hist[t][p]
    out = [None] * len(keys)
    for t, ch in enumerate(chunks):                        # 3단계: 정해진 자리에 바로 기록(래치 없음)
        for k in ch:
            p = h64(k) & (parts - 1)
            out[pos[t][p]] = k
            pos[t][p] += 1
    sizes = [sum(hist[t][p] for t in range(threads)) for p in range(parts)]
    ok = all(h64(k) & (parts - 1) == p for p in range(parts)
             for k in out[sum(sizes[:p]):sum(sizes[:p + 1])])
    print(f"{args.rows:,}개 키 → {parts}개 파티션(하위 {p_bits}비트), 스레드 {threads}개")
    print(f"파티션 크기 최소 {min(sizes):,} / 최대 {max(sizes):,} / 평균 {len(keys) // parts:,}")
    print(f"출력 배열이 파티션 순서로 정확히 채워졌나: {ok}")


# ---------------------------------------------------------------- 08강: WCOJ
def load_edges(path):
    edges = set()
    with open(path, encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            a, b = line.strip().split(",")
            edges.add((int(a), int(b)))
    return edges


def cmd_wcoj(args):
    """삼각형 R(a,b)⋈S(b,c)⋈T(a,c), a<b<c. 이진 조인 중간 결과 vs 속성 순서(generic join)."""
    if args.csv:
        edges = load_edges(args.csv)
    else:  # CSV가 없으면 정점 400개, 무작위 간선 약 6,000개 그래프
        rnd = random.Random(7)
        pairs = ((rnd.randrange(400), rnd.randrange(400)) for _ in range(6000))
        edges = {(min(a, b), max(a, b)) for a, b in pairs if a != b}
    nbr = defaultdict(set)
    for a, b in edges:
        nbr[a].add(b)
    # 이진 조인: (R ⋈ S on b) 먼저 → 중간 결과 → T와 대조
    t0 = time.perf_counter()
    inter = [(a, b, c) for a, b in edges for c in nbr.get(b, ())]
    tri1 = sum((a, c) in edges for a, b, c in inter)
    t1 = time.perf_counter() - t0
    # generic join: a를 고르고, b 후보 = N(a), c 후보 = N(a) ∩ N(b)  (교집합만 만들고 쌍은 안 만듦)
    t0 = time.perf_counter()
    tri2, touched = 0, 0
    for a, na in nbr.items():
        for b in na:
            common = na & nbr.get(b, set())
            touched += len(common)
            tri2 += len(common)
    t2 = time.perf_counter() - t0
    print(f"간선 {len(edges):,}개")
    print(f"이진 조인     중간 결과 {len(inter):>12,}행 → 삼각형 {tri1:,}  ({t1:.3f}초)")
    print(f"generic join  만든 튜플 {touched:>12,}개 → 삼각형 {tri2:,}  ({t2:.3f}초)")


def cmd_amdahl(args):
    p, s = args.fraction, args.speedup
    total = 1 / ((1 - p) + p / s)
    print(f"전체의 {p:.0%}를 {s}배 빠르게 → 전체 {total:.2f}배 (한계: {1 / (1 - p):.2f}배)")


# ---------------------------------------------------------------- 10·11강: 옵티마이저
def cmd_joinorder(args):
    """System R식 동적 계획법(left-deep) vs 탐욕. 비용 = 중간 결과 행 수의 합(C_out)."""
    card = {"sales": 5_000_000, "stores": 200, "products": 10_000, "dates": 731, "promo": 50}
    sel = {frozenset(("sales", "stores")): 1 / 200, frozenset(("sales", "products")): 1 / 10_000,
           frozenset(("sales", "dates")): 1 / 731, frozenset(("sales", "promo")): 1 / 50,
           frozenset(("products", "promo")): 1 / 10}
    filt = {"stores": 0.1, "products": 0.05, "dates": 0.25, "promo": 0.5}   # 각 차원 테이블 WHERE 선택도
    rels = list(card)

    def rows(subset):
        r = 1.0
        for t in subset:
            r *= card[t] * filt.get(t, 1)
        for pair, s in sel.items():
            if pair <= subset:
                r *= s
        return r

    best = {frozenset([t]): (0.0, [t]) for t in rels}
    for size in range(2, len(rels) + 1):
        for subset in map(frozenset, combos(rels, size)):
            cands = []
            for t in subset:
                left = subset - {t}
                if left in best and any(frozenset((t, u)) in sel for u in left):  # 카테시안 곱 금지
                    c, order = best[left]
                    cands.append((c + rows(subset), order + [t]))
            if cands:
                best[subset] = min(cands)
    cost, order = best[frozenset(rels)]
    # 탐욕: 매번 결과가 가장 작아지는 테이블을 붙임
    cur = [min(rels, key=lambda t: card[t] * filt.get(t, 1))]
    gcost = 0.0
    while len(cur) < len(rels):
        nxt = min((t for t in rels if t not in cur and any(frozenset((t, u)) in sel for u in cur)),
                  key=lambda t: rows(frozenset(cur + [t])))
        cur.append(nxt)
        gcost += rows(frozenset(cur))
    print("DP(left-deep) 최적 순서:", " ⋈ ".join(order), f" 비용 {cost:,.0f}")
    print("탐욕 순서:            ", " ⋈ ".join(cur), f" 비용 {gcost:,.0f}")
    print(f"검사한 부분집합 수: {len(best)} (테이블 {len(rels)}개 → 최대 2^{len(rels)}-1)")


def combos(items, k):
    if k == 0:
        yield []
        return
    for i, x in enumerate(items):
        for rest in combos(items[i + 1:], k - 1):
            yield [x] + rest


def cmd_cardest(args):
    """독립 가정의 함정: city와 region은 상관(도시가 정해지면 지역이 정해짐)."""
    stores = [(i, i % 50, (i % 50) // 10) for i in range(1, 201)]
    n = len(stores)
    p_city = sum(1 for s in stores if s[1] == 7) / n
    p_region = sum(1 for s in stores if s[2] == 0) / n
    actual = sum(1 for s in stores if s[1] == 7 and s[2] == 0)
    est = n * p_city * p_region
    print(f"WHERE city=7 AND region=0: 추정(독립 가정) {est:.1f}행 / 실제 {actual}행 → {actual / est:.0f}배 과소추정")
    print("조인을 k번 거치며 이런 오차가 곱해지면 오차는 (배수)^k로 커집니다:")
    for k in range(1, 6):
        print(f"  조인 {k}개: {(actual / est) ** k:>10,.0f}배")


# ---------------------------------------------------------------- 12·13강: 클라우드 DW
def cmd_hashing(args):
    """파일→워커 배정: mod N vs consistent hashing vs rendezvous(HRW). 워커를 하나 늘리면 몇 개가 이동?"""
    files = [f"part-{i:05d}.parquet" for i in range(args.files)]
    w0 = [f"w{i}" for i in range(args.workers)]
    w1 = w0 + [f"w{args.workers}"]

    def mod(ws):
        return {f: ws[h64(f) % len(ws)] for f in files}

    def ring(ws, vnodes=100):
        pts = sorted((h64(f"{w}#{v}"), w) for w in ws for v in range(vnodes))
        keys = [p[0] for p in pts]
        return {f: pts[bisect.bisect(keys, h64(f)) % len(pts)][1] for f in files}

    def hrw(ws):
        return {f: max(ws, key=lambda w: h64(f"{f}|{w}")) for f in files}

    print(f"파일 {args.files:,}개, 워커 {args.workers} → {args.workers + 1}개")
    for name, fn in (("mod N", mod), ("consistent hashing", ring), ("rendezvous(HRW)", hrw)):
        a, b = fn(w0), fn(w1)
        moved = sum(a[f] != b[f] for f in files)
        load = Counter(b.values())
        print(f"  {name:<20} 이동 {moved:>6,}개 ({moved / len(files):5.1%})  "
              f"새 워커 몫 {load[w1[-1]]:,}  최대/최소 부하 {max(load.values())}/{min(load.values())}")
    print(f"  이상적인 이동 비율: 1/{args.workers + 1} = {1 / (args.workers + 1):.1%}")


def cmd_shuffle(args):
    """셔플 조인 vs 브로드캐스트 조인: 네트워크로 보내는 행 수."""
    big, small, n = args.big, args.small, args.nodes
    shuffle = big * (n - 1) / n + small * (n - 1) / n   # 두 테이블 모두 키로 재분배
    broadcast = small * (n - 1)                          # 작은 쪽을 모든 노드에 복사
    print(f"큰 테이블 {big:,}행, 작은 테이블 {small:,}행, 노드 {n}개")
    print(f"  shuffle join   전송 {shuffle:>14,.0f}행")
    print(f"  broadcast join 전송 {broadcast:>14,.0f}행  → {'broadcast' if broadcast < shuffle else 'shuffle'}가 유리")
    print(f"  손익분기: 작은 쪽이 약 {big / (n - 1):,.0f}행(= 큰 쪽 / (노드 수 - 1))보다 작으면 broadcast")


def cmd_compilecache(args):
    """Redshift식 컴파일 캐시: 쿼리 조각이 Zipf 분포로 반복될 때 로컬·전역 캐시 적중률."""
    rnd = random.Random(9)
    kinds = args.kinds
    weights = [1 / (i + 1) ** 1.1 for i in range(kinds)]
    local, glob, hits_l, hits_g, miss = set(), set(), 0, 0, 0
    for c in range(args.clusters):
        local = set()
        for _ in range(args.queries):
            frag = rnd.choices(range(kinds), weights)[0]
            if frag in local:
                hits_l += 1
            elif frag in glob:
                hits_g += 1
                local.add(frag)
            else:
                miss += 1
                local.add(frag)
                glob.add(frag)
    total = hits_l + hits_g + miss
    print(f"클러스터 {args.clusters}개 × 쿼리 조각 {args.queries:,}개, 조각 종류 {kinds:,}")
    print(f"  로컬 캐시 적중 {hits_l / total:6.2%}")
    print(f"  전역 캐시 적중 {hits_g / total:6.2%}  (로컬 미스 중 {hits_g / max(1, hits_g + miss):.1%})")
    print(f"  컴파일 필요   {miss / total:6.2%}  (예: 건당 2초면 총 {miss * 2:,}초)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help_, **opts):
        p = sp.add_parser(name, help=help_)
        for k, (typ, default) in opts.items():
            p.add_argument("--" + k, type=typ, default=default)
        p.set_defaults(fn=fn)

    add("models", cmd_models, "03강: iterator vs materialization vs vectorized", rows=(int, 300_000), vector=(int, 2048))
    add("encode", cmd_encode, "02강: plain·dictionary·RLE·bitpack·FOR·delta 크기", rows=(int, 100_000), data=(str, "all"))
    add("shred", cmd_shred, "02강: Dremel repetition/definition level")
    add("bitslice", cmd_bitslice, "02강: bit-slicing으로 SUM·비교", rows=(int, 10_000), width=(int, 12))
    add("codegen", cmd_codegen, "05강: 표현식 트리 해석 vs 코드 생성", rows=(int, 200_000))
    add("morsel", cmd_morsel, "06강: 정적 분할 vs morsel pull", rows=(int, 1_000_000), workers=(int, 4), morsel=(int, 10_000))
    add("hashtable", cmd_hashtable, "07강: linear probing·Robin Hood·chaining 거리")
    add("radix", cmd_radix, "07강: radix 파티셔닝 3단계", rows=(int, 200_000), bits=(int, 4))
    add("wcoj", cmd_wcoj, "08강: 삼각형 쿼리 이진 조인 vs generic join", csv=(str, ""))
    add("amdahl", cmd_amdahl, "08강: Amdahl의 법칙", fraction=(float, 0.6), speedup=(float, 2.0))
    add("joinorder", cmd_joinorder, "10강: 동적 계획법 vs 탐욕 조인 순서")
    add("cardest", cmd_cardest, "11강: 독립 가정 카디널리티 오차")
    add("hashing", cmd_hashing, "12·13강: mod N vs consistent vs rendezvous", files=(int, 10_000), workers=(int, 4))
    add("shuffle", cmd_shuffle, "12강: shuffle vs broadcast 전송량", big=(int, 5_000_000), small=(int, 10_000), nodes=(int, 8))
    add("compilecache", cmd_compilecache, "13강: 컴파일 캐시 적중률", clusters=(int, 50), queries=(int, 2_000), kinds=(int, 5_000))
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
