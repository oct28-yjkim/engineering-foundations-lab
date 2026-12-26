# Bedrock 30a. 사설 DNS가 켜져 있는데 호출은 왜 실패할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**AWS PrivateLink** · 사내망에서 Bedrock 제어 API는 되지만 Converse만 시간 초과가 납니다. 같은 서비스 이름 아래 서로 다른 주소가 있습니다.

## 1. 쉬운 말로 먼저

- **인터페이스 엔드포인트** — VPC 내부의 사설 네트워크 인터페이스
- **사설 DNS** — 서비스 이름을 해당 인터페이스 주소로 해석하는 설정

## 2. 구조

**그림 30a-1. 물리 구조: 상담 서버에서 Bedrock Runtime까지**

```mermaid
flowchart TB
    A["상담 서버"] --> B["PrivateLink 인터페이스"]
    B --> C["Bedrock Runtime"]
```

**그림 30a-2. 논리 구조: 해석한 주소가 대상 인터페이스에 속하나?**

```mermaid
flowchart LR
    R{"해석한 주소가 대상 인터페이스에 속하나?"} -->|예| Y["연결과 권한 점검"]
    R -->|아니요| N["DNS 경로 수정"]
```

## 3. 동작 흐름

**그림 30a-3. 동작 흐름: 대상 선택 · 통신 확인 · 증거 대조**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as PrivateLink 인터페이스
    A->>A: 대상 선택
    A->>B: 통신 확인
    B-->>A: 처리 결과
    A->>A: 증거 대조
```

1. **대상 선택** — Converse는 `com.amazonaws.us-west-2.bedrock-runtime`처럼 사용 리전의 Runtime 서비스를 선택합니다. 관리용 bedrock과 에이전트 검색 경로도 각각 확인합니다.
2. **통신 확인** — 필요한 서브넷과 보안 그룹을 지정하고 사설 DNS를 활성화합니다. 호출 서버에서 이름을 해석해 엔드포인트 인터페이스의 사설 IP 집합과 비교하고 HTTPS 443 경로를 확인합니다.
3. **증거 대조** — 가상 질문을 한 건 호출한 시각의 VPC Flow Logs와 앱 요청 기록을 대조합니다. 연결이 되는데 접근이 거절되면 역할과 엔드포인트 정책을 함께 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `endpoint` |
| 판단 기준 | 해석한 주소가 대상 인터페이스에 속하나? |
| 조건을 충족하면 | 연결과 권한 점검 |
| 조건을 충족하지 않으면 | DNS 경로 수정 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　DNS 결과와 네트워크 기록 → 요청이 끊긴 구간

1. **Skydive에 요청** “이 실습에서 ‘DNS 결과와 네트워크 기록’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 30a-1. 증거 대조’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `10.0.1.20 True`인지 확인하세요. “**요청이 끊긴 구간**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 관리 API가 성공하면 추론도 보장되나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 30a-1. 증거 대조

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
interfaces = {"10.0.1.20","10.0.2.20"}
for ip in ["10.0.1.20","10.0.1.90"]:
    print(ip, ip in interfaces)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
10.0.1.20 True
10.0.1.90 False
```

두 주소가 모두 사설이어도 등록한 인터페이스에는 첫 주소만 있습니다. 실제 환경에서는 여러 가용 영역의 전체 주소를 비교합니다.

</details>

### LAB 30a-2. 요청과 설정 읽기

서비스 이름과 호스트의 리전, bedrock-runtime 부분을 비교합니다. 관리 API를 호출한다면 서비스 이름이 달라집니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 30a
```

<details markdown="1">
<summary>예시 펼치기 · endpoint</summary>

**1. 예시 · endpoint**

```json
{
  "serviceName": "com.amazonaws.us-west-2.bedrock-runtime",
  "host": "bedrock-runtime.us-west-2.amazonaws.com",
  "privateDns": true,
  "port": 443
}
```

</details>

## 6. 제약사항과 주의점

DNS 일치만으로 실제 통신을 입증할 수 없습니다. SDK의 사용자 지정 URL과 프록시 설정도 확인합니다.

## 7. 문제 해결

**연결 시간이 초과됩니다.** 호출 측 송신, 엔드포인트 측 443 수신, DNS 전달과 네트워크 ACL을 점검합니다.

## 확인 문제

<details markdown="1">
<summary>관리 API가 성공하면 추론도 보장되나요?</summary>

호출하는 호스트와 인터페이스가 다를 수 있습니다.

</details>

[AWS 공식 문서 · AWS PrivateLink](https://docs.aws.amazon.com/bedrock/latest/userguide/vpc-interface-endpoints.html) · [전체 지도](../README.md)

이전 글 [29c Bedrock Gateway 및 Smart Routing · 제한 미리보기](29c-smart-routing.md) · 다음 글 [30b 데이터 보존 정책](30b-retention.md)
