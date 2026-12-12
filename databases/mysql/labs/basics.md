# MySQL 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 복합 인덱스의 첫 열을 바꾸기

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
