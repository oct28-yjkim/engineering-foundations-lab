# Amazon Connect 03. 반품 기한 3일은 누가 정할까요?

[← 2강](02-routing.md) · [학습 순서](../README.md) · [4강 →](04-record.md)

고객이 “주문 B-102는 며칠 안에 반품해야 하나요?”라고 물었습니다. 서점의 일반 도서는 7일, 이번 행사 도서는 수령 후 3일 이내입니다. ‘반품’이라는 말만 알아들어서는 두 기한 중 어느 쪽인지 알 수 없습니다.

[가상 서점](../labs/bookshop.html) · [용어 사전](../glossary.md) · [결과와 해설](#result)

## 1. 쉬운 말로 먼저

앞에서는 전화나 채팅을 곧바로 사람에게 보냈습니다. 이번에는 **상담원에게 보내기 전에** 간단한 질문에 자동으로 답해 봅니다. 주문 번호는 이미 입력받았다고 가정합니다.

| 질문 | 이 설계에서 맡은 곳 |
| --- | --- |
| 고객이 어떻게 들어오고 어디서 기다리나요? | Connect가 채널과 흐름, 대기열을 관리합니다. |
| “책을 돌려보내고 싶어요”는 무슨 뜻인가요? | 말로 메뉴를 선택하게 하려면 [Amazon Lex](https://docs.aws.amazon.com/connect/latest/adminguide/get-customer-input.html)로 반품 의도를 분류할 수 있습니다. |
| 이 고객이 볼 수 있는 주문인가요? 적용할 규정은요? | [AWS Lambda 함수](https://docs.aws.amazon.com/connect/latest/adminguide/connect-lambda-functions.html)가 서점 서버에 조회를 요청합니다. 서버가 권한과 주문 당시 규정을 확인합니다. |
| 답을 어떻게 표현할까요? | 정해진 안내 문구를 쓰거나, 설명이 복잡하면 서점 앱에서 [Amazon Bedrock](../../bedrock/lessons/37-tools.md) 모델로 답변 초안을 만들 수 있습니다. |

버튼으로 문의 종류를 받고 정해진 문구로 답한다면 이 예제에 Lex나 생성형 AI가 필요하지 않습니다. **기한의 근거는 서점 주문에 적용된 규정**입니다.

## 2. 구조

**그림 03-1. 물리 구조: 센터에서 서점 시스템까지**

```mermaid
flowchart TB
    C["고객"] <--> F["Connect 흐름"]
    F <-->|동기 호출| L["AWS Lambda"]
    L <-->|주문 조회| S["서점 서버"]
    S --> D["주문과 적용 규정"]
```

**그림 03-2. 논리 구조: 기한을 말해도 되는 조건**

```mermaid
flowchart TB
    A{"조회 권한을 확인했나?"} -->|아니요| V["본인 확인 절차로 이동"]
    A -->|예| B{"요청한 주문의 규정을 찾았나?"}
    B -->|예| C["수령 후 3일 이내 안내"]
    B -->|없음 또는 시간 초과| D["반품 담당자 연결 시도"]
```

여기서 3일은 가상 주문 B-102에 적용된 규정 `P2-v2`의 값입니다. 실제 고객에게 적용되는 반품 정책은 각 판매처에서 확인합니다.

## 3. 동작 흐름

**그림 03-3. 동작 흐름: 응답을 기다릴 때와 포기할 때**

```mermaid
sequenceDiagram
    participant C as 고객
    participant F as Connect
    participant L as 조회 함수
    C->>F: 반품 기한 문의
    F->>L: 확인된 세션으로 B-102 조회
    alt 정상 응답
        L-->>F: 승인된 기한 3일
        F-->>C: 수령 후 3일 이내입니다
    else 시간 초과
        F-->>C: 조회가 늦어져 담당자에게 연결합니다
        F->>F: 반품 대기열로 전송 시도
    end
```

**동기 호출**은 함수가 응답할 때까지 흐름이 기다리는 방식입니다. [AWS Lambda function 블록](https://docs.aws.amazon.com/connect/latest/adminguide/invoke-lambda-function-block.html)의 동기 호출 제한은 최대 8초입니다. 서점은 예를 들어 3초만 기다린 뒤 상담원 연결을 시도하도록 설계할 수 있습니다. 이때도 마감과 혼잡 경로가 필요합니다.

## 4. 기능 한눈에

성공한 응답이 `{"status":"ok","days":"3"}`이라고 합시다. 이 예제에서는 모든 값이 문자열인 `STRING_MAP` 형식을 선택했습니다.

1. **호출 성공 여부**를 확인합니다. 오류나 시간 초과는 별도 안내로 보냅니다.
2. 성공해도 [함수 응답](https://docs.aws.amazon.com/connect/latest/adminguide/connect-lambda-functions.html)의 `$.External.status`를 확인합니다. ‘함수가 답했다’와 ‘주문을 찾았다’는 다릅니다.
3. `ok`이고 기한이 유효할 때만 `$.External.days`를 읽습니다. 다음 함수 호출 뒤에도 필요한 값은 **문의 속성**에 따로 저장합니다. 상담원이 다시 물어보지 않도록 문의 종류와 조회 실패 사유만 남기는 식입니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 주문 조회 결과가 그 고객에게 적용되는지 확인해야 합니다. 인증이 안 된 경우와 조회가 늦는 경우에는 다음 조치가 다릅니다.

1. **Skydive에 요청** “반품 기한 3일을 언제 말해도 될까요? 우선 비교할 두 조건만 화면에서 짚고 내 예측을 기다려 줘.”
2. **직접 실습** B-102의 정상·본인 미확인·시간 초과와 존재하지 않는 B-999를 비교하세요. 실행 전 네 경우 중 숫자를 말해도 되는 경우를 골라 보세요. 아래 Python 예제를 실행하세요.
3. **결과 확인** 정상 조회만 P2-v2 / 3 days입니다. 본인 미확인은 verify, 시간 초과와 미등록 주문은 handoff입니다. 인계를 요청한 뒤 실제 연결 여부는 따로 봐야 합니다. Skydive에 판단의 근거가 된 줄을 짚어 달라고 하세요.

**마무리 질문** 시간 초과 때 ‘보통 7일’이라고 안내하면 이 고객에게 어떤 문제가 생길까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 03-1. 추정한 기한을 말하지 않도록 분기하기

같은 B-102라도 조회 권한이 확인되지 않았다면 어떻게 해야 할까요? 저장소 최상위에서 네 조건을 실행해 보세요. 마지막은 존재하지 않는 가상 주문 B-999입니다.

```bash
python3 -B managed-cloud/connect/labs/desk.py 03
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
verified P2-v2 / 3 days
unverified verify
timeout handoff
unknown handoff
```

정상 주문에서만 3일이 나옵니다. `verify`는 본인 확인이 먼저라는 뜻이고, `handoff`는 사람이 이어받도록 연결을 시도하라는 예제의 판단입니다. 지수가 전화를 받았다는 뜻까지 담고 있지는 않습니다.

</details>

### LAB 03-2. 안내 문구 고르기

고객이 기다리는 사이 주문 조회가 시간 초과됐습니다. “보통 7일입니다”와 “주문에 적용된 기한을 확인하지 못했습니다. 반품 담당자에게 연결하겠습니다” 중 어느 쪽을 쓰겠습니까? 앞 문장은 이 주문의 실제 기한을 넘기게 할 수 있습니다. [Bedrock 05강](../../bedrock/lessons/05-schema.md)에서는 숫자 형식 검사를 통과한 7일이 어떻게 오답이 되는지 확인합니다.

## 6. 제약사항과 주의점

`authorized=True`는 서버가 이미 권한을 확인했다는 모의 입력입니다. 고객이 보낸 주문 번호나 채팅 속성만으로 이 값을 정하면 다른 사람의 주문을 보여 줄 수 있습니다. 이 예제는 조회만 하며 반품 접수나 결제를 실행하지 않습니다.

## 7. 문제 해결

| 증상 | 확인할 곳 |
| --- | --- |
| 매번 호출 오류로 빠짐 | 인스턴스와 함수의 연결, 호출 권한, 선택한 응답 형식을 봅니다. |
| 첫 함수에서 본 기한이 사라짐 | 다음 호출 전에 필요한 값을 문의 속성에 저장했는지 봅니다. |
| 7일을 유창하게 안내함 | 모델의 문장을 다듬기 전에 주문에 적용된 규정 번호와 기한을 대조합니다. |

## 확인 문제

<details markdown="1">
<summary>기한을 말할 때 모델을 꼭 호출해야 하나요?</summary>

서점 서버가 확정한 기한을 정해진 안내 문구에 넣으면 됩니다.

</details>

<details markdown="1">
<summary>조회에 실패하면 어떤 값을 반환하나요?</summary>

이 예제는 기한을 비워 두고 상담원 연결 경로로 보냅니다. 권한 미확인은 먼저 본인 확인 절차로 보냅니다.

</details>

<details markdown="1">
<summary>3초와 8초는 각각 무엇인가요?</summary>

3초는 이 서점이 선택할 수 있는 예시입니다. 8초는 Connect 흐름 블록에서 동기 호출에 설정할 수 있는 최대 대기 시간입니다.

</details>

[독립 실행 문제](../labs/basics.md#local-03) · [실습 코드](../labs/desk.py) · [검증 범위](../labs/validation.md) · [4강 →](04-record.md)
