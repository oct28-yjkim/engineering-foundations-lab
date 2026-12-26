# DB 내부 구조(CMU 15-445) 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 유일 제약을 위반한 트랜잭션 되돌리기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 유일 제약을 위반한 트랜잭션 되돌리기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `rollback`부터 마지막 줄 `0`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

메모리 SQLite에서 두 행을 한 트랜잭션으로 묶고 두 번째 삽입을 실패시킵니다.

```bash
python3 - <<'PY'
import sqlite3
db = sqlite3.connect(":memory:")
db.execute("create table item(id integer primary key)")
try:
    with db:
        db.executemany("insert into item values (?)", [(1,),(1,)])
except sqlite3.IntegrityError:
    print("rollback")
print(db.execute("select count(*) from item").fetchone()[0])
PY
```

<!-- lab: expect match=exact -->
```text
rollback
0
```

두 번째 키를 2로 바꾸면 두 행이 함께 저장됩니다.

[01강에서 이어서 실습하기](../lessons/01-relational-sql.md)
