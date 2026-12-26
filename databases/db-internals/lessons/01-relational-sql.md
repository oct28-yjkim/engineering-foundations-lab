# 01. 관계 모델과 SQL — 왜 파일 대신 DBMS인가

[학습 순서](../learning-path.md) · [다음: 02 디스크 저장소 →](02-storage.md)

음악 목록에서 Wu-Tang Clan이 낸 앨범 두 장을 찾는다고 해 봅시다. 앨범마다 가수 이름을 적어 두었다면 한쪽에만 이름을 잘못 적어도 검색에서 빠질 수 있습니다. 가수 이름을 고치려면 그 가수의 앨범을 전부 찾아야 하고요.

그래서 실습에서는 가수 명단과 앨범 목록을 따로 만들고, 앨범에는 가수의 번호를 적습니다. 이제 앨범 제목 옆에 가수 이름을 보려면 두 표에서 번호가 같은 행끼리 이어야 합니다. 이때 쓰는 연산이 **조인**입니다.

실습의 `dbi sql`을 실행하면 한 번만 등록한 Wu-Tang Clan의 이름이 두 앨범 옆에 각각 나타납니다. 이때 SQL에는 어떤 번호를 맞출지만 적습니다. 두 표를 어떤 순서로 읽어야 적게 일하고도 같은 답을 낼 수 있을지는 데이터베이스 관리 시스템(DBMS)이 결정합니다.

