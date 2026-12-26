# Bedrock 14a. 직원만 보는 환불 예외가 고객 답변에 섞였나요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**커넥터와 문서별 접근 제어** · 공개 약관과 직원용 예외 처리 문서에 같은 상품명이 있습니다. 최종 문장에 비밀이 없어도 검색 후보에 내부 문서가 반환되면 문제입니다.

## 1. 쉬운 말로 먼저

- **커넥터** — 원본과 동기화하는 연결
- **ACL** — 문서마다 열람할 사용자나 그룹을 기록한 목록

## 2. 구조

**그림 14a-1. 물리 구조: 사내 문서에서 권한별 검색 결과까지**

```mermaid
flowchart TB
    A["사내 문서"] --> B["관리형 지식 기반"]
    B --> C["권한별 검색 결과"]
```

**그림 14a-2. 논리 구조: 원본 열람 권한이 있나?**

```mermaid
flowchart LR
    R{"원본 열람 권한이 있나?"} -->|예| Y["후보에 포함"]
    R -->|아니요| N["검색 단계에서 제외"]
```

## 3. 동작 흐름

**그림 14a-3. 동작 흐름: 연결 검사 · 신원 매핑 · 누출 검사**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 관리형 지식 기반
    A->>A: 연결 검사
    A->>B: 신원 매핑
    B-->>A: 처리 결과
    A->>A: 누출 검사
```

1. **연결 검사** — 관리형에서 문서 권한을 지원하는 원본과 커넥터를 선택합니다. 웹 크롤러처럼 ACL을 지원하지 않는 연결도 있습니다.
2. **신원 매핑** — 원본 그룹과 인증 주체의 매핑을 설정한 뒤 문서와 권한을 동기화합니다. 지원 구성에서 검증된 사용자 문맥으로 같은 Retrieve 요청을 보냅니다.
3. **누출 검사** — 두 사용자의 문서 ID를 비교하고 직원 그룹에서 한 명을 제외한 뒤 다시 동기화해 검사합니다. 결과가 비어도 서비스 계정으로 재검색하지 않습니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `Retrieve` |
| 판단 기준 | 원본 열람 권한이 있나? |
| 조건을 충족하면 | 후보에 포함 |
| 조건을 충족하지 않으면 | 검색 단계에서 제외 |

연결 유형은 [관리형 지식 기반 설정](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-build-managed.html)에서 확인하세요. 시연용 이름은 실제 인증 식별자로 대체해야 합니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　사용자 역할 → 역할별로 보이는 규정 범위

1. **Skydive에 요청** “이 실습에서 ‘사용자 역할’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 14a-1. 누출 검사’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `buyer ['public']`인지 확인하세요. “**역할별로 보이는 규정 범위**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 생성 단계에서 가리기만 하면 될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 14a-1. 누출 검사

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
acl = {"public": {"buyer","staff"}, "exception": {"staff"}}
for user in ["buyer","staff","unknown"]:
    print(user, [doc for doc, users in acl.items() if user in users])
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
buyer ['public']
staff ['public', 'exception']
unknown []
```

매핑하지 않은 사용자는 이 서점에서 기본 거절합니다. 직원만 두 문서를 볼 수 있습니다.

</details>

### LAB 14a-2. 요청과 설정 읽기

인증 맥락에 대응하는 userId만 다릅니다. 고객과 직원에게 허용할 원본 ID를 호출 전 정해 두세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 14a
```

<details markdown="1">
<summary>예시 펼치기 · Retrieve</summary>

**1. bedrock-agent-runtime · Retrieve**

```json
{
  "knowledgeBaseId": "EXAMPLE123",
  "retrievalQuery": {
    "text": "환불 예외"
  },
  "userContext": {
    "userId": "buyer"
  },
  "retrievalConfiguration": {
    "managedSearchConfiguration": {
      "numberOfResults": 3
    }
  }
}
```

**2. bedrock-agent-runtime · Retrieve**

```json
{
  "knowledgeBaseId": "EXAMPLE123",
  "retrievalQuery": {
    "text": "환불 예외"
  },
  "userContext": {
    "userId": "staff"
  },
  "retrievalConfiguration": {
    "managedSearchConfiguration": {
      "numberOfResults": 3
    }
  }
}
```

</details>

## 6. 제약사항과 주의점

userContext 값만 추가해서 권한이 생기지 않습니다. 신원 전파와 커넥터의 실제 ACL 지원을 확인합니다.

## 7. 문제 해결

**퇴사자에게 내부 문서가 나옵니다.** 동기화 시각, 그룹 캐시와 검색에 사용한 신원부터 확인합니다.

## 확인 문제

<details markdown="1">
<summary>생성 단계에서 가리기만 하면 될까요?</summary>

검색 결과가 로그나 다른 도구로 넘어갈 수 있어 반환 전에 제한합니다.

</details>

[AWS 공식 문서 · 커넥터와 문서별 접근 제어](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html) · [전체 지도](../README.md)

이전 글 [13 재순위 모델과 Rerank API](13-rerank.md) · 다음 글 [14b Kendra GenAI 인덱스 연결](14b-kendra.md)
