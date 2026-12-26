# AWS 31. 이벤트에 필드 하나를 더했는데 왜 두 권이 배송될까요?

[← 30강](30-saga.md) · [과정 안내](../README.md) · [32강 →](32-cdk.md)

주문 43번은 두 권 중 한 권이 취소됐습니다. 주문팀은 배송팀에 `{"order":43,"qty":2,"cancelledQty":1}`을 보냈습니다. 배송팀의 자동 검사는 통과했는데 송장에는 여전히 두 권이 찍힙니다.

[19강](../../aws/lessons/19-events-messaging.md)의 큐에 같은 메시지를 다시 넣어도 배송 코드는 같은 계산을 합니다. **메시지의 모양과 배송할 수량을 각각 검사**해 봅시다.

[용어 사전](../glossary.md) · [AWS Samples 원본](https://github.com/aws-samples/serverless-test-samples/blob/a801c92eda191dc1ed0caa4a866500775a861f0f/typescript-test-samples/schema-and-contract-testing/README.md) · [MIT-0](https://github.com/aws-samples/serverless-test-samples/blob/a801c92eda191dc1ed0caa4a866500775a861f0f/LICENSE) · [소비자 계약 테스트 원문](https://github.com/aws-samples/serverless-test-samples/blob/a801c92eda191dc1ed0caa4a866500775a861f0f/typescript-test-samples/schema-and-contract-testing/tests/contract-testing.test.ts)

## 1. 쉬운 말로 먼저

| 용어 | 이 사례에서의 뜻 |
| --- | --- |
| 생산자 | 주문 내용을 이벤트로 발행하는 주문팀입니다. |
| 소비자 | 이벤트를 읽어 송장을 만드는 배송팀입니다. |
| 스키마 검사 | 필수 필드와 자료형이 약속에 맞는지 봅니다. |
| 계약 테스트 | 예시 이벤트를 실제 소비자 함수에 넣고 약속한 결과와 대조합니다. |

## 2. 구조

**그림 31-1. 물리 구조: 네트워크 없이 소비자 함수 시험**

```mermaid
flowchart TB
    subgraph PC["독자 PC"]
    A["contract.py"] -->|"입력과 예상 수량 읽기"| B[("예시 주문 세 건과 정답")]
    end
```

**그림 31-2. 논리 구조: 같은 입력을 보는 두 검사**

```mermaid
flowchart LR
    A["주문 43번"] -->|"필드 확인"| B["주문 번호와 수량은 양의 정수"]
    A -->|"기존 배송 함수 실행"| C["배송 2권"]
    C -->|"기대값 1권과 대조"| D["불일치"]
```

원본은 TypeScript로 두 검사를 나눕니다. 여기서는 같은 경계를 Python 함수 `valid`와 `ship`으로 표현합니다. `qty`는 최초 주문량입니다. 선택 필드 `cancelledQty`를 생략하면 취소한 책은 0권이라는 약속을 추가합니다.

## 3. 동작 흐름

**그림 31-3. 동작 흐름: 주문팀과 배송팀이 예시 한 건을 합의하는 과정**

```mermaid
sequenceDiagram
    autonumber
    participant P as 주문팀
    participant T as 테스트
    participant C as 배송 함수
    P->>T: 최초 2권, 취소 1권, 배송 기대값 1권
    T->>C: 이벤트 전달
    C-->>T: 기존 계산 2권
    T-->>P: 배송 결과 불일치
```

기대값을 배송 함수와 똑같은 식으로 계산하면 두 곳에서 똑같이 틀릴 수 있습니다. 먼저 주문팀과 배송팀이 과거 주문, 부분 취소, 전부 취소의 정답을 손으로 정해 둡니다.

## 4. 기능 한눈에

| 확인할 항목 | 읽는 방법 |
| --- | --- |
| `schema` | 예전 검사에서 `order`와 `qty`가 양의 정수인지 봅니다. 추가 필드를 허용합니다. |
| `ship`과 `expected` | 계산한 수량과 미리 적은 정답입니다. |
| `--revised` | 취소 수량 범위를 확인하고 최초 수량에서 뺍니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　이벤트의 수량 필드 → 주문 수량과 배송 수량의 차이

1. **Skydive에 요청** “이 실습에서 ‘이벤트의 수량 필드’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 31-1. 이전 배송 코드로 새 주문 읽기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `old schema=True ship=2 expected=2 match=True`인지 확인하세요. “**주문 수량과 배송 수량의 차이**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 취소 필드를 필수로 만들면 무엇이 깨질까요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/contract.py)이 든 [저장소를 내려받아](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 Python 3.9 이상으로 실행합니다. 기본 실습에는 AWS 계정이 필요 없습니다. Windows에서는 `python3` 대신 `py -3`을 쓸 수 있습니다.

### LAB 31-1. 이전 배송 코드로 새 주문 읽기

세 행의 `schema`가 같더라도 `match`가 달라질지 예상하세요.

```bash
python3 -B managed-cloud/aws-reliability/labs/contract.py
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
old schema=True ship=2 expected=2 match=True
partial schema=True ship=2 expected=1 match=False
full schema=True ship=2 expected=0 match=False
```

부분 취소와 전부 취소가 모두 실패합니다. 기존 검사 대상인 두 필드가 그대로라 `schema=True`를 받습니다.

### LAB 31-2. 과거 주문도 함께 다시 읽기

새 필드가 없는 `old` 행까지 올바르게 처리하는지 확인합니다.

```bash
python3 -B managed-cloud/aws-reliability/labs/contract.py --revised
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
old schema=True ship=2 expected=2 match=True
partial schema=True ship=1 expected=1 match=True
full schema=True ship=0 expected=0 match=True
```

과거 주문은 2권, 부분 취소는 1권, 전부 취소는 0권입니다. 배송 수량이 0이면 실제 송장 발급도 생략하는지 다음 단계에서 검사해야 합니다.

### 배포 순서 정하기

소비자부터 두 형식을 읽게 바꾸고 이전에 저장한 이벤트도 재생해 봅니다. 이후 생산자가 취소 필드를 보내기 시작합니다. 새 필드를 무시하는 소비자가 남아 있다면 그 경로에서도 잘못 배송할 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 확인할 점 |
| --- | --- |
| 선택 필드를 허용하는 규칙 | 알 수 없는 키를 거절하는 소비자는 필드 추가만으로도 실패할 수 있습니다. |
| 주문 시점의 전체 상태 | 취소 수량이 누적값인지 이번 취소분인지 합의해야 합니다. 예제는 누적값을 씁니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 검사는 성공하지만 과다 배송 | 형식만 검사함 | 부분 취소 행의 `ship`과 `expected`를 나란히 읽습니다. |
| 취소량이 주문량보다 큼 | 생산자 데이터 오류 | [잘못된 입력 테스트](../labs/test_samples.py)의 거절 조건을 봅니다. |

## 확인 문제

<details>
<summary>취소 필드를 필수로 만들면 무엇이 깨질까요?</summary>
<p>과거 주문의 재생이 실패할 수 있습니다.</p>
</details>

<details>
<summary>전부 취소한 주문의 정답은요?</summary>
<p>0권입니다.</p>
</details>

<details>
<summary>배송 함수로 기대값도 계산하면 왜 위험할까요?</summary>
<p>같은 계산 실수가 두 결과에 동시에 들어가도 통과합니다.</p>
</details>

[26강](26-outbox.md)에서 다룬 중복 이벤트도 함께 시험하세요. 올바른 수량을 한 번만 반영해야 합니다.

[실습 검증 기록](../labs/validation.md) · [← 30강](30-saga.md) · [과정 안내](../README.md) · [32강 →](32-cdk.md)
