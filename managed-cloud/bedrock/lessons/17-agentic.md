# Bedrock 17. 기한과 배송비를 함께 물으면 언제 검색을 멈출까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Agentic Retrieval** · 첫 검색에서 행사 도서의 기한만 찾았습니다. 고객은 파손 시 반송료도 묻고 있어 두 번째 근거가 더 필요합니다.

## 1. 쉬운 말로 먼저

- **Retriever** — 검색 대상 지식 기반과 그 설명
- **반복 상한** — 검색 계획을 계속 수행할 수 있는 횟수 제한

## 2. 구조

**그림 17-1. 물리 구조: 복합 질문에서 관리형 지식 기반까지**

```mermaid
flowchart TB
    A["복합 질문"] --> B["AgenticRetrieveStream"]
    B --> C["관리형 지식 기반"]
```

**그림 17-2. 논리 구조: 두 조건에 모두 근거가 있나?**

```mermaid
flowchart LR
    R{"두 조건에 모두 근거가 있나?"} -->|예| Y["안내 후보 작성"]
    R -->|아니요| N["미확인 항목 보류"]
```

## 3. 동작 흐름

**그림 17-3. 동작 흐름: 검색 대상 설명 · 계획 관찰 · 종료 판정**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as AgenticRetrieveStream
    A->>A: 검색 대상 설명
    A->>B: 계획 관찰
    B-->>A: 처리 결과
    A->>A: 종료 판정
```

1. **검색 대상 설명** — 관리형 지식 기반에 반품 약관과 배송비 공지를 준비합니다. retrievers에 ID와 어떤 정보를 찾을지 설명을 적습니다.
2. **계획 관찰** — 두 조건을 함께 묻고 `generateResponse`를 false로 설정해 검색을 관찰합니다. 스트림의 추적 이벤트와 검색된 출처를 구분해 기록합니다.
3. **종료 판정** — 반복 상한을 지정하고 애플리케이션에서 필수 근거 목록을 대조합니다. 상한에 도달하면 확인하지 못한 항목을 분리합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `AgenticRetrieveStream` |
| 판단 기준 | 두 조건에 모두 근거가 있나? |
| 조건을 충족하면 | 안내 후보 작성 |
| 조건을 충족하지 않으면 | 미확인 항목 보류 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　해결한 질문과 남은 질문 → 검색을 종료할 수 있는 시점

1. **Skydive에 요청** “이 실습에서 ‘해결한 질문과 남은 질문’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 17-1. 종료 판정’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `1 ['shipping']`인지 확인하세요. “**검색을 종료할 수 있는 시점**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 상한을 늘리면 누락된 문서가 반드시 나오나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 17-1. 종료 판정

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
need = {"days","shipping"}
for step, found in enumerate([{"days"},{"shipping"}], 1):
    need -= found
    print(step, sorted(need))
    if not need:
        break
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
1 ['shipping']
2 []
```

첫 단계에서는 배송비가 남고 두 번째에야 두 근거가 모입니다. 두 번째 결과도 days라면 미확인 항목이 남습니다.

</details>

### LAB 17-2. 요청과 설정 읽기

generateResponse와 maxAgentIteration을 찾아 답변 생성 여부와 반복 상한이 별도 설정임을 확인하세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 17
```

<details markdown="1">
<summary>예시 펼치기 · AgenticRetrieveStream</summary>

**1. bedrock-agent-runtime · AgenticRetrieveStream**

```json
{
  "agenticRetrieveConfiguration": {
    "foundationModelType": "MANAGED",
    "rerankingModelType": "MANAGED",
    "maxAgentIteration": 3
  },
  "messages": [
    {
      "role": "user",
      "content": {
        "text": "행사 반품 기한과 파손 시 반송료는?"
      }
    }
  ],
  "retrievers": [
    {
      "configuration": {
        "knowledgeBase": {
          "knowledgeBaseId": "EXAMPLE123"
        }
      },
      "description": "반품 약관과 배송비"
    }
  ],
  "generateResponse": false
}
```

</details>

## 6. 제약사항과 주의점

단순 질문은 단일 Retrieve와 지연·비용을 먼저 비교합니다. 실제 계획과 검색 횟수는 입력과 서비스 설정에 따라 달라집니다.

## 7. 문제 해결

**검색은 보이는데 답변이 없습니다.** generateResponse 값을 확인하고 검색만 요청한 경우 앱이 별도로 안내를 조립합니다.

## 확인 문제

<details markdown="1">
<summary>상한을 늘리면 누락된 문서가 반드시 나오나요?</summary>

수집된 원문 자체가 없으면 반복해도 해결되지 않습니다.

</details>

[AWS 공식 문서 · Agentic Retrieval](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-agentic-retrieve.html) · [전체 지도](../README.md)

이전 글 [16 Neptune Analytics 기반 GraphRAG](16-graph.md) · 다음 글 [18a RAG 평가 지표](18a-rag-metrics.md)
