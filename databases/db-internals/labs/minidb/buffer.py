"""03강: 버퍼 풀 교체 정책(LRU, CLOCK, LRU-K, ARC 축약판)과 순차 범람."""
import collections


class Policy:
    name = "base"

    def __init__(self, frames):
        self.frames, self.hits, self.misses, self.trace = frames, 0, 0, []

    def access(self, page):
        if self.contains(page):
            self.hits += 1
            self.touch(page)
            self.trace.append(f"{page}:hit")
            return
        self.misses += 1
        victim = self.evict() if self.size() >= self.frames else None
        self.insert(page)
        self.trace.append(f"{page}:miss" + (f"(evict {victim})" if victim is not None else ""))


class LRU(Policy):
    name = "LRU"

    def __init__(self, frames):
        super().__init__(frames)
        self.od = collections.OrderedDict()

    def contains(self, p): return p in self.od
    def size(self): return len(self.od)
    def touch(self, p): self.od.move_to_end(p)
    def insert(self, p): self.od[p] = True

    def evict(self):
        return self.od.popitem(last=False)[0]


class Clock(Policy):
    """프레임마다 참조 비트 하나. 시계 바늘이 돌며 비트가 1이면 0으로 내리고 넘어가고, 0이면 쫓아낸다."""
    name = "CLOCK"

    def __init__(self, frames):
        super().__init__(frames)
        self.slots, self.ref, self.hand = [], {}, 0

    def contains(self, p): return p in self.ref
    def size(self): return len(self.slots)
    def touch(self, p): self.ref[p] = 1

    def insert(self, p):
        if len(self.slots) < self.frames:
            self.slots.append(p)
        else:
            self.slots[self.hand] = p
            self.hand = (self.hand + 1) % self.frames
        self.ref[p] = 1

    def evict(self):
        while True:
            p = self.slots[self.hand]
            if self.ref[p]:
                self.ref[p] = 0
                self.hand = (self.hand + 1) % self.frames
            else:
                del self.ref[p]
                return p


class LRUK(Policy):
    """최근 K번 접근 중 K번째 과거 시각이 가장 오래된 페이지를 쫓아낸다. 한 번만 본 페이지는 거리 무한대."""
    name = "LRU-2"

    def __init__(self, frames, k=2):
        super().__init__(frames)
        self.k, self.now, self.hist, self.resident = k, 0, collections.defaultdict(list), set()

    def access(self, page):
        self.now += 1
        super().access(page)

    def contains(self, p): return p in self.resident
    def size(self): return len(self.resident)

    def touch(self, p):
        self.hist[p] = (self.hist[p] + [self.now])[-self.k:]

    def insert(self, p):
        self.resident.add(p)
        self.touch(p)          # 쫓겨나도 이력은 유지(실제 구현은 제한된 크기로 보관)

    def evict(self):
        def key(p):
            h = self.hist[p]
            return (0, h[-1]) if len(h) < self.k else (1, h[0])   # K번 못 채운 것 먼저, 그중 오래된 것
        v = min(self.resident, key=key)
        self.resident.remove(v)
        return v


class ARC(Policy):
    """ARC 축약판: T1(한 번 본 것), T2(두 번 이상), 유령 목록 B1/B2로 목표 크기 p를 조정."""
    name = "ARC"

    def __init__(self, frames):
        super().__init__(frames)
        self.t1, self.t2 = collections.OrderedDict(), collections.OrderedDict()
        self.b1, self.b2 = collections.OrderedDict(), collections.OrderedDict()
        self.p = 0

    def contains(self, x): return x in self.t1 or x in self.t2
    def size(self): return len(self.t1) + len(self.t2)

    def touch(self, x):
        self.t1.pop(x, None)
        self.t2.pop(x, None)
        self.t2[x] = True

    def insert(self, x):
        if x in self.b1:
            self.p = min(self.frames, self.p + max(1, len(self.b2) // max(1, len(self.b1))))
            del self.b1[x]
            self.t2[x] = True
        elif x in self.b2:
            self.p = max(0, self.p - max(1, len(self.b1) // max(1, len(self.b2))))
            del self.b2[x]
            self.t2[x] = True
        else:
            self.t1[x] = True

    def evict(self):
        if self.t1 and (len(self.t1) > self.p or not self.t2):
            v = self.t1.popitem(last=False)[0]
            self.b1[v] = True
        else:
            v = self.t2.popitem(last=False)[0]
            self.b2[v] = True
        for g in (self.b1, self.b2):
            while len(g) > self.frames:
                g.popitem(last=False)
        return v


POLICIES = {"lru": LRU, "clock": Clock, "lru2": LRUK, "arc": ARC}


def cmd_buffer(args):
    seq = args.seq.split()
    print(f"프레임 {args.frames}개, 접근 순서: {' '.join(seq)}")
    for key in args.policy.split(","):
        pol = POLICIES[key](args.frames)
        for p in seq:
            pol.access(p)
        print(f"\n[{pol.name}] 적중 {pol.hits} / 실패 {pol.misses}")
        print("  " + " ".join(pol.trace))


def cmd_flood(args):
    """핫 페이지 몇 개를 반복 읽는 OLTP + 큰 테이블 순차 스캔 1회가 섞인 작업."""
    hot = [f"h{i}" for i in range(args.hot)]
    scan = [f"s{i}" for i in range(args.scan)]
    seq = hot * 3 + scan + hot * 3
    print(f"작업: 핫 페이지 {args.hot}개 x3회 -> 순차 스캔 {args.scan}페이지 -> 핫 페이지 x3회, 프레임 {args.frames}개")
    print(f"{'정책':8} {'적중':>4} {'실패':>4}  스캔 뒤 핫 페이지 적중")
    for key in ["lru", "clock", "lru2", "arc"]:
        pol = POLICIES[key](args.frames)
        for p in seq[:len(hot) * 3 + len(scan)]:
            pol.access(p)
        before = pol.hits
        for p in seq[len(hot) * 3 + len(scan):]:
            pol.access(p)
        print(f"{pol.name:8} {pol.hits:4d} {pol.misses:4d}  {pol.hits - before}/{len(hot) * 3}")
    print("LRU·CLOCK은 한 번 읽고 버릴 스캔 페이지가 핫 페이지를 밀어냄(순차 범람). LRU-K·ARC는 '한 번 본 것'을 먼저 버림")
