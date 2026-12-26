# 06. 3만 원은 고쳤는데 3만 1원은 왜 실패할까요?

[← 05강](05-permissions.md) · [과정 안내](../README.md) · [07강 →](07-local-llm.md)

배송 조건을 `x == 30000`으로 바꾸자 고객이 신고한 주문이 통과했습니다. 그런데 다음 날 30,001원을 결제한 고객이 배송비를 냈습니다. 어디서 멈췄어야 할까요?

수정 요청에 적힌 한 건만 보면 두 수정안 `==`와 `>=`를 구별할 수 없습니다. **이전에 통과하던 금액**을 다시 넣어 구별해 봅니다.

[용어 사전](../glossary.md) · [테스트의 실제 구현](../labs/workshop.py) · [실패 후 재개](../../ai-engineering/lessons/08-recovery.md)

## 1. 쉬운 말로 먼저

| 용어 | 예시 | 실제 뜻 |
| --- | --- | --- |
| 회귀 | 30,001원이 다시 유료가 됨 | 기존에 맞던 동작을 변경으로 깨뜨린 경우 |
| 반례 | 30,001원 주문 | 제안한 규칙이 틀렸음을 보여 주는 입력 |
| 재시도 | 최신 파일로 다시 편집 | 관찰한 실패를 다음 행동에 반영하는 절차 |

## 2. 구조

**그림 06-1. 물리 구조: 두 차례의 수정에 같은 검사 사용**

```mermaid
flowchart TB
    A["한 임시 파일"] --> B["첫 검사 프로세스"]
    A --> C["재수정 뒤 새 프로세스"]
    B --> D["고정된 기대값과 비교"]
    C --> D
```

같은 파일을 두 차례 고칩니다. 각 테스트가 별도 프로세스를 쓰므로 앞에서 불러온 함수가 메모리에 남아 다음 검사를 대신하지 않습니다.

**그림 06-2. 논리 구조: 반례가 다음 행동을 결정**

```mermaid
flowchart LR
    A["경계 통과"] --> B["양옆 재검사"]
    B -->|"30001 실패"| C["수정본 다시 읽기"]
    C --> D["두 번째 편집"]
    D --> A
    B -->|"모두 통과"| E["종료"]
```

## 3. 동작 흐름

**그림 06-3. 동작 흐름: 첫 패치를 그대로 덮지 않기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 선택기
    participant B as 파일 도구
    participant C as 검사기
    A->>B: 등호 비교로 수정
    A->>C: 경계와 양옆 검사
    C-->>A: 30001에서 기대 True, 실제 False
    A->>B: 현재 함수 읽기
    B-->>A: 등호 비교 확인
    A->>B: 이상 비교로 수정
    A->>C: 같은 검사 실행
    C-->>A: 전부 통과
```

첫 패치는 `>`를 `==`로 바꿉니다. 두 번째 패치에서 바꿔야 할 원문은 이제 `==`입니다. 이 차이를 놓치면 이미 사라진 `>`를 찾게 됩니다. 여섯 번째 단계가 다시 읽기인 이유입니다.

## 4. 기능 한눈에

| 함수 또는 옵션 | 하는 일 |
| --- | --- |
| `--edit` | 기본 실습에서 사용할 연산자 후보를 차례로 받습니다. |
| `run_tests(review=True)` | 항상 경계 바로 아래, 경계, 바로 위를 검사합니다. |
| `missed` | 전체 검사에서 처음으로 남은 반례를 보여 줍니다. |

| 입력 | `>` | `==` | `>=` |
| ---: | --- | --- | --- |
| 29,999 | 유료 | 유료 | 유료 |
| 30,000 | 유료 | 무료 | 무료 |
| 30,001 | 무료 | 유료 | 무료 |

수정 전과 첫 수정 후 모두 2/3입니다. 통과 개수는 같아도 실패한 입력은 30,000에서 30,001로 이동했습니다. 그래서 검사 결과에는 실패한 입력과 기대값, 실제값을 함께 적습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　경계값과 바로 옆 금액 → 한 사례만 고친 코드가 놓친 테스트

1. **Skydive에 요청** “이 실습에서 ‘경계값과 바로 옆 금액’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 6-1. 신고된 한 건만 맞히는 후보’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 6줄입니다. 첫 줄이 `1 run_tests boundary=0/1`인지 확인하세요. “**한 사례만 고친 코드가 놓친 테스트**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 첫 수정 전후에 통과율만 보면 무엇을 놓칠까요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[맨 아래에서 실습 설명과 실행 결과 보기](#실습-설명과-실행-결과)

[실습 준비](../README.md#실습-준비) · [짧은 예제](../labs/basics.md#local-06) · [agent.py](../labs/agent.py) · [workshop.py](../labs/workshop.py)

### LAB 6-1. 신고된 한 건만 맞히는 후보

후보를 등호 비교 하나로 제한합니다. 셸이 비교 기호를 다른 뜻으로 읽지 않도록 따옴표를 유지하세요.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --edit '==' --limit 5
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 run_tests boundary=0/1
2 search free_shipping.py
3 read_file return x > 30000
4 patch > to ==
5 run_tests boundary=1/1 suite=2/3 missed=30001
status=step-limit steps=5
```

