# MCP 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 도구 호출 응답을 요청 순서로 되돌리기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 도구 호출 응답을 요청 순서로 되돌리기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `7 first`부터 마지막 줄 `8 second`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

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
