"""앱에서 수집한 합성 주문 기록을 오프라인으로 검사한다. Ceph에는 접속하지 않는다."""
import argparse
import csv
from pathlib import Path

COLUMNS = "scenario tick request_id old_read write new_read elapsed_ms records".split()
SCENARIOS = {"planned": "계획 교체", "delay": "응답 지연", "double": "연속 장애", "gap": "관측 공백"}


def read_records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != COLUMNS:
            raise ValueError("CSV 첫 줄의 항목과 순서를 requests.csv와 대조하세요.")
        rows = list(reader)
    if any(None in row or not all(row.values()) for row in rows):
        raise ValueError("빈 칸 또는 열 수가 맞지 않는 행이 있습니다.")
    return rows


def audit(rows, expected, deadline):
    """한 시나리오에서 사전에 정한 관측 횟수와 시간 한도를 적용한다."""
    if expected <= 0 or deadline <= 0:
        raise ValueError("예정 횟수와 제한 시간은 양수여야 합니다.")
    if len({row["scenario"] for row in rows}) > 1:
        raise ValueError("입력 파일에는 한 시나리오만 넣으세요.")
    seen, ids, failed = set(), set(), []
    for row in rows:
        tick = int(row["tick"])
        elapsed = int(row["elapsed_ms"])
        key = row["request_id"].strip()
        if not 0 <= tick < expected or tick in seen or elapsed < 0:
            raise ValueError("관측 순번이 범위를 벗어나거나 중복되었거나 경과 시간이 음수입니다.")
        if not key or key in ids:
            raise ValueError("요청 ID가 없거나 중복됩니다. 같은 요청의 재시도는 한 행으로 합치세요.")
        seen.add(tick)
        ids.add(key)
        checks = (
            (row["old_read"] == "ok", "기존 읽기"),
            (row["write"] == "ack", "쓰기 응답"),
            (row["new_read"] == "ok", "새 내용 대조"),
            (elapsed <= deadline, "시간 초과"),
            (row["records"] == "1", "반영 건수"),
        )
        reasons = [reason for passed, reason in checks if not passed]
        if reasons:
            failed.append((tick, key, reasons))
    return len(seen) - len(failed), sorted(failed), expected - len(seen)


def summary(name, result, expected):
    passed, failed, gaps = result
    verdict = "중단" if failed else ("판정 보류" if gaps else "표본 통과")
    return (f"{name} | 성공 {passed}/{expected} | 기준 미충족 {len(failed)} | "
            f"미관측 {gaps} | {verdict}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="한 시나리오의 CSV 파일")
    parser.add_argument("--expected", type=int, help="순번 0부터 예정했던 전체 관측 횟수")
    parser.add_argument("--deadline-ms", type=int, help="앱에서 허용한 한 요청의 전체 시간")
    args = parser.parse_args()
    try:
        if args.input is None:
            if args.expected is not None or args.deadline_ms is not None:
                parser.error("시간과 횟수를 지정하려면 --input도 지정하세요.")
            rows = read_records(Path(__file__).with_name("requests.csv"))
            for key, name in SCENARIOS.items():
                group = [r for r in rows if r["scenario"] == key]
                print(summary(name, audit(group, 5, 800), 5))
            return 0  # 네 가지 교육용 사례를 출력하는 모드
        if args.expected is None or args.deadline_ms is None:
            parser.error("입력 파일에는 --expected와 --deadline-ms가 필요합니다.")
        result = audit(read_records(args.input), args.expected, args.deadline_ms)
        print(summary("입력 기록", result, args.expected))
        for tick, key, reasons in result[1]:
            print(f"{tick} {key!r} | {', '.join(reasons)}")
        return int(bool(result[1] or result[2]))
    except (OSError, csv.Error, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
