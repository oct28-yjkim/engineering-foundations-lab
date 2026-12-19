"""15강: 분할(해시 mod N, 일관 해싱, 랑데부), 2PC, 과반 합의, 분산 조인 데이터 이동량."""
import bisect
import hashlib


def H(s):
    return int.from_bytes(hashlib.blake2b(str(s).encode(), digest_size=8).digest(), "little")


def cmd_partition(args):
    keys = [f"user{i}" for i in range(args.keys)]
    n = args.nodes

    def modn(k, n): return H(k) % n

    ring = lambda n, v: sorted((H(f"node{i}#{j}"), i) for i in range(n) for j in range(v))

    def cons(k, r):
        pts = [p for p, _ in r]
        return r[bisect.bisect(pts, H(k)) % len(r)][1]

    def hrw(k, n): return max(range(n), key=lambda i: H(f"{k}|node{i}"))

    print(f"키 {len(keys)}개를 노드 {n}개 -> {n + 1}개로 늘릴 때 옮겨야 하는 키 비율")
    moved = sum(modn(k, n) != modn(k, n + 1) for k in keys)
    print(f"  hash mod N        : {moved / len(keys):6.1%} (이론 N/(N+1) = {n / (n + 1):.1%})")
    for v in (1, args.vnodes):
        r1, r2 = ring(n, v), ring(n + 1, v)
        moved = sum(cons(k, r1) != cons(k, r2) for k in keys)
        load = [sum(cons(k, r2) == i for k in keys) for i in range(n + 1)]
        print(f"  일관 해싱(가상노드 {v:3}): {moved / len(keys):6.1%}, 증설 후 노드별 키 수 {load}")
    moved = sum(hrw(k, n) != hrw(k, n + 1) for k in keys)
    print(f"  랑데부(HRW)       : {moved / len(keys):6.1%} (이론 1/(N+1) = {1 / (n + 1):.1%})")
    print("일관 해싱·HRW는 새 노드로 가는 키만 움직임. 가상 노드가 적으면 구간 크기가 들쭉날쭉해 부하가 쏠림")


def cmd_2pc(args):
    votes = dict(v.split("=") for v in args.votes.split(","))
    print(f"코디네이터 N0, 참여자 {list(votes)}")
    print("[1단계 준비] N0 -> 모두: PREPARE T7  (각자 WAL에 기록 후 투표)")
    decision = "COMMIT"
    for node, v in votes.items():
        if v == "timeout":
            print(f"  {node}: 응답 없음 -> 타임아웃 = 반대표로 간주")
            decision = "ABORT"
            break
        print(f"  {node}: {'찬성(OK)' if v == 'ok' else '반대(ABORT)'}")
        if v != "ok":
            decision = "ABORT"
            break
    if decision == "ABORT":
        print("  반대 하나로 충분 -> 나머지 투표를 기다리지 않고 앱에 즉시 '중단' 응답")
    print(f"[2단계] N0 -> 모두: {decision} T7, 모두 ACK할 때까지 로그 유지")
    if decision == "COMMIT":
        print("  (early ack 최적화: 1단계 찬성이 모이면 2단계 전에 앱에 '커밋' 응답)")
    print("2PC 약점: 참여자 하나라도 응답이 없으면 결정이 멈춤(전원 동의 필요)")


def cmd_quorum(args):
    """Paxos·Raft처럼 과반이면 진행. 노드 수별 견딜 수 있는 장애 수."""
    print("| 복제본 수 | 과반 | 견디는 장애 | 2PC(전원)로 견디는 장애 |")
    for n in (1, 3, 5, 7):
        print(f"| {n} | {n // 2 + 1} | {(n - 1) // 2} | 0 |")
    alive = args.alive
    n = args.n
    print(f"\n복제본 {n}개 중 {alive}개 살아 있음 -> {'커밋 가능(과반)' if alive > n // 2 else '쓰기 중단(과반 없음, CAP의 C 선택)'}")


def cmd_djoin(args):
    """R(큰 테이블) ⋈ S(작은 테이블), 노드 k개. 전략별 네트워크로 보내는 행 수."""
    R, S, k = args.r, args.s, args.nodes
    print(f"R {R:,}행, S {S:,}행, 노드 {k}개 (둘 다 조인 키가 아닌 컬럼으로 분할된 상태)")
    rows = [
        ("이미 조인 키로 같이 분할됨", 0),
        ("S 브로드캐스트(모든 노드에 복사)", S * (k - 1)),
        ("R·S 둘 다 셔플(재분할)", (R + S) * (k - 1) // k),
        ("전부 한 노드로 모으기", (R + S) * (k - 1) // k),
    ]
    for name, c in rows:
        print(f"  {name:30} 전송 {c:>12,}행")
    print("작은 쪽이 충분히 작으면 브로드캐스트, 둘 다 크면 셔플. 셔플이 분산 OLAP의 가장 비싼 단계")
