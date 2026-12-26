# 10. 마지막 다섯 권도 주문할 수 있게 고쳐 보세요

[← 09강](09-evaluation.md) · [과정 안내](../README.md) · [11강 →](11-stt.md)

서점에 다섯 권이 남았고 고객도 정확히 다섯 권을 주문했습니다. 그런데 주문 버튼이 비활성화됩니다. “다섯 권 **이상**이면 주문 가능”이라는 규정을 정말로 구현했는지 확인해 보세요.

이번 과제는 `--edit`에 정답을 미리 넣지 않고 **관찰한 실패에서 수정안을 계산하는 함수**를 작성하는 것입니다. 비교 방향과 기준 숫자는 옳고, 등호 포함 여부만 틀렸다고 가정합니다. 이 가정으로 풀 수 없는 경우도 찾아봅니다.

[용어 사전](../glossary.md) · [실행 가능한 풀이](../labs/challenge.py) · [전체 과정](../README.md)

## 1. 쉬운 말로 먼저

| 용어 | 예시 | 실제 뜻 |
| --- | --- | --- |
| 행동 정책 | 실패를 보고 다음 도구 고르기 | 실행 기록을 다음 행동으로 바꾸는 규칙 |
| 가설 | 등호 포함 여부만 틀림 | 수정 방향에 관해 검사할 수 있는 설명 |
| 보류 | 범위 밖이면 사람에게 넘기기 | 안전하게 결정할 근거가 부족할 때 멈추는 선택 |

## 2. 구조

**그림 10-1. 물리 구조: 직접 작성하는 선택기와 공용 도구**

```mermaid
flowchart TB
    A["challenge.py 선택기"] --> B["agent.py 실행 루프"]
    B --> C["workshop.py 임시 폴더"]
    C --> D["파이썬 검사 프로세스"]
```

선택기는 원본 함수와 실패 한 건을 받습니다. 검사기의 정답표 전체를 가져오거나 테스트 내용을 편집하는 도구는 없습니다. 네 과제를 차례로 실행하면서 매번 새 파일로 시작합니다.

**그림 10-2. 논리 구조: 후보를 직접 만드는 규칙**

```mermaid
flowchart LR
    A["현재 비교 방향"] --> C["새 연산자"]
    B["경계 기대값"] --> C
    C --> D["패치"]
    D --> E["세 입력으로 검증"]
```

## 3. 동작 흐름

**그림 10-3. 동작 흐름: 새 문제에서 연산자 결정하기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 선택기
    participant B as 실행기
    participant C as 테스트
    A->>B: 재고 경계 테스트
    B->>C: 재고 5로 실행
    C-->>A: 기대 True, 실제 False
    A->>B: 함수 검색 후 읽기
    B-->>A: 현재 조건 확인
    A->>B: 방향을 유지하고 경계를 포함
    B->>C: 4, 5, 6 재검사
    C-->>A: 3건 통과
```

숫자가 5인지 30,000인지에 의존하지 않는 규칙을 작성합니다. 현재 연산자에서 등호를 제거하면 `>` 또는 `<`가 남습니다. 경계값의 기대가 참이면 등호를 붙이고 거짓이면 붙이지 않습니다. 입력이 `==`라면 원래 방향을 알 수 없으므로 중단합니다.

## 4. 기능 한눈에

| 함수 또는 옵션 | 하는 일 |
| --- | --- |
| `propose(source, failure)` | 현재 비교식과 경계 결과로 새 연산자를 계산합니다. |
| `make_policy(symbol)` | 실패 재현, 검색, 읽기, 편집, 재검사를 순서대로 선택합니다. |
| `Refused("ambiguous")` | 검색 결과가 한 개로 좁혀지지 않으면 멈춥니다. |

### 직접 구현해 보기

아래 골격에서 마지막 두 줄을 채워 보세요. `source`에는 두 줄짜리 함수가, `failure`에는 `x`, `expected`, `actual`이 들어옵니다. [풀이 파일](../labs/challenge.py)의 `propose`만 바꿔도 같은 실행기에 연결됩니다.

```python
def propose(source, failure):
    current = source.split()[-2]
    direction = current.rstrip("=")
    if direction not in (">", "<") or failure["actual"] == failure["expected"]:
        raise Refused("needs-human")
    # 경계값을 포함할지 결정하고 새 연산자를 반환하세요.
    raise NotImplementedError
