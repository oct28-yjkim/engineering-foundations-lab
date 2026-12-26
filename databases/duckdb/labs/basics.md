# DuckDB 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## CSV에서 잘못된 금액만 격리하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** CSV에서 잘못된 금액만 격리하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `1200 [3]`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

열 이름으로 CSV를 읽고 정수로 바꿀 수 없는 행 번호를 보존합니다.

```bash
python3 - <<'PY'
import csv, io
data = io.StringIO("amount\n500\nN/A\n700\n")
total, bad = 0, []
for line,row in enumerate(csv.DictReader(data),2):
    try:
        total += int(row["amount"])
    except ValueError:
        bad.append(line)
print(total, bad)
PY
```

<!-- lab: expect match=exact -->
```text
1200 [3]
```

N/A를 0으로 바꿔 보세요. 합계는 같지만 거부된 행 수가 달라집니다. 06강의 reject_errors와 대조하세요.

[00강에서 이어서 실습하기](../lessons/00-overview-first-query.md)
