#!/usr/bin/env python3
"""AWS Price List(공개, 인증 불필요)에서 GPU·가속기 인스턴스의 온디맨드 시간당 요금을 뽑습니다.

    python3 prices.py                         # us-east-2, 기본 목록
    python3 prices.py --region ap-northeast-2 # 서울
    python3 prices.py --types g6e.xlarge,p5.48xlarge --region us-east-1

리전별 EC2 오퍼 CSV는 수백 MB라서 내려받지 않고 한 줄씩 읽으며 필요한 행만 고릅니다.
조건: Linux, 공유 테넌시(Shared), 사전 설치 소프트웨어 없음(NA), CapacityStatus=Used, 온디맨드.
"""
import argparse, csv, io, json, sys, urllib.request

BASE = "https://pricing.us-east-1.amazonaws.com"
DEFAULT = ("g4dn.xlarge,g4dn.12xlarge,g5.xlarge,g5.12xlarge,g6.xlarge,g6.12xlarge,"
           "g6e.xlarge,g6e.12xlarge,g6e.48xlarge,p4d.24xlarge,p5.48xlarge,p5en.48xlarge,"
           "p6-b200.48xlarge,inf2.xlarge,trn1.2xlarge,trn1.32xlarge,trn2.48xlarge")


def offer_url(region):
    with urllib.request.urlopen(f"{BASE}/offers/v1.0/aws/AmazonEC2/current/region_index.json", timeout=60) as r:
        idx = json.load(r)
    return BASE + idx["regions"][region]["currentVersionUrl"].replace(".json", ".csv")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", default="us-east-2")
    ap.add_argument("--types", default=DEFAULT)
    a = ap.parse_args()
    want = set(a.types.split(","))
    url = offer_url(a.region)
    print(f"# source: {url}", file=sys.stderr)
    rows = {}
    with urllib.request.urlopen(url, timeout=600) as r:
        text = io.TextIOWrapper(r, encoding="utf-8")
        for _ in range(5):          # 메타데이터 5줄 (FormatVersion, Disclaimer, Publication Date ...)
            meta = next(text)
            if meta.startswith('"Publication Date"'):
                print(f"# {meta.strip()}", file=sys.stderr)
        reader = csv.reader(text)
        hdr = next(reader)
        col = {name: i for i, name in enumerate(hdr)}
        for row in reader:
            it = row[col["Instance Type"]]
            if it not in want:
                continue
            if (row[col["TermType"]] == "OnDemand" and row[col["Tenancy"]] == "Shared"
                    and row[col["Operating System"]] == "Linux"
                    and row[col["Pre Installed S/W"]] == "NA"
                    and row[col["CapacityStatus"]] == "Used"
                    and row[col["operation"]] == "RunInstances"):
                price = float(row[col["PricePerUnit"]])
                if price > 0:
                    rows[it] = (price, row[col["GPU"]], row[col["GPU Memory"]],
                                row[col["vCPU"]], row[col["Memory"]])
    print(f"{'instance':18} {'USD/h':>9} {'GPU':>4} {'GPU mem':>14} {'vCPU':>5} {'memory':>9}")
    for it in sorted(rows, key=lambda k: rows[k][0]):
        p, g, gm, v, m = rows[it]
        print(f"{it:18} {p:9.3f} {g:>4} {gm:>14} {v:>5} {m:>9}")
    missing = want - rows.keys()
    if missing:
        print(f"# 이 리전에 없음: {', '.join(sorted(missing))}", file=sys.stderr)


if __name__ == "__main__":
    main()
