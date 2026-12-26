# Bedrock 10. 검색 결과를 두 건으로 늘리면 답을 찾을 수 있을까요?

[09강](./09-filter.md) ← [서점 상담 실습](../README.md#practice) → [11강](./11-citations.md)

상담원이 검색 화면 첫 줄만 읽었을 때는 7일이었습니다. 두 번째 줄에는 주문에 맞는 3일 규정이 있습니다. 결과를 두 개로 늘리면 항상 이 문제가 풀릴까요?

**로컬 실습** · [결과 바로 보기](#result) · [기본 문제](../labs/basics.md#local-10) · [실습 환경](../environment.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 이번 주문에서 확인할 것 |
| --- | --- | --- |
| Retrieve | 자료 찾기 | 답변을 만들기 전 검색 결과만 확인 |
| 후보 깊이 K | 앞에서 읽을 개수 | 상위 1개와 2개를 비교 |
| Hit@K | 정답 포함 표시 | 정답 규정 ID가 범위 안에 있으면 1 |

## 2. 구조

**그림 10-1. 물리 구조: 검색 결과를 받는 곳**

```mermaid
flowchart TB
    A["상담 서버"] -->|검색어와 설정| B["Bedrock 검색"]
    B --> R["검색 결과 목록"]
    R --> J["서점 채점 코드"]
```

**그림 10-2. 논리 구조: 검색과 순위 문제 구분**

```mermaid
flowchart LR
    A["상위 한 건에 정답 없음"] --> B["두 건 확인"]
    B -->|있음| C["순위 검토"]
    B -->|없음| D["수집과 필터부터 점검"]
```

검색 결과에는 같은 문서의 서로 다른 조각이 있을 수 있습니다. 조각 두 개를 받았다고 문서도 두 종류라고 단정할 수 없습니다. 예제는 각 조각에 붙인 `policy_id`를 사용합니다.

## 3. 동작 흐름

**그림 10-3. 동작 흐름: 정답표가 있는 검색 테스트**

```mermaid
sequenceDiagram
    autonumber
    participant S as 시험 코드
    participant K as 검색기
    S->>K: 동일한 질문
    K-->>S: 규정 ID 목록
    S->>S: 앞 1개와 2개에 P2-v2가 있는지 검사
```

순위 효과만 비교하려고 일부러 다른 판이 섞인 고정 목록을 사용합니다. 09강의 정상 필터를 적용한 AWS 검색 결과로 해석하면 안 됩니다. 필터를 적용했는데도 다른 판이 보이면 요청과 원문 속성부터 다시 봅니다.

## 4. 기능 한눈에

| 확인할 대상 | 필드 또는 함수 | 해석 |
| --- | --- | --- |
| 검색문 | `retrievalQuery.text` | 질문이 두 비교군에서 동일한지 확인 |
| 후보 수 | `numberOfResults` | 요청하는 결과 수 |
| 검색 문서 | `retrievalResults[].metadata` | policy_id로 정답과 비교 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　가져온 후보 수 → 상위 한 건과 두 건의 적중 여부

1. **Skydive에 요청** “이 실습에서 ‘가져온 후보 수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 10-1. 첫 번째에서 놓친 문서 찾기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `ids=P2-v1,P2-v2 hit@1=0 hit@2=1`인지 확인하세요. “**상위 한 건과 두 건의 적중 여부**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 몇 건을 더 읽으면 첫 사례가 바뀔까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 10-1. 첫 번째에서 놓친 문서 찾기

정답은 P2-v2 한 건입니다. 첫 목록에는 두 번째 자리에 있고 두 번째 목록에는 없습니다.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 10
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Python 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
ids=P2-v1,P2-v2 hit@1=0 hit@2=1
ids=P2-v1,P1-v2 hit@1=0 hit@2=0
```

첫 사례는 두 번째 후보 덕분에 0에서 1로 바뀝니다. 다음 사례는 두 개를 모두 읽어도 0입니다. 정답 자체가 후보에 없으면 그 두 건을 아무리 다시 정렬해도 정답이 생기지 않습니다.

</details>

### LAB 10-2. Retrieve 요청 읽기

이 요청은 올바른 규정 버전으로 필터를 지정하고 세 조각을 요청합니다. 실제 응답을 받으면 아래처럼 ID를 보관합니다.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 10 --request
```

```python
ids = [hit.get("metadata", {}).get("policy_id")
       for hit in response.get("retrievalResults", [])]
print(ids, "hit@2", int("P2-v2" in ids[:2]))
```

ID가 없는 항목을 먼저 제거하면 뒤에 있던 후보가 앞으로 당겨집니다. 원래 순위는 유지하고 누락 건수는 별도로 확인하세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 정답 한 건 | 여러 조항의 포괄성은 측정하지 않음 | 필수 조항이 많으면 조항별 포함 여부 추가 |
| 고정 순서 | 실제 벡터 점수가 없음 | 인덱스 성능 수치로 쓰지 않는다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
| --- | --- | --- |
| 모든 ID가 비어 있음 | 속성 누락 | 반환된 metadata 키와 수집 설정 비교 |
| 정답을 찾았지만 답은 틀림 | 다른 조각을 사용 | 생성 응답의 인용 확인 |

## 확인 문제

<details>
<summary>몇 건을 더 읽으면 첫 사례가 바뀔까요?</summary>
<p>한 건 더 읽으면 정답이 나옵니다.</p>
</details>

<details>
<summary>두 번째 사례는 순서만 바꾸면 되나요?</summary>
<p>두 후보 안에 정답이 없습니다.</p>
</details>

<details>
<summary>Hit@2가 1이면 답변도 정확한가요?</summary>
<p>생성과 인용은 별도로 검사합니다.</p>
</details>

[재순위 실습](../../../ai-agents/ai-engineering/lessons/04-reranking.md)에서는 후보의 순서를 바꿉니다. 다음 글에서는 실제로 인용한 조각을 살펴봅니다.

[용어 사전](../glossary.md) · [실습 코드](../labs/shop.py) · [검증 범위](../labs/validation.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-retrieve.html) · [11강](./11-citations.md)
