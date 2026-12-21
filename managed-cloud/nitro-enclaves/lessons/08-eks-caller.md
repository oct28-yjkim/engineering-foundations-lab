# Nitro Enclaves 08. 옆 파드도 주문을 물어볼 수 있을까요?

[← 7강](07-eks-node.md) · [12강 학습 순서](../README.md) · [9강 →](09-sandboxes.md)

상담 파드와 배치 파드가 같은 EC2에 있습니다. 둘 다 B-102의 기한을 묻습니다. 엔클레이브에 연결할 수 있다는 사실만으로 두 요청을 허용해도 될까요?

AWS는 같은 노드의 다른 파드와 컨테이너도 그 노드에 연결된 엔클레이브와 통신할 수 있다고 설명합니다. **주소를 아는 것과 고객 주문을 읽을 권한은 별개입니다.**

**로컬 실습** · [용어 사전](../glossary.md) · [결과와 해설](#result) · [AWS 공식 문서](https://docs.aws.amazon.com/enclaves/latest/user/kubernetes.html)

## 1. 쉬운 말로 먼저

| 용어 | 이번 예시 | 실제 뜻 |
| --- | --- | --- |
| 인증 | 요청이 누구에게서 왔나 | 신원을 검증하는 절차 |
| 인가 | 상담원이 이 주문을 읽어도 되나 | 특정 대상에 어떤 동작을 허용할지 정하는 절차 |
| 담당 주문 | 검증한 B-102 | 권한 발급자가 해당 사용자에게 허용한 주문 |

## 2. 구조

**그림 08-1. 물리 구조: 같은 노드에 있는 두 호출자**

```mermaid
flowchart TB
    A["상담 파드"] -->|vsock| E["엔클레이브 입구"]
    B["배치 파드"] -->|vsock| E
    E --> V["권한 자료 검증"]
```

**그림 08-2. 논리 구조: 허용에 필요한 대조**

```mermaid
flowchart TB
    A["독립적으로 확인한 담당 주문"] --> V{"요청과 원본까지 일치?"}
    B["요청한 주문과 실제 주문"] --> V
    V -->|일치| C["읽기 동작만 허용"]
    V -->|불일치| D["결과 차단"]
```

## 3. 동작 흐름

**그림 08-3. 동작 흐름: 같은 번호로 들어온 다른 권한**

```mermaid
sequenceDiagram
    autonumber
    participant C as 상담 파드
    participant B as 배치 파드
    participant E as 판정 앱
    C->>E: 담당 증거와 B-102 조회
    E-->>C: 허용 필드
    B->>E: 증거 없이 B-102 조회
    E-->>B: 거절
```

부모까지 신뢰하지 않는 설계라면 부모가 적어 준 담당자 이름을 그대로 사용할 수 없습니다. 승인된 코드 안에서 신뢰하는 발급자의 증거를 검증하고 대상, 목적, 만료 시각, 재사용 가능 여부를 확인합니다. 암호문 속 실제 주문과도 대조합니다.

## 4. 기능 한눈에

| 확인할 대상 | 명령 또는 값 | 읽는 방법 |
| --- | --- | --- |
| 담당 자료 | `assignment` | 예제에서는 검증이 끝난 입력으로 가정 |
| 주문 번호 | `requested`와 `actual` | 요청의 번호와 실제 주문을 비교 |
| 동작 | `lookup_order` | 조회만 허용하며 환불은 별도 절차 |

[AgentCore 권한 강의](../../bedrock/lessons/37c-identity-policy.md)에서 업무 권한을, [06강](06-attestation.md)에서 실행 이미지 승인을 다시 비교해 보세요.

## 5. LAB

### LAB 08-1. 통신 가능 여부와 주문 조회 권한을 구분합니다

출력 순서는 담당 주문, 요청한 주문, 동작, 허용 여부입니다. 실제 주문은 B-102로 고정했습니다.

```bash
python3 -B managed-cloud/nitro-enclaves/labs/shop.py 08
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
B-102 B-102 lookup_order True
None B-102 lookup_order False
B-102 B-101 lookup_order False
B-102 B-102 refund False
```

둘째 줄은 담당 자료가 없고 셋째 줄은 다른 주문을 요청했습니다. 마지막은 같은 주문에 대해 환불을 시도합니다. 세 경우 모두 거절됩니다. 이 연습은 신원을 직접 인증하지 않습니다.

</details>

### LAB 08-2. 원본만 바뀌는 경우

요청과 담당 자료는 B-102지만 암호문을 열어 보니 B-101입니다. `test_authorization`은 실제 주문이 다를 때도 응답을 차단합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 전용 노드만으로 권한 보장 불가 | 같은 노드의 통신 가능성 | 업무 권한 검사를 내부에 유지 |
| 부모가 요청을 재전송할 수 있음 | 통신 성공과 최신성은 별개 | 만료와 중복 처리 정책 점검 |

## 7. 문제 해결

| 증상 | 먼저 의심할 원인 | 확인 방법 |
| --- | --- | --- |
| 다른 파드도 결과 수신 | CID만 확인 | 담당 자료가 없을 때 거절되는지 확인 |
| 정상 상담까지 거절 | 원본과 요청의 주문 불일치 | 원문 대신 요청 참조값으로 이력 대조 |

## 확인 문제

<details markdown="1">
<summary>KMS 성공은 업무 승인인가요?</summary>

키 사용 조건을 통과했다는 의미입니다.

</details>

<details markdown="1">
<summary>전용 노드가 도움이 될까요?</summary>

같은 노드에 배치되는 대상을 줄이는 데 도움이 됩니다.

</details>

<details markdown="1">
<summary>환불은 왜 거절되나요?</summary>

허용 목록에 읽기 동작만 있습니다.

</details>

[실습 환경](../environment.md) · [실습 코드](../labs/shop.py) · [검증 기록](../labs/validation.md) · [판정 함수와 파드 전체 중 어디를 격리할까요? →](09-sandboxes.md)