[용어 사전](../glossary.md#01-관계-모델과-sql) · 원 강의 [#01 Relational Model & Algebra](https://www.youtube.com/watch?v=7NPIENPr-zk) · [#02 Modern SQL](https://www.youtube.com/watch?v=O5gU9NQjCAs) · 노트 [01-relationalmodel.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/01-relationalmodel.pdf) · [02-modernsql.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/02-modernsql.pdf)

이 강의를 마치면:

- 데이터베이스와 DBMS, 데이터 모델과 스키마를 구분합니다.
- 관계 대수 7개 연산(σ, π, ∪, ∩, −, ×, ⋈)을 SQL 문장과 짝지어 말합니다.
- 같은 결과를 내는 두 실행 순서(조인 후 필터, 필터 후 조인)의 비용 차이를 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 데이터베이스 | 학생 명단 | 서로 관련된 데이터의 모음 |
| DBMS | 명단을 관리하는 행정실 | 데이터베이스를 저장·조회·보호하는 소프트웨어(PostgreSQL, MySQL) |
| 데이터 모델 | 건축 규칙 | 데이터를 표현하는 방식(관계형, 문서, 키-값, 그래프, 벡터) |
| 스키마 | 설계도 | 특정 데이터를 그 모델로 표현한 구체적 정의(테이블과 열) |
| 관계(relation) | 표 | 행의 순서가 없고 같은 행이 중복되지 않는 집합. 보통 표로 표현합니다. |
| 튜플 | 표의 한 줄 | 속성 값의 묶음(행) |
| 기본 키(PK) | 학번 | 튜플 하나를 유일하게 가리키는 속성 |
| 외래 키(FK) | 다른 표의 학번을 적은 칸 | 다른 관계의 키를 가리켜 관계를 잇는 속성 |
| 데이터 독립성 | 전기 콘센트 규격 | 저장 방식(트리→해시)이 바뀌어도 쿼리는 그대로 동작 |
| 선언적 언어 | "역까지 데려다 줘" | 무엇을 원하는지만 말하고 방법은 DBMS가 고름 |

## 2. 구조: 3단 스키마와 관계 모델

**그림 1-1. 논리 구조: 3단 스키마와 데이터 독립성**

```mermaid
flowchart TB
    APP["애플리케이션<br/>SQL: 무엇을 원하나"] --> EXT["외부 스키마<br/>뷰(비밀번호 열 숨김)"]
    EXT --> LOG["논리 스키마<br/>테이블·열·키·제약"]
    LOG --> PHY["물리 스키마<br/>파일·페이지·인덱스(02강부터)"]
    PHY --> DISK[("디스크")]
    LOG -. "논리적 데이터 독립성" .- EXT
    PHY -. "물리적 데이터 독립성" .- LOG
```

**물리 구조: 해당 없음** — 이 강의는 관계 모델과 SQL의 의미를 다룹니다. 물리 스키마가 디스크에 놓이는 모습은 [02강](02-storage.md)부터 그립니다.

1960년대 IMS(IBM, 아폴로 계획에 쓰임) 같은 계층형 DB는 데이터를 트리로 저장할지 해시로 저장할지에 따라 API가 달라져서, 저장 방식을 바꾸면 애플리케이션 코드를 다시 짜야 했습니다. Ted Codd의 관계 모델(1970)은 세 가지를 약속했습니다.

| 요소 | 뜻 |
| --- | --- |
| 구조 | 관계는 집합이고, 관계끼리는 포인터가 아니라 **값**으로 연결된다 |
| 무결성 | 제약(PK, FK, CHECK, NOT NULL)을 DBMS가 지킨다 |
| 조작 | 선언적 API(관계 대수, 나중에 SQL)로 묻는다 |

## 3. 동작 흐름: SQL 한 줄이 결과가 되기까지

**그림 1-2. 동작 흐름: SQL 한 줄이 결과가 되기까지**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant P as 파서·바인더
    participant O as 옵티마이저(11강)
    participant E as 실행 엔진(10강)
    participant S as 저장소(02~06강)
    U->>P: SELECT a.name, b.name FROM artist a JOIN album b ON a.id=b.artist_id WHERE b.year > 1993
    P->>O: 관계 대수 트리 π(σ(artist ⋈ album))
    O->>O: 필터를 조인 아래로 내림(σ 먼저) + 조인 알고리즘 선택
    O->>E: 물리 계획
    E->>S: 페이지 요청(순차 스캔 또는 인덱스)
    S-->>E: 튜플
    E-->>U: 결과 관계(이것도 관계라서 다시 입력으로 쓸 수 있음)
```

강의가 강조한 점: 관계 대수의 출력도 관계이므로 연산을 계속 이어 붙일 수 있고, **같은 결과를 내는 순서가 여러 개**입니다. 1조 행 두 테이블을 조인한 뒤 필터하는 것과, 필터해서 5행만 남긴 뒤 조인하는 것은 결과가 같지만 비용은 하늘과 땅 차이입니다. "늘 극단(5행 vs 1조 행)을 생각하라."

## 4. 기능 한눈에

| 관계 대수 | SQL | 메모 |
| --- | --- | --- |
| σ 선택 | WHERE | 조건에 맞는 튜플만 |
| π 투영 | SELECT 열 목록 | 열 고르기, 식 계산 |
| ∪ 합집합 | UNION (ALL) | SQL은 기본이 bag(중복 허용), 관계 대수는 set |
| ∩ 교집합 | INTERSECT | |
| − 차집합 | EXCEPT | "앨범 없는 아티스트" |
| × 곱 | CROSS JOIN | 모든 조합 |
| ⋈ 조인 | JOIN ... ON | 자연 조인(NATURAL JOIN)은 열 이름이 같으면 자동 매칭이라 권장 안 함 |
| 확장 | GROUP BY, 집계, ORDER BY | 원래 7개 연산에 나중에 추가 |
| 현대 SQL | 윈도 함수, CTE, LATERAL | 행을 접지 않는 집계, 재귀(튜링 완전), 앞 FROM 항목 참조 |

SQL 역사 요약: IBM System R의 SEQUEL → 상표 분쟁으로 SQL. ANSI 1986, ISO 1987 표준. 이후 SQL:2023에 property graph까지 들어왔지만 **표준을 그대로 구현한 시스템은 없고** 최소 공통분모는 SQL-92입니다. 자연어나 LLM이 SQL을 대체한다는 주장은 반복되지만, 강사는 가장 그럴듯한 확장으로 Google의 pipe SQL을 꼽았습니다.

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 가수와 앨범의 ID가 일치하는 행끼리 연결합니다. 한 명에게 앨범이 두 장 있으면 두 쌍이 만들어집니다.

1. **Skydive에 요청** “가수를 한 번만 등록했는데 왜 결과에는 두 번 나올까요? 우선 비교할 두 조건만 화면에서 짚고 내 예측을 기다려 줘.”
2. **직접 실습** 가수 목록과 조인 결과를 나란히 두세요. Wu-Tang Clan이 몇 번 나오는지 세고 앨범이 없는 가수가 어디에 표시되는지 찾습니다. 아래 Python 예제를 실행하세요.
3. **결과 확인** Wu-Tang Clan은 앨범 두 장에 각각 표시됩니다. Ice Cube는 내부 조인에서 사라지고 차집합에서 보입니다. Skydive에 판단의 근거가 된 줄을 짚어 달라고 하세요.

**마무리 질문** 앨범이 없는 가수까지 포함해 가수별로 세려면 기준 표와 조인을 어떻게 바꾸겠습니까?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 실행합니다. python3 표준 라이브러리의 sqlite3만 쓰므로 설치가 필요 없습니다(비용 0원).

```bash
source databases/db-internals/labs/env.sh
dbi sql
```

예상 출력:

<!-- lab: expect -->
```text
[선택 σ(year<1993)] SELECT name, year FROM artist WHERE year < 1993
    ('Wu-Tang Clan', 1992)
    ('Notorious BIG', 1992)
    ('GZA', 1990)
    ('Ice Cube', 1984)
[투영 π(name)] SELECT name FROM artist
    ('Wu-Tang Clan',)
    ('Notorious BIG',)
    ('GZA',)
    ('Ice Cube',)
    ('Epik High',)
[조인 ⋈] SELECT a.name, b.name FROM artist a JOIN album b ON a.id = b.artist_id ORDER BY b.year
    ('Wu-Tang Clan', 'Enter the Wu-Tang')
    ('Notorious BIG', 'Ready to Die')
    ('GZA', 'Liquid Swords')
    ('Wu-Tang Clan', 'Wu-Tang Forever')
    ('Epik High', 'Map the Soul')
[집계 + GROUP BY] SELECT a.name, COUNT(*) n FROM artist a JOIN album b ON a.id=b.artist_id GROUP BY a.name ORDER BY n DESC, a.name
    ('Wu-Tang Clan', 2)
    ('Epik High', 1)
    ('GZA', 1)
    ('Notorious BIG', 1)
[차집합(앨범 없는 아티스트)] SELECT name FROM artist EXCEPT SELECT a.name FROM artist a JOIN album b ON a.id=b.artist_id
    ('Ice Cube',)
[윈도 함수(연도별 순위)] SELECT name, year, RANK() OVER (ORDER BY year) r FROM album
    ('Enter the Wu-Tang', 1993, 1)
    ('Ready to Die', 1994, 2)
    ('Liquid Swords', 1995, 3)
    ('Wu-Tang Forever', 1997, 4)
    ('Map the Soul', 2009, 5)
[CTE 재귀(1~5)] WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM c WHERE n<5) SELECT group_concat(n) FROM c
    ('1,2,3,4,5',)
