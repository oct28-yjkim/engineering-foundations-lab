# 서점 서비스 신청부터 AI 정산까지 / Bookstore rollout and billing

서점 상담 기능을 배포한 날, 비용 원장에는 0점이 찍혔습니다. 모델이 무료였을까요? 배포가 중단돼 상담 요청이 도착하지 않았을 수도 있고, 배포에 성공했지만 권한이나 잔액이 부족했을 수도 있습니다. **호출 수를 보기 전에 서쪽의 버전부터 확인하세요.**

The bookstore launched an AI assistant, but the ledger shows zero credits. Was the model free? A failed rollout, a revoked session, and a low balance can all produce the same bill. **Check the version in the west region first.**

**자리 부족**을 선택하고 서비스 크기만 중형에서 소형으로 바꾸세요. 세 카드에서 서쪽 버전과 실제 청구가 함께 바뀌는지 확인하세요.

Choose **No capacity** and change only the service size from medium to small. Check the west version and the charge on the three cards.

<div id="bookstore-flow" data-step="apply"><a href="https://oct28-yjkim.github.io/engineering-foundations-lab/capstones/developer-platform/#bookstore-flow">서점 실습 열기 / Open the simulation</a></div>

카드를 누르면 같은 실행의 상세 기록이 열립니다. 화면은 Python과 SQLite로 미리 실행한 216가지 모의 사례를 사용합니다. JSON에서 원본 기록과 재현 명령을 볼 수 있습니다.

Select a card to inspect that stage of the same run. The interface uses 216 simulated cases recorded with Python and SQLite. Expand the JSON panel for the full trace and a command to reproduce it.

<a id="apply"></a>

## 신청서를 세 번 보내면 서비스가 몇 개 생길까요? / What does a retry create?

`books` 팀은 자기 영역에만 신청할 수 있습니다. `orders`를 대상으로 요청하면 첫 쓰기 전에 거절됩니다. 올바른 신청이라도 대장을 만든 직후 작업이 끊기면 `books-catalog`라는 이름만 있고 배포할 명세는 없습니다.

The books team can deploy only in its own namespace. A request for orders fails before the first write. If a valid request stops just after registration, the service has a name but no deployment specification.

| 같은 키로 보낸 신청 / Same key | 새로 쓴 항목 / New write | 다음 단계 / Handoff |
| --- | --- | --- |
| 첫 시도 / First try | 서비스 대장 / `component` | 명세 없음 / No plan |
| 재시도 / Retry | 배포 명세 / `deployment` | 계획과 승인 / Plan and approval |
| 재확인 / Replay | 없음 / None | 같은 계획 / Same plan |

마지막 시도의 추가 쓰기가 0건인 것이 멱등성(idempotency)의 증거입니다. JSON에서 `stages.apply.writes`를 찾아 보세요. 크기를 바꾸면 복제본 수와 승인 대상인 계획의 식별값도 달라집니다.

The final replay makes zero writes. That is the evidence for idempotency. Inspect the write history in the apply stage. Changing the size also changes the replica count and the digest of the plan under review.

<a id="deploy"></a>

## 오류가 없어도 배포가 멈추는 이유 / Why zero errors may be inconclusive

승인한 계획과 배포 후보가 일치해야 동쪽 시험을 시작합니다. 이 예제는 현재 CPU 사용률 90%를 목표 60%로 낮추기 위해 현재 복제본 수에 1.5를 곱하고 올림합니다. 중형은 3개에서 5개로 늘려야 합니다. 빈자리 하나로 충분한 쪽은 1개에서 2개로 늘리는 소형입니다.

The candidate must match the approved plan. To bring CPU usage from 90% to 60%, this model multiplies the replica count by 1.5 and rounds up. Medium needs five replicas instead of three. A single free slot works for small, which grows from one to two.

자리 두 개를 확보한 뒤 다음 표와 비교하세요. 동쪽의 시험 배포(canary)는 요청 50건 이상, 오류율 3% 이하일 때만 서쪽으로 확대됩니다.

Restore two free slots. The east canary needs at least 50 requests and an error rate of at most 3% to advance west.

