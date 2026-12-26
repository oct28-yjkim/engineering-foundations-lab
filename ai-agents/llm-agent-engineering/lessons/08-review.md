# 08. 수정 담당과 검토 담당이 다르면 무엇을 넘길까요?

[← 07강](07-local-llm.md) · [과정 안내](../README.md) · [09강 →](09-evaluation.md)

수정 담당은 “고쳤습니다”라고 말했고 검토 담당도 동의했습니다. 그런데 30,001원 주문이 여전히 실패합니다. 두 에이전트의 의견을 합치면 이 패치를 받아도 될까요?

검토 담당에게 규정, 변경분, 독립 검사 결과를 전달합니다. 실행기는 **검증 통과와 검토 동의**가 모두 있을 때만 다음 단계로 넘깁니다. 검토 담당에게는 코드 수정 도구를 주지 않습니다.

[용어 사전](../glossary.md) · [검토 함수](../labs/review.py) · [도구 권한 구분](../../mcp/lessons/04-authorization-trust.md)

## 1. 쉬운 말로 먼저

| 용어 | 예시 | 실제 뜻 |
| --- | --- | --- |
| 역할 분담 | 수정 담당과 검토 담당 | 목표별로 지시와 사용할 수 있는 도구를 다르게 설정하는 방식 |
| 인계 | 규정, 변경분, 검사 결과 | 다음 역할이 판단할 수 있도록 넘기는 자료 |
| 승인 조건 | 두 조건 모두 충족 | 다음 단계로 진행할지 결정하는 규칙 |

## 2. 구조

**그림 08-1. 물리 구조: 같은 컴퓨터에서 요청 분리하기**

```mermaid
flowchart TB
    A["실행기"] --> B["수정용 대화"]
    A --> C["검토용 새 대화"]
    B --> D["로컬 모델 서버"]
    C --> D
    A --> E["테스트 실행"]
```

모델 하나를 서로 다른 두 대화로 호출할 수 있습니다. 그러면 수정 대화가 검토 입력에 통째로 들어가지 않습니다. 같은 모델이 비슷한 오류를 반복할 가능성은 남으므로 독립된 테스트가 필요합니다.

**그림 08-2. 논리 구조: 동의와 검증을 따로 확인**

```mermaid
flowchart LR
    A["수정안"] --> B["세 건 검사"]
    A --> C["검토 의견"]
    B --> D["모두 확인"]
    C --> D
    D --> E["ready 또는 hold"]
```

## 3. 동작 흐름

**그림 08-3. 동작 흐름: 검토 담당에게 쓰기 도구를 주지 않기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 수정 담당
    participant B as 실행기
    participant C as 검토 담당
    A->>B: 변경분 제출
    B->>B: 실행 결과 재확인
    B->>C: rule, diff, tests
    C-->>B: accept 또는 return
    B->>B: 검증 결과와 판단 결합
    B-->>A: ready 또는 hold
```

실습에서 `team`은 검토 의견을 직접 지정할 수 있습니다. 결과가 틀린데도 동의하거나, 결과가 맞아도 다른 우려가 남아 반려하는 상황을 재현하기 위해서입니다. 실제 모델 경로는 먼저 전체 검사를 통과한 경우에만 검토 요청을 한 번 더 보냅니다.

## 4. 기능 한눈에

| 함수 또는 옵션 | 하는 일 |
| --- | --- |
| `handoff(repo)` | 규정과 최종 변경분을 모으고 세 입력을 다시 실행합니다. |
| `second_opinion()` | 새 대화에 `verdict` 도구 하나만 노출합니다. |
| `gate(verified, decision)` | 참과 `accept`가 모두 있을 때 `ready`를 반환합니다. |

| 테스트 | 검토 의견 | 다음 단계 |
| --- | --- | --- |
| 실패 | 동의 | 보류하고 반례 전달 |
| 통과 | 반려 | 변경 범위와 요구사항 재검토 |
| 통과 | 동의 | 사람이 검토할 후보로 준비 |

`ready`는 이 예제의 작업 상태입니다. 원격 저장소에 패치를 보내거나 자동으로 병합하는 단계는 없습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　검토자에게 제공한 증거 → 잘못된 수정을 발견한 근거

1. **Skydive에 요청** “이 실습에서 ‘검토자에게 제공한 증거’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 8-1. 틀린 코드에 동의하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `handoff=rule,diff,tests suite=2/3`인지 확인하세요. “**잘못된 수정을 발견한 근거**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 검토자가 수정 없이 동의만 할 수 있나요?

실행기 계획 · 출력 대조 2 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[맨 아래에서 실습 설명과 실행 결과 보기](#실습-설명과-실행-결과)

[실습 준비](../README.md#실습-준비) · [짧은 예제](../labs/basics.md#local-08) · [review.py](../labs/review.py) · [lab.py](../labs/lab.py)

### LAB 8-1. 틀린 코드에 동의하기

모델 의견이 언제나 긍정적이라고 가정하고 첫 후보를 `==`로 정합니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py team --edit '=='
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
handoff=rule,diff,tests suite=2/3
reviewer=accept gate=hold
```

