"""05강: 해시 테이블. 정적(선형 탐사, 로빈 후드, 쿠쿠) vs 동적(확장 해싱, 선형 해싱)."""
import hashlib


def h(key, seed=0, mod=None):
    v = int.from_bytes(hashlib.blake2b(f"{seed}:{key}".encode(), digest_size=8).digest(), "little")
    return v % mod if mod else v


KEYS = ["A", "B", "C", "D", "E", "F", "G", "H"]


def cmd_probe(args):
    n = args.slots
    print(f"슬롯 {n}개, 키 {KEYS[:args.keys]}")
    # 선형 탐사
    table = [None] * n
    total = 0
    for k in KEYS[:args.keys]:
        i = h(k, mod=n)
        d = 0
        while table[(i + d) % n] is not None:
            d += 1
        table[(i + d) % n] = (k, d)
        total += d
    print("\n[선형 탐사] 충돌이면 다음 칸. (키, 원래 자리에서 떨어진 거리)")
    print("  " + " ".join(f"[{i}]{s[0]}+{s[1]}" if s else f"[{i}]-" for i, s in enumerate(table)))
    print(f"  거리 합 {total}, 최대 {max(s[1] for s in table if s)}")
    print("  삭제는 그냥 비우면 탐색이 끊김 -> 묘비(tombstone)를 남기거나 뒤 원소를 당겨옴")
    # 로빈 후드
    table = [None] * n
    for k in KEYS[:args.keys]:
        cur, d, i = k, 0, h(k, mod=n)
        while True:
            slot = table[(i + d) % n]
            if slot is None:
                table[(i + d) % n] = (cur, d)
                break
            if slot[1] < d:           # 가난한(멀리 온) 키가 부자(가까운) 키 자리를 뺏음
                table[(i + d) % n] = (cur, d)
                cur, d = slot[0], slot[1]
                i = h(cur, mod=n)
            d += 1
    print("\n[로빈 후드] 더 멀리 온 키가 자리를 차지 -> 거리 편차가 줄어듦")
    print("  " + " ".join(f"[{i}]{s[0]}+{s[1]}" if s else f"[{i}]-" for i, s in enumerate(table)))
    print(f"  거리 합 {sum(s[1] for s in table if s)}, 최대 {max(s[1] for s in table if s)}")
    # 쿠쿠
    t = [[None] * n, [None] * n]
    log = []
    for k in KEYS[:args.keys]:
        cur, side = k, 0
        for _ in range(2 * n):
            pos = h(cur, seed=side, mod=n)
            if t[side][pos] is None:
                t[side][pos] = cur
                break
            t[side][pos], cur = cur, t[side][pos]
            log.append(f"{t[side][pos]}가 T{side}[{pos}]의 {cur}를 쫓아냄")
            side ^= 1
        else:
            log.append(f"{cur}: 순환 -> 테이블 2배로 재구성 필요")
    print("\n[쿠쿠 해싱] 해시 함수 2개, 테이블 2개. 조회는 항상 2곳만 보면 됨(O(1) 보장)")
    print(f"  T0: {t[0]}\n  T1: {t[1]}")
    for line in log:
        print("  " + line)


def cmd_extendible(args):
    """확장 해싱: 디렉터리(전역 깊이)가 버킷(지역 깊이)을 가리킴. 넘친 버킷만 쪼갬."""
    cap = args.bucket
    gd = 1
    buckets = [{"ld": 1, "keys": []}, {"ld": 1, "keys": []}]
    directory = [0, 1]
    keys = [int(x) for x in args.keys.split()]

    def show():
        print(f"  전역 깊이 {gd}, 디렉터리 {len(directory)}칸")
        seen = set()
        for i, b in enumerate(directory):
            tag = "" if b in seen else f"-> 버킷{b} (지역 깊이 {buckets[b]['ld']}) {buckets[b]['keys']}"
            seen.add(b)
            print(f"    {format(i, '0' + str(gd) + 'b')} {tag or '-> 버킷' + str(b) + ' (공유)'}")

    for k in keys:
        while True:
            idx = k & ((1 << gd) - 1)
            b = directory[idx]
            if len(buckets[b]["keys"]) < cap:
                buckets[b]["keys"].append(k)
                break
            if buckets[b]["ld"] == gd:
                directory = directory + directory
                gd += 1
                print(f"  {k} 삽입: 버킷{b} 가득 + 지역 깊이 = 전역 깊이 -> 디렉터리 2배({len(directory)}칸)")
            ld = buckets[b]["ld"] + 1
            buckets[b]["ld"] = ld
            nb = len(buckets)
            buckets.append({"ld": ld, "keys": []})
            old = buckets[b]["keys"]
            buckets[b]["keys"] = [x for x in old if not (x >> (ld - 1)) & 1]
            buckets[nb]["keys"] = [x for x in old if (x >> (ld - 1)) & 1]
            for i in range(len(directory)):
                if directory[i] == b and (i >> (ld - 1)) & 1:
                    directory[i] = nb
            print(f"  {k} 삽입: 버킷{b} 분할 -> 버킷{b}, 버킷{nb} (지역 깊이 {ld})")
    print(f"키를 하위 비트로 배치, 버킷 용량 {cap}")
    show()


def cmd_linear(args):
    """선형 해싱: 넘친 버킷이 아니라 split 포인터가 가리키는 버킷을 차례로 쪼갬. 디렉터리 없음."""
    n0, cap = 4, args.bucket
    level, split = 0, 0
    buckets = [[] for _ in range(n0)]
    overflow_events = []

    def addr(k):
        a = k % (n0 * 2 ** level)
        return k % (n0 * 2 ** (level + 1)) if a < split else a

    for k in [int(x) for x in args.keys.split()]:
        b = addr(k)
        buckets[b].append(k)
        if len(buckets[b]) > cap:
            overflow_events.append(f"{k} -> 버킷{b} 넘침(오버플로 체인), 포인터가 가리키는 버킷{split} 분할")
            old = buckets[split]
            buckets.append([])
            m = n0 * 2 ** (level + 1)
            buckets[split] = [x for x in old if x % m == split]
            buckets[-1] = [x for x in old if x % m != split]
            split += 1
            if split == n0 * 2 ** level:
                level, split = level + 1, 0
    for e in overflow_events:
        print("  " + e)
    print(f"최종: level {level}, split 포인터 {split}, 버킷 {len(buckets)}개 (용량 {cap}, 넘친 만큼은 체인)")
    for i, b in enumerate(buckets):
        print(f"  버킷{i}: {b}")
    print("넘친 버킷과 쪼개진 버킷이 다를 수 있음 -> 잠깐 체인이 생기지만 디렉터리 2배 같은 큰 작업이 없음")
