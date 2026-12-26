# Bedrock 16. 행사 이름만 아는데 어느 규정을 적용할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Neptune Analytics 기반 GraphRAG** · 상품 설명에는 겨울전 참여 사실만 있고 별도 공지에 겨울전 반품 규정이 있습니다. 두 문서의 공통 항목을 따라가 봅니다.

## 1. 쉬운 말로 먼저

- **엔터티** — 도서나 행사처럼 구별할 수 있는 대상
- **관계** — 참여한다 또는 적용한다처럼 대상 사이를 잇는 정보

## 2. 구조

**그림 16-1. 물리 구조: S3 원문에서 관련 근거까지**

```mermaid
flowchart TB
    A["S3 원문"] --> B["Neptune Analytics 기반 GraphRAG"]
    B --> C["관련 근거"]
```

**그림 16-2. 논리 구조: 상품에서 조항까지 연결됐나?**

```mermaid
flowchart LR
    R{"상품에서 조항까지 연결됐나?"} -->|예| Y["두 출처 확인"]
    R -->|아니요| N["빠진 관계 조사"]
```

## 3. 동작 흐름

**그림 16-3. 동작 흐름: 문서 구성 · 그래프 구성 · 근거 추적**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Neptune Analytics 기반 GraphRAG
    A->>A: 문서 구성
    A->>B: 그래프 구성
    B-->>A: 처리 결과
    A->>A: 근거 추적
```

1. **문서 구성** — S3에 상품과 행사, 행사와 규정의 관계를 명시한 두 문서를 둡니다. 같은 행사는 같은 식별자로 표기합니다.
2. **그래프 구성** — 지원 리전에서 Neptune Analytics를 사용하는 지식 기반을 설정하고 데이터를 수집합니다. 문서에서 추출한 관계가 검색의 추가 문맥이 됩니다.
3. **근거 추적** — 상품만 포함한 질문으로 Retrieve를 실행합니다. 반환된 조각에서 행사 참여와 규정 적용의 근거를 모두 찾습니다. 하나씩 문서를 제외한 비교군도 둡니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `Retrieve` |
| 판단 기준 | 상품에서 조항까지 연결됐나? |
| 조건을 충족하면 | 두 출처 확인 |
| 조건을 충족하지 않으면 | 빠진 관계 조사 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　행사에서 상품으로 이어지는 관계 → 선택된 규정 ID

1. **Skydive에 요청** “이 실습에서 ‘행사에서 상품으로 이어지는 관계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 16-1. 근거 추적’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `book P2-v2`인지 확인하세요. “**선택된 규정 ID**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 관계만 연결되면 최종 안내가 가능한가요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 16-1. 근거 추적

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
edges = {"book":"winter", "winter":"P2-v2"}
for item in ["book","gift"]:
    print(item, edges.get(edges.get(item), "unknown"))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
book P2-v2
gift unknown
```

두 번의 조회로 book에서 P2-v2까지 이어집니다. gift는 첫 관계부터 없으므로 같은 행사로 추정하지 않습니다.

</details>

### LAB 16-2. 요청과 설정 읽기

Retrieve 본문에는 그래프를 생성하는 옵션이 없습니다. knowledgeBaseId가 가리키는 지식 기반의 저장소를 확인하세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 16
```

<details markdown="1">
<summary>예시 펼치기 · Retrieve</summary>

**1. bedrock-agent-runtime · Retrieve**

```json
{
  "knowledgeBaseId": "EXAMPLE123",
  "retrievalQuery": {
    "text": "이 책이 참여한 행사의 반품 조건은?"
  }
}
```

</details>

## 6. 제약사항과 주의점

사전 조회는 관계를 설명하는 축소 예제입니다. 실제 자동 추출이 틀릴 수 있으므로 관계를 주장한 원문을 검토하세요.

## 7. 문제 해결

**작년 겨울전이 섞입니다.** 행사명에 연도와 행사 식별자를 함께 넣고 수집 결과를 비교합니다.

## 확인 문제

<details markdown="1">
<summary>관계만 연결되면 최종 안내가 가능한가요?</summary>

주문일과 규정의 적용 기간도 대조해야 합니다.

</details>

[AWS 공식 문서 · Neptune Analytics 기반 GraphRAG](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-build-graphs.html) · [전체 지도](../README.md)

이전 글 [15 정형 데이터 쿼리](15-structured.md) · 다음 글 [17 Agentic Retrieval](17-agentic.md)
