# PostgreSQL 실습

[과정 목차](../README.md) · [실습 환경](../../shared/environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## NULL을 포함한 열의 집계 확인하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** NULL을 포함한 열의 집계 확인하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `(3, 2, 15.0)`부터 마지막 줄 `(3, 3, 10.0)`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

표준 SQL 집계가 빈 값과 0을 다루는 방식을 메모리 SQLite로 확인합니다.

```bash
python3 - <<'PY'
import sqlite3
db = sqlite3.connect(":memory:")
for value in ["NULL", "0"]:
    query = f"with x(v) as (values(10),(20),({value})) select count(*),count(v),avg(v) from x"
    print(db.execute(query).fetchone())
PY
```

<!-- lab: expect match=exact -->
```text
(3, 2, 15.0)
(3, 3, 10.0)
```

같은 쿼리를 PostgreSQL 콘솔에서도 실행하세요. 평균을 낼 때 어떤 값이 분모에 들어가는지 대조합니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-query.md)