```

| 먼저 손으로 풀 입력 | 경계의 기대값 | 내 함수가 반환해야 할 값 |
| --- | --- | --- |
| `x > 5` | 참 | `>=` |
| `x < 7` | 참 | `<=` |
| `x >= 10000` | 거짓 | `>` |
| `x == 5` | 참 | 방향을 알 수 없어 보류 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　주문량과 남은 재고 → 마지막 수량과 초과 주문의 처리 차이

1. **Skydive에 요청** “이 실습에서 ‘주문량과 남은 재고’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 10-1. 새 이슈의 기준선 확인’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `Fill an order of 5 if at least 5 units remain.`인지 확인하세요. “**마지막 수량과 초과 주문의 처리 차이**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 30,000이라는 상수를 풀이에 쓰면 안 되는 이유는요?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[맨 아래에서 실습 설명과 실행 결과 보기](#실습-설명과-실행-결과)

[실습 준비](../README.md#실습-준비) · [짧은 예제](../labs/basics.md#local-10) · [challenge.py](../labs/challenge.py) · [test_agent.py](../labs/test_agent.py)

### LAB 10-1. 새 이슈의 기준선 확인

재고가 4권, 5권, 6권일 때 각각 주문을 받아야 할지 먼저 적습니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py reproduce --issue stock
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
Fill an order of 5 if at least 5 units remain.
before=2/3 {'x': 5, 'expected': True, 'actual': False}
```

4권은 부족하고 5권과 6권은 충분합니다. 출력에는 실패한 5권만 남습니다.

### LAB 10-2. 직접 만든 정책을 네 과제에 실행하기

제공된 풀이로도 바로 실행할 수 있습니다. 정답 후보를 인자로 넘기지 않는 점과 재고 문제에서 선택한 연산자를 보세요.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/challenge.py
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
shipping verified
returns verified
coupon verified
1 run_tests boundary=0/1
2 search can_fill.py
3 read_file return x > 5
4 patch > to >=
5 run_tests boundary=1/1 suite=3/3
status=verified steps=5
--- a/can_fill.py
+++ b/can_fill.py
@@ -1,2 +1,2 @@
 def can_fill(x):
-    return x > 5
+    return x >= 5
stock verified
```

이 결과는 규칙 기반 정책이 가정에 맞춘 네 문제를 해결한 기록입니다. 비교 방향까지 틀린 문제에서는 이 규칙이 실패할 수 있습니다.

### LAB 10-3. 한 건만 맞힌 후보와 비교하기

대본으로 돌아가 `==`를 먼저 넣습니다. 재고가 여섯 권이라면 어떤 오류가 생길까요?

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --issue stock --edit '==' '>=' --diff
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 run_tests boundary=0/1
2 search can_fill.py
3 read_file return x > 5
4 patch > to ==
5 run_tests boundary=1/1 suite=2/3 missed=6
6 read_file return x == 5
7 patch == to >=
8 run_tests boundary=1/1 suite=3/3
status=verified steps=8
--- a/can_fill.py
+++ b/can_fill.py
@@ -1,2 +1,2 @@
 def can_fill(x):
-    return x > 5
+    return x >= 5
```

첫 후보는 6권을 거절해서 재검사에 실패합니다. 같은 변경분에 도달했지만 대본은 8단계, 직접 만든 정책은 5단계를 썼습니다.

### 제출할 검토 메모

