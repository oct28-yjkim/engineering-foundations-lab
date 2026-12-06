"""02강: 슬롯 페이지, 튜플 레이아웃, LSM(로그 구조) 저장소."""
import struct


# ---------------------------------------------------------------- 슬롯 페이지
class SlottedPage:
    """헤더(슬롯 수, 데이터 시작 오프셋) + 슬롯 배열(앞에서 자람) + 튜플 데이터(뒤에서 자람)."""

    HEADER = 8      # slot_count(4) + free_end(4)
    SLOT = 4        # offset(2) + length(2)

    def __init__(self, size=256):
        self.size = size
        self.data = bytearray(size)
        self.slots = []          # [(offset, length)], 삭제된 슬롯은 (0, 0)
        self.free_end = size     # 튜플 데이터가 시작되는 위치(뒤에서 앞으로)

    def free_space(self):
        return self.free_end - (self.HEADER + self.SLOT * len(self.slots))

    def insert(self, tup: bytes):
        reuse = next((i for i, s in enumerate(self.slots) if s == (0, 0)), None)
        need = len(tup) + (0 if reuse is not None else self.SLOT)
        if need > self.free_space():
            return None
        self.free_end -= len(tup)
        self.data[self.free_end:self.free_end + len(tup)] = tup
        if reuse is None:
            self.slots.append((self.free_end, len(tup)))
            return len(self.slots) - 1
        self.slots[reuse] = (self.free_end, len(tup))
        return reuse

    def get(self, slot):
        off, ln = self.slots[slot]
        return bytes(self.data[off:off + ln]) if ln else None

    def delete(self, slot):
        self.slots[slot] = (0, 0)

    def dead_bytes(self):
        live = sum(ln for _, ln in self.slots)
        return (self.size - self.free_end) - live

    def compact(self):
        """살아 있는 튜플만 뒤쪽으로 다시 모은다. 슬롯 번호(= record ID)는 그대로 유지."""
        tuples = [(i, self.get(i)) for i, s in enumerate(self.slots) if s != (0, 0)]
        self.free_end = self.size
        for i, t in tuples:
            self.free_end -= len(t)
            self.data[self.free_end:self.free_end + len(t)] = t
            self.slots[i] = (self.free_end, len(t))

    def show(self, page_id=0):
        hdr_end = self.HEADER + self.SLOT * len(self.slots)
        print(f"  페이지 {page_id}: 크기 {self.size}B | 헤더+슬롯배열 0..{hdr_end} | "
              f"빈 공간 {self.free_space()}B | 데이터 {self.free_end}..{self.size} | 죽은 바이트 {self.dead_bytes()}B")
        for i, (off, ln) in enumerate(self.slots):
            if ln == 0:
                print(f"    슬롯 {i}: (삭제됨)")
            else:
                print(f"    슬롯 {i}: offset={off:3d} len={ln:2d} -> {self.get(i).decode(errors='replace')!r}")


def cmd_page(args):
    page = SlottedPage(args.size)
    names = ["GZA", "RZA", "Method Man", "Ghostface Killah", "Raekwon", "Inspectah Deck",
             "U-God", "Masta Killa", "Cappadonna", "Ol' Dirty Bastard"]
    print(f"[1] 가변 길이 튜플을 페이지({args.size}B)가 찰 때까지 삽입")
    rids = []
    for n in names:
        slot = page.insert(n.encode())
        if slot is None:
            print(f"  {n!r} 삽입 실패: 빈 공간 {page.free_space()}B < 필요 {len(n) + page.SLOT}B -> 새 페이지 필요")
            break
        rids.append((0, slot))
        print(f"  삽입 {n!r:22} -> record ID (page 0, slot {slot}), 남은 공간 {page.free_space()}B")
    page.show()
    print("\n[2] 슬롯 1, 3 삭제 (데이터는 그대로, 슬롯만 비움)")
    page.delete(1)
    page.delete(3)
    page.show()
    print("\n[3] 압축(compaction): 살아 있는 튜플을 뒤로 모음. 슬롯 번호는 그대로라 인덱스의 record ID가 깨지지 않음")
    page.compact()
    page.show()
    print("\n[4] 빈 슬롯 재사용 삽입")
    s = page.insert(b"Wu-Tang")
    print(f"  'Wu-Tang' -> slot {s}")
    page.show()


# ---------------------------------------------------------------- 튜플 레이아웃
def cmd_tuple(args):
    """CREATE TABLE t (id INT, age SMALLINT, name VARCHAR, gpa FLOAT) 한 행을 바이트로."""
    rows = [(1, 21, "GZA", 3.9), (2, None, "Raekwon the Chef", None)]
    for row in rows:
        nulls = 0
        for i, v in enumerate(row):
            if v is None:
                nulls |= 1 << i
        header = struct.pack("<IB", 0xABCD0001, nulls)  # (가짜) 생성 트랜잭션 ID + NULL 비트맵
        body = b""
        layout = []
        for name, fmt, v in [("id", "<i", row[0]), ("age", "<h", row[1]), ("name", None, row[2]), ("gpa", "<d", row[3])]:
            start = len(header) + len(body)
            if v is None:
                layout.append((name, start, 0, "NULL(비트맵에만 표시, 공간 없음)"))
                continue
            if fmt is None:
                if len(v) <= 12:
                    chunk = struct.pack("<I", len(v)) + v.encode().ljust(12, b"\0")
                    desc = f"인라인 문자열 길이 {len(v)}"
                else:   # German string: 길이 + 4바이트 접두사 + 포인터
                    chunk = struct.pack("<I", len(v)) + v.encode()[:4] + struct.pack("<II", 7, 120)
                    desc = f"길이 {len(v)} > 12 -> 접두사 {v[:4]!r} + 오버플로 포인터(page 7, off 120)"
            else:
                chunk = struct.pack(fmt, v)
                desc = repr(v)
            pad = (-len(header + body)) % 8 if fmt == "<d" else 0   # 8바이트 정렬
            if pad:
                body += b"\0" * pad
                layout.append(("(padding)", start, pad, "word 정렬"))
                start += pad
            body += chunk
            layout.append((name, start, len(chunk), desc))
        raw = header + body
        print(f"행 {row}")
        print(f"  헤더: txn=0xABCD0001, NULL 비트맵={nulls:04b} (1=NULL, 오른쪽이 첫 컬럼)")
        for name, off, ln, desc in layout:
            print(f"  {name:10} offset {off:2d} len {ln:2d}  {desc}")
        print(f"  전체 {len(raw)}B: {raw.hex(' ')}\n")


