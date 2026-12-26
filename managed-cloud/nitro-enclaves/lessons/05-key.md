# Nitro Enclaves 05. 부모가 중계하는데 데이터 키는 누가 열까요?

[← 4강](04-vsock.md) · [12강 학습 순서](../README.md) · [6강 →](06-attestation.md)

제휴 서점은 주문 파일과 그 파일을 여는 키를 함께 보내려고 합니다. 두 개를 한꺼번에 받는 부모가 주문도 열 수 있는 것 아닐까요?

제휴사는 **데이터 키도 암호화해서** 보냅니다. 승인된 엔클레이브가 AWS KMS에 이 키를 풀어 달라고 요청합니다. KMS가 돌려줄 때도 엔클레이브 안에서만 열 수 있게 한 번 더 보호합니다.

**로컬 실습** · [용어 사전](../glossary.md) · [결과와 해설](#result) · [AWS 공식 문서](https://docs.aws.amazon.com/kms/latest/APIReference/API_Decrypt.html)

## 1. 쉬운 말로 먼저

| 용어 | 이번 예시 | 실제 뜻 |
| --- | --- | --- |
| 키 관리 서비스 | 데이터 키 보호 | 키의 사용 권한을 확인하고 암호화 연산을 수행하는 서비스 |
| 데이터 키 | 주문에 직접 쓰는 키 | 데이터 자체를 암호화하고 복호화하는 키 |
| 봉투 암호화 | 주문과 키를 따로 보호 | 데이터 키로 본문을 암호화하고 다른 키로 데이터 키를 보호하는 방식 |
| 수신자 | 결과를 열 엔클레이브 | 요청에 실행 증명 문서와 키 암호화 방식을 전달하는 항목 |
| 프록시 | 부모에서 접속을 중계하는 프로그램 | 한쪽이 보낸 통신을 목적지로 전달하는 중간 서비스 |
| TLS | 엔클레이브와 KMS가 맺는 연결 | 통신 상대를 확인하고 오가는 데이터를 보호하는 프로토콜 |

## 2. 구조

**그림 05-1. 물리 구조: 중계 지점과 TLS 연결 양 끝**

```mermaid
flowchart TB
    E["엔클레이브 · 임시 개인 키"] <-->|vsock| P["부모 프록시"]
    P <-->|네트워크| K["AWS KMS"]
    E -.->|TLS 연결의 상대| K
```

**그림 05-2. 논리 구조: 두 암호문의 쓰임**

```mermaid
flowchart TB
    A["암호화한 데이터 키"] --> K["KMS의 수신자용 응답"]
    K --> E["내부에서 데이터 키 복원"]
    B["암호화한 주문"] --> D["주문 열기"]
    E --> D
```

## 3. 동작 흐름

**그림 05-3. 동작 흐름: 부모를 경유하는 키 요청**

```mermaid
sequenceDiagram
    autonumber
    participant E as 엔클레이브
    participant P as 프록시
    participant K as KMS
    E->>E: 임시 키 쌍과 증명 준비
    E->>P: TLS로 보호한 요청
    P->>K: 요청 중계
    K->>K: 권한과 증명 확인
    K-->>P: 수신자용 응답
    P-->>E: 응답 중계
    E->>E: 내부 개인 키로 열기
```

공개 키는 KMS가 결과를 잠그는 데 씁니다. 그 짝인 개인 키는 엔클레이브에 남습니다. 부모 프록시는 외부 연결을 중계하고 TLS는 엔클레이브와 KMS 사이에서 끝납니다. 여기서 KMS로 보내는 암호문은 데이터 키입니다.

## 4. 기능 한눈에

| 확인할 대상 | 명령 또는 값 | 읽는 방법 |
| --- | --- | --- |
| 일반 복호화 | `Plaintext` | 호출자가 바로 사용할 수 있는 값 |
| 수신자 지정 | `CiphertextForRecipient` | 해당 개인 키가 있어야 열리는 결과 |
| 실패 처리 | `empty` | 예제에서 사용할 응답이 없으므로 중단 |

[데이터 키의 수명](https://docs.aws.amazon.com/kms/latest/developerguide/data-keys.html) · [공식 KMS 연결 예제](https://docs.aws.amazon.com/enclaves/latest/user/connect-enclave-kms.html)

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　키 요청과 응답의 수신자 → 데이터 키를 읽을 수 있는 주체

1. **Skydive에 요청** “이 실습에서 ‘키 요청과 응답의 수신자’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 05-1. KMS 응답의 두 필드를 판독합니다’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `Plaintext plaintext`인지 확인하세요. “**데이터 키를 읽을 수 있는 주체**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 본문을 암호화한 키는 무엇인가요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 05-1. KMS 응답의 두 필드를 판독합니다

다음은 가상 응답의 필드 분류입니다. 반환값의 원문을 출력하지 않고 처리 방식을 확인합니다.

```bash
python3 -B managed-cloud/nitro-enclaves/labs/shop.py 05
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
Plaintext plaintext
CiphertextForRecipient wrapped
missing empty
```

`wrapped`일 때만 수신자용 응답이 있습니다. 첫 줄의 `plaintext`는 이 설계에서 경고 신호입니다. 마지막 줄은 결과를 사용할 수 없습니다. 이 실습은 키를 만들거나 KMS를 호출하지 않습니다.

</details>

### LAB 05-2. 응답에 두 필드가 모두 있다면

비정상 입력에 평문과 재암호화 결과가 함께 들어오면 `response_kind`는 평문 위험을 먼저 보고합니다. AWS의 정상 수신자 응답에서 `Plaintext`는 비어 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 프록시가 필요함 | 엔클레이브에 외부 네트워크가 없음 | 프록시 대상과 키 리전 확인 |
| 응답 형식만으로 접근 통제 불가 | 다른 허용 정책이 있을 수 있음 | 다음 강의의 증명 없는 요청도 검사 |

## 7. 문제 해결

| 증상 | 먼저 의심할 원인 | 확인 방법 |
| --- | --- | --- |
| 접속 시간 초과 | 중계 대상 또는 경로 불일치 | 프록시 허용 목록과 KMS 엔드포인트 확인 |
| 부모에서 평문이 반환됨 | 다른 호출에 일반 복호화 허용 | 사용을 멈추고 호출 주체와 정책 확인 |

## 확인 문제

<details markdown="1">
<summary>본문을 암호화한 키는 무엇인가요?</summary>

데이터 키입니다.

</details>

<details markdown="1">
<summary>공개 키를 알면 응답을 열 수 있나요?</summary>

응답 복호화에는 대응하는 개인 키가 필요합니다.

</details>

<details markdown="1">
<summary>가짜 응답으로 실제 권한을 증명했나요?</summary>

필드 분류만 확인했습니다. 실제 성공과 거절은 별도 계정에서 시험합니다.

</details>

[실습 환경](../environment.md) · [실습 코드](../labs/shop.py) · [검증 기록](../labs/validation.md) · [같은 역할로 실행한 새 버전을 왜 거절할까요? →](06-attestation.md)
