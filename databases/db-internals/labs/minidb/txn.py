"""12·13강: 충돌 직렬성, 2PL과 교착, T/O·OCC, MVCC 스냅숏 격리."""
import collections


def parse(s):
    """'T1:R(A) T2:W(A) ...' -> [(txn, op, obj)]"""
    out = []
    for tok in s.split():
        t, rest = tok.split(":")
        out.append((t, rest[0], rest[2:-1] if len(rest) > 1 else ""))
    return out


def cycle(edges):
    g = collections.defaultdict(set)
    for a, b, _ in edges:
        g[a].add(b)
    color, stack = {}, []

    def dfs(u):
        color[u] = 1
        stack.append(u)
        for v in sorted(g[u]):
            if color.get(v) == 1:
                return stack[stack.index(v):] + [v]
            if v not in color:
                c = dfs(v)
                if c:
                    return c
        color[u] = 2
        stack.pop()
        return None

    for n in sorted(g):
        if n not in color:
            c = dfs(n)
            if c:
                return c
    return None


def cmd_serial(args):
    sched = parse(args.schedule)
    print("스케줄: " + " ".join(f"{t}:{o}({x})" if x else f"{t}:{o}" for t, o, x in sched))
    edges = []
    for i, (t1, o1, x1) in enumerate(sched):
        for t2, o2, x2 in sched[i + 1:]:
            if t1 != t2 and x1 and x1 == x2 and "W" in (o1, o2):
                kind = {("R", "W"): "R-W(반복 불가 읽기)", ("W", "R"): "W-R(더티 읽기)", ("W", "W"): "W-W(갱신 분실)"}[(o1, o2)]
                print(f"  충돌 {t1}:{o1}({x1}) -> {t2}:{o2}({x2})  {kind}  => 간선 {t1}->{t2}")
                if (t1, t2, x1) not in edges:
                    edges.append((t1, t2, x1))
    c = cycle(edges)
    if c:
        print(f"선행 그래프에 순환 {' -> '.join(c)} => 충돌 직렬 가능하지 않음")
    else:
        order = []
        es = {(a, b) for a, b, _ in edges}
        indeg = {t: 0 for t in dict.fromkeys(t for t, _, _ in sched)}
        for a, b in es:
            indeg[b] += 1
        while indeg:
            t = sorted(k for k, v in indeg.items() if v == 0)[0]
            order.append(t)
            del indeg[t]
            for a, b in es:
                if a == t and b in indeg:
                    indeg[b] -= 1
        print(f"순환 없음 => 충돌 직렬 가능. 동등한 직렬 순서: {' -> '.join(order)}")


def cmd_2pl(args):
    """S/X 락 + 대기 그래프 교착 탐지. wait-die / wound-wait 예방도 비교."""
    reqs = parse(args.schedule)      # R=S락, W=X락
    ts = {t: i for i, t in enumerate(dict.fromkeys(t for t, _, _ in reqs))}
    for policy in ["detect", "wait-die", "wound-wait"]:
        locks = collections.defaultdict(dict)   # obj -> {txn: mode}
        waits, aborted, log = {}, set(), []
        for t, op, x in reqs:
            if t in aborted:
                continue
            mode = "S" if op == "R" else "X"
            holders = {h: m for h, m in locks[x].items() if h != t}
            conflict = [h for h, m in holders.items() if mode == "X" or m == "X"]
            if not conflict:
                cur = locks[x].get(t)
                locks[x][t] = "X" if "X" in (cur, mode) else "S"
                log.append(f"{t} {mode}({x}) 획득")
                continue
            h = conflict[0]
            if policy == "detect":
                waits[t] = h
                log.append(f"{t} {mode}({x}) 대기 <- {h}가 보유")
                path, cur = [t], h
                while cur != t and cur in waits and cur not in path:
                    path.append(cur)
                    cur = waits[cur]
                if cur == t:
                    victim = max(path, key=lambda z: ts[z])
                    log.append(f"  대기 그래프 순환 {' -> '.join(path + [t])}: 교착! 가장 늦게 시작한 {victim} 중단")
                    aborted.add(victim)
            elif policy == "wait-die":
                if ts[t] < ts[h]:
                    log.append(f"{t}(더 오래됨) {mode}({x}) -> {h}를 기다림")
                    waits[t] = h
                else:
                    log.append(f"{t}(더 젊음) {mode}({x}) -> 기다리지 않고 스스로 중단(die)")
                    aborted.add(t)
            else:
                if ts[t] < ts[h]:
                    log.append(f"{t}(더 오래됨) {mode}({x}) -> {h}를 중단시키고 락 뺏음(wound)")
                    aborted.add(h)
                    locks[x].pop(h, None)
                    locks[x][t] = mode
                else:
                    log.append(f"{t}(더 젊음) {mode}({x}) -> {h}를 기다림")
                    waits[t] = h
        print(f"\n[{policy}] 시작 순서(우선순위) {list(ts)}")
        for line in log:
            print("  " + line)
        print(f"  중단: {sorted(aborted) or '없음'}")