# ---------------------------------------------------------------- LSM
class Bloom:
    def __init__(self, m=64, k=3):
        self.m, self.k, self.bits = m, k, 0

    def _h(self, key):
        import hashlib
        d = hashlib.blake2b(str(key).encode(), digest_size=16).digest()
        return [int.from_bytes(d[i * 4:(i + 1) * 4], "little") % self.m for i in range(self.k)]

    def add(self, key):
        for h in self._h(key):
            self.bits |= 1 << h

    def may_contain(self, key):
        return all(self.bits >> h & 1 for h in self._h(key))


class LSM:
    def __init__(self, memtable_size=4, fanout=3):
        self.mem = {}
        self.memtable_size = memtable_size
        self.fanout = fanout
        self.levels = [[]]       # 레벨별 SSTable 목록. SSTable = (정렬된 [(key, op, val)], bloom)
        self.physical_writes = 0
        self.logical_writes = 0

    def _sstable(self, items):
        bloom = Bloom()
        for k, _, _ in items:
            bloom.add(k)
        self.physical_writes += len(items)
        return (items, bloom)

    def put(self, key, val, op="PUT"):
        self.logical_writes += 1
        self.mem[key] = (op, val)
        if len(self.mem) >= self.memtable_size:
            self.flush()

    def delete(self, key):
        self.put(key, None, "DEL")

    def flush(self):
        items = sorted((k, op, v) for k, (op, v) in self.mem.items())
        self.levels[0].insert(0, self._sstable(items))   # 최신이 앞
        self.mem = {}
        print(f"    flush -> L0 SSTable {[k for k, _, _ in items]}")
        self._maybe_compact(0)

    def _maybe_compact(self, lvl):
        if len(self.levels[lvl]) < self.fanout:
            return
        merged = {}
        for items, _ in reversed(self.levels[lvl]):        # 오래된 것부터 덮어써서 최신만 남김
            for k, op, v in items:
                merged[k] = (op, v)
        if lvl + 1 < len(self.levels):
            for items, _ in self.levels[lvl + 1]:
                for k, op, v in items:
                    merged.setdefault(k, (op, v))
        last = lvl + 1 >= len(self.levels) - 1 and (lvl + 1 == len(self.levels) or len(self.levels) == lvl + 2)
        out = sorted((k, op, v) for k, (op, v) in merged.items() if not (op == "DEL" and last))
        self.levels[lvl] = []
        if lvl + 1 == len(self.levels):
            self.levels.append([])
        self.levels[lvl + 1] = [self._sstable(out)]
        print(f"    compaction L{lvl} -> L{lvl + 1}: {len(out)}개 키로 병합(삭제 표시 정리)")
        self._maybe_compact(lvl + 1)

    def get(self, key):
        probes = ["MemTable"]
        if key in self.mem:
            op, v = self.mem[key]
            return (None if op == "DEL" else v), probes
        for li, lvl in enumerate(self.levels):
            for si, (items, bloom) in enumerate(lvl):
                if not items or not (items[0][0] <= key <= items[-1][0]):
                    probes.append(f"L{li}#{si}:범위밖")
                    continue
                if not bloom.may_contain(key):
                    probes.append(f"L{li}#{si}:블룸=없음")
                    continue
                probes.append(f"L{li}#{si}:이진탐색")
                for k, op, v in items:
                    if k == key:
                        return (None if op == "DEL" else v), probes
        return None, probes


def cmd_lsm(args):
    db = LSM(args.memtable, args.fanout)
    print(f"[1] 쓰기: MemTable {args.memtable}개가 차면 정렬해 SSTable로 내림, 한 레벨에 {args.fanout}개 모이면 병합")
    for i in range(1, 25):
        key = f"k{(i * 7) % 13:02d}"
        db.put(key, f"v{i}")
    db.delete("k05")
    db.put("k99", "last")
    print("\n[2] 현재 구조")
    print(f"  MemTable: {sorted(db.mem)}")
    for i, lvl in enumerate(db.levels):
        print(f"  L{i}: " + " | ".join(str([k for k, _, _ in items]) for items, _ in lvl))
    print("\n[3] 읽기 경로: MemTable -> L0(최신부터) -> L1 ... 처음 찾은 값이 최신")
    for key in ["k99", "k03", "k05", "k50"]:
        v, probes = db.get(key)
        print(f"  get({key}) = {v!r:6}  경로: {' -> '.join(probes)}")
    print(f"\n[4] 쓰기 증폭: 논리 쓰기 {db.logical_writes}회, SSTable에 실제로 쓴 레코드 {db.physical_writes}개 "
          f"= {db.physical_writes / db.logical_writes:.2f}배")
