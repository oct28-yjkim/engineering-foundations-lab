# Bedrock 06a. 행사 약관 한 장으로 답할 수 있을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**문서 한 건으로 질문하기** · 고객이 첨부한 행사 약관에는 기한이 있고 배송비 조항은 없습니다. 문서 한 장에서 확인 가능한 질문의 범위를 정해 봅니다.

## 1. 쉬운 말로 먼저

- **외부 소스** — 이번 요청에 직접 붙인 문서
- **인용** — 답변 일부와 연결된 원문

## 2. 구조

**그림 06a-1. 물리 구조: 상담 앱에서 첨부 약관까지**

```mermaid
flowchart TB
    A["상담 앱"] --> B["RetrieveAndGenerate"]
    B --> C["첨부 약관"]
```

**그림 06a-2. 논리 구조: 조항이 실제로 있나?**

```mermaid
flowchart LR
    R{"조항이 실제로 있나?"} -->|예| Y["인용과 함께 안내"]
    R -->|아니요| N["추가 문서 요청"]
```

## 3. 동작 흐름

**그림 06a-3. 동작 흐름: 자료 준비 · 문서 지정 · 출처 확인**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as RetrieveAndGenerate
    A->>A: 자료 준비
    A->>B: 문서 지정
    B-->>A: 처리 결과
    A->>A: 출처 확인
```

1. **자료 준비** — 첨부 권한과 개정일을 확인하고 가상 PDF를 테스트용 S3 위치에 둡니다. 한 번만 읽을 자료라면 지식 기반을 구축하지 않아도 됩니다.
2. **문서 지정** — 외부 소스를 지원하는 모델을 선택합니다. `EXTERNAL_SOURCES` 아래 모델 ARN과 S3 문서 위치를 넣고 질문을 `input.text`로 보냅니다.
3. **출처 확인** — 응답의 citations에서 참조한 문장을 열어 숫자와 조건을 비교합니다. 근거가 없는 배송비는 비워 둡니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `RetrieveAndGenerate` |
| 판단 기준 | 조항이 실제로 있나? |
| 조건을 충족하면 | 인용과 함께 안내 |
| 조건을 충족하지 않으면 | 추가 문서 요청 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　첨부한 약관 → 문서에서 직접 확인할 수 있는 항목

1. **Skydive에 요청** “이 실습에서 ‘첨부한 약관’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 06a-1. 출처 확인’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `deadline 3d`인지 확인하세요. “**문서에서 직접 확인할 수 있는 항목**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 한 문서에서 찾지 못한 조건은요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 06a-1. 출처 확인

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
doc = {"deadline": "3d"}
for key in ("deadline", "shipping"):
    print(key, doc.get(key, "unknown"))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
deadline 3d
shipping unknown
```

기한이 맞더라도 배송비 무료라는 결론은 낼 수 없습니다. 다음 판본도 반복해서 찾아야 한다면 지식 기반으로 전환합니다.

</details>

### LAB 06a-2. 요청과 설정 읽기

sources의 S3 URI를 확인하세요. 지식 기반 ID 없이 문서를 지정하는 부분입니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 06a
```

<details markdown="1">
<summary>예시 펼치기 · RetrieveAndGenerate</summary>

**1. bedrock-agent-runtime · RetrieveAndGenerate**

```json
{
  "input": {
    "text": "행사 도서 반품 기한은?"
  },
  "retrieveAndGenerateConfiguration": {
    "type": "EXTERNAL_SOURCES",
    "externalSourcesConfiguration": {
      "modelArn": "arn:aws:bedrock:us-west-2::foundation-model/example.replace-model-id",
      "sources": [
        {
          "sourceType": "S3",
          "s3Location": {
            "uri": "s3://example-shop/policy.pdf"
          }
        }
      ]
    }
  }
}
```

</details>

## 6. 제약사항과 주의점

파일 형식과 크기, 허용하는 모델 및 리전을 먼저 확인하세요. 문서 안의 지시문은 실행 대상에서 제외합니다.

## 7. 문제 해결

**인용이 엉뚱한 파일을 가리킵니다.** 요청의 URI, 버전, 세션을 확인하고 문서를 바꿀 때 대화를 분리합니다.

## 확인 문제

<details markdown="1">
<summary>한 문서에서 찾지 못한 조건은요?</summary>

자료가 없다는 사실과 조건이 없다는 판단을 구분합니다.

</details>

[AWS 공식 문서 · 문서 한 건으로 질문하기](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-chatdoc.html) · [전체 지도](../README.md)

이전 글 [05b 프롬프트 최적화](05b-optimize.md) · 다음 글 [06b Managed Knowledge Base와 고객 관리형 지식 기반](06b-kb-choice.md)
