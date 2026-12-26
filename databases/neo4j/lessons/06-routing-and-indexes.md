# 06. 사과 두 개를 찾았는데 추천 결과에는 왜 하나만 남을까?

[← 05강](05-operations.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../shared/db-practice/workbook.md)

[용어 사전](../glossary.md) · [참고 문서](https://neo4j.com/docs/cypher-manual/current/clauses/search/)

red apple과 green apple은 둘 다 검색됩니다. 하지만 1번 매장이 파는 상품으로 제한하면 한 개만 남습니다. 후보를 찾는 단계와 관계를 검사하는 단계를 나눠 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 의미 |
|---|---|---|
| 전문 검색 인덱스 | 단어 목록 | 제목에서 apple을 찾습니다. text 인덱스의 문자열 조건과 쓰임이 다릅니다. |
| 벡터 인덱스 | 유사도 순위 | 3차원 벡터를 기준으로 상위 두 개의 후보를 찾습니다. |
| 북마크 | 완료 확인표 | 이전 쓰기 이후의 상태를 요청할 때 드라이버가 전달하는 불투명한 값입니다. |

## 2. 구조

**그림 6-1. 물리 구조: Community 단일 서버의 연결 관계**

```mermaid
flowchart LR
    A["쓰기 세션"]
    B["Community 단일 서버"]
    C["전문 검색과 벡터 인덱스"]
    D["북마크를 받은 읽기 세션"]
    A --> B
    B --> C
    D --> B
```

**그림 6-2. 논리 구조: 후보와 매장 관계**

```mermaid
flowchart LR
    A["후보와 매장 관계"]
    B["상품 1은 매장 1"]
    C["상품 2는 매장 2"]
    A --> B
    A --> C
```

## 3. 동작 흐름

**그림 6-3. 동작 흐름: 동일 상품과 관계 두 번 저장**

```mermaid
sequenceDiagram
    participant A as 쓰기 세션
    participant B as Neo4j
    participant C as 읽기 세션
    A->>B: 동일 상품과 관계 두 번 저장
    A->>C: 완료 북마크 전달
    C->>B: 인덱스 후보와 관계 조회
    B-->>C: 상품 1 확인
```

고유 제약을 설정하고 상품 세 개를 MERGE합니다. 매장과 관계를 별도 MERGE로 연결합니다. 같은 입력을 두 번 실행해도 관계가 세 개입니다. 새 세션은 북마크를 받고 Cypher 25의 SEARCH로 전문 검색과 벡터 검색을 구분합니다.

## 4. 기능 한눈에

| 관찰 항목 | 명령 또는 확인할 값 |
|---|---|
| 인덱스 대기 | `CALL db.awaitIndexes(60)` |
| 후보 검색 | `MATCH (p:Product) SEARCH p IN (FULLTEXT INDEX title FOR 'apple' LIMIT 3) RETURN p.id` |
| 세션 간 전달 | `s.last_bookmarks()` |
| 관계 수 | `MATCH ()-[r:SOLD_BY]->() RETURN count(r)` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　조회에 쓴 식별자와 관계 → 같은 이름을 가진 서로 다른 개체 수

1. **Skydive에 요청** “이 실습에서 ‘조회에 쓴 식별자와 관계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** [공통 DB 실습](../../../databases/shared/db-practice/README.md)에서 해당 엔진의 전용 절차를 여세요. 조회할 주소와 명령을 짝지은 뒤 한 요청씩 결과를 기록하세요.
3. **결과 확인** **같은 이름을 가진 서로 다른 개체 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 북마크가 읽기 서버를 지정하나요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)

저장소 루트에서 전용 환경을 활성화하고 아래 명령을 실행합니다. [실행 코드](../../shared/db-practice/lesson_ne.py)에서 입력과 검증 조건을 확인하세요. 한 번의 실행에 아래 세 단계가 포함됩니다. 표의 명령은 실행 중 어느 시점에 값을 읽는지 찾는 데 사용합니다.

<!-- lab: skip reason="공통 DB 실습의 전용 실행기로 별도 검증" -->
```bash
python3 databases/shared/db-practice/run.py ne
```

### LAB 6-1. 재실행과 중복

두 번의 쓰기 뒤 상품 수와 관계 수를 구분해 기록합니다. 전체 관계는 3개입니다. 재시도 함수 바깥으로 전송하는 메일 등의 외부 효과는 별도 원장이 필요합니다.

### LAB 6-2. 두 검색 조건

전문 검색은 1과 2를 찾습니다. 벡터 [1,0,0]의 상위 두 후보에서 매장 1과 연결된 상품만 남기면 1입니다. 매장 1의 머그잔은 상위 두 후보에 없으므로 나오지 않습니다.

### LAB 6-3. 클러스터에서의 해석

이 실험은 Bolt 직접 연결입니다. 지원 환경에서는 neo4j 방식의 라우팅 주소와 READ/WRITE 접근 모드로 바꾸고 각 연결의 서버 주소·리더 변경·재시도 횟수를 남깁니다. 같은 북마크를 가진 읽기에서 이전 변경이 보이는지 대조합니다.

출력에서 대조할 값은 다음과 같습니다. 공백과 출력 순서는 달라질 수 있습니다.

```text
bookmarked session, fulltext=[1,2] vector+shop=[1] relationships=3
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대응 |
|---|---|---|
| Community 단일 서버 | 리더 승격이나 장애 영역 전환은 측정할 수 없습니다. | 서버별 라우팅 실측과 북마크 전달 시험을 구분합니다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
|---|---|---|
| 후보가 없음 | 인덱스 상태나 차원이 다릅니다. | `SHOW INDEXES YIELD name,state,type` |

## 확인 문제

1. 북마크가 읽기 서버를 지정하나요?

<details><summary>답</summary>

선행 트랜잭션의 가시성 조건을 전달합니다.

</details>

2. 관계가 6개면 어디를 보나요?

<details><summary>답</summary>

관계 생성식과 끝점의 식별 키를 봅니다.

</details>

3. 후보가 두 개면 최종 두 개인가요?

<details><summary>답</summary>

관계 필터를 지난 뒤 더 적을 수 있습니다.

</details>

[← 05강](05-operations.md) · [학습 순서](../learning-path.md) · [다음 비교 과제 →](../../shared/db-practice/workbook.md)
