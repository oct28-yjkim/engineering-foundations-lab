# Bedrock 15. 주문일을 묻는데 다른 고객의 행까지 읽는다면요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**정형 데이터 쿼리** · 행사 규정이 바뀐 날에 주문이 두 건 있습니다. 상담원이 물은 B-102의 주문일과 조회 대상 고객을 동시에 고정합니다.

## 1. 쉬운 말로 먼저

- **GenerateQuery** — 자연어 질문을 실행 가능한 쿼리 후보로 변환
- **읽기 전용 뷰** — 필요한 행과 열만 노출하는 조회 범위

## 2. 구조

**그림 15-1. 물리 구조: 상담 앱에서 주문 조회 뷰까지**

```mermaid
flowchart TB
    A["상담 앱"] --> B["정형 지식 기반"]
    B --> C["주문 조회 뷰"]
```

**그림 15-2. 논리 구조: 요청한 주문 한 건인가?**

```mermaid
flowchart LR
    R{"요청한 주문 한 건인가?"} -->|예| Y["주문일 대조"]
    R -->|아니요| N["실행 또는 응답 보류"]
```

## 3. 동작 흐름

**그림 15-3. 동작 흐름: 스키마 제한 · SQL 먼저 확인 · 대조 실행**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 정형 지식 기반
    A->>A: 스키마 제한
    A->>B: SQL 먼저 확인
    B-->>A: 처리 결과
    A->>A: 대조 실행
```

1. **스키마 제한** — 지원 데이터 저장소의 읽기 전용 뷰에 상품과 주문일 설명을 붙입니다. 계정별 행 접근 제한을 데이터 계층에 둡니다.
2. **SQL 먼저 확인** — GenerateQuery에 질문과 지식 기반 ARN을 지정합니다. 생성된 SQL의 참조 테이블, 고객 범위와 날짜 기준을 검사합니다. 이 단계는 변환만 수행합니다.
3. **대조 실행** — 검토된 읽기 쿼리의 결과를 주문 원장과 대조합니다. 아래는 SQLite에 합성 주문을 넣고 고정한 SQL로 조회하는 예입니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GenerateQuery` |
| 판단 기준 | 요청한 주문 한 건인가? |
| 조건을 충족하면 | 주문일 대조 |
| 조건을 충족하지 않으면 | 실행 또는 응답 보류 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　조회한 행과 열의 범위 → 필요한 고객 정보만 남았는지

1. **Skydive에 요청** “이 실습에서 ‘조회한 행과 열의 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 15-1. 대조 실행’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `[('12-01',)]`인지 확인하세요. “**필요한 고객 정보만 남았는지**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** GenerateQuery만 호출하면 실제 주문일도 읽나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 15-1. 대조 실행

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
import sqlite3
db = sqlite3.connect(":memory:")
db.execute("create table orders(id, owner, day)")
db.executemany("insert into orders values(?,?,?)", [("B-102","A","12-01"), ("B-101","B","11-30")])
for owner in ["A","B"]:
    print(db.execute("select day from orders where id=? and owner=?", ("B-102",owner)).fetchall())
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
[('12-01',)]
[]
```

다른 고객에게는 주문 번호가 맞아도 빈 목록입니다. 실제 조회에서 사용자는 로그인 정보에서 읽습니다.

</details>

### LAB 15-2. 요청과 설정 읽기

실제 주문 테이블 명세가 연결된 지식 기반 ARN을 확인합니다. 이 입력에는 SQL 실행 명령이 들어 있지 않습니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 15
```

<details markdown="1">
<summary>예시 펼치기 · GenerateQuery</summary>

**1. bedrock-agent-runtime · GenerateQuery**

```json
{
  "queryGenerationInput": {
    "type": "TEXT",
    "text": "담당 고객의 B-102 주문일은?"
  },
  "transformationConfiguration": {
    "mode": "TEXT_TO_SQL",
    "textToSqlConfiguration": {
      "type": "KNOWLEDGE_BASE",
      "knowledgeBaseConfiguration": {
        "knowledgeBaseArn": "arn:aws:bedrock:us-west-2:123456789012:knowledge-base/EXAMPLE123"
      }
    }
  }
}
```

</details>

## 6. 제약사항과 주의점

생성 SQL을 그대로 실행하지 않습니다. 데이터베이스의 권한과 비용 제한을 함께 적용하고 실제 시간대 경계도 확인하세요.

## 7. 문제 해결

**반품 판본이 하루씩 밀립니다.** UTC 저장 시각과 매장 영업일 기준을 비교합니다.

## 확인 문제

<details markdown="1">
<summary>GenerateQuery만 호출하면 실제 주문일도 읽나요?</summary>

변환된 쿼리와 실행 결과는 별개입니다.

</details>

[AWS 공식 문서 · 정형 데이터 쿼리](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-build-structured.html) · [전체 지도](../README.md)

이전 글 [14b Kendra GenAI 인덱스 연결](14b-kendra.md) · 다음 글 [16 Neptune Analytics 기반 GraphRAG](16-graph.md)
