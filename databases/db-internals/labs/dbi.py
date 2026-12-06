#!/usr/bin/env python3
"""CMU 15-445 DB 내부 구조 LAB. 표준 라이브러리만 사용(설치 불필요, 각 명령 1초 이내).
사용: python3 dbi.py <명령> [옵션]    명령 목록: python3 dbi.py list
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from minidb import storage, buffer, layout, hashing, btree, execution, optimizer, txn, recovery, distributed, sqldemo  # noqa: E402

COMMANDS = {
    "sql": (sqldemo.cmd_sql, "01 관계 대수·SQL을 sqlite3로", []),
    "page": (storage.cmd_page, "02 슬롯 페이지 삽입·삭제·압축", [("--size", int, 128)]),
    "tuple": (storage.cmd_tuple, "02 튜플 바이트 레이아웃(NULL 비트맵, 정렬, 긴 문자열)", []),
    "lsm": (storage.cmd_lsm, "02 LSM 트리 쓰기·읽기·병합", [("--memtable", int, 4), ("--fanout", int, 3)]),
    "buffer": (buffer.cmd_buffer, "03 교체 정책 추적", [("--frames", int, 3), ("--seq", str, "A B C A B D A B E A B C"),
                                                    ("--policy", str, "lru,clock,lru2,arc")]),
    "flood": (buffer.cmd_flood, "03 순차 범람(sequential flooding)", [("--frames", int, 6), ("--hot", int, 3), ("--scan", int, 20)]),
    "nsm": (layout.cmd_nsm, "04 행 저장 vs 컬럼 저장 읽기량", []),
    "compress": (layout.cmd_compress, "04 RLE·사전·비트패킹·델타·비트맵", []),
    "probe": (hashing.cmd_probe, "05 선형 탐사·로빈 후드·쿠쿠", [("--slots", int, 8), ("--keys", int, 7)]),
    "extendible": (hashing.cmd_extendible, "05 확장 해싱", [("--bucket", int, 2), ("--keys", str, "1 4 5 7 12 9 13 6")]),
    "linear": (hashing.cmd_linear, "05 선형 해싱", [("--bucket", int, 2), ("--keys", str, "4 8 12 5 9 13 17 21 6 1")]),
    "btree": (btree.cmd_btree, "06 B+트리 분할·검색·범위", [("--order", int, 4), ("--keys", str, "10 20 30 40 50 60 70 80 25 35"),
                                                     ("--find", int, 35), ("--range", int, (20, 55))]),
    "fanout": (btree.cmd_fanout, "06 팬아웃과 높이", [("--page", int, 8192), ("--entry", int, 16)]),
    "crab": (btree.cmd_crab, "07 래치 크래빙", [("--order", int, 4), ("--keys", str, "10 20 30 40 50 60 70"),
                                           ("--find", int, 60), ("--insert", int, 45)]),
    "sort": (execution.cmd_sort, "08 외부 병합 정렬 패스 수", [("--pages", int, 108), ("--buffers", int, 5)]),
    "joincost": (execution.cmd_joincost, "09 조인 알고리즘 I/O 비용", [("--M", int, 1000), ("--m", int, 100000), ("--N", int, 500),
                                                              ("--n", int, 40000), ("--B", int, 100), ("--io-ms", float, 0.1)]),
    "join": (execution.cmd_join, "09 중첩 루프·해시·정렬-병합 실제 실행", [("--r", int, 300), ("--s", int, 1000)]),
    "model": (execution.cmd_model, "10 반복자 vs 벡터화 호출 수", [("--rows", int, 100000), ("--batch", int, 1024)]),
    "hist": (optimizer.cmd_hist, "11 히스토그램 선택도", [("--lo", int, 10), ("--hi", int, 30), ("--buckets", int, 10)]),
    "indep": (optimizer.cmd_indep, "11 독립 가정 오류", []),
    "selinger": (optimizer.cmd_selinger, "11 Selinger DP 조인 순서", []),
    "serial": (txn.cmd_serial, "12 선행 그래프·충돌 직렬성", [("--schedule", str, "T1:R(A) T2:W(A) T2:R(B) T1:W(B)")]),
    "2pl": (txn.cmd_2pl, "12 2PL 교착 탐지·예방", [("--schedule", str, "T1:W(A) T2:W(B) T1:W(B) T2:W(A)")]),
    "occ": (txn.cmd_occ, "13 OCC 검증", []),
    "mvcc": (txn.cmd_mvcc, "13 스냅숏 격리 쓰기 치우침", []),
    "aries": (recovery.cmd_aries, "14 ARIES 분석·재실행·취소", []),
    "policy": (recovery.cmd_policy, "14 steal/force, 그룹 커밋", []),
    "partition": (distributed.cmd_partition, "15 mod N·일관 해싱·랑데부", [("--keys", int, 10000), ("--nodes", int, 4), ("--vnodes", int, 64)]),
    "2pc": (distributed.cmd_2pc, "15 2단계 커밋", [("--votes", str, "N1=ok,N2=ok,N3=ok")]),
    "quorum": (distributed.cmd_quorum, "15 과반 합의", [("--n", int, 5), ("--alive", int, 3)]),
    "djoin": (distributed.cmd_djoin, "15 분산 조인 전송량", [("--r", int, 10_000_000), ("--s", int, 50_000), ("--nodes", int, 8)]),
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("list", "-h", "--help"):
        for name, (_, desc, _) in COMMANDS.items():
            print(f"  {name:11} {desc}")
        return
    name = sys.argv[1]
    if name not in COMMANDS:
        sys.exit(f"알 수 없는 명령: {name}. python3 dbi.py list")
    fn, desc, opts = COMMANDS[name]
    p = argparse.ArgumentParser(prog=f"dbi {name}", description=desc)
    for flag, typ, default in opts:
        if isinstance(default, tuple):
            p.add_argument(flag, type=typ, nargs=len(default), default=default)
        else:
            p.add_argument(flag, type=typ, default=default)
    fn(p.parse_args(sys.argv[2:]))


if __name__ == "__main__":
    main()
