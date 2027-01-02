"""08~10강: 외부 정렬, 조인 비용, 실제 조인 알고리즘, 처리 모델."""
import collections
import math
import random
import time


def cmd_sort(args):
    """N 페이지, 버퍼 B 페이지 외부 병합 정렬: 패스 수 = 1 + ceil(log_{B-1}(ceil(N/B)))."""
    N, B = args.pages, args.buffers
    runs = math.ceil(N / B)
    print(f"N={N}페이지, B={B}버퍼")
    print(f"  패스 0: B페이지씩 읽어 정렬 -> 길이 {B}의 정렬 run {runs}개")
    p = 0
    while runs > 1:
        p += 1
        new = math.ceil(runs / (B - 1))
        print(f"  패스 {p}: {B - 1}개씩 병합(출력 버퍼 1개) -> run {new}개")
        runs = new
    passes = p + 1
    print(f"  총 패스 {passes}, I/O = 2 x N x 패스 = {2 * N * passes:,}")
    print(f"  공식 확인: 1 + ceil(log_{B - 1}({math.ceil(N / B)})) = {1 + math.ceil(math.log(math.ceil(N / B), B - 1))}")


def cmd_joincost(args):
    M, m, N, n, B, io = args.M, args.m, args.N, args.n, args.B, args.io_ms
    print(f"R: {M}페이지·{m:,}행, S: {N}페이지·{n:,}행, 버퍼 {B}페이지, I/O 1회 {io}ms")
    rows = []
    rows.append(("단순 중첩 루프(행 단위)", M + m * N))
    rows.append(("블록 중첩 루프(B-2 블록)", M + math.ceil(M / (B - 2)) * N))
    rows.append(("인덱스 중첩 루프(조회 1회 C=3)", M + m * 3))
    sort_r = 2 * M * (1 + math.ceil(math.log(math.ceil(M / B), B - 1)))
    sort_s = 2 * N * (1 + math.ceil(math.log(math.ceil(N / B), B - 1)))
    rows.append(("정렬-병합 조인", sort_r + sort_s + M + N))
    rows.append(("Grace 해시 조인(분할+탐사)", 3 * (M + N)))
    for name, c in rows:
        sec = c * io / 1000
        t = f"{sec / 3600:.1f}시간" if sec > 3600 else f"{sec:.2f}초"
        print(f"  {name:28} {c:>12,} I/O  {t}")
    print("작은 쪽(R)을 바깥에. 해시 조인은 B > sqrt(작은 쪽) 정도면 2패스로 끝남")


def make_tables(nr, ns, seed=1):
    random.seed(seed)
    R = [(i, f"r{i}") for i in range(nr)]
    S = [(random.randrange(nr), f"s{j}") for j in range(ns)]
    return R, S


def cmd_join(args):
    R, S = make_tables(args.r, args.s)
    res = {}
    t = time.perf_counter(); cmp = 0; out = 0
    for r in R:
        for s in S:
            cmp += 1
            if r[0] == s[0]:
                out += 1
    res["중첩 루프"] = (out, cmp, time.perf_counter() - t)
    t = time.perf_counter()
    table = collections.defaultdict(list)
    for r in R:                       # build: 작은 쪽
        table[r[0]].append(r)
    out = 0; probes = 0
    for s in S:                       # probe
        probes += 1
        out += len(table.get(s[0], ()))
    res["해시 조인"] = (out, probes, time.perf_counter() - t)
    t = time.perf_counter()
    a, b = sorted(R), sorted(S)
    i = j = out = steps = 0
    while i < len(a) and j < len(b):
        steps += 1
        if a[i][0] < b[j][0]:
            i += 1
        elif a[i][0] > b[j][0]:
            j += 1
        else:
            k = j
            while k < len(b) and b[k][0] == a[i][0]:
                out += 1; k += 1
            i += 1
    res["정렬-병합"] = (out, steps, time.perf_counter() - t)
    print(f"R {len(R)}행 x S {len(S)}행, 조건 R.id = S.rid")
    for name, (o, work, sec) in res.items():
        print(f"  {name:8} 결과 {o}행, 비교·탐사 {work:,}회")
    print("결과 행 수는 같고 일의 양만 다름 (시간은 환경마다 달라 출력하지 않음)")


def cmd_model(args):
    """Volcano(행 하나씩 next) vs 벡터화(배치 단위) 함수 호출 수 비교."""
    data = list(range(args.rows))
    calls = 0

    def scan():
        nonlocal calls
        for v in data:
            calls += 1
            yield v

    def filt(child):
        nonlocal calls
        for v in child:
            calls += 1
            if v % 10 == 0:
                yield v

    s = 0
    for v in filt(scan()):
        calls += 1
        s += v
    vol = calls
    calls = 0
    total = 0
    for i in range(0, len(data), args.batch):
        calls += 1                                  # scan.next() 가 배치를 돌려줌
        batch = data[i:i + args.batch]
        calls += 1                                  # filter.next()
        sel = [v for v in batch if v % 10 == 0]
        calls += 1                                  # agg 가 배치 소비
        total += sum(sel)
    print(f"SELECT SUM(v) FROM t WHERE v % 10 = 0, 행 {args.rows:,}개")
    print(f"  반복자(Volcano) 모델: 연산자 next() 호출 {vol:,}회, 결과 {s}")
    print(f"  벡터화 모델(배치 {args.batch}): next() 호출 {calls:,}회, 결과 {total}")
    print("  물질화(materialization) 모델: 연산자마다 결과 전체를 한 번에 넘김 -> 호출은 연산자 수만큼, 대신 중간 결과 메모리 큼")
