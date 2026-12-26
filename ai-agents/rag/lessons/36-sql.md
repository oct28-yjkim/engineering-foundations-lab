# RAG 36. “어제 산 책을 오늘 반품할 수 있나요?”에 답하려면

[← 35편](35-bench.md) · [RAG 60편 목차](../README.md) · [37편 →](37-hops.md)

“어제 산 책을 오늘 반품할 수 있나요?” 구입일은 알지만 아직 책을 받지 않았을 수도 있습니다. 주문에 관한 사실과 약관에 적힌 조건을 어디에서 각각 읽어야 할까요?

**8부 · 여러 자료를 연결하는 검색　|　SQL과 문서 검색** · [실습 결과 바로 보기](#rag-results)

## 1. 주문은 행으로, 규정은 문장으로 읽습니다 { #1-쉬운-말로-먼저 }

허용된 주문의 수령일과 상품 유형, 규정 버전은 고정된 읽기 쿼리로 가져옵니다. 그 값으로 해당 조항을 검색합니다. 문장에서 확인한 숫자와 기준일로 날짜를 계산하고, 마지막에 계산 결과와 조항을 연결합니다. 주문을 찾지 못했을 때 다른 주문으로 대신할 수는 없습니다.

## 2. 구조

**그림 36-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["상담 API"] --- Y["주문 DB"]
    X --- Z["규정 인덱스"]
    end
```

**그림 36-2. 논리 구조: 마지막 날짜 계산**

```mermaid
flowchart LR
    A["내 주문 한 건"] --> B["SQL에서 수령일 조회"]
    A --> C["규정에서 적용 일수 확인"]
    B --> D["마지막 날짜 계산"]
    C --> D
```

## 3. 동작 흐름

가상의 규정은 수령일을 첫날로 세고 달력 날짜로 3일을 허용합니다. 6월 10일에 받아 첫날을 썼으므로 마지막 날은 12일입니다. 수령하지 않은 주문에는 기한 계산을 시작하지 않습니다.

**그림 36-3. 동작 흐름: 수령일부터 날짜 계산**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as SQL과 문서 검색
    participant C as 결과
    A->>B: 주문과 소유자 조회
    B->>B: 버전별 규정 검색
    B->>C: 수령일부터 날짜 계산
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　주문 날짜와 적용 기간 → 해당 시점에 유효한 규정 판본

1. **Skydive에 요청** “이 실습에서 ‘주문 날짜와 적용 기간’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `P2-v2 2026-06-12`인지 확인하세요. “**해당 시점에 유효한 규정 판본**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 주문 ID만 같으면 다른 사용자의 행을 읽어도 될까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

메모리 속 SQLite에 주문 두 건을 만들고 사용자와 주문 ID를 함께 조회합니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
import sqlite3
from datetime import date, timedelta

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE orders(id, owner, received, version)")
db.executemany("INSERT INTO orders VALUES(?,?,?,?)",
               [(1, "u", "2026-06-10", 2), (2, "u", None, 2)])
policy = {2: ("P2-v2", 3)}
for oid in (1, 2):
    row = db.execute("SELECT received, version FROM orders WHERE owner=? AND id=?",
                     ("u", oid)).fetchone()
    if row and row[0] and row[1] in policy:
        ref, days = policy[row[1]]
        print(ref, date.fromisoformat(row[0]) + timedelta(days=days-1))
    else:
        print("확인 필요")
db.close()
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
P2-v2 2026-06-12
확인 필요
```

첫 주문만 날짜가 나옵니다. 규정 검색을 사전 조회로 단순화했기 때문에 수령일이 빠진 경우와 버전이 없는 경우를 쉽게 바꿔 볼 수 있습니다.

</details>

## 5. 제약과 점검 방법

실제 규정에는 시간대, 업무일, 접수 시각과 예외가 있을 수 있습니다. 계산 기준을 명시하고 애매하면 보류하세요. 소유자 값은 인증한 사용자 정보에서 정합니다.

## 확인 문제

<details>
<summary>주문 ID만 같으면 다른 사용자의 행을 읽어도 될까요?</summary>
<p>소유권이나 위임을 서버에서 확인해야 합니다. SQL 매개변수 처리는 접근 권한 확인을 대신하지 않습니다.</p>
</details>

## 더 읽기

[버전별 규정 검색](../../rag-evaluation/lessons/01-metadata.md) · [SQLite 매개변수 처리](https://docs.python.org/3/library/sqlite3.html)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>주문 수령일과 규정으로 계산한 반품 마감일</summary>

메모리 DB에서 해당 고객의 주문을 조회하고 규정 버전으로 기한을 찾습니다. 이 서점에서는 받은 날을 첫날로 세어 3일째까지 반품할 수 있습니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 6월 10일 수령 | `P2-v2 2026-06-12` | 버전 2의 규정을 적용해 10일, 11일, 12일을 셉니다. 마지막 날은 12일입니다. |
| 수령일 미기록 | `확인 필요` | 날짜를 셀 출발점이 없어서 마감일을 확정하지 않습니다. |

수령일을 6월 30일로 바꿔 보세요. 두 날짜를 더하면 다음 달 2일이 됩니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 35편](35-bench.md) · [RAG 60편 목차](../README.md) · [37편 →](37-hops.md)
