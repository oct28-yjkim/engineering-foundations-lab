# Bedrock 47a. 택배사 휴무와 서점 반품 기한을 어떻게 함께 안내할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**웹 검색 도구** · 고객은 택배사 휴무일과 본인 주문의 기한을 물었습니다. 외부 검색에는 공개된 업체 공지만 필요합니다. 주문 번호를 뺀 질문을 만들어 봅니다.

## 1. 쉬운 말로 먼저

- **Web Search** — 지원 모델이 필요할 때 쓰는 관리형 웹 검색 도구
- **URL 인용** — 응답 구절을 웹 원문과 연결하는 정보

## 2. 구조

**그림 47a-1. 물리 구조: 공개 질문에서 인용 원문까지**

```mermaid
flowchart TB
    A["공개 질문"] --> B["Responses 웹 검색"]
    B --> C["인용 원문"]
```

**그림 47a-2. 논리 구조: 공개 자료로 확인할 내용인가?**

```mermaid
flowchart LR
    R{"공개 자료로 확인할 내용인가?"} -->|예| Y["웹 공지 출처 표시"]
    R -->|아니요| N["사내 규정으로 분리"]
```

## 3. 동작 흐름

**그림 47a-3. 동작 흐름: 질문 분리 · 도구 활성화 · 인용 대조**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Responses 웹 검색
    A->>A: 질문 분리
    A->>B: 도구 활성화
    B-->>A: 처리 결과
    A->>A: 인용 대조
```

1. **질문 분리** — 업체명과 휴무 기간만 남겨 공개 질문을 구성합니다. 주문일, 고객 주소와 주문 번호는 내부에서 [검색 필터](09-filter.md)에만 사용합니다.
2. **도구 활성화** — 지원 모델과 리전에서 Responses의 tools에 web_search를 추가합니다. external_web_access를 false로 지정하면 외부 웹에서 페이지를 직접 가져오는 동작이 제한됩니다. 검색 인덱스 사용과 구분하세요.
3. **인용 대조** — 검색 도구 호출 여부와 답변의 `annotations`에서 url_citation을 확인합니다. 공지 날짜·적용 지역을 확인하고 서점 기한에는 내부 규정 ID를 붙입니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `Responses` |
| 판단 기준 | 공개 자료로 확인할 내용인가? |
| 조건을 충족하면 | 웹 공지 출처 표시 |
| 조건을 충족하지 않으면 | 사내 규정으로 분리 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　외부 정보와 내부 규정의 출처 → 주장마다 연결된 인용

1. **Skydive에 요청** “이 실습에서 ‘외부 정보와 내부 규정의 출처’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 47a-1. 인용 대조’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `['carrier', 'month'] True`인지 확인하세요. “**주장마다 연결된 인용**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 택배사 공지로 반품 기한을 바꿔도 될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 47a-1. 인용 대조

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
data = {"carrier":"demo", "month":"2026-12", "order":"B-102", "address":"private"}
public = {k:data[k] for k in ("carrier","month")}
print(sorted(public), set(public).isdisjoint({"order","address"}))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
['carrier', 'month'] True
```

공개 질문에는 허용한 두 필드만 있습니다. 실제 앱에서는 허용 필드의 값 안에도 고객 정보가 섞이지 않았는지 확인합니다.

</details>

### LAB 47a-2. 요청과 설정 읽기

공개 질문에 주문 번호가 빠졌는지, 도구의 external_web_access가 어떤 값인지 확인합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 47a
```

<details markdown="1">
<summary>예시 펼치기 · Responses</summary>

**1. 예시 · Responses**

```json
{
  "model": "REPLACE_SUPPORTED_MODEL",
  "input": "택배사 공개 휴무 안내를 출처와 함께 요약해 주세요.",
  "tools": [
    {
      "type": "web_search",
      "external_web_access": false
    }
  ]
}
```

</details>

## 6. 제약사항과 주의점

도구를 등록해도 모델이 항상 검색하지는 않습니다. 외부 본문을 읽는 권한과 지원 모델, 지역 및 비용을 확인하세요.

## 7. 문제 해결

**최신 공지인데 인용이 없습니다.** 도구가 실제 실행됐는지와 캐시·외부 접근 설정을 확인하고 미확인 정보는 보류합니다.

## 확인 문제

<details markdown="1">
<summary>택배사 공지로 반품 기한을 바꿔도 될까요?</summary>

서점의 적용 규정에 연장 조건이 있는지 별도로 봅니다.

</details>

[AWS 공식 문서 · 웹 검색 도구](https://docs.aws.amazon.com/bedrock/latest/userguide/web-search.html) · [전체 지도](../README.md)

이전 글 [36d Claude Managed Agents for Amazon Bedrock · 미리보기](36d-managed-agents.md) · 다음 글 [47b 양방향 음성 스트리밍](47b-speech.md)
