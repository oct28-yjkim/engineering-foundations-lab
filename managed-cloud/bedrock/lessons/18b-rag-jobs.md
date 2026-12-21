# Bedrock 18b. 검색 평가와 답변 평가를 한 표에서 비교하려면요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Bedrock RAG 평가 작업** · 같은 세 질문으로 두 평가 작업을 실행했습니다. 출력 파일에서 사례의 줄 순서가 바뀌었습니다. 어떤 키로 연결해야 할까요?

## 1. 쉬운 말로 먼저

- **검색 전용 평가** — 가져온 문맥을 심사하는 작업
- **검색·생성 평가** — 생성된 답변까지 심사하는 작업

## 2. 구조

**그림 18b-1. 물리 구조: S3 평가 세트에서 S3 결과까지**

```mermaid
flowchart TB
    A["S3 평가 세트"] --> B["Bedrock 평가 작업"]
    B --> C["S3 결과"]
```

**그림 18b-2. 논리 구조: 양쪽에 같은 질문이 있나?**

```mermaid
flowchart LR
    R{"양쪽에 같은 질문이 있나?"} -->|예| Y["단계별 결과 비교"]
    R -->|아니요| N["미완료로 분리"]
```

## 3. 동작 흐름

**그림 18b-3. 동작 흐름: 데이터 준비 · 작업 두 개 구성 · 결과 결합**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock 평가 작업
    A->>A: 데이터 준비
    A->>B: 작업 두 개 구성
    B-->>A: 처리 결과
    A->>A: 결과 결합
```

1. **데이터 준비** — 콘솔에서 평가 유형별 예제 JSONL을 받아 같은 질문과 해당 유형의 기준 자료를 입력합니다. 질문별 고유 키를 별도 대조표에 두고 입력과 출력 S3 경로를 나눕니다.
2. **작업 두 개 구성** — 같은 지식 기반과 검색 설정을 사용합니다. 검색 전용은 문맥 지표를, 검색·생성은 생성 모델과 답변 지표를 지정합니다. 심사 모델과 S3 읽기·쓰기 역할을 확인하고 두 작업 ARN을 보관합니다.
3. **결과 결합** — 각 ARN으로 GetEvaluationJob의 상태와 실패 사유를 확인합니다. 완료된 결과만 질문 키로 결합합니다. 누락은 0점과 구분합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `ListEvaluationJobs` · `GetEvaluationJob` |
| 판단 기준 | 양쪽에 같은 질문이 있나? |
| 조건을 충족하면 | 단계별 결과 비교 |
| 조건을 충족하지 않으면 | 미완료로 분리 |

## 5. LAB

### LAB 18b-1. 결과 결합

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
retrieval = {"q1":1, "q2":0, "q3":1}
generation = {"q2":1, "q1":0}
for key, hit in retrieval.items():
    print(key, hit, generation.get(key, "missing"))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
q1 1 0
q2 0 1
q3 1 missing
```

q1은 근거를 찾고도 틀렸고 q2는 근거를 놓치고 맞혔습니다. q3는 비교할 생성 결과가 아직 없습니다.

</details>

### LAB 18b-2. 요청과 설정 읽기

이름 조건으로 작업을 찾고 선택한 작업 ARN으로 상세 설정과 출력 경로를 확인합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 18b
```

<details markdown="1">
<summary>예시 펼치기 · ListEvaluationJobs, GetEvaluationJob</summary>

**1. bedrock · ListEvaluationJobs**

```json
{
  "nameContains": "bookshop"
}
```

**2. bedrock · GetEvaluationJob**

```json
{
  "jobIdentifier": "arn:aws:bedrock:us-west-2:123456789012:evaluation-job/012345678901"
}
```

</details>

## 6. 제약사항과 주의점

두 작업 사이 원본을 다시 수집하면 비교 조건이 달라집니다. 평가와 생성에 쓰이는 호출 비용도 따로 확인합니다.

## 7. 문제 해결

**두 작업의 행 수가 다릅니다.** 입력 버전, 처리 실패와 출력 경로를 비교한 뒤 빠진 키부터 재검사합니다.

## 확인 문제

<details markdown="1">
<summary>작업이 완료되면 모든 질문이 성공했나요?</summary>

작업 상태와 개별 레코드 결과를 모두 확인합니다.

</details>

[AWS 공식 문서 · Bedrock RAG 평가 작업](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-evaluation-metrics.html) · [전체 지도](../README.md)

이전 글 [18a RAG 평가 지표](18a-rag-metrics.md) · 다음 글 [19 모델 평가와 LLM 심사](19-judge.md)
