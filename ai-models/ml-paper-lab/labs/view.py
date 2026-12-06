"""lab.py JSON 출력에서 필요한 값만 골라 읽기 좋게 출력합니다(표준 라이브러리만).

사용(env.sh를 source한 뒤):
  ml --lab ridge | mlv observed.ols_test_mse observed.ridge_test_mse
  ml --lab all | mlv --summary
경로는 점으로 잇고 리스트는 숫자로 고릅니다(observed.kmeans.history.0).
실수는 유효숫자 6자리로 줄여 기기마다 마지막 자리가 다른 것을 감춥니다.
"""
import json
import sys


def fmt(value):
    if isinstance(value, bool) or value is None:
        return json.dumps(value)
    if isinstance(value, float):
        text = f"{value:.6g}"
        return "0" if text in ("0", "-0") else text
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(fmt(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {fmt(v)}" for k, v in value.items()) + "}"
    return str(value)


def pick(node, path):
    for part in path.split("."):
        if isinstance(node, list):
            node = node[int(part)]
        else:
            node = node[part]
    return node


def main(argv):
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("FAIL: 입력이 JSON이 아님(ml 출력을 파이프로 넘기세요)")
        return 1
    if "results" not in data:
        print(fmt(data))
        return 1
    results = data["results"]
    if argv[:1] == ["--summary"]:
        for r in results:
            print(f"{r['lab']:<15} {r['result']}  seed={r['seed']}")
        print(f"network_calls={data['network_calls']} file_writes={data['file_writes']} "
              f"paper_scale_reproduction={fmt(data['paper_scale_reproduction'])}")
        return 0
    for r in results:
        if len(results) > 1:
            print(f"[{r['lab']}]")
        for path in argv:
            try:
                print(f"{path} = {fmt(pick(r, path))}")
            except (KeyError, IndexError, ValueError):
                print(f"{path} = (없음)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
