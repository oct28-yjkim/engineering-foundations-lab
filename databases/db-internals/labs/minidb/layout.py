"""04강: 저장 모델(NSM·DSM·PAX)과 컬럼 압축."""
import random
import struct
import zlib


ROWS = [(i, ["Kim", "Lee", "Park", "Choi"][i % 4], 20 + i % 30, ["Seoul", "Busan"][i % 7 == 0]) for i in range(1000)]


def cmd_nsm(args):
    """SELECT AVG(age) WHERE city='Busan' 을 행 저장(NSM)과 컬럼 저장(DSM)에서 읽는 바이트."""
    page = 4096
    rec = 4 + 8 + 4 + 8                  # id int, name char(8), age int, city char(8)
    nsm_pages = -(-len(ROWS) * rec // page)
    col_bytes = {"id": 4, "name": 8, "age": 4, "city": 8}
    dsm_pages = {c: -(-len(ROWS) * b // page) for c, b in col_bytes.items()}
    need = ["age", "city"]
    print(f"행 {len(ROWS)}개, 행 크기 {rec}B, 페이지 {page}B")
    print(f"[NSM 행 저장] 한 페이지에 행 {page // rec}개. 두 컬럼만 필요해도 전 페이지 {nsm_pages}개 읽음")
    print(f"[DSM 컬럼 저장] 컬럼별 페이지 수 {dsm_pages}. 필요한 {need}만 읽으면 {sum(dsm_pages[c] for c in need)}개")
    hit = [r for r in ROWS if r[3] == "Busan"]
    print(f"결과: Busan {len(hit)}명, 평균 나이 {sum(r[2] for r in hit) / len(hit):.2f}")
    print("[OLTP] id=7 한 행 전체 읽기: NSM 1페이지, DSM 컬럼 4개에서 1페이지씩 = 4페이지(튜플 재조립 비용)")
    print("[PAX] 페이지 안에서만 컬럼별로 묶음: 한 페이지 = 한 행 그룹, 그 안은 컬럼 순서 (Parquet row group과 같은 생각)")


def rle(col):
    out = []
    for v in col:
        if out and out[-1][0] == v:
            out[-1][1] += 1
        else:
            out.append([v, 1])
    return out


def bitpack_width(vals):
    return max(1, max(vals).bit_length())


def cmd_compress(args):
    random.seed(7)
    sorted_city = sorted(r[3] for r in ROWS)
    names = [r[1] for r in ROWS]
    ages = [r[2] for r in ROWS]
    ts = [1_700_000_000 + i * 60 + random.randint(0, 3) for i in range(1000)]

    print("[1] RLE (run-length): 정렬된 city 컬럼")
    runs = rle(sorted_city)
    print(f"  원본 {len(sorted_city)}개 값 -> (값, 개수) {runs}. 정렬해야 효과가 큼")
    print(f"  정렬 안 된 city: run {len(rle([r[3] for r in ROWS]))}개")

    print("\n[2] 사전(dictionary) 인코딩: name 컬럼")
    dic = {v: i for i, v in enumerate(sorted(set(names)))}
    codes = [dic[v] for v in names]
    raw = sum(len(v) for v in names)
    w = bitpack_width(codes)
    print(f"  사전 {dic}, 코드 앞 8개 {codes[:8]}")
    print(f"  원본 문자열 {raw}B -> 코드 {w}비트 x {len(codes)} = {w * len(codes) // 8}B + 사전. "
          "사전을 정렬해 두면 name > 'L' 같은 범위 조건을 코드로 바로 비교 가능")

    print("\n[3] 비트 패킹: age 컬럼(20~49)")
    w = bitpack_width(ages)
    print(f"  int32 {4 * len(ages)}B -> {w}비트씩 = {w * len(ages) // 8}B")

    print("\n[4] 델타 + 비트 패킹: 1분 간격 타임스탬프")
    deltas = [ts[0]] + [b - a for a, b in zip(ts, ts[1:])]
    w = bitpack_width(deltas[1:])
    print(f"  앞 4개 {ts[:4]} -> 기준값 {deltas[0]} + 차이 {deltas[1:4]}...")
    print(f"  int64 {8 * len(ts)}B -> 8B + {w}비트 x {len(ts) - 1} = {8 + w * (len(ts) - 1) // 8}B")

    print("\n[5] 비트맵 인코딩: city 값마다 비트 벡터 하나 (값 종류가 적을 때만)")
    bm = {c: sum(1 << i for i, r in enumerate(ROWS) if r[3] == c) for c in ("Seoul", "Busan")}
    for c, b in bm.items():
        print(f"  {c:5}: 1의 개수 {bin(b).count('1')}, 앞 16비트 {format(b & 0xFFFF, '016b')[::-1]}")
    print(f"  비트맵 2개 = {2 * len(ROWS) // 8}B. 값이 1만 종류면 1만 x 1000비트 = 1.25MB -> 손해")

    print("\n[6] 범용 압축(zlib)과 비교: 블록 단위라 압축을 풀어야 읽을 수 있음")
    blob = ",".join(names).encode()
    print(f"  name CSV {len(blob)}B -> zlib {len(zlib.compress(blob))}B. 하지만 쿼리 시 전부 풀어야 함(사전·RLE는 압축된 채 비교 가능)")