> 재고 5권일 때 주문이 거절됐습니다. `can_fill.py`의 `>`를 `>=`로 바꾸고 4권 거절, 5권·6권 허용을 확인했습니다. 실제 재고 차감이나 동시 주문은 검사하지 않았습니다.

추가 과제로 `x < 5`처럼 방향까지 뒤집힌 구현을 생각해 보세요. 경계만 보면 `x > 5`와 똑같이 거짓입니다. 어느 방향이 필요한지는 4권과 6권 결과가 알려 줍니다. 이 반례를 살리려면 반복 한도를 키우기 전에 선택기에 어떤 정보를 더 전달해야 할지 적어 보세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 함수 한 줄의 고정 서식 | 공백으로 나눠 연산자를 찾습니다. | 일반 코드에는 언어별 구문 분석과 변경 범위 검사가 필요합니다. |
| 방향과 숫자는 고정 | 경계 하나로는 부등호 방향을 결정할 수 없습니다. | 양옆 검사가 실패하면 보류하고 가설을 다시 세웁니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `needs-human` | 연산자 방향이 없거나 가정을 벗어났습니다. | 실제 소스와 경계 실패가 서로 맞는지 대조합니다. |
| `ambiguous` | 검색 결과가 없거나 여러 개입니다. | 함수 이름과 모듈 정보를 함께 확인합니다. |

## 확인 문제

<details>
<summary>30,000이라는 상수를 풀이에 쓰면 안 되는 이유는요?</summary>
<p>반품, 쿠폰, 재고의 경계가 다릅니다. 숫자를 코드에 고정할 필요가 없습니다.</p>
</details>

<details>
<summary>경계의 기대값이 거짓인 문제는요?</summary>
<p>쿠폰은 10,000원을 초과해야 하므로 정확히 그 금액에서는 거짓입니다.</p>
</details>

<details>
<summary>실제 저장소에 적용하기 전 가장 먼저 바꿀 것은요?</summary>
<p>신뢰할 수 없는 코드를 실행할 격리 환경과 수정 권한을 정하고 기존 테스트 명령과 검토 기준을 확인합니다.</p>
</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>재고 조건을 고친 두 방법</summary>

재고가 정확히 다섯 권 남은 주문을 재현했습니다. 실패를 보고 연산자를 고르는 정책과, 먼저 `==`를 시도한 뒤 다시 고치는 대본을 비교했습니다.

**다시 실행하기** · 저장소 최상위 폴더에서 실행하세요.

```text
python3 -B ai-agents/llm-agent-engineering/labs/lab.py reproduce --issue stock
python3 -B ai-agents/llm-agent-engineering/labs/challenge.py
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --issue stock --edit '==' '>=' --diff
```

**실제 출력에서 확인할 줄**

```text
before=2/3 {'x': 5, 'expected': True, 'actual': False}

4 patch > to >=
5 run_tests boundary=1/1 suite=3/3
status=verified steps=5
stock verified

5 run_tests boundary=1/1 suite=2/3 missed=6
8 run_tests boundary=1/1 suite=3/3
status=verified steps=8
```

**두 실행의 최종 조건은 `x >= 5`로 같습니다.** 직접 만든 정책은 5단계에 끝났습니다. 대본은 처음에 6권도 거절해 읽기·수정·재검사 세 단계가 더 필요했습니다. 두 방법 모두 재고 4권은 거절하고 5권과 6권은 허용했습니다.

[단계별 실습으로 돌아가기](#5-lab) · [검증 환경](../labs/validation.md)

[09강의 평가표](09-evaluation.md)에 이 정책의 결과를 추가해 보세요. 처음 세 과제와 새 재고 과제는 분리해 기록하고, 모델의 결과는 [07강](07-local-llm.md)의 실행 기록과 비교하세요.

</details>

다음 강의에서는 “배송비 테스트 결과를 알려 주세요”라는 음성 요청을 받아씁니다.

---

[← 09강](09-evaluation.md) · [과정 안내](../README.md) · [11강 →](11-stt.md)
