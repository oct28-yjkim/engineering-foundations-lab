# Supabase 실습

[과정 목차](../README.md) · [실습 환경](local-lab.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 사용자별 읽기 결과 비교하기

메모리 SQLite의 파라미터 조회로 소유자별로 보여야 하는 행 집합을 먼저 정의합니다.

```bash
python3 - <<'PY'
import sqlite3
db = sqlite3.connect(":memory:")
db.execute("create table docs(owner text, title text)")
db.executemany("insert into docs values (?,?)",[("a","notes"),("b","plan")])
for user in ("a","b",None):
    print(user, db.execute("select title from docs where owner=?", (user,)).fetchall())
PY
```

<!-- lab: expect match=exact -->
```text
a [('notes',)]
b [('plan',)]
None []
```

이 결과를 실제 RLS 정책 테스트의 기대값으로 사용하세요. 여기서 실행한 조회는 데이터베이스 정책을 적용하지 않습니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-request.md)
