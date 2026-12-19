#!/usr/bin/env python3
"""12개의 독립된 교육용 예제. 클러스터 설정이나 실제 데이터에 접근하지 않는다."""
import argparse
import math
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory


def remaining(locations, offline):
    """서버 하나가 멈추면 그 서버의 모든 디스크에 접근할 수 없다."""
    return sum(host not in offline for host in locations)


def replicas():
    for label, hosts in [("같은 서버에 세 사본", "aaa"), ("서로 다른 서버에 세 사본", "abc")]:
        print(f"{label} | a 정지 후 {remaining(hosts, {'a'})}개")


def quorum():
    total = 3
    need = total // 2 + 1
    for live in (2, 1):
        result = "충족" if live >= need else "부족"
        print(f"MON {total}개 중 {live}개 응답 | 과반수 {need}개 | {result}")


def objects():
    # 실제 사진 대신 길이를 눈으로 셀 수 있는 바이트열을 사용한다.
    store = {("orders", "receipt.jpg"): b"abc", ("archive", "receipt.jpg"): b"abcd"}
    for (pool, name), data in store.items():
        print(f"{pool}/{name} | {len(data)}바이트")


def distinct_hosts(candidates, unavailable, size):
    """미리 정해 둔 후보에서 호스트 중복만 제거한다. 실제 CRUSH 해시 계산은 생략한다."""
    selected = {}
    for host, osd in candidates:
        if host not in unavailable and host not in selected:
            selected[host] = osd
            if len(selected) == size:
                break
    return selected


def placement():
    candidates = [('a', 0), ('a', 1), ('b', 2), ('c', 3), ('d', 4)]
    for label, excluded in [("기본 배치", set()), ("b 제외", {"b"})]:
        chosen = distinct_hosts(candidates, excluded, 3)
        print(label, "|", " ".join(f"osd.{n}@{h}" for h, n in chosen.items()))


def capacity():
    logical, copies, k, m = 12, 3, 4, 2
    print(f"{copies}중 복제 | 원본 {logical} GiB | 합계 {logical * copies} GiB")
    print(f"EC {k}+{m} | 원본 {logical} GiB | 합계 {logical * (k + m) / k:g} GiB")


def segments(offset, length, object_size):
    """단순 스트라이핑에서 구간을 객체 경계 기준으로 나눈다."""
    if object_size <= 0 or offset < 0 or length < 0:
        raise ValueError("객체 크기는 양수, 위치와 길이는 0 이상이어야 합니다.")
    while length:
        number, start = divmod(offset, object_size)
        take = min(length, object_size - start)
        yield number, start, take
        offset += take
        length -= take


def rbd():
    size = 4 * 1024 * 1024
    for number, start, length in segments(size - 2, 6, size):
        print(f"객체 {number} | 시작 {start} | 길이 {length}")


def rename():
    with TemporaryDirectory(prefix="efl-ceph-") as folder:
        before = Path(folder) / "receipt.jpg"
        after = before.with_name("paid.jpg")
        content = b"receipt"
        before.write_bytes(content)
        before.rename(after)
        if before.exists() or after.read_bytes() != content:
            raise RuntimeError("이름 변경 후 경로와 내용을 확인하세요.")
        print(f"이름 변경 | {before.name} → {after.name}")
        print("이전 경로 없음 | 내용 동일")


def prefix():
    shop = {"2026/receipt.jpg": b"a", "2026/return.jpg": b"b", "2025/receipt.jpg": b"c"}
    start = "2026/"
    print(f"shop | 전체 키 {len(shop)}개")
    print(f"{start} |", *sorted(key for key in shop if key.startswith(start)))


def preflight():
    # 실습 기록에 적힌 전용 디스크의 사용 여부만 확인. 운영체제에 디스크를 묻지 않는다.
    free = {"a": True, "b": True, "c": True}
    for label, available in [("후보 호스트 a, b, c", True), ("c의 디스크 사용 중", False)]:
        free["c"] = available
        stop = "" if all(free.values()) else " | 중단"
        print(f"{label} | 준비 {sum(free.values())}/{len(free)}{stop}")


def integrations():
    # 표의 연결을 연습하기 위한 예시다. 실제 CSI 핸들의 형식을 추측하지 않는다.
    claims = {"claim-shop": "pv-42"}
    targets = {"vol-17": ("volumes", "volume-17"), "pv-42": ("kube", "csi-vol-42")}
    for name, ref in (("OpenStack", "vol-17"), ("Kubernetes", "claim-shop")):
        steps = [ref]
        if ref in claims:
            steps.append(claims[ref])
        steps.append("/".join(targets[steps[-1]]))
        print(name, "|", " → ".join(steps))


def nearest_rank(samples, fraction):
    if not samples or not 0 < fraction <= 1:
        raise ValueError("측정값과 0 초과 1 이하의 비율이 필요합니다.")
    return sorted(samples)[math.ceil(len(samples) * fraction) - 1]


def metrics():
    durations = [2] * 18 + [20, 50]
    print(f"요청 {len(durations)}건 | 평균 {mean(durations):g} ms | p95 {nearest_rank(durations, 0.95)} ms")
    start, end, seconds = 1000, 1300, 5
    print(f"{seconds}초 동안 {end-start}건 | 초당 {(end-start)/seconds:g}건")


def recovery():
    original = b"receipt"
    online = {key: original for key in "abc"}

    def show(label, note=""):
        print(f"{label} | {' '.join(online)} | {len(online)}/3{note}")

    show("정상")
    del online["b"]  # 모형의 접근 가능한 사본 목록에서만 제외한다.
    show("b 정지")
    online["d"] = online["a"]
    if not all(data == original for data in online.values()):
        raise RuntimeError("복구한 내용이 원본과 다릅니다.")
    show("d에 복구", " | 내용 동일")


LESSONS = (replicas, quorum, objects, placement, capacity, rbd, rename,
           prefix, preflight, integrations, metrics, recovery)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", choices=[f"{i:02d}" for i in range(len(LESSONS))] + ["all"])
    key = parser.parse_args().lesson
    if key == "all":
        for index, lesson in enumerate(LESSONS):
            print(f"[{index:02d}]")
            lesson()
    else:
        LESSONS[int(key)]()