검토자의 동의가 2/3이라는 증거를 덮어쓰지 못했습니다.

### LAB 8-2. 같은 패치에서 검토 의견만 바꾸기

각 실행은 `>=`로 고칩니다. 검토 담당의 대답만 바꿔 보세요.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py team --vote return
python3 -B ai-agents/llm-agent-engineering/labs/lab.py team --vote accept
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
handoff=rule,diff,tests suite=3/3
reviewer=return gate=hold
handoff=rule,diff,tests suite=3/3
reviewer=accept gate=ready
```

두 결과 모두 3/3입니다. 두 번째 결과만 `ready`가 됩니다.

### 선택 실습 · 수정과 검토를 두 대화로 나누기

[07강의 서버](07-local-llm.md)를 실행한 경우에만 아래 명령을 사용합니다. 같은 모델을 두 역할로 부릅니다. 수정 단계가 검증을 통과하면 `--reviewer`로 지정한 모델에 새 대화를 보내고, `verdict`를 요청합니다.

<!-- lab: skip reason="선택 실습, 실행 중인 로컬 모델 서버 필요" -->
```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py local --approve-demo --diff \
  --model Qwen/Qwen2.5-7B-Instruct --reviewer Qwen/Qwen2.5-7B-Instruct
```

수정 단계에서 이미 실패했다면 검토 결과 줄이 없어도 정상입니다. 두 역할을 나누기 전과 비교해 추가 호출이 실제로 어떤 실패를 걸러 냈는지 기록하세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 검토 요청 최대 1회 | 무제한 왕복을 막습니다. | 반려되면 사람이 규정과 변경분을 확인합니다. |
| 검토 입력 세 항목 | 상세한 과거 대화는 제외합니다. | 운영에서는 기준 커밋과 재현 명령도 함께 넘깁니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `accept`인데 `hold` | 직접 실행한 검사가 실패했습니다. | `suite`의 통과 수를 먼저 봅니다. |
| 검토자가 `patch`를 제안함 | 수정 역할과 검토 역할을 혼동했습니다. | 검토 스키마의 허용 이름은 `verdict` 하나입니다. |

## 확인 문제

<details>
<summary>검토자가 수정 없이 동의만 할 수 있나요?</summary>
<p>동의와 반려 두 가지 판단을 할 수 있습니다. 파일 쓰기는 허용하지 않습니다.</p>
</details>

<details>
<summary>두 대화가 같은 모델을 쓰면 독립된 두 증거인가요?</summary>
<p>같은 오류가 반복될 수 있습니다. 테스트가 제공하는 별도의 근거를 함께 봅니다.</p>
</details>

<details>
<summary>실제 모드와 team 모드는 어떻게 다른가요?</summary>
<p>team은 검토 의견을 지정해 오류 상황도 실험합니다. 실제 모드는 검사 통과 뒤 별도 모델 호출을 보냅니다.</p>
</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>검토 의견과 최종 판정</summary>

검토자가 잘못된 패치에 동의하는 경우, 올바른 패치를 반려하는 경우, 두 조건이 모두 맞는 경우를 재현했습니다. 검토 의견은 직접 지정했습니다.

**다시 실행하기** · 저장소 최상위 폴더에서 실행하세요.

```text
python3 -B ai-agents/llm-agent-engineering/labs/lab.py team --edit '=='
python3 -B ai-agents/llm-agent-engineering/labs/lab.py team --vote return
python3 -B ai-agents/llm-agent-engineering/labs/lab.py team --vote accept
```

**실제 출력에서 확인할 줄**

```text
handoff=rule,diff,tests suite=2/3
reviewer=accept gate=hold

handoff=rule,diff,tests suite=3/3
reviewer=return gate=hold

handoff=rule,diff,tests suite=3/3
reviewer=accept gate=ready
```

**세 번째 실행만 다음 단계로 넘어갔습니다.** 첫 실행은 검토자가 동의해도 검사 한 건이 실패했습니다. 두 번째는 검사가 모두 맞아도 반려됐습니다. `ready`는 검토 조건을 충족한 상태이며 코드 병합은 일어나지 않습니다.

[단계별 실습으로 돌아가기](#5-lab) · [검증 환경](../labs/validation.md)

</details>

한 건을 검토하는 기준이 생겼습니다. 다음에는 여러 과제에서 해결률을 집계할 때 거절된 요청을 어떻게 셀지 알아봅니다.

---

[← 07강](07-local-llm.md) · [과정 안내](../README.md) · [09강 →](09-evaluation.md)
