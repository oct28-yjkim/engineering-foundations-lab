#!/usr/bin/env python3
"""MySQL 8.4 데이터 파일을 바이트 단위로 읽어 보는 학습용 도구(표준 라이브러리만 사용).

공식 이미지에는 ibd2sdi·innochecksum·mysqlbinlog가 없어서, 강의 LAB은 이 도구로
.ibd(테이블스페이스), #ib_redoN(redo), *.dblwr(doublewrite), mysql-bin.NNNNNN(binlog)을
직접 엽니다. 오프셋은 mysql-server 태그 mysql-8.4.11의 헤더 파일을 따릅니다.

  fil0types.h·fil0fil.h   페이지 공통 머리(38바이트)·꼬리(8바이트)·페이지 유형 번호
  page0types.h            INDEX 페이지 머리(56바이트)·infimum 99·supremum 112
  rem/rec.h               COMPACT 레코드 머리 5바이트(info·n_owned·heap_no·status·next)
  log0constants.h         redo 블록 512바이트(머리 12·꼬리 4), 파일 머리 4블록
  binlog_event.h          binlog 이벤트 머리 19바이트·이벤트 유형 번호

읽기 전용입니다. 서버가 쓰는 중인 파일을 직접 열지 말고 복사본을 여세요.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
import zlib
from pathlib import Path

PAGE = 16384

PAGE_TYPES = {
    0: "ALLOCATED", 1: "UNUSED", 2: "UNDO_LOG", 3: "INODE", 4: "IBUF_FREE_LIST",
    5: "IBUF_BITMAP", 6: "SYS", 7: "TRX_SYS", 8: "FSP_HDR", 9: "XDES", 10: "BLOB",
    13: "UNKNOWN", 20: "LEGACY_DBLWR", 21: "RSEG_ARRAY", 22: "LOB_INDEX", 23: "LOB_DATA", 24: "LOB_FIRST",
    17853: "SDI", 17854: "RTREE", 17855: "INDEX",
}

BINLOG_TYPES = {
    2: "QUERY", 4: "ROTATE", 15: "FORMAT_DESCRIPTION", 16: "XID", 19: "TABLE_MAP",
    29: "ROWS_QUERY", 30: "WRITE_ROWS", 31: "UPDATE_ROWS", 32: "DELETE_ROWS",
    33: "GTID", 34: "ANONYMOUS_GTID", 35: "PREVIOUS_GTIDS", 40: "TRANSACTION_PAYLOAD",
    42: "GTID_TAGGED",
}

# --- 공통 -----------------------------------------------------------------

def u8(b: bytes, o: int) -> int:
    return b[o]


def u16(b: bytes, o: int) -> int:
    return struct.unpack_from(">H", b, o)[0]


def u32(b: bytes, o: int) -> int:
    return struct.unpack_from(">I", b, o)[0]


def u48(b: bytes, o: int) -> int:
    return int.from_bytes(b[o:o + 6], "big")


def u64(b: bytes, o: int) -> int:
    return struct.unpack_from(">Q", b, o)[0]


def read_pages(path: Path) -> bytes:
    data = path.read_bytes()
    if len(data) % PAGE:
        sys.exit(f"{path}: 크기 {len(data)}가 16KiB의 배수가 아님")
    return data


def page_of(data: bytes, n: int) -> bytes:
    return data[n * PAGE:(n + 1) * PAGE]


def fil_header(p: bytes) -> dict:
    """페이지 공통 머리 38바이트."""
    return {
        "checksum": u32(p, 0), "page_no": u32(p, 4), "prev": u32(p, 8), "next": u32(p, 12),
        "lsn": u64(p, 16), "type": u16(p, 24), "space_id": u32(p, 34),
    }


def type_name(t: int) -> str:
    return PAGE_TYPES.get(t, f"type{t}")


def nil(v: int) -> str:
    return "-" if v == 0xFFFFFFFF else str(v)

# --- .ibd: 페이지 목록 -------------------------------------------------------

def index_header(p: bytes) -> dict:
    h = 38
    n_heap = u16(p, h + 4)
    return {
        "n_dir_slots": u16(p, h + 0), "heap_top": u16(p, h + 2),
        "n_heap": n_heap & 0x7FFF, "compact": bool(n_heap & 0x8000),
        "free": u16(p, h + 6), "garbage": u16(p, h + 8), "last_insert": u16(p, h + 10),
        "n_recs": u16(p, h + 16), "max_trx_id": u64(p, h + 18),
        "level": u16(p, h + 26), "index_id": u64(p, h + 28),
    }


def fsp_flags_text(f: int) -> str:
    """fsp0types.h FSP_FLAGS_*: bit0 POST_ANTELOPE, bit1~4 ZIP_SSIZE, bit5 ATOMIC_BLOBS,
    bit6~9 PAGE_SSIZE(0=16KiB), bit10 DATA_DIR, bit11 SHARED, bit12 TEMPORARY, bit13 ENCRYPTION, bit14 SDI."""
    out = []
    if f & 0x21:
        out.append("COMPACT 이후 형식" if f & 1 else "REDUNDANT 형식")
    else:
        out.append("행 형식 표시 없음")
    if f & (1 << 5):
        out.append("긴 값 행 밖 저장(DYNAMIC)")
    ps = (f >> 6) & 0xF
    out.append("페이지 16KiB" if ps == 0 else f"페이지 {512 << ps}바이트")
    if f & (1 << 11):
        out.append("공유 테이블스페이스")
    if f & (1 << 13):
        out.append("암호화")
    if f & (1 << 14):
        out.append("SDI 있음")
    return ", ".join(out)


# 시스템 테이블스페이스(ibdata1, space 0)의 고정 페이지 — fsp0types.h FSP_*_PAGE_NO
SYS_PAGES = {3: "change buffer 머리", 4: "change buffer B-트리 루트", 5: "트랜잭션 시스템 머리",
             6: "첫 롤백 세그먼트", 7: "데이터 사전 머리"}


def cmd_space(a) -> None:
    data = read_pages(Path(a.file))
    p0 = page_of(data, 0)
    fsp = 38
    space_id = u32(p0, fsp)
    undo = space_id >= 0xFFFFFF00
    size = u32(p0, fsp + 8)
    flags = u32(p0, fsp + 16)
    print(f"파일 {Path(a.file).name}: {len(data)} 바이트 = 페이지 {len(data) // PAGE}장 (16KiB)")
    kind = "undo 테이블스페이스" if undo else ("시스템 테이블스페이스" if space_id == 0 else "테이블스페이스")
    print(f"FSP 머리(페이지 0, 38~): space_id={space_id} ({kind}) size={size}페이지 flags=0x{flags:x}")
    print("  flags 해석: " + fsp_flags_text(flags))
    counts: dict[str, int] = {}
    for n in range(len(data) // PAGE):
        p = page_of(data, n)
        if p == bytes(PAGE):
            counts["(빈 페이지)"] = counts.get("(빈 페이지)", 0) + 1
            continue
        h = fil_header(p)
        name = type_name(h["type"])
        counts[name] = counts.get(name, 0) + 1
        if h["page_no"] != n:
            print(f"{n:>4}  경고: 머리의 page_no={h['page_no']}")
        if n < a.limit:
            if h["type"] == 17855:
                ih = index_header(p)
                print(f"  page {n}: {name} index_id={ih['index_id']} level={ih['level']} n_recs={ih['n_recs']} prev={nil(h['prev'])} next={nil(h['next'])}")
            elif h["type"] == 17853:
                ih = index_header(p)
                print(f"  page {n}: {name} level={ih['level']} n_recs={ih['n_recs']}")
            else:
                note = ""
                if space_id == 0 and n in SYS_PAGES:
                    note = f"  ← {SYS_PAGES[n]}"
                elif undo and name == "RSEG_ARRAY":
                    note = "  ← 롤백 세그먼트 목록"
                elif undo and name == "SYS":
                    note = "  ← 롤백 세그먼트 머리(undo 슬롯 1024개)"
                print(f"  page {n}: {name}{note}")
    print("유형별 페이지 수: " + ", ".join(f"{k} {v}" for k, v in counts.items()))  # 실행마다 달라질 수 있어 LAB 비교에서는 가림

# --- .ibd: 한 페이지의 레코드 사슬 --------------------------------------------

def walk_records(p: bytes):
    """infimum(99)에서 next 포인터를 따라 supremum(112)까지. COMPACT 형식만."""
    off = 99
    seen = set()
    while True:
        if off in seen or not (0 < off < PAGE):
            raise ValueError(f"레코드 사슬이 끊김: offset {off}")
        seen.add(off)
        b5 = p[off - 5]
        heap_status = u16(p, off - 4)
        nxt = struct.unpack_from(">h", p, off - 2)[0]
        yield {
            "offset": off, "info": b5 >> 4, "n_owned": b5 & 0x0F,
            "heap_no": heap_status >> 3, "status": heap_status & 0x07, "next_rel": nxt,
        }
        if off == 112:
            return
        off = (off + nxt) % PAGE


STATUS = {0: "일반", 1: "노드포인터", 2: "infimum", 3: "supremum"}


def info_text(info: int) -> str:
    out = []
    if info & 0x2:
        out.append("삭제표시")
    if info & 0x1:
        out.append("최소레코드")
    if info & 0x4:
        out.append("버전")
    if info & 0x8:
        out.append("instant")
    return ",".join(out) or "-"


def cmd_page(a) -> None:
    data = read_pages(Path(a.file))
    p = page_of(data, a.page)
    fh = fil_header(p)
    print(f"[FIL 머리 0~37] page_no={fh['page_no']} type={type_name(fh['type'])}({fh['type']}) "
          f"space_id={fh['space_id']} prev={nil(fh['prev'])} next={nil(fh['next'])} lsn={fh['lsn']}")
    tail_lsn = u32(p, PAGE - 4)
    same = tail_lsn == fh["lsn"] & 0xFFFFFFFF
    print(f"[FIL 꼬리 16376~16383] 끝 4바이트가 머리 lsn의 하위 4바이트와 같음: {'예' if same else '아니오(쓰다 만 페이지)'}")
    if fh["type"] not in (17855, 17853):
        return
    ih = index_header(p)
    print(f"[INDEX 머리 38~93] index_id={ih['index_id']} level={ih['level']} n_recs={ih['n_recs']} "
          f"n_heap={ih['n_heap']} n_dir_slots={ih['n_dir_slots']} heap_top={ih['heap_top']} "
          f"garbage={ih['garbage']}바이트 형식={'COMPACT' if ih['compact'] else 'REDUNDANT'}")
    print("[레코드 사슬] offset  heap_no  상태        info      n_owned  next(상대)")
    for r in walk_records(p):
        print(f"             {r['offset']:>6}  {r['heap_no']:>7}  {STATUS[r['status']]:<10}  {info_text(r['info']):<8}  {r['n_owned']:>7}  {r['next_rel']:>+6}")
    slots = [u16(p, PAGE - 8 - 2 * (i + 1)) for i in range(ih["n_dir_slots"])]
    print(f"[페이지 디렉터리 끝에서부터] 슬롯 {len(slots)}개 → offset {slots}")

# --- .ibd: 레코드 값 해석 -----------------------------------------------------

def parse_cols(spec: str):
    cols = []
    for item in spec.split(","):
        name, typ = item.split(":")
        nullable = typ.endswith("?")
        typ = typ.rstrip("?")
        cols.append((name, typ, nullable))
    return cols


def decode_int(b: bytes) -> int:
    # InnoDB는 부호 있는 정수의 부호 비트를 뒤집어 big-endian으로 저장(정렬을 바이트 비교로 하려고)
    bits = 8 * len(b)
    v = int.from_bytes(b, "big") ^ (1 << (bits - 1))
    return v - (1 << bits) if v >= 1 << (bits - 1) else v


def cmd_rows(a) -> None:
    """클러스터 인덱스 리프의 레코드를 열 단위로 해석. PK는 첫 열 하나만 지원."""
    data = read_pages(Path(a.file))
    p = page_of(data, a.page)
    cols = parse_cols(a.cols)
    nullables = [c for c in cols if c[2]]
    # utf8mb4 같은 가변 폭 문자셋에서는 CHAR(n)도 가변 길이로 저장됨(DYNAMIC/COMPACT)
    varcols = [c for c in cols if c[1] in ("varchar", "char")]
    nbytes_null = (len(nullables) + 7) // 8
    for r in walk_records(p):
        if r["status"] != 0:
            continue
        off = r["offset"]
        cur = off - 5 - nbytes_null
        nullbits = int.from_bytes(p[cur:off - 5][::-1], "little") if nbytes_null else 0
        is_null = {}
        for i, c in enumerate(nullables):
            is_null[c[0]] = bool(nullbits >> i & 1)
        lens = {}
        for c in varcols:
            if is_null.get(c[0]):
                continue
            cur -= 1
            lens[c[0]] = p[cur]  # 짧은 값(127바이트 이하)만: 길이 1바이트
        header_bytes = off - cur
        parts = [("가변길이", p[cur:off - 5 - nbytes_null])]
        if nbytes_null:
            parts.append(("NULL비트", p[off - 5 - nbytes_null:off - 5]))
        parts.append(("머리5", p[off - 5:off]))
        pos = off
        out = []
        for idx, (name, typ, _nullable) in enumerate(cols):
            start = pos
            if is_null.get(name):
                out.append(f"{name}=NULL")
            elif typ == "int":
                out.append(f"{name}={decode_int(p[pos:pos + 4])}")
                pos += 4
            elif typ in ("varchar", "char"):
                n = lens[name]
                out.append(f"{name}='{p[pos:pos + n].decode()}'")
                pos += n
            elif typ.startswith("char"):
                n = int(typ[4:])
                out.append(f"{name}='{p[pos:pos + n].decode()}'")
                pos += n
            parts.append((name, p[start:pos]))
            if idx == 0:  # PK 뒤에 숨은 열 두 개
                trx = u48(p, pos)
                roll = int.from_bytes(p[pos + 6:pos + 13], "big")
                kind = "insert" if roll >> 55 else "update"
                out.append(f"DB_TRX_ID={trx}")
                out.append(f"DB_ROLL_PTR={kind}(rseg={(roll >> 48) & 0x7F} undo_page={(roll >> 16) & 0xFFFFFFFF} undo_offset={roll & 0xFFFF})")
                parts.append(("DB_TRX_ID 6바이트", None))
                parts.append(("DB_ROLL_PTR 7바이트", None))
                pos += 13
        print(f"offset {off}: 앞쪽 머리 {header_bytes}바이트, {info_text(r['info'])}, " + " ".join(out))
        if a.hex:
            print("    " + " | ".join(f"{k} {v.hex(' ')}" if v is not None else k for k, v in parts if v is None or len(v)))

# --- .ibd: SDI(테이블 정의 JSON) ---------------------------------------------

def cmd_sdi(a) -> None:
    data = read_pages(Path(a.file))
    for n in range(len(data) // PAGE):
        p = page_of(data, n)
        if fil_header(p)["type"] != 17853 or index_header(p)["level"] != 0:
            continue
        # 삭제 표시된 SDI 레코드(ALTER 전 옛 정의, purge 대기)는 건너뜀
        recs = sorted((r for r in walk_records(p) if r["status"] == 0 and not r["info"] & 0x2),
                      key=lambda r: u32(p, r["offset"]))
        for r in recs:
            off = r["offset"]
            # SDI 레코드: type(4) id(8) DB_TRX_ID(6) DB_ROLL_PTR(7) 원래 길이(4) 압축 길이(4) 데이터
            sdi_type, sdi_id = u32(p, off), u64(p, off + 4)
            ulen, clen = u32(p, off + 25), u32(p, off + 29)
            blob = p[off + 33:off + 33 + clen]
            obj = json.loads(zlib.decompress(blob))
            kind = {1: "테이블", 2: "테이블스페이스"}.get(sdi_type, str(sdi_type))
            print(f"SDI 레코드(page {n}): 종류={kind}(type {sdi_type}) sdi_id={sdi_id} zlib_bytes={clen} → json_bytes={ulen}")
            dd = obj["dd_object"]
            if obj["dd_object_type"] == "Table":
                print(f"  테이블 {dd['name']} 엔진 {dd['engine']} row_format={dd['row_format']}(2=DYNAMIC) mysqld_version_id={obj['mysqld_version_id']}")
                for c in dd["columns"]:
                    hidden = {1: "보임", 2: "숨김(SE)", 3: "숨김(SQL)", 4: "숨김(사용자)"}.get(c["hidden"], c["hidden"])
                    priv = dict(kv.split("=", 1) for kv in c.get("se_private_data", "").split(";") if "=" in kv)
                    extra = ""
                    if "version_added" in priv:
                        extra = f"  [INSTANT 추가: version_added={priv['version_added']}, 옛 행에 쓸 기본값 바이트={priv.get('default', '-')}]"
                    if "version_dropped" in priv:
                        extra += f"  [INSTANT 삭제: version_dropped={priv['version_dropped']}]"
                    print(f"  열 {c['ordinal_position']}: {c['name']:<12} {c['column_type_utf8']:<14} {hidden}{extra}")
                for i in dd["indexes"]:
                    print(f"  인덱스 {i['name']}: " + ", ".join(
                        f"{dd['columns'][e['column_opx']]['name']}{'' if e['hidden'] is False else '(숨김)'}" for e in i["elements"]))
            else:
                print(f"  {obj['dd_object_type']} {dd.get('name')}")

# --- redo -------------------------------------------------------------------

def cmd_redo(a) -> None:
    b = Path(a.file).read_bytes()
    blk = 512
    fmt, start_lsn = u32(b, 0), u64(b, 8)
    creator = b[16:48].split(b"\0")[0].decode()
    flags = u32(b, 48)
    print(f"파일 {Path(a.file).name}: {len(b)} 바이트 = 블록 {len(b) // blk}개(512바이트)")
    # LOG_HEADER_FLAG_* n은 비트 (n-1): 1 NO_LOGGING, 2 CRASH_UNSAFE, 3 NOT_INITIALIZED, 4 FILE_FULL
    ftxt = ",".join(n for i, n in ((1, "NO_LOGGING"), (2, "CRASH_UNSAFE"), (3, "NOT_INITIALIZED"), (4, "FILE_FULL")) if flags >> (i - 1) & 1) or "없음"
    print(f"[블록 0 파일 머리] format={fmt} start_lsn={start_lsn} creator='{creator}' header_flags={ftxt}")
    for name, off in (("블록 1 체크포인트1", blk), ("블록 3 체크포인트2", 3 * blk)):
        print(f"[{name}] checkpoint_lsn={u64(b, off + 8)}")
    print("[블록 2] 암호화 정보 자리(암호화 안 하면 0으로 채움): " + ("모두 0" if b[2 * blk:3 * blk] == bytes(blk) else "값 있음"))
    # 예비 파일은 옛 파일을 재활용하므로 뒤쪽에 예전 내용이 남아 있음.
    # 블록 번호가 이 파일의 LSN과 맞는 블록만 이어서 세고, 처음 어긋나는 곳을 redo의 끝으로 봄.
    used = 0
    last = None
    for i in range(4, len(b) // blk):
        o = i * blk
        lsn = start_lsn + (i - 4) * blk
        hdr_no, data_len = u32(b, o) & 0x3FFFFFFF, u16(b, o + 4)
        if hdr_no != 1 + (lsn // blk) % 0x40000000 or data_len == 0:
            break
        used += 1
        last = (hdr_no, data_len, u16(b, o + 6), u32(b, o + 8), u32(b, o + 508), lsn)
    print(f"data_blocks={used} (블록 번호가 LSN과 이어지는 블록. 그 뒤는 재활용 전의 옛 내용)")
    if last:
        no, dl, frg, ep, crc, lsn = last
        print(f"[마지막 유효 블록] 머리 12바이트: hdr_no={no} data_len={dl} first_rec_group={frg} epoch={ep} / 꼬리 4바이트: crc32c=0x{crc:08x} / 블록 시작 lsn={lsn}")
    if a.lsn:
        want = int(a.lsn)
        off = 2048 + (want - start_lsn)
        if not (2048 <= off < len(b)):
            print(f"LSN이 이 파일 범위 밖(다음 파일에 있음)")
        else:
            blk_off = off - off % blk
            hdr = u32(b, blk_off) & 0x3FFFFFFF
            expect = 1 + (want // blk) % 0x40000000
            print(f"LSN → 파일 위치: offset = 2048 + (LSN − start_lsn), 그 블록에 적힌 번호가 LSN/512+1과 같음: {'예' if hdr == expect else '아니오'}")


# --- doublewrite --------------------------------------------------------------

def cmd_dblwr(a) -> None:
    """doublewrite 파일(들)에서 페이지 사본을 찾고, 원하면 .ibd의 같은 페이지와 바이트 비교."""
    rows = []
    total = 0
    for f in a.files:
        data = Path(f).read_bytes()
        total += len(data) // PAGE
        for i in range(len(data) // PAGE):
            p = data[i * PAGE:(i + 1) * PAGE]
            if p == bytes(PAGE):
                continue
            h = fil_header(p)
            rows.append((Path(f).name, i, h["space_id"], h["page_no"], type_name(h["type"]), p))
    print(f"doublewrite 파일 {len(a.files)}개, 슬롯 {total}개(16KiB씩), filled_slots={len(rows)}")
    if a.space is None:
        return
    found = sorted({(pno, t) for _, _, sp, pno, t, _ in rows if sp == a.space})
    if a.page is None:
        print(f"space_id={a.space}의 페이지 사본: " + (", ".join(f"page {pno} {t}" for pno, t in found) or "없음"))
    if a.page is not None and a.ibd:
        target = page_of(read_pages(Path(a.ibd)), a.page)
        same = any(sp == a.space and pno == a.page and p == target for _, _, sp, pno, _, p in rows)
        print(f"page {a.page} 사본이 {Path(a.ibd).name}의 page {a.page}와 16384바이트 모두 같음: {'예' if same else '아니오'}")


# --- binlog -------------------------------------------------------------------

def packed_int(b: bytes, o: int):
    f = b[o]
    if f < 251:
        return f, o + 1
    if f == 252:
        return struct.unpack_from("<H", b, o + 1)[0], o + 3
    if f == 253:
        return int.from_bytes(b[o + 1:o + 4], "little"), o + 4
    return struct.unpack_from("<Q", b, o + 1)[0], o + 9


def rows_text(body: bytes, cols, typ: int) -> str:
    """ROWS 이벤트 v2의 행 이미지를 값으로. LONG·STRING(CHAR)·VARCHAR만 해석."""
    if not cols:
        return f"행 이미지 {len(body) - 10}바이트"
    o = 8
    extra = struct.unpack_from("<H", body, o)[0]
    o += extra
    n, o = packed_int(body, o)
    nb = (n + 7) // 8
    o += nb * (2 if typ == 31 else 1)  # 포함 열 비트맵(UPDATE는 전·후 두 개)
    images = []
    try:
        while o < len(body):
            nulls = int.from_bytes(body[o:o + nb], "little")
            o += nb
            vals = []
            for i, (t, m) in enumerate(cols):
                if nulls >> i & 1:
                    vals.append("NULL")
                elif t == 3:
                    vals.append(str(struct.unpack_from("<i", body, o)[0])); o += 4
                elif t in (15, 254):
                    if (m or 0) > 255:
                        ln = struct.unpack_from("<H", body, o)[0]; o += 2
                    else:
                        ln = body[o]; o += 1
                    vals.append("'" + body[o:o + ln].decode() + "'"); o += ln
                else:
                    raise ValueError
            images.append("(" + ", ".join(vals) + ")")
    except (ValueError, struct.error, UnicodeDecodeError):
        return f"행 이미지 {len(body) - 10}바이트"
    if typ == 31:
        return " ; ".join(f"전 {images[i]} → 후 {images[i + 1]}" for i in range(0, len(images) - 1, 2))
    return "행 " + ", ".join(images)


def uuid_text(raw: bytes) -> str:
    h = raw.hex()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"


def cmd_binlog(a) -> None:
    b = Path(a.file).read_bytes()
    if b[:4] != b"\xfebin":
        sys.exit("binlog 매직(0xFE 'bin')이 아님")
    print(f"파일 {Path(a.file).name}: {len(b)} 바이트, 매직 fe 62 69 6e")
    if not a.no_pos:
        print("  pos   유형                크기  server_id  next_pos  내용")
    pos = 4
    checksum = 0
    tables: dict[int, list] = {}
    while pos + 19 <= len(b):
        ts, typ, sid, size, nxt, flags = struct.unpack_from("<IBIIIH", b, pos)
        body = b[pos + 19:pos + size - checksum]
        name = BINLOG_TYPES.get(typ, f"type{typ}")
        info = ""
        if typ == 15:
            raw = b[pos + 19:pos + size]  # FORMAT_DESCRIPTION은 앞 이벤트 설정과 무관하게 원본 그대로 봄
            ver = raw[2:52].split(b"\0")[0].decode()
            hlen = raw[56]
            # 본문 끝 = 체크섬 알고리즘 1바이트(1=CRC32) + 이 이벤트의 CRC32 4바이트
            checksum = 4 if raw[-5] == 1 else 0
            info = f"server_version={ver} 머리길이={hlen} 체크섬={'CRC32(이벤트마다 끝 4바이트)' if checksum else '없음'}"
        elif typ in (33, 34):
            gno = struct.unpack_from("<q", body, 17)[0]
            last_c, seq = struct.unpack_from("<qq", body, 26)
            info = f"GTID {uuid_text(body[1:17])}:{gno} last_committed={last_c} sequence_number={seq}"
        elif typ == 2:
            dblen, _err, svlen = body[8], struct.unpack_from("<H", body, 9)[0], struct.unpack_from("<H", body, 11)[0]
            o = 13 + svlen
            db = body[o:o + dblen].decode()
            q = body[o + dblen + 1:].decode(errors="replace")
            info = f"db={db or '-'} query={q[:60]}"
        elif typ == 19:
            tid = int.from_bytes(body[0:6], "little")
            o = 8
            dl = body[o]
            db = body[o + 1:o + 1 + dl].decode()
            o += 2 + dl
            tl = body[o]
            tb = body[o + 1:o + 1 + tl].decode()
            o += 2 + tl
            ncol, o = packed_int(body, o)
            types = list(body[o:o + ncol])
            names = {1: "TINY", 2: "SHORT", 3: "LONG", 8: "LONGLONG", 12: "DATETIME", 15: "VARCHAR",
                     246: "NEWDECIMAL", 252: "BLOB", 253: "VAR_STRING", 254: "STRING", 17: "TIMESTAMP2", 18: "DATETIME2"}
            o += ncol
            _mlen, o = packed_int(body, o)
            meta = []
            for t in types:  # 열 메타데이터: VARCHAR=최대 바이트 2(LE), STRING=실제유형1+길이1, LONG=없음
                if t == 15:
                    meta.append(struct.unpack_from("<H", body, o)[0]); o += 2
                elif t == 254:
                    meta.append(body[o + 1]); o += 2
                else:
                    meta.append(None)
            tables[tid] = list(zip(types, meta))
            info = f"table_id={tid} {db}.{tb} 열 {ncol}개 유형=" + ",".join(names.get(t, str(t)) for t in types)
        elif typ in (30, 31, 32):
            tid = int.from_bytes(body[0:6], "little")
            info = f"table_id={tid} " + rows_text(body, tables.get(tid), typ)
        elif typ == 16:
            info = f"xid={struct.unpack_from('<Q', body, 0)[0]}"
        elif typ == 35:
            n = struct.unpack_from("<Q", body, 0)[0]
            info = f"이전 파일까지의 GTID 집합 {n}개 UUID"
        elif typ == 4:
            # relay log 안의 ROTATE는 체크섬 유무가 파일 앞 FORMAT_DESCRIPTION과 다를 수 있어 이름 부분만 추림
            nm = body[8:].decode(errors="replace")
            nm = nm[:next((i for i, ch in enumerate(nm) if not (ch.isalnum() or ch in "._-")), len(nm))]
            info = f"다음 파일 {nm} pos {struct.unpack_from('<Q', body, 0)[0]}"
        if pos >= a.start:
            if a.no_pos:
                print(f"{name:<18}  server_id {sid}  {info}")
            else:
                print(f"{pos:>5}   {name:<18}  {size:>4}  {sid:>9}  {nxt:>8}  {info}")
        if size == 0:
            break
        pos += size

# --- main -----------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("space", help=".ibd 페이지 목록과 유형")
    s.add_argument("file")
    s.add_argument("--limit", type=int, default=16, help="자세히 보일 앞쪽 페이지 수")
    s.set_defaults(fn=cmd_space)
    s = sub.add_parser("page", help="한 페이지의 머리·레코드 사슬·디렉터리")
    s.add_argument("file")
    s.add_argument("page", type=int)
    s.set_defaults(fn=cmd_page)
    s = sub.add_parser("rows", help="클러스터 인덱스 리프 레코드를 열로 해석")
    s.add_argument("file")
    s.add_argument("page", type=int)
    s.add_argument("--cols", required=True, help="예: id:int,code:char4,note:varchar?  (?=NULL 허용)")
    s.add_argument("--hex", action="store_true")
    s.set_defaults(fn=cmd_rows)
    s = sub.add_parser("sdi", help=".ibd 안의 테이블 정의(SDI JSON)")
    s.add_argument("file")
    s.set_defaults(fn=cmd_sdi)
    s = sub.add_parser("redo", help="#ib_redoN 파일 머리·체크포인트·블록")
    s.add_argument("file")
    s.add_argument("--lsn")
    s.set_defaults(fn=cmd_redo)
    s = sub.add_parser("dblwr", help="doublewrite 파일의 페이지 사본")
    s.add_argument("files", nargs="+")
    s.add_argument("--space", type=int)
    s.add_argument("--page", type=int)
    s.add_argument("--ibd", help="비교할 .ibd 복사본")
    s.set_defaults(fn=cmd_dblwr)
    s = sub.add_parser("binlog", help="binlog 이벤트 목록")
    s.add_argument("file")
    s.add_argument("--start", type=int, default=0, help="이 위치부터 출력")
    s.add_argument("--no-pos", action="store_true", help="위치·크기 칸 없이(relay log처럼 위치가 실행마다 다를 때)")
    s.set_defaults(fn=cmd_binlog)
    a = ap.parse_args(argv)
    a.fn(a)
    return 0


if __name__ == "__main__":
    import signal
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # `| head`로 잘라 읽어도 Traceback 없이 끝냄
    raise SystemExit(main())
