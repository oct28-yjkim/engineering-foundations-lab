# MySQL 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 복합 인덱스의 첫 열을 바꾸기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 복합 인덱스의 첫 열을 바꾸기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `SCAN`부터 마지막 줄 `SEARCH`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

메모리 SQLite의 실행 계획으로 인덱스 열 순서의 영향을 관찰합니다.

```bash
python3 - <<'PY'
import sqlite3
db = sqlite3.connect(":memory:")
db.execute("create table logs(service text, ts integer, body text)")
db.execute("create index by_time on logs(service,ts)")
for cond in ["ts=10","service='api' and ts=10"]:
    row = db.execute("explain query plan select body from logs where "+cond).fetchone()
    print(row[3].split()[0])
PY
```

<!-- lab: expect match=exact -->
```text
SCAN
SEARCH
```

인덱스를 (ts,service)로 바꾸고 다시 봅니다. MySQL에서는 강의의 EXPLAIN으로 실제 접근 방식을 별도로 확인하세요.

[00강에서 이어서 실습하기](../lessons/00-overview-first-query.md)
