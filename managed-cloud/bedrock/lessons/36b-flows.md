# Bedrock 36b. 검색 결과가 두 건이면 어디로 보내야 할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Bedrock Flows** · 행사 도서 규정이 없거나 두 판이 모두 검색됐을 때 상담원이 검토해야 합니다. 경로가 정해져 있으므로 조건과 결과를 명시해 봅니다.

## 1. 쉬운 말로 먼저

- **노드** — 입력을 받아 한 단계를 처리하는 요소
- **조건 연결** — 계산한 값에 따라 실행할 다음 단계를 선택하는 연결

## 2. 구조

**그림 36b-1. 물리 구조: 서점 입력에서 규정 조회와 검산 Lambda까지**

```mermaid
flowchart TB
    A["서점 입력"] --> B["Bedrock Flows"]
    B --> C["규정 조회와 검산 Lambda"]
```

**그림 36b-2. 논리 구조: 유효한 조항이 한 건인가?**

```mermaid
flowchart LR
    R{"유효한 조항이 한 건인가?"} -->|예| Y["안내 생성"]
    R -->|아니요| N["담당자 검토"]
```

## 3. 동작 흐름

**그림 36b-3. 동작 흐름: 그래프 구성 · 분기 연결 · 버전 검증**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock Flows
    A->>A: 그래프 구성
    A->>B: 분기 연결
    B-->>A: 처리 결과
    A->>A: 버전 검증
```

1. **그래프 구성** — 입력 노드의 질문을 지식 기반 검색에 연결합니다. 검색 결과와 주문 정보를 Lambda로 넘겨 적용 가능한 정책 ID만 남기고 중복을 제거한 수를 반환합니다.
2. **분기 연결** — 조건 노드가 숫자 1이면 안내 생성과 출력으로, 나머지이면 검토 요청으로 보냅니다. 프롬프트 변수와 각 출력의 자료형을 확인한 뒤 준비와 테스트를 거칩니다.
3. **버전 검증** — 준비한 버전에 별칭을 연결하고 InvokeFlow에 흐름 ID, 별칭과 시작 노드 출력을 넣습니다. 응답 스트림에서 실제로 거친 노드, 최종 출력과 완료 사유를 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `InvokeFlow` |
| 판단 기준 | 유효한 조항이 한 건인가? |
| 조건을 충족하면 | 안내 생성 |
| 조건을 충족하지 않으면 | 담당자 검토 |

테스트용 노드 이름과 실제 흐름의 이름을 맞추세요. 다음 도구 선택을 모델에 맡기려면 [Harness와 Runtime](36a-harness-runtime.md)에서 반복 상한을 비교합니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　검색 건수와 흐름 버전 → 검토가 필요한 분기

1. **Skydive에 요청** “이 실습에서 ‘검색 건수와 흐름 버전’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 36b-1. 버전 검증’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `0 review`인지 확인하세요. “**검토가 필요한 분기**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 모델이 다음 도구를 매번 골라야 할까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 36b-1. 버전 검증

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for ids in [[],["P2","P2"],["P1","P2"]]:
    n = len(set(ids))
    print(n, "answer" if n == 1 else "review")
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
0 review
1 answer
2 review
```

같은 규정의 조각 두 개는 한 건으로 봅니다. 서로 다른 규정 두 개는 어떤 판이 유효한지 다시 확인합니다.

</details>

### LAB 36b-2. 요청과 설정 읽기

inputs에서 시작 노드의 이름과 출력 이름을 확인합니다. 실행 경로를 살필 수 있도록 enableTrace를 켰습니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 36b
```

<details markdown="1">
<summary>예시 펼치기 · InvokeFlow</summary>

**1. bedrock-agent-runtime · InvokeFlow**

```json
{
  "flowIdentifier": "EXAMPLE123",
  "flowAliasIdentifier": "ALIAS12345",
  "enableTrace": true,
  "inputs": [
    {
      "nodeName": "FlowInputNode",
      "nodeOutputName": "document",
      "content": {
        "document": "B-102 행사 반품 기한"
      }
    }
  ]
}
```

</details>

## 6. 제약사항과 주의점

이 코드의 입력은 주문 종류와 버전 필터를 이미 거친 정책 ID입니다. 실제 노드마다 접근 권한과 호출 비용이 다릅니다.

## 7. 문제 해결

**항상 검토 분기로 갑니다.** 조건 입력이 숫자 1인지 문자열인지, 참조한 Lambda 출력 필드가 맞는지 확인합니다.

## 확인 문제

<details markdown="1">
<summary>모델이 다음 도구를 매번 골라야 할까요?</summary>

여기서는 유효한 ID 개수로 다음 노드를 결정할 수 있습니다.

</details>

[AWS 공식 문서 · Bedrock Flows](https://docs.aws.amazon.com/bedrock/latest/userguide/flows.html) · [전체 지도](../README.md)

이전 글 [35b Bedrock Marketplace](35b-marketplace.md) · 다음 글 [36c Agents Classic · 기존 고객용](36c-classic.md)
