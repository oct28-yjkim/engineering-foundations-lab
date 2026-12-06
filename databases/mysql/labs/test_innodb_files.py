"""innodb_files.py 단위 테스트 — 합성 바이트로 오프셋 해석을 확인(서버 불필요)."""
import io
import struct
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import innodb_files as f  # noqa: E402

PAGE = f.PAGE


def compact_page(records):
    """INDEX 페이지 하나: records = [(heap_no, info, payload_bytes)], 키 순서대로 사슬 연결."""
    p = bytearray(PAGE)
    struct.pack_into(">I", p, 4, 4)            # page_no
    struct.pack_into(">II", p, 8, 0xFFFFFFFF, 0xFFFFFFFF)
    struct.pack_into(">Q", p, 16, 123456789)   # lsn
    struct.pack_into(">H", p, 24, 17855)       # INDEX
    struct.pack_into(">I", p, 34, 7)           # space id
    struct.pack_into(">I", p, PAGE - 4, 123456789 & 0xFFFFFFFF)
    h = 38
    struct.pack_into(">H", p, h + 0, 2)
    struct.pack_into(">H", p, h + 4, 0x8000 | (2 + len(records)))
    struct.pack_into(">H", p, h + 16, len(records))
    struct.pack_into(">Q", p, h + 28, 42)      # index id
    offs = []
    pos = 120
    for heap_no, info, payload in records:
        origin = pos + 5
        p[origin:origin + len(payload)] = payload
        p[origin - 5] = info << 4
        struct.pack_into(">H", p, origin - 4, heap_no << 3)
        offs.append(origin)
        pos = origin + len(payload)
    chain = [99] + offs + [112]
    for a, b in zip(chain, chain[1:]):
        struct.pack_into(">h", p, a - 2, b - a)
    struct.pack_into(">H", p, 99 - 4, (0 << 3) | 2)
    struct.pack_into(">H", p, 112 - 4, (1 << 3) | 3)
    struct.pack_into(">H", p, PAGE - 10, 99)
    struct.pack_into(">H", p, PAGE - 12, 112)
    return bytes(p)


def run(args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        f.main(args)
    return buf.getvalue()


class IntCodec(unittest.TestCase):
    def test_sign_bit_flip(self):
        self.assertEqual(f.decode_int(bytes.fromhex("80000001")), 1)
        self.assertEqual(f.decode_int(bytes.fromhex("7fffffff")), -1)
        self.assertEqual(f.decode_int(bytes.fromhex("80000000")), 0)


class PageParsing(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        recs = [(2, 0, bytes.fromhex("80000001") + bytes(13)),
                (3, 0x2, bytes.fromhex("80000002") + bytes(13))]
        data = bytes(PAGE) * 4 + compact_page(recs)
        self.path = Path(self.tmp.name) / "t.ibd"
        self.path.write_bytes(data)

    def tearDown(self):
        self.tmp.cleanup()

    def test_chain_and_delete_mark(self):
        page = f.page_of(self.path.read_bytes(), 4)
        chain = list(f.walk_records(page))
        self.assertEqual([r["offset"] for r in chain][0], 99)
        self.assertEqual(chain[-1]["offset"], 112)
        self.assertEqual([r["heap_no"] for r in chain], [0, 2, 3, 1])
        self.assertTrue(chain[2]["info"] & 0x2)

    def test_page_command(self):
        out = run(["page", str(self.path), "4"])
        self.assertIn("index_id=42", out)
        self.assertIn("삭제표시", out)
        self.assertIn("머리 lsn의 하위 4바이트와 같음: 예", out)

    def test_rows_command(self):
        out = run(["rows", str(self.path), "4", "--cols", "id:int"])
        self.assertIn("id=1", out)
        self.assertIn("id=2", out)


class BinlogParsing(unittest.TestCase):
    def event(self, typ, body, pos):
        size = 19 + len(body) + 4
        return struct.pack("<IBIIIH", 0, typ, 8411, size, pos + size, 0) + body + b"\0\0\0\0"

    def test_events(self):
        fde_body = struct.pack("<H", 4) + b"8.4.11".ljust(50, b"\0") + bytes(4) + bytes([19]) + bytes(40) + bytes([1])
        pos = 4
        blob = b"\xfebin"
        ev = self.event(15, fde_body, pos)
        blob += ev
        pos += len(ev)
        xid = self.event(16, struct.pack("<Q", 77), pos)
        blob += xid
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "mysql-bin.000001"
            p.write_bytes(blob)
            out = run(["binlog", str(p)])
        self.assertIn("server_version=8.4.11", out)
        self.assertIn("CRC32", out)
        self.assertIn("xid=77", out)


if __name__ == "__main__":
    unittest.main()