| 동쪽 시험 / East canary | 판단 / Decision | 서쪽 / West | 배포 기록 / Release |
| --- | --- | --- | --- |
| 승인 불일치 / Plan mismatch | 시작 전 거절 / Reject before testing | v1 | 없음 / None |
| 0 / 49 | 표본 부족 / Wait for data | v1 | 없음 / None |
| 5 / 100 | 동쪽 원복 / Roll back east | v1 | 없음 / None |
| 1 / 100 | 확대 / Promote | v2 | `artifacts.release` |

<a id="serve"></a>

## 권한을 회수했는데 왜 6점이 청구될까요? / Why does a charge arrive after revocation?

서쪽 v2의 주 모델이 고장 났습니다. 승인된 예비 모델은 6점이고 1점짜리 외부 모델은 허용 목록에 없습니다. 잔액이 5점이면 호출을 거절합니다. 잔액이 충분해도 7분부터는 기존 세션을 사용할 수 없습니다.

The primary model is down. The approved backup costs six credits. The one-credit external model is outside the allowlist. Five credits cannot fund the call. At minute seven even a funded session loses access.

정상 흐름에서는 4분에 예비 모델을 한 번 호출합니다. 5분에 새 세션 발급이 중지되고 7분에 기존 세션도 차단됩니다. 8분에 도착한 두 알림은 모두 **4분의 같은 시도**를 가리킵니다. SQLite의 `charges`는 실행·팀·요청·시도를 고유 키로 묶어 한 행에 6점만 기록합니다.

In a normal run, the backup handles one call at minute four. New sessions stop at minute five and existing sessions lose access at minute seven. Both notifications at minute eight refer to **the same attempt at minute four**. The ledger keys each charge by run, team, request, and attempt. Two notifications produce one six-credit row.

**확인 문제**　배포 실패, 권한 회수, 잔액 5점을 각각 재현하세요. 모두 청구는 0점입니다. 서쪽 버전이 v1인 경우는 배포 실패뿐입니다. 나머지 둘은 요청 시각과 잔액으로 구분할 수 있습니다.

**Check your reasoning**　Reproduce a failed rollout, revocation, and a five-credit balance. All cost zero. Only the first leaves west on v1. Use the request time and remaining balance to distinguish the other two.

## 같은 실행을 파일로 추적하기 / Trace one run locally

저장소 루트에서 새 실행 ID로 시작하세요. 각 명령은 같은 SQLite 파일에서 앞 단계가 남긴 값을 읽습니다. 마지막에 `artifacts`의 계획, 승인, 배포 기록과 영수증을 대조하세요.

Start with a fresh run ID at the repository root. Each command reads the previous stage from the same SQLite file. Compare the plan, approval, release, and receipt under `artifacts`.

```bash
python3 -B capstones/flow.py apply --db lab-workspaces/books.sqlite --run books-42
python3 -B capstones/flow.py deploy --db lab-workspaces/books.sqlite --run books-42
python3 -B capstones/flow.py serve --db lab-workspaces/books.sqlite --run books-42
python3 -B capstones/flow.py show --db lab-workspaces/books.sqlite --run books-42
python3 -B capstones/test_flow.py
```

## 심화 과제 / Advanced project

1~2주차에는 신청 중단과 재시도를, 3~4주차에는 승인 불일치와 표본 부족을 자동으로 검증하세요. 5~6주차에는 늦게 온 청구를 재전송하세요. 7~8주차에는 청구가 0점인 세 경우의 원인을 실행 기록만으로 구분하는 보고서를 작성하세요.

In weeks 1–2, test interrupted requests and retries. In weeks 3–4, check plan mismatches and small samples. Replay late charges in weeks 5–6. In weeks 7–8, diagnose all three zero-cost outcomes using only the recorded evidence.

[신청 재개 / Resume](../platform-engineering/self-service/lessons/02-resume.md) · [배포 기준 / Rollout gate](../platform-engineering/gitops/lessons/03-gate.md) · [원장 / Ledger](../ai-inference/ai-platform/lessons/02-ledger.md) · [구현 / Source](flow.py) · [검사 / Tests](test_flow.py)
