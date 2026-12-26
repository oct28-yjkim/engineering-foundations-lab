# Bedrock 09. 주문 당시의 규정만 고르려면 무엇을 걸러야 할까요?

[05강](./05-schema.md) ← [서점 상담 실습](../README.md#practice) → [10강](./10-retrieve.md)

행사 도서의 기한은 원래 7일이었습니다. 규정이 2판에서 3일로 바뀌었습니다. 오늘 문의한 고객의 주문은 개정 전일 수도 있습니다. 어느 날짜의 규정을 찾을지는 무엇으로 결정할까요?

**로컬 실습** · [결과 바로 보기](#result) · [기본 문제](../labs/basics.md#local-09) · [실습 환경](../environment.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 이번 주문에서 확인할 것 |
| --- | --- | --- |
| 메타데이터 | 문서에 붙인 꼬리표 | 상품 종류와 규정 버전 |
| 필터 | 후보에 들어올 조건 | 두 조건을 동시에 확인 |
| 지식 기반 | 검색할 문서와 인덱스 | 관리 방식에 따라 필터 위치가 다르다. |

## 2. 구조

**그림 09-1. 물리 구조: 주문 정보와 규정집**

```mermaid
flowchart TB
    O["주문 시스템 · sale, 2"] --> A["상담 서버"]
    A -->|Retrieve| K["Bedrock Knowledge Bases"]
    D["S3 규정집과 메타데이터"] -->|동기화| K
```

**그림 09-2. 논리 구조: 검색 대상 줄이기**

```mermaid
flowchart LR
    A["세 조항"] --> B["행사 도서 두 건"]
    B --> C["2판 한 건"]
    C --> D["P2-v2 · 3일"]
```

[RAG 10편](../../../ai-agents/rag-evaluation/lessons/01-metadata.md)의 문서 세 건을 씁니다. 일반 도서 2판은 P1-v2, 행사 도서는 P2-v1과 P2-v2입니다. 주문 B-102가 가진 두 값은 `kind=sale`과 숫자 `version=2`입니다.

## 3. 동작 흐름

**그림 09-3. 동작 흐름: 두 조건을 하나의 필터로 전달**

```mermaid
sequenceDiagram
    autonumber
    participant A as 상담 서버
    participant K as 지식 기반
    A->>K: 행사 도서이면서 2판인 규정
    K-->>A: 후보와 문서 메타데이터
    A->>A: 적용 가능한 규정 ID 확인
```

고객 관리형 벡터 지식 기반의 S3 예시에서 `sale-v2.txt` 옆의 `sale-v2.txt.metadata.json`에 아래 값을 둡니다. 규정 본문은 ‘행사 도서는 수령 후 3일 이내에 반품할 수 있습니다.’입니다.

```json
{"metadataAttributes":{"policy_id":"P2-v2","kind":"sale","version":2}}
```

주문 시스템에서 가져온 값으로 `equals` 두 개를 만들고 `andAll`로 묶습니다. 문의한 고객이 지정한 임의의 문자열을 접근 권한으로 사용하지 않습니다.

## 4. 기능 한눈에

| 확인할 대상 | 필드 또는 함수 | 해석 |
| --- | --- | --- |
| 고객 관리형 벡터 검색 | `vectorSearchConfiguration.filter` | 벡터 저장소의 필터 지원 확인 |
| Bedrock 관리형 검색 | `managedSearchConfiguration.filter` | 관리형 요청 경로 |
| 공통 부모 | `retrievalConfiguration` | 두 검색 설정 중 하나만 선택 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　주문에 기록한 판본 → 정확히 일치하는 문서 ID

1. **Skydive에 요청** “이 실습에서 ‘주문에 기록한 판본’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 09-1. 존재하지 않는 판까지 비교하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `version=1 hits=P2-v1`인지 확인하세요. “**정확히 일치하는 문서 ID**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 2판만 고르면 충분할까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 09-1. 존재하지 않는 판까지 비교하기

버전만 1, 2, 3으로 바꿉니다. 로컬 프로그램은 세 문서의 속성을 직접 비교합니다.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 09
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Python 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
version=1 hits=P2-v1
version=2 hits=P2-v2
version=3 hits=-
```

버전 3에는 일치하는 문서가 없습니다. 최신 기한이 3일이라는 이유로 제한을 풀어 2판을 반환하면 잘못된 안내가 됩니다.

</details>

### LAB 09-2. Retrieve 요청 읽기

첫 명령은 관리형 지식 기반, 두 번째는 고객 관리형 벡터 지식 기반의 요청입니다.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 09 --request --managed
python3 -B managed-cloud/bedrock/labs/shop.py 09 --request
```

두 JSON에서 `filter`의 바로 위 키가 다릅니다. [관리형 검색 설정](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agent-runtime_ManagedSearchConfiguration.html)과 [벡터 검색 설정](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agent-runtime_KnowledgeBaseVectorSearchConfiguration.html)을 비교하세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 고정 후보 3개 | 검색 순위를 계산하지 않음 | 다음 강의에서 순위 문제를 따로 본다. |
| 단일 규정 예시 | 복수 예외 조항이 없음 | 실제 적용 범위를 검토한다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
| --- | --- | --- |
| 후보가 비어 있음 | 문자열과 숫자 혼용 | 원본 메타데이터의 2와 따옴표로 감싼 2 비교 |
| 개정 전 내용 노출 | 동기화 미완료 | 마지막 동기화 결과와 반환된 policy_id 대조 |

## 확인 문제

<details>
<summary>2판만 고르면 충분할까요?</summary>
<p>일반 도서와 행사 도서가 모두 남습니다.</p>
</details>

<details>
<summary>3판이 없다면요?</summary>
<p>다른 판을 안내하지 않고 보류합니다.</p>
</details>

<details>
<summary>두 설정을 동시에 넣나요?</summary>
<p>사용 중인 지식 기반에 맞는 하나만 지정합니다.</p>
</details>

후보를 올바르게 제한해도 여러 조각 중 어떤 것이 상단에 보일지는 검색에 달려 있습니다.

[용어 사전](../glossary.md) · [실습 코드](../labs/shop.py) · [검증 범위](../labs/validation.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-config.html) · [10강](./10-retrieve.md)
