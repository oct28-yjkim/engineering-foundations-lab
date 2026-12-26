# Nitro Enclaves 11. Bedrock에는 어떤 응답을 보내야 할까요?

[← 10강](10-order.md) · [12강 학습 순서](../README.md) · [12강 →](12-release.md)

상담 모델이 B-102 조회를 요청하면서 `turn7`이라는 번호를 보냈습니다. B-102만 돌려주면 충분할까요? 같은 주문을 두 번 조회했다면 어떤 요청에 대한 답인지 구분하기 어렵습니다.

주문 번호는 업무 대상을 식별합니다. **도구 요청 ID**는 대화에서 어느 요청에 답하는지 식별합니다. 이 강의는 [Bedrock 37강](../../bedrock/lessons/37-tools.md)의 결과와 실제로 대조합니다.

**로컬 실습** · [용어 사전](../glossary.md) · [결과와 해설](#result) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock/latest/userguide/tool-use-client-side.html)

## 1. 쉬운 말로 먼저

| 용어 | 이번 예시 | 실제 뜻 |
| --- | --- | --- |
| 도구 호출 | 모델이 주문 조회를 요청 | 앱이 실행할 기능과 입력을 제안하는 과정 |
| 도구 요청 ID | turn7 | 요청과 그 결과를 짝짓는 값 |
| 도구 결과 | 반품 규정과 기한 응답 | 애플리케이션이 모델에 돌려주는 결과 블록 |

## 2. 구조

**그림 11-1. 물리 구조: 모델 추론과 주문 판정의 위치**

```mermaid
flowchart TB
    M["Bedrock · 모델 추론"] <-->|도구 요청과 응답| P["부모 EC2 · 대화 앱"]
    P <-->|vsock| E["엔클레이브 · 권한 확인과 판정"]
```

**그림 11-2. 논리 구조: 도구 호출을 실행할 조건**

```mermaid
flowchart TB
    A["이름과 입력과 요청 ID"] --> B{"배정된 주문 조회?"}
    B -->|예| C["판본 검사 후 최소 응답"]
    B -->|아니요| D["실행 중단"]
    C --> E["원래 ID 연결"]
```

## 3. 동작 흐름

**그림 11-3. 동작 흐름: 도구를 한 번 쓰는 대화**

```mermaid
sequenceDiagram
    autonumber
    participant M as 모델
    participant P as 대화 앱
    participant E as 판정 앱
    M->>P: lookup_order와 turn7
    P->>E: 검증 자료와 주문 전달
    E-->>P: 세 필드
    P->>M: turn7의 toolResult
    M-->>P: 안내 문장 후보
```

클라이언트 측 호출에서는 애플리케이션이 도구를 실행합니다. 서버가 신뢰하는 담당 자료로 주문을 대조하고 반환값을 검사한 뒤 원래 대화와 함께 결과 메시지를 보냅니다. 모델 입력은 질문과 이력까지 포함하므로 다른 경로로 원문이 들어오지 않는지도 확인합니다.

## 4. 기능 한눈에

| 확인할 대상 | 명령 또는 값 | 읽는 방법 |
| --- | --- | --- |
| 호출 | `lookup_order` | 읽기 전용 도구 |
| 결과 위치 | `content[0].toolResult` | 도구 요청 ID와 JSON 내용 포함 |
| 거절 | `ValueError` | 이 실습에서는 잘못된 호출에 대해 전송 중단 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　도구명과 요청 ID → 원래 요청과 연결되는 응답 필드

1. **Skydive에 요청** “이 실습에서 ‘도구명과 요청 ID’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 11-1. 도구 이름과 요청 ID를 확인해 답을 연결합니다’입니다.
3. **결과 확인** **원래 요청과 연결되는 응답 필드**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** turn7이면 B-102 조회 권한이 있나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 11-1. 도구 이름과 요청 ID를 확인해 답을 연결합니다

출력에서 turn7을 찾고 안쪽 JSON을 [10강](10-order.md#result)의 첫 줄과 비교합니다. 이후 두 요청은 도구 이름과 요청 ID만 각각 바꿉니다.

```bash
python3 -B managed-cloud/nitro-enclaves/labs/shop.py 11
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
{"role": "user", "content": [{"toolResult": {"toolUseId": "turn7", "content": [{"json": {"order_id": "B-102", "policy_id": "P2-v2", "days": 3}}]}}]}
name denied
toolUseId denied
```

첫 줄은 다음 대화에 추가할 메시지 한 건입니다. 두 번째는 환불로 동작이 바뀌었고 세 번째는 ID가 비었습니다. 두 실패에서 정상 결과를 만들지 않습니다. 전체 Converse 요청이나 실제 모델 응답은 포함하지 않습니다.

</details>

### LAB 11-2. 기존 37강과 나란히 검사하기

아래 명령을 저장소 루트에서 실행하세요. `test_bedrock_37`은 기존 서점 코드에 같은 주문을 넣어 두 `toolResult`가 일치하는지와 금액·메모 제외 여부를 검사합니다.

```bash
python3 -B -m unittest discover -s managed-cloud/nitro-enclaves/labs -p 'test_*.py' -k test_bedrock_37
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 한 번의 호출만 처리 | 예제의 조립 범위 | 복수 요청은 ID마다 개별 대조 |
| 부모가 결과를 고칠 수 있음 | 메모리 격리와 응답 무결성은 별개 | 중요한 판정은 신뢰 가능한 소비자가 출처와 내용 검증 |

## 7. 문제 해결

| 증상 | 먼저 의심할 원인 | 확인 방법 |
| --- | --- | --- |
| 도구 응답이 연결되지 않음 | ID 누락 또는 변형 | 원래 응답의 toolUseId 대조 |
| 허용하지 않은 동작 요청 | 모델 출력에 다른 도구 이름 | 도구 목록과 서버의 권한 조건 점검 |

## 확인 문제

<details markdown="1">
<summary>turn7이면 B-102 조회 권한이 있나요?</summary>

요청을 연결하는 값이므로 별도 인가가 필요합니다.

</details>

<details markdown="1">
<summary>메모가 질문에 들어갔다면요?</summary>

도구의 필드 제한으로 이미 입력된 메모를 지울 수 없습니다.

</details>

<details markdown="1">
<summary>모델은 어디서 실행되나요?</summary>

이 설계에서는 Bedrock입니다. 판정 코드만 엔클레이브에 둡니다.

</details>

[실습 환경](../environment.md) · [실습 코드](../labs/shop.py) · [검증 기록](../labs/validation.md) · [새 버전 배포 후 이전 버전은 언제 닫을까요? →](12-release.md)
