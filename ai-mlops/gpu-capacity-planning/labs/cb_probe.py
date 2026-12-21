#!/usr/bin/env python3
"""Capacity Block 가용 수량을 이진 탐색으로 추정합니다 (조회만, 구매하지 않음).

DescribeCapacityBlockOfferings는 "이 수량·기간으로 예약 가능한 오퍼링이 있나?"만 답하고
남은 수량은 알려 주지 않습니다. 그래서 InstanceCount를 1~64 사이에서 이진 탐색합니다.
조회 API는 무료입니다. AWS CLI v2가 필요합니다.

    python3 cb_probe.py --type p5.48xlarge --hours 24 --region us-east-2
    python3 cb_probe.py --mock 13          # AWS 없이 탐색 과정만 보기 (가용 13대라고 가정)
"""
import argparse, json, subprocess, sys


def offerings(itype, count, hours, region):
    out = subprocess.run(
        ["aws", "ec2", "describe-capacity-block-offerings", "--region", region,
         "--instance-type", itype, "--instance-count", str(count),
         "--capacity-duration-hours", str(hours), "--output", "json"],
        capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(out.stderr.strip())
    return json.loads(out.stdout).get("CapacityBlockOfferings", [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--type", default="p5.48xlarge")
    ap.add_argument("--hours", type=int, default=24, help="24~336 (1일 단위) 또는 168의 배수")
    ap.add_argument("--region", default="us-east-2")
    ap.add_argument("--max", type=int, default=64)
    ap.add_argument("--mock", type=int, help="AWS 대신 '가용 N대'로 가정")
    a = ap.parse_args()

    def probe(n):
        if a.mock is not None:
            return [{"InstanceCount": n, "UpfrontFee": f"{n*1000:.2f}", "StartDate": "mock",
                     "AvailabilityZone": "mock-1a"}] if n <= a.mock else []
        return offerings(a.type, n, a.hours, a.region)

    lo, hi, best, calls = 1, a.max, None, 0
    while lo <= hi:
        mid = (lo + hi) // 2
        offs = probe(mid)
        calls += 1
        mark = f"있음 ({len(offs)}개)" if offs else "없음"
        print(f"  InstanceCount={mid:2d} → {mark}")
        if offs:
            best = (mid, min(offs, key=lambda o: float(o["UpfrontFee"])))
            lo = mid + 1
        else:
            hi = mid - 1
    if not best:
        print(f"{a.type} {a.hours}시간: 1대도 예약 가능한 블록 없음 (조회 {calls}회)")
        return
    n, o = best
    fee = float(o["UpfrontFee"])
    print(f"{a.type} {a.hours}시간: 최대 {n}대까지 예약 가능 (조회 {calls}회)")
    print(f"  가장 싼 {n}대 블록: {o.get('AvailabilityZone')} 시작 {o.get('StartDate')} 선불 ${fee:,.2f}"
          f" = 대당 시간당 ${fee / n / a.hours:,.2f}")


if __name__ == "__main__":
    main()
