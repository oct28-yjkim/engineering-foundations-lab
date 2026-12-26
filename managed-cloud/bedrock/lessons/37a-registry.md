# Bedrock 37a. 검색 결과에 같은 이름의 주문 도구가 두 개라면요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Registry** · 직원이 ‘주문 조회’를 검색하자 개발용과 운영용 도구가 함께 나왔습니다. 이름이 같은 경우 설명만 보고 첫 항목에 연결하면 다른 데이터가 나올 수 있습니다.

## 1. 쉬운 말로 먼저

- **Registry** — 조직에서 에이전트와 도구를 등록하고 찾는 카탈로그
- **레코드** — 소유자와 연결 정보를 검토할 수 있는 등록 단위

## 2. 구조

**그림 37a-1. 물리 구조: 도구 소유자에서 상담 앱까지**

```mermaid
flowchart TB
    A["도구 소유자"] --> B["AWS Agent Registry"]
    B --> C["상담 앱"]
```

**그림 37a-2. 논리 구조: 승인한 대상과 일치하나?**

```mermaid
flowchart LR
    R{"승인한 대상과 일치하나?"} -->|예| Y["연결 후보로 선택"]
    R -->|아니요| N["담당자 재검토"]
```

## 3. 동작 흐름

**그림 37a-3. 동작 흐름: 내부 등록 · 승인 후 검색 · 연결 정보 고정**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as AWS Agent Registry
    A->>A: 내부 등록
    A->>B: 승인 후 검색
    B-->>A: 처리 결과
    A->>A: 연결 정보 고정
```

1. **내부 등록** — 내부 Registry에 MCP 서버나 도구 레코드를 제출합니다. 설명에 읽기 전용 여부와 담당 팀을 적고 검토자가 실제 연결 주소와 입력 스키마를 대조합니다.
2. **승인 후 검색** — 승인된 리소스를 찾을 때 `SearchRegistryRecords`에 검색문과 검색할 Registry ID 목록을 넣습니다. 응답 `registryRecords`의 식별자로 등록 세부 정보를 다시 읽습니다.
3. **연결 정보 고정** — 서점의 배포 설정에 검토한 레코드 ID와 대상 주소를 기록합니다. 운영 중 주소나 스키마가 바뀌면 이전 테스트를 다시 돌리고 Gateway 권한도 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `SearchRegistryRecords` |
| 판단 기준 | 승인한 대상과 일치하나? |
| 조건을 충족하면 | 연결 후보로 선택 |
| 조건을 충족하지 않으면 | 담당자 재검토 |

실습의 dev와 prod는 서점에서 붙인 별칭입니다. 검색 결과를 그대로 배포 설정에 덮어쓰지 마세요. [Converse 도구 사용](37-tools.md)에서 입력 스키마를 하나로 고정한 이유도 같습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　동명 도구의 연결 정보 → 승인된 환경의 호출 대상

1. **Skydive에 요청** “이 실습에서 ‘동명 도구의 연결 정보’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 37a-1. 연결 정보 고정’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `lookup dev False`인지 확인하세요. “**승인된 환경의 호출 대상**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 설명이 같은 두 도구 중 먼저 나온 것을 호출해도 될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 37a-1. 연결 정보 고정

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
catalog = [("dev", "lookup", "test"), ("prod", "lookup", "orders")]
pinned = ("prod", "orders")
for rid, name, host in catalog:
    print(name, rid, (rid, host) == pinned)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
lookup dev False
lookup prod True
```

이름을 비교하면 두 후보가 모두 통과합니다. 서점이 검토한 ID와 대상까지 일치하는 것은 두 번째입니다. host를 test로 바꾸면 이전 승인을 재사용할 수 없습니다.

</details>

### LAB 37a-2. 요청과 설정 읽기

registryIds로 검색 범위를 제한하고 searchQuery로 용도를 설명합니다. 처음 나온 레코드를 자동 실행하지 않습니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 37a
```

<details markdown="1">
<summary>예시 펼치기 · SearchRegistryRecords</summary>

**1. bedrock-agentcore · SearchRegistryRecords**

```json
{
  "registryIds": [
    "shop0123456789"
  ],
  "searchQuery": "read-only order lookup",
  "maxResults": 5
}
```

</details>

## 6. 제약사항과 주의점

공개 검색에 노출하는 절차와 조직 내부 승인은 구분합니다. 검색할 수 있는 리소스도 고객 주문을 열람하려면 별도 허가가 필요합니다.

## 7. 문제 해결

**팀이 등록한 도구가 검색되지 않습니다.** 조회한 Registry ID, 레코드 승인 상태와 검색 주체가 볼 수 있는 범위를 확인합니다.

## 확인 문제

<details markdown="1">
<summary>설명이 같은 두 도구 중 먼저 나온 것을 호출해도 될까요?</summary>

승인된 식별자와 연결 대상을 먼저 대조합니다.

</details>

[AWS 공식 문서 · Registry](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/registry.html) · [전체 지도](../README.md)

이전 글 [36a Harness와 Runtime](36a-harness-runtime.md) · 다음 글 [37b Gateway](37b-gateway.md)
