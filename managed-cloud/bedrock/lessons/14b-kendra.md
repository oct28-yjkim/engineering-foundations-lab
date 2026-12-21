# Bedrock 14b. 이미 운영 중인 Kendra 검색을 그대로 쓸 수 있을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Kendra GenAI 인덱스 연결** · 서점 사내 검색에서 찾은 배송 안내가 Bedrock 상담 창에서도 같은 원문인지 확인합니다. 검색 순번 대신 원본 경로를 비교합니다.

## 1. 쉬운 말로 먼저

- **GenAI 인덱스** — Kendra에서 생성형 검색을 지원하는 인덱스
- **출처** — 검색한 조각이 속한 원본 위치

## 2. 구조

**그림 14b-1. 물리 구조: Kendra GenAI 인덱스에서 상담 도우미까지**

```mermaid
flowchart TB
    A["Kendra GenAI 인덱스"] --> B["Bedrock 지식 기반"]
    B --> C["상담 도우미"]
```

**그림 14b-2. 논리 구조: 같은 원본을 찾았나?**

```mermaid
flowchart LR
    R{"같은 원본을 찾았나?"} -->|예| Y["본문 판본 비교"]
    R -->|아니요| N["연결과 권한 조사"]
```

## 3. 동작 흐름

**그림 14b-3. 동작 흐름: 기존 인덱스 점검 · 기반 연결 · 양쪽 검색**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock 지식 기반
    A->>A: 기존 인덱스 점검
    A->>B: 기반 연결
    B-->>A: 처리 결과
    A->>A: 양쪽 검색
```

1. **기존 인덱스 점검** — Kendra에서 인덱스 유형, 리전, 동기화 상태를 확인하고 기준 질문과 원본 URI를 기록합니다.
2. **기반 연결** — 지식 기반 생성 시 기존 Kendra GenAI 인덱스를 선택합니다. 서비스 역할의 조회 권한과 연결한 인덱스 ARN을 대조합니다.
3. **양쪽 검색** — 같은 권한과 질문으로 Retrieve 결과의 location과 metadata를 원본에 대응시킵니다. 문서 제목이 같아도 경로와 수정일을 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GetKnowledgeBase` · `Retrieve` |
| 판단 기준 | 같은 원본을 찾았나? |
| 조건을 충족하면 | 본문 판본 비교 |
| 조건을 충족하지 않으면 | 연결과 권한 조사 |

## 5. LAB

### LAB 14b-1. 양쪽 검색

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
original = {"policy/v2","shipping"}
returned = {"shipping","policy/v1"}
print(sorted(original - returned), sorted(returned - original))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
['policy/v2'] ['policy/v1']
```

한쪽에서만 보이는 문서를 양방향으로 뽑으면 신판 누락과 구판 노출이 동시에 보입니다.

</details>

### LAB 14b-2. 요청과 설정 읽기

검색 요청은 Kendra 인덱스 ARN 대신 Bedrock 지식 기반 ID를 받습니다. 첫 번째 조회에서 연결 정보를 대조하세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 14b
```

<details markdown="1">
<summary>예시 펼치기 · GetKnowledgeBase, Retrieve</summary>

**1. bedrock-agent · GetKnowledgeBase**

```json
{
  "knowledgeBaseId": "EXAMPLE123"
}
```

**2. bedrock-agent-runtime · Retrieve**

```json
{
  "knowledgeBaseId": "EXAMPLE123",
  "retrievalQuery": {
    "text": "배송 안내"
  }
}
```

</details>

## 6. 제약사항과 주의점

모든 Kendra 인덱스가 호환되지는 않습니다. 사용자 권한 전파와 지원 검색 옵션을 별도로 시험합니다.

## 7. 문제 해결

**Kendra에서는 보이지만 Bedrock에서는 누락됩니다.** 대상 인덱스와 서비스 역할, 접근 주체와 결과 수를 확인합니다.

## 확인 문제

<details markdown="1">
<summary>순번이 다르면 같은 문서가 아닌가요?</summary>

순위가 달라도 원본 식별자가 같을 수 있습니다.

</details>

[AWS 공식 문서 · Kendra GenAI 인덱스 연결](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-build-kendra-genai-index.html) · [전체 지도](../README.md)

이전 글 [14a 커넥터와 문서별 접근 제어](14a-document-acl.md) · 다음 글 [15 정형 데이터 쿼리](15-structured.md)