def cmd_occ(args):
    """OCC 역방향(backward) 검증: 내가 읽은 것을 나보다 먼저 커밋한 트랜잭션이 썼으면 중단."""
    txns = [
        ("T1", {"A"}, {"A"}, 1, 3),
        ("T2", {"A", "B"}, {"B"}, 2, 4),
        ("T3", {"C"}, {"C"}, 2, 5),
    ]
    committed = []
    print("트랜잭션 (읽기 집합, 쓰기 집합, 시작, 검증 시각)")
    for name, rs, ws, start, val in sorted(txns, key=lambda x: x[4]):
        bad = [c for c in committed if c[2] > start and c[1] & rs]
        if bad:
            print(f"  {name} 검증@{val}: 시작({start}) 뒤 커밋한 {bad[0][0]}가 {sorted(bad[0][1] & rs)}를 씀 -> 중단 후 재시작")
        else:
            print(f"  {name} 검증@{val}: 겹침 없음 -> 쓰기 단계, 커밋")
            committed.append((name, ws, val))


def cmd_mvcc(args):
    """스냅숏 격리의 쓰기 치우침(write skew): 흰 공·검은 공 예제."""
    db = {"marble1": [(0, "black")], "marble2": [(0, "white")]}   # 키 -> [(커밋 ts, 값)]
    clock = 1

    def read(snap, k):
        return [v for ts, v in db[k] if ts <= snap][-1]

    t1_snap = t2_snap = clock
    print(f"초기: marble1=black, marble2=white. T1·T2 둘 다 스냅숏 ts={t1_snap}에서 시작")
    t1_writes = {k: "white" for k in db if read(t1_snap, k) == "black"}
    t2_writes = {k: "black" for k in db if read(t2_snap, k) == "white"}
    print(f"  T1: 검은 공을 모두 흰색으로 -> 쓰기 {t1_writes}")
    print(f"  T2: 흰 공을 모두 검은색으로 -> 쓰기 {t2_writes}")
    print(f"  쓰기 집합이 겹치나? {set(t1_writes) & set(t2_writes) or '아니오'} -> SI의 first-committer-wins 검사 통과")
    for w in (t1_writes, t2_writes):
        clock += 1
        for k, v in w.items():
            db[k].append((clock, v))
    final = {k: read(clock, k) for k in db}
    print(f"  최종: {final}")
    print("  직렬 실행이면 둘 다 white 또는 둘 다 black이어야 함 -> SI는 직렬 가능하지 않음")
    print("  해결: PostgreSQL SERIALIZABLE(SSI)은 읽기-쓰기 의존 순환을 감지해 한쪽을 중단")
    print("\n[버전 체인] marble1: " + " -> ".join(f"ts{ts}:{v}" for ts, v in db["marble1"]))
    print("  오래된 버전은 아무 활성 트랜잭션도 못 볼 때 GC(PostgreSQL VACUUM, MySQL purge)")
