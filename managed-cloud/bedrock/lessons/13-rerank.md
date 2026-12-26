# Bedrock 13. 두 번째 조항을 첫 번째로 올릴 수 있을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**재순위 모델과 Rerank API** · 검색은 관련 문장 세 건을 가져왔습니다. 생성 모델에는 한 건만 전달할 수 있습니다. 정답 조항이 후보 안과 밖에 있을 때를 비교합니다.

## 1. 쉬운 말로 먼저

- **재순위** — 이미 찾은 후보를 질문과 다시 대조하는 작업
- **index** — 점수를 받은 원래 후보의 위치

## 2. 구조

**그림 13-1. 물리 구조: 검색 후보에서 생성 입력까지**

```mermaid
flowchart TB
    A["검색 후보"] --> B["Bedrock Rerank"]
    B --> C["생성 입력"]
```

**그림 13-2. 논리 구조: 후보에 정답이 있나?**

```mermaid
flowchart LR
    R{"후보에 정답이 있나?"} -->|예| Y["순서 재평가"]
    R -->|아니요| N["검색 범위 점검"]
```

## 3. 동작 흐름

**그림 13-3. 동작 흐름: 순서 보존 · 후보 채점 · 출처 복원**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock Rerank
    A->>A: 순서 보존
    A->>B: 후보 채점
    B-->>A: 처리 결과
    A->>A: 출처 복원
```

1. **순서 보존** — Retrieve 결과의 ID와 본문을 같은 순서로 고정합니다. 원래 후보의 위치를 0부터 붙입니다.
2. **후보 채점** — Rerank에 질문, inline 문서와 지원 모델 ARN을 넣습니다. 반환 개수를 1로 제한하고 relevanceScore와 index를 읽습니다.
3. **출처 복원** — 결과의 index로 원래 문서를 선택합니다. 재정렬된 순번으로 출처를 매기면 엉뚱한 문서를 인용합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `Rerank` |
| 판단 기준 | 후보에 정답이 있나? |
| 조건을 충족하면 | 순서 재평가 |
| 조건을 충족하지 않으면 | 검색 범위 점검 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　재정렬 전후의 문서 순서 → 최종 출처와 원문 ID의 연결

1. **Skydive에 요청** “이 실습에서 ‘재정렬 전후의 문서 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 13-1. 출처 복원’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `P2-v2 True`인지 확인하세요. “**최종 출처와 원문 ID의 연결**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 재순위가 새 문서를 검색할까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 13-1. 출처 복원

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for ids in [["P1","P2-v2"], ["P1","P3"]]:
    chosen = ids[1]
    print(chosen, chosen == "P2-v2")
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
P2-v2 True
P3 False
```

두 응답이 같은 index 1을 가리켜도 두 번째 목록에는 정답이 없습니다. 이때는 수집과 검색 필터를 먼저 검사합니다.

</details>

### LAB 13-2. 요청과 설정 읽기

sources의 두 번째 원문은 index 1입니다. numberOfResults를 1로 줄여도 원래 위치는 유지됩니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 13
```

<details markdown="1">
<summary>예시 펼치기 · Rerank</summary>

**1. bedrock-agent-runtime · Rerank**

```json
{
  "queries": [
    {
      "type": "TEXT",
      "textQuery": {
        "text": "행사 도서 기한"
      }
    }
  ],
  "sources": [
    {
      "type": "INLINE",
      "inlineDocumentSource": {
        "type": "TEXT",
        "textDocument": {
          "text": "일반 7일"
        }
      }
    },
    {
      "type": "INLINE",
      "inlineDocumentSource": {
        "type": "TEXT",
        "textDocument": {
          "text": "행사 3일"
        }
      }
    }
  ],
  "rerankingConfiguration": {
    "type": "BEDROCK_RERANKING_MODEL",
    "bedrockRerankingConfiguration": {
      "modelConfiguration": {
        "modelArn": "arn:aws:bedrock:us-west-2::foundation-model/example.replace-model-id"
      },
      "numberOfResults": 1
    }
  }
}
```

</details>

## 6. 제약사항과 주의점

후보마다 추가 처리가 필요합니다. 후보 수에 따라 지연과 비용이 어떻게 달라지는지도 기록합니다.

## 7. 문제 해결

**인용과 답이 어긋납니다.** 재순위 전후 위치와 원문 ID 매핑을 비교합니다.

## 확인 문제

<details markdown="1">
<summary>재순위가 새 문서를 검색할까요?</summary>

넘겨준 후보에서만 고릅니다.

</details>

[AWS 공식 문서 · 재순위 모델과 Rerank API](https://docs.aws.amazon.com/bedrock/latest/userguide/rerank.html) · [전체 지도](../README.md)

이전 글 [12 하이브리드 검색](12-hybrid.md) · 다음 글 [14a 커넥터와 문서별 접근 제어](14a-document-acl.md)
