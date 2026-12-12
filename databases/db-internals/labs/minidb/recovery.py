"""14강: WAL과 ARIES 복구(분석 -> 재실행 -> 취소, CLR)."""

LOG = [
    # lsn, txn, type, page, before, after, prev
    (10, "T1", "BEGIN", None, None, None, None),
    (20, "T1", "UPDATE", "P1", "A=1", "A=2", 10),
    (30, "T2", "BEGIN", None, None, None, None),
    (40, "T2", "UPDATE", "P2", "B=5", "B=6", 30),
    (50, None, "CKPT", None, None, None, None),
    (60, "T1", "UPDATE", "P3", "C=7", "C=8", 20),
    (70, "T1", "COMMIT", None, None, None, 60),
    (80, "T3", "BEGIN", None, None, None, None),
    (90, "T3", "UPDATE", "P1", "A=2", "A=3", 80),
    (100, "T2", "UPDATE", "P3", "C=8", "C=9", 40),
]
# 크래시 시점에 디스크에 내려간 페이지와 pageLSN (steal: 미커밋 변경도 일부 내려감)
DISK = {"P1": 20, "P2": 40, "P3": 0}


def cmd_aries(args):
    print("로그(크래시 직전까지 flush됨):")
    for lsn, t, ty, p, b, a, prev in LOG:
        print(f"  LSN {lsn:3} {t or '-':3} {ty:7} {p or '':3} {b or '':4} -> {a or '':4} prevLSN={prev}")
    print(f"디스크 페이지 pageLSN: {DISK}\n")

    # 1) 분석: 체크포인트부터 앞으로 읽으며 ATT(활성 트랜잭션), DPT(더티 페이지) 재구성
    att, dpt = {"T1": 20, "T2": 40}, {"P1": 20, "P2": 40}     # 체크포인트 기록 내용
    print(f"[1 분석] 체크포인트(LSN 50)의 ATT={att}, DPT={dpt}에서 시작")
    for lsn, t, ty, p, *_ in LOG:
        if lsn <= 50:
            continue
        if ty == "COMMIT":
            att.pop(t, None)
            print(f"  LSN {lsn}: {t} 커밋 -> ATT에서 제거")
        elif t:
            att[t] = lsn
            if p and p not in dpt:
                dpt[p] = lsn
                print(f"  LSN {lsn}: {p} 처음 더러워짐 -> DPT[{p}] recLSN={lsn}")
    print(f"  결과 ATT(lastLSN)={att}  DPT(recLSN)={dpt}")

    # 2) 재실행: min(recLSN)부터 모든 변경 재적용(패자 것도). pageLSN >= lsn 이면 건너뜀
    start = min(dpt.values())
    pages = dict(DISK)
    print(f"\n[2 재실행] min(recLSN)={start}부터, 커밋 여부와 상관없이 '역사 반복'")
    for lsn, t, ty, p, b, a, _ in LOG:
        if lsn < start or ty != "UPDATE":
            continue
        if p not in dpt or lsn < dpt[p] or pages[p] >= lsn:
            print(f"  LSN {lsn} {p}: 건너뜀 (pageLSN {pages[p]} >= {lsn}, 이미 디스크에 있음)")
            continue
        pages[p] = lsn
        print(f"  LSN {lsn} {p}: {a} 재적용, pageLSN={lsn}")

    # 3) 취소: 패자 트랜잭션을 lastLSN부터 prevLSN 사슬을 따라 거꾸로. 각 취소마다 CLR 기록
    print(f"\n[3 취소] 패자 {sorted(att)}를 큰 LSN부터 되돌림. 되돌릴 때마다 CLR(보상 로그) 추가")
    by_lsn = {r[0]: r for r in LOG}
    todo = dict(att)
    nxt = 110
    while todo:
        t, lsn = max(todo.items(), key=lambda x: x[1])
        rec = by_lsn[lsn]
        if rec[2] == "UPDATE":
            print(f"  LSN {nxt}: CLR {t} undo LSN {lsn} ({rec[3]} {rec[5]} -> {rec[4]}), undoNext={rec[6]}")
            nxt += 10
        if rec[6] is None or by_lsn[rec[6]][2] == "BEGIN":
            print(f"  LSN {nxt}: {t} END (취소 완료)")
            nxt += 10
            del todo[t]
        else:
            todo[t] = rec[6]
    print("\nCLR은 undoNext만 따라가므로 취소 도중 또 크래시가 나도 같은 일을 두 번 되돌리지 않음")


def cmd_policy(args):
    print("버퍼 풀 정책과 필요한 로그")
    print("  | 정책 | 미커밋 페이지를 디스크에 써도 되나(steal) | 커밋 시 페이지를 꼭 내려야 하나(force) | 필요 |")
    rows = [("no-steal + force", "아니오", "예", "로그 없음(그림자 페이징). 느림, 메모리 한계"),
            ("steal + no-force", "예", "아니오", "undo + redo 로그 = WAL. 대부분의 DB")]
    for r in rows:
        print("  | " + " | ".join(r) + " |")
    print("\n그룹 커밋: 커밋 여러 개를 모아 fsync 1번")
    for n in (1, 8, 64):
        print(f"  fsync 1회 2ms, 한 번에 {n:2}개 커밋 -> 최대 {n * 500:,} 커밋/초")
