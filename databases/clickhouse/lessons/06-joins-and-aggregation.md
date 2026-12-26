# 06. JOIN·집계·근사 딥다이브 — 오른쪽 테이블은 메모리로, 고유 수는 요약으로

[← 05 엔진·Materialized View](05-engines-and-mv.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·장애 훈련 →](07-operations.md)

[용어 사전](../glossary.md) · [공식 문서](https://clickhouse.com/docs/sql-reference/statements/select/join)

주문에 고객 이름을 붙였을 뿐인데 주문 건수가 늘었습니다. 고객 표에 같은 번호가 여러 번 나오면 **조인**이 일치하는 쌍을 모두 만들기 때문입니다. 키의 중복과 메모리 사용량을 확인하고, 고유 개수를 정확히 세는 방법과 근삿값을 구하는 방법을 비교합니다.

이 강의를 마치면:

- 중복 키 JOIN에서 행 수가 왜 늘어나는지 실측하고 ANY·SEMI·ANTI·IN으로 의도를 표현합니다.
- `join_algorithm`별 메모리 사용과 메모리 제한에서의 동작 차이를 확인합니다.
- Dictionary(`dictGet`)로 JOIN 없이 차원 값을 붙이고, 갱신 시점을 이해합니다.
- `uniq`·`uniqExact`·`uniqHLL12`와 `quantile`·`quantileExact`의 오차와 메모리를 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 왼쪽 / 오른쪽 테이블 | 줄 서는 손님 / 미리 펼쳐 둔 명단 | `A JOIN B`에서 B(오른쪽)를 먼저 메모리에 올리고 A(왼쪽)를 한 행씩 대조 |
| 해시 테이블 | 이름표별 서랍장 | 한쪽 표의 행을 키별로 메모리에 모아 두고 다른 쪽의 키와 일치하는 행을 빠르게 찾는 자료 구조 |
| multiplicity(곱 증가) | 한 손님이 명단에 3번 있으면 3번 입장 | 오른쪽에 같은 키가 n개면 왼쪽 1행이 n행이 됨 |
| `ANY LEFT JOIN` | 명단에서 처음 찾은 한 명만 | 왼쪽 행마다 오른쪽 매칭 1개만 붙임 (곱 증가 없음) |
| `SEMI JOIN` / `IN` | 명단에 있는 손님만 통과 | 오른쪽 열은 안 붙이고 "있는지"만 확인 |
| `ANTI JOIN` | 명단에 없는 손님만 통과 | 오른쪽에 키가 없는 왼쪽 행만 |
| `join_algorithm` | 대조 방법 선택 | `hash`, `parallel_hash`, `grace_hash`(디스크로 나눔), `full_sorting_merge`(정렬 후 맞대기) 등 |
| Dictionary | 메모리에 상주하는 조회표 | 테이블을 주기적으로 읽어 메모리에 올려 두고 `dictGet`으로 키 조회 |
| 근사 집계 | 표본 조사 | 정확한 집합 대신 작은 요약(HyperLogLog, 표본)으로 계산. 오차 대신 메모리·속도 이득 |
| `-If` 조합자 | 조건부 계산기 | `countIf(cond)`, `sumIf(x, cond)`처럼 집계에 조건을 붙임 |

## 2. 구조

**그림 6-1. 논리 구조: hash JOIN의 build·probe 단계와 Dictionary**

```mermaid
flowchart LR
    subgraph Build["1단계: 오른쪽 읽기"]
        R[("오른쪽 테이블")] --> HT["메모리 해시 테이블<br/>max_bytes_in_join 한도"]
    end
    subgraph Probe["2단계: 왼쪽 흘려보내기"]
        L[("왼쪽 테이블")] -->|블록 단위| P["키로 해시 테이블 조회"]
        HT --> P
        P --> O["결과 블록"]
    end
    D[("Dictionary<br/>메모리 상주")] -. dictGet: JOIN 없이 조회 .-> O
    O --> A["집계<br/>uniq, quantile, -If"]
```

**그림 6-2. 물리 구조: JOIN 중 서버 메모리 배치**

```mermaid
flowchart TB
    subgraph SRV["clickhouse-server 메모리"]
        HT[("오른쪽 테이블 해시 테이블<br/>쿼리마다 새로 만듦 · max_bytes_in_join")]
        DIC[("Dictionary<br/>서버 메모리에 상주 · 주기적 갱신")]
        TH["probe 스레드들<br/>왼쪽 블록 처리"]
    end
    RD[("오른쪽 테이블 part")] -- "1단계: 전부 읽기" --> HT
    LD[("왼쪽 테이블 part")] -- "2단계: 블록 단위" --> TH
    TH --> HT
    TH -. "dictGet" .-> DIC
    SRC[("Dictionary 원본<br/>테이블·파일·외부 DB")] -. "LIFETIME마다 다시 읽기" .-> DIC
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class TH proc
    class HT,DIC,RD,LD store
    class SRC ext
```

| join_algorithm | 방식 | 메모리 | 언제 |
| --- | --- | --- | --- |
| `hash` | 오른쪽 전체를 해시 테이블 1개로 | 오른쪽 크기만큼 | 오른쪽이 작을 때 (기본 후보) |
| `parallel_hash` | 오른쪽을 여러 해시 테이블로 나눠 병렬로 채움 | hash보다 약간 더 | 오른쪽이 중간 크기, 코어가 많을 때 (기본 후보) |
| `grace_hash` | 키로 버킷을 나누고 일부를 디스크에 | 한도 안에서 유지 | 오른쪽이 메모리보다 클 때 |
| `full_sorting_merge` | 양쪽을 키로 정렬한 뒤 맞대기 | 정렬 버퍼 | 양쪽이 이미 키 순서이거나 둘 다 클 때 |
| `direct` | Dictionary·Join 엔진에서 키 직접 조회 | 추가 없음 | 오른쪽이 Dictionary일 때 |

26.8 기본값은 `join_algorithm = 'direct,parallel_hash,hash,ie_join'`입니다. 쓸 수 있는 것 중 앞의 것을 고릅니다.

## 3. 동작 흐름: hash JOIN 한 번

**그림 6-3. 동작 흐름: hash JOIN 한 번**

```mermaid
sequenceDiagram
    autonumber
    participant Q as 쿼리
    participant R as 오른쪽 테이블
    participant H as 해시 테이블(메모리)
    participant L as 왼쪽 테이블
    participant A as 집계
    Q->>R: 필요한 열만 전부 읽기
    R->>H: 키별로 행 저장 (중복 키는 목록으로)
    alt 크기가 max_bytes_in_join 초과
        H-->>Q: 오류 191 (hash) / 디스크로 나눔 (grace_hash)
    end
    loop 왼쪽 블록마다
        L->>H: 키 조회
        H-->>A: 매칭된 오른쪽 행 수만큼 결과 행
    end
    A-->>Q: 최종 결과
```

- 오른쪽은 **끝까지 다 읽어야** 첫 결과가 나옵니다. 그래서 "작은 테이블을 오른쪽에" 두는 것이 기본 원칙입니다(26.8은 `query_plan_join_swap_table = auto`로 크기를 보고 바꾸기도 합니다).
- 오른쪽에 같은 키가 n개면 3단계 반복에서 왼쪽 1행이 n행이 됩니다. 이것이 JOIN 후 `sum`·`count`가 부풀려지는 가장 흔한 원인입니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 일반 JOIN | `FROM e JOIN u USING user_id` |
| 왼쪽 행마다 매칭 1개만 | `FROM e ANY LEFT JOIN u USING user_id` |
| 있는지만 확인 | `FROM e LEFT SEMI JOIN v USING user_id`, `WHERE user_id IN (SELECT ...)` |
| 없는 것만 | `FROM e LEFT ANTI JOIN v USING user_id` |
| 알고리즘 지정 | URL 파라미터 `join_algorithm=grace_hash` 또는 `SETTINGS join_algorithm='grace_hash'` |
| JOIN 메모리 한도 | `max_bytes_in_join`, `max_rows_in_join` |
| Dictionary 만들기 | `CREATE DICTIONARY d (...) PRIMARY KEY k SOURCE(CLICKHOUSE(...)) LAYOUT(FLAT()) LIFETIME(...)` |
| Dictionary 조회 | `dictGet('db.d', 'attr', toUInt64(key))`, `dictGetOrDefault(...)` |
| 고유 수 | `uniqExact`(정확), `uniq`·`uniqCombined`·`uniqHLL12`(근사) |
| 분위수 | `quantileExact`(정확), `quantile`(표본), `quantileTDigest` |
| 조건부·소계 | `countIf`, `sumIf`, `GROUP BY ... WITH ROLLUP` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　조인 방식과 근사 함수 → 정확한 값과의 차이 및 자원 사용

1. **Skydive에 요청** “이 실습에서 ‘조인 방식과 근사 함수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. 중복 키 JOIN으로 행이 곱해지는 것 보기’입니다.
3. **결과 확인** **정확한 값과의 차이 및 자원 사용**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 주문 50만 행을 쿠폰 테이블과 JOIN했더니 매출 합계가 원래보다 커졌습니다. 원인을 어떻게 확인하고 어떻게 고칠까요?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 시작합니다. 이 강의는 `l06` 데이터베이스만 만들고 `lab.events`(50만 행, 사용자 5만 명)는 읽기만 합니다. 예상 출력은 실측값입니다(실측: ClickHouse 26.8.56.12, 4 vCPU). `ms`·`memory`는 매번 조금씩 다릅니다.

```bash
source databases/clickhouse/labs/env.sh
chq "CREATE DATABASE IF NOT EXISTS l06"
```

### LAB 6-1. 중복 키 JOIN으로 행이 곱해지는 것 보기

사용자 표(`users`, 사용자당 1행)와 태그 표(`user_tags`, 사용자 절반은 태그가 2개)를 만듭니다.

```bash
chq "CREATE TABLE l06.users (user_id UInt32, country LowCardinality(String), tier LowCardinality(String))
     ENGINE = MergeTree ORDER BY user_id"
chq "INSERT INTO l06.users
     SELECT number + 1,
            arrayElement(['KR','US','JP','DE','SG'], cityHash64(concat(toString(number + 1), ':country')) % 5 + 1),
            if(number % 10 = 0, 'vip', 'normal')
     FROM numbers(50000)"
chq "CREATE TABLE l06.user_tags (user_id UInt32, tag String) ENGINE = MergeTree ORDER BY user_id"
chq "INSERT INTO l06.user_tags SELECT number + 1, 'a' FROM numbers(50000)"
chq "INSERT INTO l06.user_tags SELECT number + 1, 'b' FROM numbers(50000) WHERE number % 2 = 0"

chq "SELECT (SELECT count() FROM lab.events) AS events, (SELECT count() FROM l06.users) AS users, (SELECT count() FROM l06.user_tags) AS tags"
chq "SELECT count() FROM lab.events e JOIN l06.users u USING user_id"
chq "SELECT count() FROM lab.events e JOIN l06.user_tags t USING user_id"
chq "SELECT count() FROM lab.events e ANY LEFT JOIN l06.user_tags t USING user_id"
```

예상 출력:

<!-- lab: expect -->
```text
500000	50000	75000
500000
750000
500000
```

- 키가 유일한 `users`와 JOIN하면 50만 행 그대로입니다.
- `user_tags`와 JOIN하면 **75만 행**이 됩니다. 태그가 2개인 사용자의 이벤트가 2번씩 나왔습니다. 이 상태로 `sum(revenue)`를 하면 매출이 1.5배쯤 부풀려집니다.
- `ANY LEFT JOIN`은 왼쪽 행마다 매칭 1개만 붙여 50만 행을 유지합니다.

### LAB 6-2. SEMI·IN·ANTI, 그리고 ANY INNER JOIN의 함정

vip 사용자(10%)의 이벤트만, 또는 vip가 아닌 이벤트만 셉니다.

```bash
chq "SELECT count() FROM lab.events e LEFT SEMI JOIN (SELECT user_id FROM l06.users WHERE tier = 'vip') v USING user_id"
chq "SELECT count() FROM lab.events WHERE user_id IN (SELECT user_id FROM l06.users WHERE tier = 'vip')"
chq "SELECT count() FROM lab.events e LEFT ANTI JOIN (SELECT user_id FROM l06.users WHERE tier = 'vip') v USING user_id"
# 주의: ANY INNER JOIN
chq "SELECT count() FROM lab.events e ANY INNER JOIN l06.user_tags t USING user_id"
```

예상 출력:

<!-- lab: expect -->
```text
50000
50000
450000
50000
```

- SEMI JOIN과 `IN`은 같은 답(5만)이고, ANTI는 나머지(45만)입니다. 오른쪽 열이 필요 없으면 `IN`이 가장 읽기 쉽습니다.
- **`ANY INNER JOIN`은 50만이 아니라 5만**입니다. ClickHouse에서 `ANY INNER`는 오른쪽뿐 아니라 **왼쪽도 키마다 1행만** 남깁니다(사용자 5만 명 = 5만 행). "왼쪽 행은 다 두고 오른쪽 1개만"을 원하면 `ANY LEFT JOIN`을 씁니다.

### LAB 6-3. JOIN 알고리즘별 메모리와 한도 초과

같은 50만 행 테이블을 `event_id`로 자기 자신과 JOIN합니다(오른쪽도 50만 행).

```bash
Q="SELECT count(), sum(length(r.session_id)) FROM lab.events l JOIN lab.events r ON l.event_id = r.event_id"
for a in hash parallel_hash grace_hash full_sorting_merge; do
  ID=$(newid); echo "$a $(chq "$Q" query_id=$ID join_algorithm=$a | tr '\t' ' ') $(qlog $ID | jq -c '{ms, memory}')"
done
# 해시 테이블 한도를 약 4MB로 줄이면
for a in hash grace_hash full_sorting_merge; do
  echo "$a: $(chq "$Q" join_algorithm=$a max_bytes_in_join=4000000 2>&1 | cut -c1-110)"
done
```

예상 출력:

<!-- lab: expect -->
```text
hash 500000 6444450 {"ms":32,"memory":"30.80 MiB"}
parallel_hash 500000 6444450 {"ms":29,"memory":"38.33 MiB"}
grace_hash 500000 6444450 {"ms":57,"memory":"34.71 MiB"}
full_sorting_merge 500000 6444450 {"ms":42,"memory":"21.71 MiB"}
hash: Code: 191. DB::Exception: Limit for JOIN exceeded, max bytes: 3.81 MiB, current bytes: 4.88 MiB: While executi
grace_hash: 500000	6444450
full_sorting_merge: 500000	6444450
```

- 결과는 네 알고리즘 모두 같습니다. 이 크기에서는 시간 차이가 작고, 정렬 기반인 `full_sorting_merge`가 메모리를 가장 적게 씁니다.
- 해시 테이블 한도를 넘으면 `hash`는 **오류 191로 실패**합니다. `grace_hash`는 버킷을 나눠 디스크를 쓰고, `full_sorting_merge`는 해시 테이블 자체가 없어서 같은 한도에서도 끝까지 계산합니다.

### LAB 6-4. Dictionary로 JOIN 없이 차원 붙이기

```bash
chq "CREATE DICTIONARY l06.user_dict (user_id UInt64, country String, tier String)
     PRIMARY KEY user_id
     SOURCE(CLICKHOUSE(DB 'l06' TABLE 'users' USER 'lab' PASSWORD 'lab_password'))
     LAYOUT(FLAT()) LIFETIME(MIN 0 MAX 300)"
chq "SELECT dictGet('l06.user_dict', 'tier', toUInt64(user_id)) AS tier, count() AS events, sum(revenue) AS revenue
     FROM lab.events GROUP BY tier ORDER BY tier"
chq "SELECT name, status, element_count, formatReadableSize(bytes_allocated) AS mem FROM system.dictionaries WHERE database = 'l06'"

# 원본 테이블을 바꾸면 Dictionary는 언제 바뀔까
chq "ALTER TABLE l06.users UPDATE tier = 'vip' WHERE user_id = 12" mutations_sync=1
chq "SELECT (SELECT tier FROM l06.users WHERE user_id = 12) AS table_value, dictGet('l06.user_dict', 'tier', toUInt64(12)) AS dict_value"
chq "SYSTEM RELOAD DICTIONARY l06.user_dict"
chq "SELECT dictGet('l06.user_dict', 'tier', toUInt64(12)) AS dict_value"
```

예상 출력:

<!-- lab: expect -->
```text
normal	450000	1815599.78
vip	50000	198473.61
user_dict	LOADED	50000	2.50 MiB
vip	normal
vip
```

- `dictGet`은 행마다 메모리 배열을 바로 조회하므로 JOIN 단계가 없습니다. 5만 키가 2.5MiB를 차지합니다.
- 원본을 바꿔도 **Dictionary는 옛 값(`normal`)을 계속 돌려줍니다.** `LIFETIME`(여기서는 최대 300초) 안에 자동으로 다시 읽거나, `SYSTEM RELOAD DICTIONARY`로 즉시 다시 읽습니다.

### LAB 6-5. 고유 수: 정확 vs 근사

`event_id`는 정확히 50만 개입니다. 비교가 공정하도록 스레드 1개로 실행합니다.

```bash
for f in "uniqExact(event_id)" "uniq(event_id)" "uniqCombined(event_id)" "uniqHLL12(event_id)"; do
  ID=$(newid); echo "$f = $(chq "SELECT $f FROM lab.events" query_id=$ID max_threads=1)  memory $(qlog $ID | jq -r .memory)"
done
# 중간 상태(다른 서버나 MV로 넘길 때의 크기)
chq "SELECT length(toString(uniqExactState(event_id))) AS exact_bytes,
            length(toString(uniqState(event_id)))      AS uniq_bytes,
            length(toString(uniqHLL12State(event_id))) AS hll12_bytes
     FROM lab.events"
```

예상 출력:

<!-- lab: expect -->
```text
uniqExact(event_id) = 500000  memory 17.16 MiB
uniq(event_id) = 502643  memory 4.14 MiB
uniqCombined(event_id) = 503065  memory 4.20 MiB
uniqHLL12(event_id) = 497813  memory 4.13 MiB
4000003	251308	2651
```

| 함수 | 결과 | 오차 | 상태 크기 |
| --- | --- | --- | --- |
| `uniqExact` | 500,000 | 0 | 약 4 MB (값 50만 개 × 8바이트) |
| `uniq` | 502,643 | +0.53% | 약 250 KB |
| `uniqCombined` | 503,065 | +0.61% | — |
| `uniqHLL12` | 497,813 | −0.44% | 약 2.6 KB |

정확한 값은 고유 값 수에 비례해 커지고, 근사 함수는 거의 고정 크기입니다. 05 강의의 `uniqState`처럼 미리 집계해 저장하거나 여러 서버에서 합칠 때 이 차이가 커집니다. 근사 함수는 같은 입력에 같은 결과를 냅니다(무작위가 아님).

### LAB 6-6. 분위수와 조건부·소계 집계

```bash
chq "SELECT quantileExact(0.99)(duration_ms) AS p99_exact, quantile(0.99)(duration_ms) AS p99_sample, quantileTDigest(0.99)(duration_ms) AS p99_tdigest FROM lab.events"
chq "SELECT country,
            countIf(event_type = 'purchase') AS purchases,
            sumIf(revenue, event_type = 'purchase') AS revenue,
            round(purchases / uniqExact(session_id), 3) AS conv
     FROM lab.events GROUP BY country WITH ROLLUP ORDER BY country"
```

예상 출력:

<!-- lab: expect -->
```text
5000	5009	5000.3125
	20091	2014073.39	0.201
DE	4086	413686.07	0.201
JP	4000	398322.8	0.201
KR	3923	390467.12	0.198
SG	4069	415362.66	0.204
US	4013	396234.74	0.2
```

- `quantile`은 최대 8,192개 표본으로 계산해서 **실행할 때마다 값이 조금 바뀝니다**(이전 실행에서는 4997). 매번 같은 값이 필요하면 `quantileExact`나 `quantileTDigest`를 씁니다.
- `WITH ROLLUP`은 국가가 빈 값인 **전체 합계 행**을 추가합니다. `-If` 조합자로 WHERE 없이 한 번의 스캔에서 여러 조건 집계를 냅니다.

### 정리

```bash
chq "DROP DATABASE IF EXISTS l06"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 오른쪽 테이블은 메모리에 올라감(hash 계열) | 오른쪽이 크면 메모리 초과(오류 241) 또는 `max_bytes_in_join` 초과(오류 191) | 작은 쪽을 오른쪽에, 필요한 열만 서브쿼리로 골라서. 큰 JOIN은 `grace_hash`·`full_sorting_merge` |
| 중복 키는 행을 곱함 | JOIN 후 `sum`·`count`가 부풀려짐 | JOIN 전 오른쪽 키의 `count() = uniqExact(key)` 확인, 필요하면 `ANY LEFT JOIN`이나 미리 집계 |
| `ANY INNER JOIN`은 양쪽 모두 키당 1행 | 왼쪽 행이 사라짐 | 왼쪽을 모두 유지하려면 `ANY LEFT JOIN` |
| 매칭 없는 LEFT JOIN 열은 NULL이 아니라 기본값 | 숫자 0, 문자열 `''`로 채워져 진짜 0과 구분 안 됨 | `join_use_nulls = 1` 설정 또는 매칭 여부를 별도 열로 |
| Dictionary는 주기적으로만 갱신 | `LIFETIME` 사이에는 옛 값 | 갱신이 중요하면 짧은 LIFETIME 또는 변경 후 `SYSTEM RELOAD DICTIONARY` |
| Dictionary는 메모리 상주 | 키가 많으면 서버 메모리를 계속 차지(`FLAT`은 최대 키 값 기준 배열) | `system.dictionaries.bytes_allocated` 확인, 큰 키는 `HASHED` 레이아웃 |
| 근사 고유 수의 오차 | 수십만 단위에서 ±0.5% 내외 | 정산·과금처럼 정확해야 하는 값은 `uniqExact` |
| `quantile`은 표본 기반 | 실행마다 값이 다름 | 재현이 필요하면 `quantileExact`(메모리 큼) 또는 `quantileTDigest` |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| JOIN 후 합계가 너무 큼 | 오른쪽 키 중복: `SELECT key, count() FROM 오른쪽 GROUP BY key HAVING count() > 1 LIMIT 5` |
| JOIN 후 행이 너무 적음 | `INNER`인지 `LEFT`인지, `ANY INNER`를 쓰지 않았는지 |
| `Limit for JOIN exceeded` (191) | 오른쪽 크기, `max_bytes_in_join`. `join_algorithm`을 `grace_hash`나 `full_sorting_merge`로 |
| `Memory limit exceeded` (241) | `system.query_log`의 `memory_usage`, 오른쪽에 불필요한 열이 있는지 |
| `dictGet` 값이 옛날 값 | `system.dictionaries`의 `last_successful_update_time`, `LIFETIME` |
| 근사 집계 값이 리포트마다 다름 | `quantile`(표본) 사용 여부. `uniq` 계열은 같은 입력이면 같은 값이므로 입력 범위 차이를 확인 |

## 8. 더 보기

- [JOIN 문법과 종류](https://clickhouse.com/docs/sql-reference/statements/select/join)
- [join_algorithm 설정](https://clickhouse.com/docs/operations/settings/settings)
- [Dictionary](https://clickhouse.com/docs/sql-reference/dictionaries)
- [uniq 계열 함수](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/uniq)
- [quantile 함수](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/quantile)
- 원리를 더 깊이: [심화 04 JOIN·집계·근사 알고리즘](../advanced/04-joins-and-aggregation.md)

## 확인 문제

1. 주문 50만 행을 쿠폰 테이블과 JOIN했더니 매출 합계가 원래보다 커졌습니다. 원인을 어떻게 확인하고 어떻게 고칠까요?
2. 오른쪽 테이블이 서버 메모리보다 커서 JOIN이 실패합니다. 쿼리를 바꾸지 않고 시도할 수 있는 설정은?
3. 일별 방문자 수를 `uniqExact`로 구해 더하면 월 방문자 수가 될까요? 대신 무엇을 해야 할까요?

<details><summary>답 보기</summary>

1. 쿠폰 테이블에 같은 주문 키가 여러 행 있어서 주문 행이 곱해진 것입니다. `SELECT order_id, count() FROM coupons GROUP BY order_id HAVING count() > 1`로 확인하고, 쿠폰을 주문별로 먼저 집계하거나 `ANY LEFT JOIN`으로 1개만 붙입니다.
2. `join_algorithm = 'grace_hash'`(디스크로 나눔) 또는 `'full_sorting_merge'`(정렬 후 맞대기)로 바꿉니다. 오른쪽에서 필요한 열만 고르는 것도 함께 합니다.
3. 안 됩니다. 여러 날 방문한 사람이 중복으로 세어집니다. 일별로 `uniqState`를 저장해 두고 월 단위로 `uniqMerge`하거나, 월 범위에서 바로 `uniq`/`uniqExact`를 계산합니다.

</details>

---

[← 05 엔진·Materialized View](05-engines-and-mv.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·장애 훈련 →](07-operations.md)
