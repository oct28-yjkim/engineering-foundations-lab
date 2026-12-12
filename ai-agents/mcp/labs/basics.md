# MCP 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 도구 호출 응답을 요청 순서로 되돌리기

두 JSON-RPC 응답이 역순으로 도착했습니다. 요청 ID로 본문을 찾아 순서대로 읽습니다.

```bash
python3 - <<'PY'
import json
requests = [7, 8]
raw = '[{"id":8,"result":"second"},{"id":7,"result":"first"}]'
replies = json.loads(raw)
by_id = {r["id"]: r["result"] for r in replies}
assert len(by_id) == len(replies)
for key in requests:
    print(key, by_id.get(key, "missing"))
PY
```

<!-- lab: expect match=exact -->
```text
7 first
8 second
```

두 번째 응답의 ID를 9로 바꾸면 7번이 누락됩니다. 같은 ID가 두 번 올 때도 확인하세요.

[00강에서 이어서 실습하기](../lessons/00-overview-first-call.md)
