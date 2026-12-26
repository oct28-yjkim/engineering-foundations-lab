# 09. 세 가지 수정 전략 중 무엇을 채택할까요?

[← 08강](08-review.md) · [과정 안내](../README.md) · [10강 →](10-capstone.md)

배송비, 반품, 쿠폰 조건을 하나씩 고치는 실험을 했습니다. 세 과제 중 두 과제는 경계 입력을 통과했습니다. 그렇다면 해결률은 2/3일까요?

세 과제에 같은 예산을 주고, 이전에 되던 두 입력까지 통과한 과제만 셉니다. **시도하지 못했거나 거절된 과제도 분모에 둡니다.** 이 규칙이 전략별 순위에 어떤 영향을 주는지 비교합니다.

[용어 사전](../glossary.md) · [SWE-bench 개요](https://www.swebench.com/SWE-bench/) · [공식 평가 절차](https://www.swebench.com/SWE-bench/guides/evaluation/) · [LLM 평가 강의](../../../ai-models/cme295/lessons/07-llm-evaluation.md)

## 1. 쉬운 말로 먼저

| 용어 | 예시 | 실제 뜻 |
| --- | --- | --- |
| 평가 과제 | 쿠폰 조건 버그 하나 | 동일한 출발 상태와 요구사항이 주어진 작업 |
| 해결률 | 세 과제 중 하나 해결 | 정해진 검증을 통과한 과제 수를 전체 과제 수로 나눈 값 |
| 평가 실행기 | 패치를 적용하고 검사하는 프로그램 | 모든 후보에 같은 준비와 판정 절차를 적용하는 코드 |

## 2. 구조

**그림 09-1. 물리 구조: 각 시도마다 독립된 파일 사용**

```mermaid
flowchart TB
    A["평가 실행기"] --> B["새 배송 작업 폴더"]
    A --> C["새 반품 작업 폴더"]
    A --> D["새 쿠폰 작업 폴더"]
```

한 전략을 세 과제에 적용한 뒤 다음 전략도 원래 코드에서 시작합니다. 총 아홉 번의 실행입니다. 마지막 재고 문제는 비교표를 만들 때 사용하지 않습니다.

**그림 09-2. 논리 구조: 한 과제의 해결 조건**

```mermaid
flowchart LR
    A["수정안 제출"] --> B["경계 검사"]
    B -->|"통과"| C["양옆 포함 검사"]
    C -->|"통과"| D["해결 1건"]
    A -->|"거절"| E["미해결"]
    C -->|"회귀"| E
```

## 3. 동작 흐름

**그림 09-3. 동작 흐름: 쿠폰 버그의 무변경 제안**

```mermaid
sequenceDiagram
    autonumber
    participant A as 평가자
    participant B as 선택기
    participant C as 실행기
    A->>B: 10000원 초과 시 쿠폰 허용
    B->>C: 원래 함수 읽기
    C-->>B: x가 10000 이상
    B->>C: 같은 연산자로 편집 요청
    C-->>A: comparison 거절
    A->>A: 분모에 한 과제 추가, 해결은 0
```

배송은 30,000원 이상, 반품은 7일 이하, 쿠폰은 10,000원 초과입니다. 같은 `>=`를 모두 제시하면 배송은 맞고, 반품은 방향이 반대이며, 쿠폰은 원래 코드와 같습니다. 따라서 세 과제 모두에서 마지막 행동이 테스트일 것이라고 가정하면 안 됩니다.

## 4. 기능 한눈에

| 함수 또는 옵션 | 하는 일 |
| --- | --- |
| `boundary` | 한 번 수정한 뒤 경계 입력을 통과한 과제 수입니다. |
| `resolved` | 변경과 전체 검사까지 확인한 과제 수입니다. |
| `rejected` | 이 표에서 같은 비교식 제안 등으로 거절된 과제 수입니다. |
| `steps` | 실제로 결과를 기록한 도구 행동 수의 합입니다. |

| 전략 | 배송 | 반품 | 쿠폰 |
| --- | --- | --- | --- |
| equal | `==` | `==` | `==` |
| inclusive | `>=` | `>=` | `>=` |
| per-rule | `>=` | `<=` | `>` |

`per-rule`에는 사람이 각 규정에 맞는 후보를 넣었습니다. 검증기가 정답을 제대로 알아보는지 확인할 때 씁니다. 이 수치를 새 문제에 대한 모델의 성공률로 해석할 수는 없습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　거절을 포함한 전체 과제 → 전략별 성공률과 비용

1. **Skydive에 요청** “이 실습에서 ‘거절을 포함한 전체 과제’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 9-1. 거절도 한 과제로 세기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 4줄입니다. 첫 줄이 `1 run_tests boundary=0/1`인지 확인하세요. “**전략별 성공률과 비용**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 거절된 쿠폰 과제를 빼면 어떤 문제가 생기나요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[맨 아래에서 실습 설명과 실행 결과 보기](#실습-설명과-실행-결과)

[실습 준비](../README.md#실습-준비) · [짧은 예제](../labs/basics.md#local-09) · [lab.py](../labs/lab.py) · [test_agent.py](../labs/test_agent.py)

### LAB 9-1. 거절도 한 과제로 세기

쿠폰 문제의 원래 연산자를 그대로 제안합니다. 마지막으로 성공한 도구를 찾아보세요.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --issue coupon --edit '>='
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 run_tests boundary=0/1
2 search can_use.py
3 read_file return x >= 10000
status=comparison steps=3
```

파일 읽기까지 세 단계가 기록됐습니다. 네 번째 제안은 현재 코드와 같아 거절되므로 테스트 결과가 존재하지 않습니다.

### LAB 9-2. 같은 세 과제로 세 전략 비교하기

각 과제에 최대 5단계를 배정합니다. 첫 두 전략의 경계 통과 수와 최종 해결 수를 비교하세요.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py evaluate
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
equal boundary=2/3 resolved=0/3 rejected=0 steps=15
inclusive boundary=2/3 resolved=1/3 rejected=1 steps=13
per-rule boundary=3/3 resolved=3/3 rejected=0 steps=15
```

`equal`은 경계 두 건을 통과하고도 전체 문제를 한 건도 해결하지 못합니다. `inclusive`의 13단계는 두 과제의 5단계씩과 거절 전 3단계를 더한 값입니다. 조기 거절로 적게 쓴 단계를 효율 개선으로 해석하지 마세요.

### 실제 SWE-bench로 확장할 때

[SWE-bench](https://www.swebench.com/SWE-bench/)에서는 실제 저장소와 이슈를 보고 패치를 생성합니다. [공식 평가 도구](https://www.swebench.com/SWE-bench/guides/evaluation/)는 해당 환경에 패치를 적용하고 저장소 테스트로 평가합니다. 위의 세 과제는 평가 원리를 연습하는 자체 예제입니다.

| 준비할 항목 | 이 실습 | 실제 평가에서 확인할 것 |
| --- | --- | --- |
| 과제 식별 | `shipping` 등 | 데이터셋, 분할, `instance_id`, 기준 커밋 |
| 후보 | 연산자 하나 | `model_name_or_path`와 실제 저장소에 적용할 `model_patch` |
| 실행 | 임시 파일과 Python | 공식 평가 환경과 저장소별 테스트 |
| 보고 | 경계 통과와 해결 수 | 전체 과제 수, 해결 수, 환경 오류 수, 시도별 비용 |

실제 평가를 시작할 때는 같은 과제 목록으로 각 전략을 실행하고 예측을 JSONL 한 줄에 한 건씩 저장합니다. 예제의 `free_shipping.py` 변경분은 공식 과제에 적용할 수 없습니다. 환경 구축 오류와 패치 실패를 따로 기록해야 비교할 때 원인을 찾을 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 과제 3개, 전략당 1회 | 한 건의 차이로 비율이 크게 변합니다. | 새 문제와 반복 실험을 추가합니다. |
| 고정 후보 | 확률적 생성이나 비용은 재지 않습니다. | 실제 모델에서는 토큰과 시간, 모델 버전도 저장합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 두 전략의 경계 성적이 같음 | 양쪽 입력 결과가 다릅니다. | `resolved`와 남은 반례를 비교합니다. |
| 제출 수보다 검사 수가 적음 | 검사 단계 전 거절됐습니다. | `rejected`와 마지막 행동을 대조합니다. |

## 확인 문제

<details>
<summary>거절된 쿠폰 과제를 빼면 어떤 문제가 생기나요?</summary>
<p>같은 세 과제를 풀었다고 할 수 없고 해결률이 부풀려집니다.</p>
</details>

<details>
<summary>항상 등호 비교가 위험한 이유는요?</summary>
<p>정확한 경계는 맞혀도 그보다 크거나 작은 범위를 모두 제외합니다.</p>
</details>

<details>
<summary>이 표의 3/3을 SWE-bench 점수로 써도 되나요?</summary>
<p>세 개의 자체 예제에 미리 정한 연산자를 넣은 결과입니다. 공식 과제와 평가 환경은 따로 있습니다.</p>
</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>세 가지 전략의 해결률</summary>

배송·반품·쿠폰 세 과제에 같은 다섯 단계 한도를 주었습니다. 경계 입력을 한 번 맞힌 수와 모든 검사를 통과한 수를 따로 셌습니다.

**다시 실행하기** · 저장소 최상위 폴더에서 실행하세요.

```text
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --issue coupon --edit '>='
python3 -B ai-agents/llm-agent-engineering/labs/lab.py evaluate
```

**실제 출력에서 확인할 줄**

```text
3 read_file return x >= 10000
status=comparison steps=3

equal boundary=2/3 resolved=0/3 rejected=0 steps=15
inclusive boundary=2/3 resolved=1/3 rejected=1 steps=13
per-rule boundary=3/3 resolved=3/3 rejected=0 steps=15
```

**같은 2/3도 최종 해결 수는 0건과 1건으로 갈렸습니다.** `inclusive`에서 쿠폰 제안은 원래 코드와 같아서 거절됐고, 세 단계만 기록됐습니다. 13단계를 쓴 이유입니다. `per-rule`은 사람이 정한 후보로 얻은 비교 기준이며 공식 SWE-bench 성적과 구분합니다.

[단계별 실습으로 돌아가기](#5-lab) · [검증 환경](../labs/validation.md)

</details>

다음 강의에서는 표에 넣지 않은 재고 문제를 풀고, 미리 정한 후보가 없어도 동작하는 선택기를 작성합니다.

---

[← 08강](08-review.md) · [과정 안내](../README.md) · [10강 →](10-capstone.md)