`boundary=1/1` 다음에 `suite=2/3`이 남습니다. 이때 `verified`를 기록하면 새로 생긴 오류를 숨기게 됩니다.

### LAB 6-2. 실패 뒤 세 단계 더 사용하기

두 번째 수정안을 추가합니다. 6번의 소스와 7번에서 교체하는 원문을 대조하세요.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --edit '==' '>='
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 run_tests boundary=0/1
2 search free_shipping.py
3 read_file return x > 30000
4 patch > to ==
5 run_tests boundary=1/1 suite=2/3 missed=30001
6 read_file return x == 30000
7 patch == to >=
8 run_tests boundary=1/1 suite=3/3
status=verified steps=8
```

대본이 두 번째 후보를 미리 받았습니다. 검사기는 후보의 순서를 모르고 같은 세 입력으로 다시 채점합니다. 마지막에 3/3이 되어야 멈춥니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 정수 경계 주변 3개 | 모든 금액의 동작을 증명하지는 못합니다. | 실제 서비스라면 할인 전후 금액과 예외 상품도 검사합니다. |
| 후보를 미리 제공 | 실패를 알아내는 과정에 집중합니다. | 10강에서는 관찰로 다음 연산자를 만듭니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 처음부터 3/3 | 첫 후보가 기본값 `>=`입니다. | `--edit` 뒤에 `==`를 먼저 넣었는지 봅니다. |
| `edit-limit` | 두 번 편집한 뒤 또 수정을 요청했습니다. | 마지막 차이와 실패한 입력을 남기고 중단합니다. |

## 확인 문제

<details>
<summary>첫 수정 전후에 통과율만 보면 무엇을 놓칠까요?</summary>
<p>해결된 한 건과 새로 깨진 한 건이 서로 상쇄된 사실입니다.</p>
</details>

<details>
<summary>두 번째 수정에 필요한 최소 추가 단계는요?</summary>
<p>이 대본에서는 읽기, 편집, 재검사로 세 단계입니다.</p>
</details>

<details>
<summary>반례가 남은 채 한도가 끝나면요?</summary>
<p>해결하지 못한 과제로 기록합니다. 패치가 있다는 사실만으로 성공 처리하지 않습니다.</p>
</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>첫 수정과 재수정 비교</summary>

첫 수정안으로 `==`를 넣고, 실패한 주문을 확인한 뒤 두 번째 후보 `>=`로 다시 고쳤습니다. 아래에는 첫 수정부터 마지막 재검사까지를 담았습니다.

**다시 실행하기** · 저장소 최상위 폴더에서 실행하세요.

```text
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --edit '==' '>='
```

**실제 출력에서 확인할 줄**

```text
4 patch > to ==
5 run_tests boundary=1/1 suite=2/3 missed=30001
6 read_file return x == 30000
7 patch == to >=
8 run_tests boundary=1/1 suite=3/3
status=verified steps=8
```

**30,001원이 두 후보를 구별합니다.** 30,000원만 검사하면 두 후보가 모두 맞습니다. `missed=30001`을 보고 현재 파일을 다시 읽은 뒤 `==`를 `>=`로 교체하자 전체 검사도 2/3에서 3/3으로 바뀌었습니다.

[단계별 실습으로 돌아가기](#5-lab) · [검증 환경](../labs/validation.md)

</details>

다음에는 대본이 고르던 행동을 로컬 모델의 도구 호출로 받아 봅니다.

---

[← 05강](05-permissions.md) · [과정 안내](../README.md) · [07강 →](07-local-llm.md)