[NULL 비교(= NULL은 항상 거짓)] SELECT (NULL = NULL) eq, (NULL IS NULL) is_null
    (None, 1)

[실행 계획] 인덱스 없을 때 vs 있을 때
   SCAN album
   SEARCH album USING INDEX album_artist (artist_id=?)
sqlite 3.53.1
```

확인할 점:

- 조인 결과도 관계라서 다시 GROUP BY에 넣을 수 있습니다.
- `NULL = NULL`은 참이 아니라 NULL입니다. NULL 비교는 `IS NULL`로.
- 같은 쿼리라도 인덱스를 만들면 `SCAN`(순차 스캔)이 `SEARCH ... USING INDEX`로 바뀝니다. SQL은 그대로인데 실행 방법만 바뀐 것, 이것이 물리적 데이터 독립성입니다.

같은 SQL이 DBMS마다 다르게 동작하는 예(강의 데모, 2025-08-27과 2025-01-01의 차이):

| DBMS | 식 | 결과 |
| --- | --- | --- |
| PostgreSQL | `DATE '2025-08-27' - DATE '2025-01-01'` | 238 (일) |
| MySQL | 같은 식 | 726 (날짜를 정수 20250827 − 20250101로 계산, `DATEDIFF` 필요) |
| SQLite | `julianday('2025-08-27') - julianday('2025-01-01')` | 238.0 |

```bash
python3 - <<'PY'
import sqlite3
db = sqlite3.connect(":memory:")
print("SQLite julianday 차이:", db.execute("SELECT julianday('2025-08-27') - julianday('2025-01-01')").fetchone()[0])
print("문자열 연결 ||:", db.execute("SELECT 'Wu' || '-' || 'Tang'").fetchone()[0])
print("LIKE는 SQLite에서 ASCII 대소문자 무시:", db.execute("SELECT 'GZA' LIKE 'gza'").fetchone()[0])
PY
```

예상 출력:

<!-- lab: expect -->
```text
SQLite julianday 차이: 238.0
문자열 연결 ||: Wu-Tang
LIKE는 SQLite에서 ASCII 대소문자 무시: 1
```

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| 표준 준수 | 모든 DBMS가 SQL 방언을 가짐. 날짜·문자열·대소문자 규칙이 다름 |
| bag 의미론 | SQL은 중복을 허용(제거 비용 때문). 집합이 필요하면 DISTINCT |
| 집계와 비집계 혼용 | `SELECT name, AVG(x)`는 표준상 오류. SQLite는 임의 값, MySQL은 예전에 허용. SQL:2023 `ANY_VALUE` |
| 순서 | ORDER BY 없으면 결과 순서는 보장되지 않음 |
| 중첩 쿼리 성능 | 순진하게는 바깥 행마다 안쪽을 다시 실행. 조인으로 다시 쓰기(decorrelation)가 핵심인데 PostgreSQL은 이 부분이 약함 |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| `WHERE avg_score > 3`이 오류 | WHERE 단계에는 집계 결과가 아직 없음 | HAVING 사용. PostgreSQL은 HAVING에서 별칭 불가라 식을 반복 |
| PostgreSQL에서 `"Name"` 열을 못 찾음 | 큰따옴표는 식별자, 따옴표 없는 식별자는 소문자로 바뀜 | 열 이름을 소문자로 통일 |
| MySQL과 PostgreSQL의 문자열 비교 결과가 다름 | MySQL 기본 콜레이션은 대소문자 무시 | 콜레이션 명시 또는 LOWER() |
| CSV를 그냥 쓰면 안 되나? | 무결성(Wu-Tang Clan 표기 불일치), 동시 쓰기, 크래시 중 쓰기 | DBMS가 이 셋을 한 번에 해결 |

## 8. 확인 문제

1. 데이터 모델과 스키마의 차이를 한 문장으로 말해 보세요.

<details><summary>답</summary>
데이터 모델은 데이터를 표현하는 규칙(관계형, 문서형 등)이고, 스키마는 그 규칙으로 특정 데이터를 표현한 설계도(어떤 테이블에 어떤 열)입니다.
</details>

2. "앨범을 낸 적 없는 아티스트"를 관계 대수 연산 두 개로 표현하면?

<details><summary>답</summary>
π<sub>name</sub>(artist) − π<sub>name</sub>(artist ⋈ album). SQL로는 EXCEPT 또는 NOT EXISTS.
</details>

3. 관계 모델이 IMS 같은 계층형 DB보다 나았던 핵심 이유는?

<details><summary>답</summary>
데이터 독립성입니다. 저장 구조(트리, 해시, 인덱스)를 바꿔도 애플리케이션 쿼리를 고칠 필요가 없습니다. 관계끼리 포인터가 아니라 값으로 연결되기 때문에 가능합니다.
</details>
