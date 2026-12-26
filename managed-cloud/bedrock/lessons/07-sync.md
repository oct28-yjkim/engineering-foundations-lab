# Bedrock 07. S3의 7일을 3일로 고쳤는데 왜 옛 답이 나올까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**문서 수집과 동기화** · 파일의 수정 시각과 검색 가능한 시각은 다릅니다. 삭제한 조항이 아직 남아 있는지도 확인해야 합니다.

## 1. 쉬운 말로 먼저

- **수집 작업** — 원본 변경을 검색 대상에 반영하는 작업
- **통계** — 추가·수정·삭제·실패 수를 보여 주는 기록

## 2. 구조

**그림 07-1. 물리 구조: S3 원본에서 검색 인덱스까지**

```mermaid
flowchart TB
    A["S3 원본"] --> B["수집 작업"]
    B --> C["검색 인덱스"]
```

**그림 07-2. 논리 구조: 변경분이 검색에 보이나?**

```mermaid
flowchart LR
    R{"변경분이 검색에 보이나?"} -->|예| Y["새 판본 사용"]
    R -->|아니요| N["게시 보류"]
```

## 3. 동작 흐름

**그림 07-3. 동작 흐름: 수정 전 기록 · 동기화 추적 · 반영 검증**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 수집 작업
    A->>A: 수정 전 기록
    A->>B: 동기화 추적
    B-->>A: 처리 결과
    A->>A: 반영 검증
```

1. **수정 전 기록** — 기존 검색에서 문서 ID와 규정 버전을 캡처합니다. 같은 경로의 내용을 수정하고 폐기 대상 파일 하나를 지웁니다.
2. **동기화 추적** — S3 데이터 소스의 `StartIngestionJob` 응답에서 작업 ID를 받아 `GetIngestionJob`으로 상태와 statistics를 확인합니다. 실패 사유를 원본 경로와 연결합니다.
3. **반영 검증** — 완료 후 검색에서 새 판본 포함과 구판 제외를 모두 확인합니다. 즉시 보이지 않으면 제한된 횟수로 다시 조회하고 마지막 확인 시각을 기록합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `StartIngestionJob` · `GetIngestionJob` |
| 판단 기준 | 변경분이 검색에 보이나? |
| 조건을 충족하면 | 새 판본 사용 |
| 조건을 충족하지 않으면 | 게시 보류 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　원본 수정과 동기화 시점 → 인덱스에서 검색된 판본

1. **Skydive에 요청** “이 실습에서 ‘원본 수정과 동기화 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 07-1. 반영 검증’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `['P2-v2'] ['P2-v1']`인지 확인하세요. “**인덱스에서 검색된 판본**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 최초로 새 판본이 보인 시각만 기록하면 될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 07-1. 반영 검증

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
target = {"P2-v2"}
for seen in [{"P2-v1"}, {"P2-v1","P2-v2"}, {"P2-v2"}]:
    print(sorted(target - seen), sorted(seen - target))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
['P2-v2'] ['P2-v1']
[] ['P2-v1']
[] []
```

왼쪽은 빠진 문서, 오른쪽은 남아 있는 구판입니다. 두 번째 상태는 새 문서만 검사하면 성공으로 오판합니다.

</details>

### LAB 07-2. 요청과 설정 읽기

첫 단계에서 돌려받은 ingestionJobId가 두 번째 단계의 어느 자리에 들어가는지 확인합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 07
```

<details markdown="1">
<summary>예시 펼치기 · StartIngestionJob, GetIngestionJob</summary>

**1. bedrock-agent · StartIngestionJob**

```json
{
  "knowledgeBaseId": "EXAMPLE123",
  "dataSourceId": "DATASRC123"
}
```

**2. bedrock-agent · GetIngestionJob**

```json
{
  "knowledgeBaseId": "EXAMPLE123",
  "dataSourceId": "DATASRC123",
  "ingestionJobId": "INGEST1234"
}
```

</details>

## 6. 제약사항과 주의점

상위 검색 한 번에 구판이 없다고 삭제 완료를 단정할 수 없습니다. 문서별 상태와 구판 전용 검색도 확인합니다.

## 7. 문제 해결

**완료인데 수정 건수가 0입니다.** 동기화한 원본 접두사와 대상 데이터 소스 ID부터 비교합니다.

## 확인 문제

<details markdown="1">
<summary>최초로 새 판본이 보인 시각만 기록하면 될까요?</summary>

구판 제외 여부와 실패 건수도 함께 기록합니다.

</details>

[AWS 공식 문서 · 문서 수집과 동기화](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-data-source-sync-ingest.html) · [전체 지도](../README.md)

이전 글 [06b Managed Knowledge Base와 고객 관리형 지식 기반](06b-kb-choice.md) · 다음 글 [08 벡터 저장소와 문서 분할](08-chunking.md)
