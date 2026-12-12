# DB 내부 구조(CMU 15-445) 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 유일 제약을 위반한 트랜잭션 되돌리기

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
