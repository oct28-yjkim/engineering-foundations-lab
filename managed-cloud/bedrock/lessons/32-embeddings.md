# Bedrock 32. 한국어 ‘반송’과 ‘돌려보내기’를 같은 뜻으로 찾을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**임베딩 모델 직접 호출** · 규정에는 반송이라는 단어만 있습니다. 고객이 돌려보내기라고 써도 같은 조항을 찾는지 모델을 바꿔 비교합니다.

## 1. 쉬운 말로 먼저

- **임베딩** — 문장 의미를 수치 배열로 표현한 값
- **코사인 유사도** — 두 벡터의 방향이 얼마나 비슷한지 비교한 값

## 2. 구조

**그림 32-1. 물리 구조: 한국어 문장에서 벡터 인덱스까지**

```mermaid
flowchart TB
    A["한국어 문장"] --> B["Titan Text Embeddings V2"]
    B --> C["벡터 인덱스"]
```

**그림 32-2. 논리 구조: 기대 조항이 상위에 있나?**

```mermaid
flowchart LR
    R{"기대 조항이 상위에 있나?"} -->|예| Y["표현별 성능 집계"]
    R -->|아니요| N["실패 표현 수집"]
```

## 3. 동작 흐름

**그림 32-3. 동작 흐름: 비교 자료 작성 · 벡터 추출 · 검색 시험**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Titan Text Embeddings V2
    A->>A: 비교 자료 작성
    A->>B: 벡터 추출
    B-->>A: 처리 결과
    A->>A: 검색 시험
```

1. **비교 자료 작성** — 동의어 질문과 오타, 코드가 섞인 질문을 분리하고 각각 기대 문서 ID를 붙입니다. 문서와 질문에 같은 임베딩 모델 및 차원을 씁니다.
2. **벡터 추출** — InvokeModel에서 `amazon.titan-embed-text-v2:0`을 지정하고 inputText와 dimensions, normalize를 JSON 본문에 넣습니다. 반환된 embedding의 길이와 저장소 차원을 대조합니다.
3. **검색 시험** — 각 질문으로 후보 순위를 계산합니다. 모델을 바꿀 때는 문서도 새로 변환하고 같은 질문 세트에서 상위 적중률을 비교합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `InvokeModel` |
| 판단 기준 | 기대 조항이 상위에 있나? |
| 조건을 충족하면 | 표현별 성능 집계 |
| 조건을 충족하지 않으면 | 실패 표현 수집 |

## 5. LAB

### LAB 32-1. 검색 시험

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
from math import hypot
q = (1, 0)
docs = {"return":(3,4), "send":(1,5)}
for key, d in docs.items():
    print(key, round(sum(a*b for a,b in zip(q,d,strict=True))/(hypot(*q)*hypot(*d)), 2))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
return 0.6
send 0.2
```

가상 2차원에서는 return이 먼저입니다. 이 숫자로 실제 모델의 한국어 품질을 결론 내릴 수 없습니다. 후보 ID를 정답표와 대조하세요.

</details>

### LAB 32-2. 요청과 설정 읽기

두 요청의 inputText만 다르게 두고 모델과 dimensions, normalize는 유지합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 32
```

<details markdown="1">
<summary>예시 펼치기 · InvokeModel</summary>

**1. bedrock-runtime · InvokeModel**

```json
{
  "modelId": "amazon.titan-embed-text-v2:0",
  "contentType": "application/json",
  "body": "{\"inputText\":\"반송 조건\",\"dimensions\":1024,\"normalize\":true}"
}
```

**2. bedrock-runtime · InvokeModel**

```json
{
  "modelId": "amazon.titan-embed-text-v2:0",
  "contentType": "application/json",
  "body": "{\"inputText\":\"책을 돌려보내려면\",\"dimensions\":1024,\"normalize\":true}"
}
```

</details>

## 6. 제약사항과 주의점

길이가 0인 벡터는 별도로 처리합니다. 차원이 같아도 다른 모델의 벡터를 같은 공간에서 섞지 않습니다.

## 7. 문제 해결

**교체 후 검색이 엉뚱해졌습니다.** 문서 재변환 여부, 거리 함수와 정규화 설정을 확인합니다.

## 확인 문제

<details markdown="1">
<summary>임베딩 숫자만 보고 한국어 품질을 알까요?</summary>

표현별 정답 문서 순위로 검증합니다.

</details>

[AWS 공식 문서 · 임베딩 모델 직접 호출](https://docs.aws.amazon.com/bedrock/latest/userguide/titan-embedding-models.html) · [전체 지도](../README.md)

이전 글 [31b Bedrock Data Automation](31b-automation.md) · 다음 글 [33 지도 미세 조정과 강화 미세 조정](33-tuning.md)
