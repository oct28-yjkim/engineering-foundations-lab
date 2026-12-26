# 01. JSON 형식은 맞는데 왜 반품 접수가 거절될까요?

[← 실습 준비](../README.md) · [과정 안내](../README.md) · [02강 →](02-context.md)

“행사 도서를 두 권 샀는데 세 권을 반품하고 싶어요.” 챗봇이 주문 번호와 수량을 정확히 뽑아냈습니다. `{"order":42,"sale":true,"qty":3}`은 읽을 수 있는 JSON입니다. 이걸 그대로 반품 접수에 써도 될까요?

가상의 서점 장부에서 주문 42번은 행사 도서 **두 권**, 43번은 일반 도서 한 권입니다. 장부에 접근하기도 전에 발견할 수 있는 오류와 장부가 있어야 발견하는 오류를 나눠 봅시다.

[용어 사전](../glossary.md) · [AI Engineering from Scratch 11단계 03강](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/03-structured-outputs/docs/en.md) · [출처와 이용 조건](../sources.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 구조화된 출력 | 칸이 있는 신청서 | 프로그램이 다음 단계에서 읽을 수 있도록 필드와 자료형을 정한 결과입니다. |
| 스키마 | 빈 양식 | 필수 이름과 각 값의 자료형을 정합니다. |
| 업무 규칙 | 구매 내역 대조 | 이번 요청의 사실관계와 허용 수량을 따집니다. |

## 2. 구조

**그림 01-1. 물리 구조: 반품 요청과 두 주문을 메모리에 보관**

```mermaid
flowchart TB
    subgraph PC["로컬 PC · Python 프로세스"]
    S["shop.py"] -->|"호출"| M["policy.py"]
    M -->|"조회"| D[("주문 42번과 43번")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class S,M proc
    class D store
```

**그림 01-2. 논리 구조: 접수 전 세 가지 질문**

```mermaid
flowchart LR
    A["문자열"] -->|"읽을 수 있나"| B["JSON 해석"]
    B -->|"칸과 값의 종류가 맞나"| C["스키마 검사"]
    C -->|"실제로 몇 권 샀나"| D["주문 장부 대조"]
```

`order`와 `qty`는 정수, `sale`은 참·거짓만 받습니다. 세 필드가 정확히 있어야 합니다. `sale`을 채운 주체가 모델이라면 행사 여부가 맞는지 확인할 근거는 주문 장부입니다.

## 3. 동작 흐름

**그림 01-3. 동작 흐름: 세 권을 돌려보내겠다는 요청**

```mermaid
sequenceDiagram
    autonumber
    participant C as 챗봇
    participant V as 검증 함수
    participant D as 주문 장부
    C->>V: 주문 42번 수량 3
    Note over V: 정수이고 필수 칸이 모두 있음
    V->>D: 42번의 실제 구매 수량
    D-->>V: 행사 도서 두 권
    V-->>C: quantity 반환
```

먼저 `json.loads`로 읽고 필드와 자료형을 검사합니다. 그다음 주문의 존재와 행사 여부를 확인하고 `1 ≤ 반품 수량 ≤ 구매 수량`을 적용합니다. 앞에서 걸리면 뒷단의 장부 조회는 생략합니다.

## 4. 기능 한눈에

| 실습 코드 | 확인할 내용 |
| --- | --- |
| `validate(raw)` | 처음 발견한 실패 이유 하나를 반환합니다. |
| `type(value) is int` | 파이썬에서 정수처럼 동작하기도 하는 `True`가 수량으로 통과하지 않게 합니다. |
| `PURCHASES` | 고객의 주장과 대조할 주문 기록입니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 올바른 JSON도 주문 장부와 모순될 수 있습니다. 입력 자체에서 아는 사실과 장부가 있어야 아는 사실을 구분합니다.

1. **Skydive에 요청** “두 권을 사고 세 권을 반품할 수 있을까요? 우선 비교할 두 조건만 화면에서 짚고 내 예측을 기다려 줘.”
2. **직접 실습** 42번 주문의 구입 수량을 두 권으로 고정하세요. 문법·필수 필드·자료형 오류를 확인하고 0권·3권·2권으로 변경합니다. 아래 Python 예제를 실행하세요.
3. **결과 확인** 0과 3은 quantity로 거절되고 2는 ok입니다. 문자열 모양만 검사해서는 3권의 문제를 가려낼 수 없습니다. Skydive에 판단의 근거가 된 줄을 짚어 달라고 하세요.

**마무리 질문** 장부 없이 거절할 수 있는 입력과 장부를 확인해야 하는 입력을 하나씩 말해 보세요.

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비](../README.md#실습-준비)를 마친 뒤 저장소 최상위 폴더에서 실행합니다. [명령을 처리하는 코드](../labs/shop.py) · [이번 강의의 함수](../labs/policy.py)

### LAB 01-1. 문법과 자료형을 구분하기

세 번째 입력의 `true`가 수량 1로 인정될지 예측해 보세요.

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py syntax
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
{"order":42,} syntax
{"order":42,"sale":true} fields
{"order":42,"sale":true,"qty":true} type
```

첫 줄은 쉼표 뒤에 항목이 없어 읽지 못합니다. 둘째는 `qty`가 빠졌습니다. 셋째는 칸이 모두 있지만 수량 자리에 참·거짓을 넣어 `type`에서 멈춥니다.

### LAB 01-2. 구매한 두 권과 비교하기

행사 여부는 맞습니다. 수량만 0, 3, 2로 바꿉니다.

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py business
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
qty=0 result=quantity
qty=3 result=quantity
qty=2 result=ok
```

0권은 하한, 3권은 상한을 벗어납니다. 2권일 때만 `ok`입니다. 이때 확인한 것은 수량과 주문 정보입니다. 아직 반품 기한을 확인하거나 돈을 돌려주지는 않았습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 이전 반품 없음 | 이미 일부를 반품했다면 남은 수량이 다릅니다. | 실제 앱은 구매량에서 완료·진행 중인 반품을 뺀 뒤 결정합니다. |
| 주문 소유자 확인 생략 | 두 행의 가상 장부만 사용합니다. | 실제 요청에서는 로그인한 사용자에게 허용된 주문을 조회합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 수량 1이 거절됨 | 숫자를 문자열로 출력함 | `qty`에 따옴표가 붙었는지 확인합니다. |
| 구매량이 맞는데 product가 나옴 | 일반 도서와 행사 도서를 바꿔 보냄 | 장부의 `sale`과 요청 값을 대조합니다. |

## 확인 문제

<details>
<summary>장부 없이 3권이라는 숫자가 틀렸다고 할 수 있나요?</summary>
<p>이 양식은 정수만 확인하므로 구매 기록이 필요합니다.</p>
</details>

<details>
<summary>필드가 하나 더 오면요?</summary>
<p>이 실습은 허용한 세 칸만 받으므로 fields를 반환합니다.</p>
</details>

<details>
<summary>ok가 나면 바로 환불해도 될까요?</summary>
<p>기한, 소유자, 이전 반품과 최종 승인을 추가로 확인해야 합니다.</p>
</details>

[MCP 도구 계약](../../mcp/lessons/02-contracts-context-cache.md)에서도 같은 구분을 씁니다. 이제 42번 주문이 행사 대상임을 확인했으니 해당 규정을 모델에 전달해 봅시다.

---

[← 실습 준비](../README.md) · [과정 안내](../README.md) · [02강 →](02-context.md)
