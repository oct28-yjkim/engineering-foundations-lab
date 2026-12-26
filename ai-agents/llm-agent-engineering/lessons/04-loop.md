# 04. 코드를 고친 직후 멈추면 성공일까요?

[← 03강](03-context.md) · [과정 안내](../README.md) · [05강 →](05-permissions.md)

화면에 `patch > to >=`가 찍혔습니다. 바뀐 줄은 맞아 보이는데 실행기는 `step-limit`로 끝났습니다. 이 결과를 성공으로 집계해도 될까요?

**패치가 적용된 시점과 적용한 패치를 검증한 시점**을 나눠 기록하면 이유를 알 수 있습니다. 실행 단계를 하나만 늘려서 확인합니다.

[용어 사전](../glossary.md) · [ReAct 논문](https://arxiv.org/abs/2210.03629) · [재고 조회 루프](../../ai-engineering/lessons/06-agent-loop.md)

## 1. 쉬운 말로 먼저

| 용어 | 예시 | 실제 뜻 |
| --- | --- | --- |
| 행동 | 비교식 수정 요청 | 현재 상태에서 선택한 도구와 인자 |
| 관찰 | 테스트 0/1 | 실행 환경에서 돌려준 결과 |
| 단계 한도 | 이번 요청은 최대 다섯 번 | 도구 제안과 실행을 반복할 수 있는 상한 |

## 2. 구조

**그림 04-1. 물리 구조: 한 요청을 처리하는 프로세스**

```mermaid
flowchart TB
    A["실행기 run"] --> B["행동 선택 함수 choose"]
    A --> C["Workshop"]
    C --> D["Python 테스트 프로세스"]
```

현재 예제에서는 선택기와 실행기가 같은 프로세스에 있습니다. `local` 모드에서는 선택기가 별도 추론 서버에 요청합니다. 어느 쪽이든 파일과 테스트는 실행기가 관리합니다.

**그림 04-2. 논리 구조: 수정 뒤에 확인 단계 남기기**

```mermaid
flowchart LR
    A["실패 재현"] --> B["검색하고 읽기"]
    B --> C["수정"]
    C --> D["다시 검사"]
    D -->|"실패, 기회 남음"| B
    D -->|"모두 통과"| E["검증 완료"]
```

## 3. 동작 흐름

**그림 04-3. 동작 흐름: 네 번째 단계와 다섯 번째 단계**

```mermaid
sequenceDiagram
    autonumber
    participant A as 선택기
    participant B as 실행기
    participant C as 함수 파일
    A->>B: 수정 요청
    B->>C: 비교식 기록
    C-->>B: 변경분
    B-->>A: 편집됨
    A->>B: 테스트 요청
    B->>C: 변경된 함수 실행
    C-->>B: 실제 반환값
    B-->>A: 세 건 통과
```

ReAct는 추론과 외부 행동을 번갈아 사용하고 관찰을 다음 선택에 반영하는 접근입니다. 여기서는 그중 밖에서 확인할 수 있는 행동과 결과를 기록합니다. 모델의 설명이 아무리 그럴듯해도 `verified`를 설정하는 쪽은 검증 코드입니다.

## 4. 기능 한눈에

| 함수 또는 옵션 | 하는 일 |
| --- | --- |
| `scripted(issue, edits)` | 마지막 행동과 결과에 따라 다음 도구를 고르는 연습용 선택기입니다. |
| `run(repo, choose, limit)` | 제안과 실행을 반복하고 거절, 검증 성공 또는 한도 도달 시 멈춥니다. |
| `repo.verified` | 처음 실패했고 수정한 뒤 세 건을 모두 통과한 경우에만 참입니다. |

[실행 루프](../labs/agent.py)의 핵심을 다음처럼 줄여 볼 수 있습니다. 한 차례가 끝날 때마다 도구에 요청한 값과 돌아온 결과를 함께 저장합니다.

```python
for _ in range(limit):
    action = choose(tuple(events))
    result = execute(repo, action)
    if action.name == "run_tests" and repo.edits and not result["failures"]:
        result["review"] = repo.run_tests(review=True)
    events.append(Event(action, result))
    if repo.verified:
        return events, "verified"
return events, "step-limit"
```

실제 함수는 여기에 도구 거절도 처리합니다. 경계 검사를 통과하면 실행기가 같은 단계에서 세 건의 추가 검사를 시작합니다. 그래서 다섯 번째 행동에 검사 결과가 둘입니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　수정 뒤에 허용한 실행 단계 → 테스트로 확인한 최종 상태

1. **Skydive에 요청** “이 실습에서 ‘수정 뒤에 허용한 실행 단계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 4-1. 한 단계를 아끼면’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 5줄입니다. 첫 줄이 `1 run_tests boundary=0/1`인지 확인하세요. “**테스트로 확인한 최종 상태**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 5단계가 테스트를 5번 실행했다는 뜻인가요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[맨 아래에서 실습 설명과 실행 결과 보기](#실습-설명과-실행-결과)

[실습 준비](../README.md#실습-준비) · [짧은 예제](../labs/basics.md#local-04) · [agent.py](../labs/agent.py)

### LAB 4-1. 한 단계를 아끼면

검색과 읽기를 각각 한 번 사용합니다. 네 번째 단계가 끝난 뒤 무엇이 아직 확인되지 않았는지 보세요.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --limit 4
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 run_tests boundary=0/1
2 search free_shipping.py
3 read_file return x > 30000
4 patch > to >=
status=step-limit steps=4
```

네 단계 안에 수정했지만 수정한 파일을 실행한 기록이 없습니다. 한도에 도달한 실행으로 남깁니다.

### LAB 4-2. 검사할 기회를 한 번 더 주면

원본과 선택기는 그대로 두고 한도만 5로 바꿉니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --limit 5
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 run_tests boundary=0/1
2 search free_shipping.py
3 read_file return x > 30000
4 patch > to >=
5 run_tests boundary=1/1 suite=3/3
status=verified steps=5
```

처음 네 줄이 동일합니다. 마지막 검사가 만든 증거 덕분에 해결 여부를 판정할 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 최대 8단계 | 한 번 잘못 고친 뒤 3단계를 더 쓸 수 있습니다. | 두 번째 후보도 실패하면 사람에게 남은 반례를 전달합니다. |
| 도구 수와 소요 시간은 별개 | 모델 요청과 테스트 시간이 다릅니다. | 실무에서는 총 시간과 토큰 예산도 함께 둡니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `step-limit` | 재검사까지 진행하지 못했거나 반례가 남았습니다. | 마지막 줄 위에 `suite=3/3`이 있는지 봅니다. |
| `no-candidate` | 대본의 수정안을 모두 썼습니다. | 06강처럼 두 번째 후보를 지정합니다. |

## 확인 문제

<details>
<summary>5단계가 테스트를 5번 실행했다는 뜻인가요?</summary>
<p>검색과 편집도 각 한 단계입니다. 세 건 검사는 실행기가 추가로 시작합니다.</p>
</details>

<details>
<summary>제안한 이름이 거절되면 단계는 어떻게 세나요?</summary>
<p>출력의 steps는 기록까지 끝난 행동 수입니다. 거절 사유를 따로 남기고 즉시 끝납니다.</p>
</details>

<details>
<summary>모델에게 검증 완료를 선언하는 함수를 주면요?</summary>
<p>선언은 의견으로만 다뤄야 합니다. 이 실습에서는 테스트 결과를 독립적으로 확인합니다.</p>
</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>4단계와 5단계 실행 비교</summary>

동일한 패치를 적용하되 실행 한도만 네 단계에서 다섯 단계로 늘렸습니다. 파일을 고쳤다는 기록과 새 코드를 실행했다는 기록을 구분해 보세요.

**다시 실행하기** · 저장소 최상위 폴더에서 실행하세요.

```text
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --limit 4
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --limit 5
```

**실제 출력에서 확인할 줄**

```text
4 patch > to >=
status=step-limit steps=4

4 patch > to >=
5 run_tests boundary=1/1 suite=3/3
status=verified steps=5
```

**네 번째 단계에서는 검증할 기회가 없었습니다.** 두 실행 모두 같은 비교식을 썼지만 첫 실행은 `step-limit`에서 멈췄습니다. 두 번째 실행에서만 다섯 번째 도구가 변경된 함수를 실행해 `suite=3/3`을 확인했습니다.

[단계별 실습으로 돌아가기](#5-lab) · [검증 환경](../labs/validation.md)

</details>

다음에는 다음 행동을 정확히 고른 경우에도 실행기가 수정을 거부해야 하는 상황을 봅니다.

---

[← 03강](03-context.md) · [과정 안내](../README.md) · [05강 →](05-permissions.md)
