# Bedrock 12. 상품 코드가 한 글자 다른 책을 어떻게 구별할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**하이브리드 검색** · 두 책은 제목이 같지만 한정판 코드만 다릅니다. 의미가 비슷한 문서와 코드가 일치하는 문서를 각각 찾습니다.

## 1. 쉬운 말로 먼저

- **의미 검색** — 임베딩으로 비슷한 내용을 찾는 방법
- **하이브리드 검색** — 텍스트 일치와 의미 검색을 함께 쓰는 방법

## 2. 구조

**그림 12-1. 물리 구조: 질문에서 필터 가능한 원문 필드까지**

```mermaid
flowchart TB
    A["질문"] --> B["벡터 지식 기반"]
    B --> C["필터 가능한 원문 필드"]
```

**그림 12-2. 논리 구조: 원하는 코드가 상위에 있나?**

```mermaid
flowchart LR
    R{"원하는 코드가 상위에 있나?"} -->|예| Y["판본 대조"]
    R -->|아니요| N["검색 설정 확인"]
```

## 3. 동작 흐름

**그림 12-3. 동작 흐름: 저장소 확인 · 동일 질문 실행 · 순위 비교**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 벡터 지식 기반
    A->>A: 저장소 확인
    A->>B: 동일 질문 실행
    B-->>A: 처리 결과
    A->>A: 순위 비교
```

1. **저장소 확인** — 고객 관리형의 지원 저장소와 필터 가능한 텍스트 필드를 확인합니다. 예를 들어 조건을 충족하는 OpenSearch Serverless 인덱스를 이용할 수 있습니다.
2. **동일 질문 실행** — `vectorSearchConfiguration.overrideSearchType`을 SEMANTIC과 HYBRID로 바꿉니다. 질문, 결과 수, 접근 필터는 고정합니다.
3. **순위 비교** — 상품 코드가 있는 질문과 자연어만 있는 질문을 분리합니다. 결과의 메타데이터를 읽고 코드 일치, 정답 순위와 지연을 비교합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `Retrieve` |
| 판단 기준 | 원하는 코드가 상위에 있나? |
| 조건을 충족하면 | 판본 대조 |
| 조건을 충족하지 않으면 | 검색 설정 확인 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　상품 코드와 검색 방식 → 정확한 코드의 순위

1. **Skydive에 요청** “이 실습에서 ‘상품 코드와 검색 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 12-1. 순위 비교’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `semantic 2`인지 확인하세요. “**정확한 코드의 순위**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 두 실험의 필터를 다르게 두면요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 12-1. 순위 비교

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for mode, ids in [("semantic", ["AB12","AB21"]), ("hybrid", ["AB21","AB12"])]:
    print(mode, ids.index("AB21") + 1)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
semantic 2
hybrid 1
```

가상의 첫 목록에서는 정답이 두 번째입니다. 실제 결과의 순위가 같다면 원문 필드에 코드가 어떤 형태로 저장됐는지 봅니다.

</details>

### LAB 12-2. 요청과 설정 읽기

두 입력의 차이는 overrideSearchType 한 필드입니다. 후보 수까지 바뀌면 두 설정의 효과가 섞입니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 12
```

<details markdown="1">
<summary>예시 펼치기 · Retrieve</summary>

**1. bedrock-agent-runtime · Retrieve**

```json
{
  "knowledgeBaseId": "EXAMPLE123",
  "retrievalQuery": {
    "text": "AB21 행사 규정"
  },
  "retrievalConfiguration": {
    "vectorSearchConfiguration": {
      "overrideSearchType": "SEMANTIC",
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
    "text": "AB21 행사 규정"
  },
  "retrievalConfiguration": {
    "vectorSearchConfiguration": {
      "overrideSearchType": "HYBRID",
      "numberOfResults": 3
    }
  }
}
```

</details>

## 6. 제약사항과 주의점

일치가 필수인 식별자는 메타데이터 필터로 별도 제한합니다. 혼합 검색만으로 정확한 코드 일치를 강제할 수 없습니다.

## 7. 문제 해결

**HYBRID 요청이 거절됩니다.** 저장소의 지원 조건과 필터 가능한 텍스트 필드를 확인합니다.

## 확인 문제

<details markdown="1">
<summary>두 실험의 필터를 다르게 두면요?</summary>

검색 방식의 효과를 분리할 수 없습니다.

</details>

[AWS 공식 문서 · 하이브리드 검색](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-config.html) · [전체 지도](../README.md)

이전 글 [08 벡터 저장소와 문서 분할](08-chunking.md) · 다음 글 [13 재순위 모델과 Rerank API](13-rerank.md)
