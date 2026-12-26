# Bedrock 08. 반품 조항과 예외가 잘린 위치를 찾으려면요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**벡터 저장소와 문서 분할** · 일반 기한 다음 줄에 행사 도서 예외가 나옵니다. 기한이 검색돼도 두 줄이 떨어져 있으면 모델이 예외를 놓칩니다.

## 1. 쉬운 말로 먼저

- **분할 크기** — 한 조각에 들어갈 토큰의 목표 범위
- **겹침** — 이웃 조각에서 반복해 보존하는 구간

## 2. 구조

**그림 08-1. 물리 구조: 원본 문서에서 벡터 저장소까지**

```mermaid
flowchart TB
    A["원본 문서"] --> B["분할 처리기"]
    B --> C["벡터 저장소"]
```

**그림 08-2. 논리 구조: 조건과 기한이 함께 있나?**

```mermaid
flowchart LR
    R{"조건과 기한이 함께 있나?"} -->|예| Y["근거 후보 유지"]
    R -->|아니요| N["분할 재검토"]
```

## 3. 동작 흐름

**그림 08-3. 동작 흐름: 경계 확인 · 두 구성 비교 · 근거 검사**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 분할 처리기
    A->>A: 경계 확인
    A->>B: 두 구성 비교
    B-->>A: 처리 결과
    A->>A: 근거 검사
```

1. **경계 확인** — 원문에서 제목·조건·예외가 이어지는 부분에 정답 표시를 합니다. 고객 관리형 데이터 소스의 분할 전략과 저장소의 필드 구성을 확인합니다.
2. **두 구성 비교** — 테스트 원본을 고정하고 고정 크기와 겹침을 적용한 구성, 작은 조각을 찾고 상위 문맥을 반환하는 계층형 구성을 분리해 수집합니다.
3. **근거 검사** — 반환된 원문에 조건과 숫자가 함께 들어 있는지 확인합니다. 겹침을 늘리면 조각 수와 중복도 함께 셉니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GetDataSource` · `Retrieve` |
| 판단 기준 | 조건과 기한이 함께 있나? |
| 조건을 충족하면 | 근거 후보 유지 |
| 조건을 충족하지 않으면 | 분할 재검토 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　문서를 나눈 위치 → 기한과 예외가 함께 들어 있는지

1. **Skydive에 요청** “이 실습에서 ‘문서를 나눈 위치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 08-1. 근거 검사’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `3 False`인지 확인하세요. “**기한과 예외가 함께 들어 있는지**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 겹침이 크면 항상 유리할까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 08-1. 근거 검사

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
words = ["일반", "7일", "행사", "3일", "파손"]
for step in [3, 2]:
    chunks = [words[i:i+3] for i in range(0, len(words), step)]
    print(step, any({"행사","3일"} <= set(c) for c in chunks))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
3 False
2 True
```

세 단어씩 이동하면 행사와 3일 사이가 잘립니다. 두 단어씩 이동하면 두 번째 조각에 두 단어가 같이 들어갑니다.

</details>

### LAB 08-2. 요청과 설정 읽기

GetDataSource로 설정을 읽고 두 번째 요청의 원문 결과와 비교합니다. 데이터 소스 ID와 지식 기반 ID는 용도가 다릅니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 08
```

<details markdown="1">
<summary>예시 펼치기 · GetDataSource, Retrieve</summary>

**1. bedrock-agent · GetDataSource**

```json
{
  "knowledgeBaseId": "EXAMPLE123",
  "dataSourceId": "DATASRC123"
}
```

**2. bedrock-agent-runtime · Retrieve**

```json
{
  "knowledgeBaseId": "EXAMPLE123",
  "retrievalQuery": {
    "text": "행사 예외"
  }
}
```

</details>

## 6. 제약사항과 주의점

실습 단위는 단어입니다. 실제 분할은 토큰과 문서 구조에 영향받습니다. 전략 변경에는 새 데이터 소스가 필요할 수 있습니다.

## 7. 문제 해결

**검색 결과 개수가 요청보다 적습니다.** 계층형에서 여러 하위 조각이 같은 상위 조각으로 합쳐졌는지 봅니다.

## 확인 문제

<details markdown="1">
<summary>겹침이 크면 항상 유리할까요?</summary>

비슷한 후보가 중복되어 다른 근거를 밀어낼 수 있습니다.

</details>

[AWS 공식 문서 · 벡터 저장소와 문서 분할](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-chunking.html) · [전체 지도](../README.md)

이전 글 [07 문서 수집과 동기화](07-sync.md) · 다음 글 [12 하이브리드 검색](12-hybrid.md)
