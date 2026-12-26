# 01. 3만 원인데 왜 배송비가 붙을까요?

[AI 에이전트](../../README.md) · [과정 안내](../README.md) · [02강 →](02-function-calling.md)

서점에서 29,999원어치를 사면 배송비가 붙고, 30,001원어치를 사면 무료입니다. 안내에는 **3만 원 이상 무료**라고 적혀 있습니다. 그런데 정확히 30,000원을 결제한 고객도 배송비를 냈습니다. 어느 주문부터 다시 돌려 볼까요?

우선 세 금액을 그대로 남겨 둡니다. 가운데 주문으로 버그를 재현하고, 양옆의 주문으로 이전 동작이 유지되는지 확인합니다. 이번 강의에서는 에이전트가 고칠 파일을 찾고 한 줄을 바꾼 뒤 이 세 주문으로 결과를 입증하는 과정을 따라갑니다.

[용어 사전](../glossary.md) · [도구와 하네스](../../../ai-models/cme295/lessons/06-ai-agents.md) · [Python의 파일 차이 비교](https://docs.python.org/3/library/difflib.html#difflib.unified_diff)

## 1. 쉬운 말로 먼저

| 용어 | 예시 | 실제 뜻 |
| --- | --- | --- |
| 코딩 에이전트 | 버그를 맡은 개발자 | 목표를 받아 도구로 코드를 읽고 변경 결과를 확인하는 프로그램 |
| 기준선 | 수정 전 3건 중 2건 통과 | 같은 조건에서 변경 전후를 비교하기 위한 최초 측정값 |
| 패치 | `>`를 `>=`로 고친 한 줄 | 원본과 수정본 사이의 변경 내용 |

## 2. 구조

**그림 01-1. 물리 구조: 실제 코드가 실행되는 곳**

```mermaid
flowchart TB
    A["lab.py 실행기"] --> B["임시 폴더의 함수 파일 4개"]
    A --> C["테스트용 Python 프로세스"]
    C --> B
```

모델 없이도 파일을 찾고 고치고 다시 실행할 수 있습니다. `demo`에서는 사람이 미리 정한 규칙이 다음 도구를 고릅니다. 07강에서는 이 자리를 로컬 LLM으로 바꿉니다.

**그림 01-2. 논리 구조: 같은 입력으로 전후 비교**

```mermaid
flowchart LR
    A["배송 규정"] --> B["기대값 3개"]
    C["수정된 함수"] --> D["실제값 3개"]
    B --> E["일치 여부"]
    D --> E
```

## 3. 동작 흐름

**그림 01-3. 동작 흐름: 한 줄을 고친 뒤 다시 확인하기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 행동 선택기
    participant B as 실행기
    participant C as 테스트
    A->>B: 경계 주문 실행
    B->>C: 30000원 검사
    C-->>B: 무료 배송 실패
    B-->>A: 기대 True, 실제 False
    A->>B: 함수 검색과 읽기 후 비교식 수정
    B->>C: 경계 재검사 후 세 건 검사
    C-->>B: 세 건 모두 통과
```

`free_shipping(x)`의 반환값은 배송비가 무료이면 `True`입니다. 수정 전 `30000 > 30000`은 거짓입니다. 등호를 더하면 가운데 값만 뒤집히고, 29,999원과 30,001원은 원래의 결과를 유지합니다.

## 4. 기능 한눈에

| 함수 또는 옵션 | 하는 일 |
| --- | --- |
| `reproduce` | 원본으로 세 건을 실행해 어긋난 입력을 출력합니다. |
| `demo --diff` | 도구를 선택하는 다섯 단계와 마지막 변경분을 보여 줍니다. |
| `Workshop.run_tests()` | 새 Python 프로세스에서 함수를 호출해 실제값을 가져옵니다. |

| 주문 금액 | 규정 | 원래 코드 `>` | 수정안 `>=` |
| ---: | --- | --- | --- |
| 29,999원 | 유료 | 유료 | 유료 |
| 30,000원 | 무료 | 유료 | 무료 |
| 30,001원 | 무료 | 무료 | 무료 |

테스트가 규정을 제대로 옮겼는지 먼저 보세요. 기대값까지 원래 코드로 계산하면 둘 다 같은 실수를 해서 실패를 발견하지 못합니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　무료 배송 경계 금액 → 예상 배송비와 구현 결과

1. **Skydive에 요청** “이 실습에서 ‘무료 배송 경계 금액’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 1-1. 원본으로 재현하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `Free shipping at 30000 won or more.`인지 확인하세요. “**예상 배송비와 구현 결과**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 29,999원과 30,001원만 검사하면요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[맨 아래에서 실습 설명과 실행 결과 보기](#실습-설명과-실행-결과)

[실습 준비](../README.md#실습-준비) · [짧은 예제](../labs/basics.md#local-01) · [lab.py](../labs/lab.py) · [workshop.py](../labs/workshop.py)

### LAB 1-1. 원본으로 재현하기

먼저 실패할 금액을 종이에 적고 다음 결과의 `x`와 비교하세요.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py reproduce
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
Free shipping at 30000 won or more.
before=2/3 {'x': 30000, 'expected': True, 'actual': False}
```

`before=2/3`은 실제 주문 세 건 중 두 건에서 규정과 함수의 결과가 같다는 뜻입니다. 가운데 금액 한 건만 실패합니다.

### LAB 1-2. 다섯 단계로 고치기

새로운 임시 폴더에서 같은 버그로 시작합니다. 출력의 1번과 5번, 그리고 맨 아래 두 줄을 비교하세요.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --diff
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
--- a/free_shipping.py
+++ b/free_shipping.py
@@ -1,2 +1,2 @@
 def free_shipping(x):
-    return x > 30000
+    return x >= 30000
```

`boundary`는 경계 한 건, `suite`는 경계를 포함한 세 건의 검사입니다. 마지막에 `-`로 시작하는 한 줄이 빠지고 `+`로 시작하는 한 줄이 추가됐습니다. 실행을 마치면 예제 폴더가 사라집니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 비교식 한 곳 | 재현과 검증을 따로 보기 위한 작은 문제입니다. | 다른 모듈의 영향은 실제 저장소에서 별도 검사합니다. |
| 행동은 대본으로 결정 | 같은 흐름을 반복해 볼 수 있습니다. | 모델의 코딩 능력을 재려면 07강과 09강으로 갑니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 파일을 찾지 못함 | 시작 폴더가 다릅니다. | `README.md`와 `ai-agents`가 함께 있는 저장소 루트에서 실행합니다. |
| 다시 실행해도 2/3 | 매번 원본을 다시 만듭니다. | 한 번의 `demo --diff` 안에서 전후 값을 대조합니다. |

## 확인 문제

<details>
<summary>29,999원과 30,001원만 검사하면요?</summary>
<p>두 값 모두 원래 코드가 맞히므로 문제를 놓칩니다.</p>
</details>

<details>
<summary>첫 단계가 0/1인데 왜 기준선은 2/3일까요?</summary>
<p>첫 단계는 경계 한 건만, 기준선은 세 건을 모두 실행합니다.</p>
</details>

<details>
<summary>수정된 파일을 다음 명령에서 찾을 수 있나요?</summary>
<p>각 실행이 끝날 때 임시 폴더를 정리합니다. 변경분은 출력에서 확인할 수 있습니다.</p>
</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>배송비 수정 전후 비교</summary>

배송비가 잘못 붙은 30,000원 주문을 재현하고, 한 줄을 고친 뒤 29,999원과 30,001원도 함께 검사했습니다.

**다시 실행하기** · 저장소 최상위 폴더에서 실행하세요.

```text
python3 -B ai-agents/llm-agent-engineering/labs/lab.py reproduce
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --diff
```

**실제 출력에서 확인할 줄**

```text
before=2/3 {'x': 30000, 'expected': True, 'actual': False}

4 patch > to >=
5 run_tests boundary=1/1 suite=3/3
status=verified steps=5
```

**30,000원 주문만 유료에서 무료로 바뀌었습니다.** `before=2/3`에서 틀린 한 건이 `x=30000`입니다. `boundary=1/1`은 이 주문을 고쳤다는 뜻이고 `suite=3/3`은 양옆 두 주문도 그대로라는 뜻입니다. 마지막 숫자 5는 도구를 실행한 횟수입니다.

[단계별 실습으로 돌아가기](#5-lab) · [검증 환경](../labs/validation.md)

</details>

다음 강의에서는 파일을 읽는 요청에 모델이 인자를 하나 더 넣으면 어떤 일이 생기는지 살펴봅니다.

---

[AI 에이전트](../../README.md) · [과정 안내](../README.md) · [02강 →](02-function-calling.md)
