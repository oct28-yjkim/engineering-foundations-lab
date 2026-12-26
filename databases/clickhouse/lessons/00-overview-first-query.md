# 00. ClickHouse 한눈에 보기 — 구성 요소와 첫 쿼리

[학습 순서](../learning-path.md) · [다음: 01 열 저장·자료형·압축 →](01-columns-and-types.md)

쇼핑몰에서 국가별로 구매가 몇 건 있었는지 집계했습니다. 결과는 다섯 줄입니다. 이번엔 구매 여부 대신 휴대폰으로 접속했는지를 기준으로 삼았더니 역시 다섯 줄이 나옵니다. 결과를 받아 보는 쪽에서는 두 요청이 비슷해 보이는데, 서버가 읽은 양도 비슷했을까요?

실습 데이터 50만 건을 놓고 비교해 보면 첫 쿼리는 65,536행을, 두 번째 쿼리는 50만 행을 읽었습니다. 이 차이를 이해하려면 **어떤 순서로 데이터를 저장해 두었는지** 살펴봐야 합니다. 이 테이블에서는 같은 종류의 행동이 가까이 모여 있어 구매 기록을 찾을 때 건너뛸 수 있는 구간이 많습니다.

ClickHouse는 데이터를 열마다 따로 저장하고, 정렬된 묶음으로 관리합니다. 첫 집계를 마치면 서버가 쿼리마다 남기는 기록인 `system.query_log`를 열어 봅시다. 화면에 돌려준 행 수와 그 답을 구하려고 읽은 행 수를 나란히 볼 수 있습니다.

[용어 사전](../glossary.md) · [공식 문서](https://clickhouse.com/docs/intro)

이 강의를 마치면:

- 서버 안의 구성 요소(접속 창구, 쿼리 처리기, 테이블 엔진, 저장소, 백그라운드 작업, system 테이블)가 각각 무엇을 하는지 말할 수 있습니다.
- Docker로 서버를 띄우고 `curl`만으로 쿼리를 보냅니다.
- 쿼리 하나가 **몇 행·몇 바이트를 읽었는지** `system.query_log`에서 직접 찾습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| OLAP | 매출 장부 전체를 훑어 합계 내기 | 국가별 구매 건수처럼 많은 행에서 합계나 개수를 계산하는 분석 작업 |
| 열 지향 저장 | 엑셀을 열 단위로 잘라 따로 보관 | 열마다 파일이 따로라서 쿼리에 쓴 열만 디스크에서 읽음 |
| 테이블 엔진 | 서랍장 종류 | 데이터를 어떻게 저장·합칠지 정하는 방식. 기본은 `MergeTree` |
| part | 한 번에 들어온 택배 상자 | INSERT 한 번으로 생기는 정렬된 데이터 묶음. 나중에 background merge로 합쳐짐 |
| 정렬 키 (`ORDER BY`) | 사전의 가나다 순서 | part 안의 정렬 기준이자 읽을 범위를 고르는 목차. 중복을 막지는 않음 |
| 블록 | 컨베이어 벨트 위 상자 하나 | 쿼리 실행 중 한 번에 처리하는 행 묶음(보통 수천~수만 행) |
| HTTP 인터페이스 (8123) | 웹 창구 | `curl`로 SQL을 보내는 입구 |
| Native 인터페이스 (9000) | 전용 창구 | `clickhouse-client`와 드라이버가 쓰는 빠른 바이너리 프로토콜 |
| system 테이블 | 서버의 계기판 | `system.parts`, `system.query_log`처럼 서버 상태를 SQL로 보는 가상 테이블 |

## 2. 구조

**그림 0-1. 물리 구조: clickhouse-server 프로세스 하나의 내부**

```mermaid
flowchart TB
    C1["curl / 브라우저"] -->|HTTP 8123| IF
    C2["clickhouse-client / 드라이버"] -->|Native 9000| IF
    subgraph Server["clickhouse-server 프로세스 하나"]
        IF["접속 창구<br/>인증·설정·쿼리 ID"]
        IF --> Q["쿼리 처리기<br/>파서 → Analyzer → 계획 → Pipeline"]
        Q --> E["테이블 엔진<br/>MergeTree 계열, MV, Dictionary"]
        E --> S[("저장소<br/>/var/lib/clickhouse<br/>part 디렉터리 · 열 파일")]
        BG["백그라운드 작업<br/>merge · mutation · TTL"] --> S
        SYS["system 테이블<br/>parts · query_log · merges · mutations"]
        Q -.기록.-> SYS
        BG -.기록.-> SYS
    end
```

**그림 0-2. 논리 구조: 데이터베이스·테이블 엔진·part 관계**

```mermaid
flowchart LR
    SRV["서버"] --> DB1["데이터베이스 l01 … l07<br/>강의별"]
    SRV --> SYS["데이터베이스 system<br/>parts · query_log …"]
    DB1 --> T1["테이블<br/>ENGINE = MergeTree"]
    DB1 --> V["Materialized View"]
    DB1 --> DI["Dictionary"]
    T1 --> PT["파티션"] --> PA["part<br/>바뀌지 않는 디렉터리"]
    PA --> COL["열 파일 .bin + mark"]
    V -. "INSERT마다 실행" .-> T1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class SRV,DB1,SYS ctrl
    class T1,PT,PA,COL store
    class V,DI proc
```

| 구성 요소 | 하는 일 | 이 코스에서 자세히 |
| --- | --- | --- |
| 접속 창구 | HTTP·Native 요청을 받고 사용자·권한·설정을 확인 | 00 |
| 저장 형식 | 열마다 파일, 압축, 자료형 | [01](01-columns-and-types.md) |
| MergeTree | part·granule·정렬 키·파티션으로 읽을 범위 줄이기 | [02](02-mergetree-parts-index.md) |
| 쿼리 처리기 | SQL을 실행 계획과 pipeline으로 바꿔 여러 스레드로 실행 | [03](03-query-execution.md) |
| 쓰기 경로 | INSERT → part, background merge, mutation·삭제 | [04](04-insert-merge-mutation.md) |
| 엔진 계열·MV | Replacing·Aggregating 엔진, Materialized View | [05](05-engines-and-mv.md) |
| JOIN·집계 | hash JOIN, Dictionary, 근사 집계 | [06](06-joins-and-aggregation.md) |
| 운영 | system 테이블로 진단, 장애 훈련, TTL·백업 | [07](07-operations.md) |

이 코스의 실습 서버는 **단일 노드 하나**입니다([compose.yaml](../compose.yaml)). 여러 노드 복제(Keeper, ReplicatedMergeTree, Distributed)는 [심화 07](../advanced/07-distributed-and-recovery.md)에서 설계합니다.

## 3. 동작 흐름: SELECT 한 번

**그림 0-3a. 동작 흐름: SELECT에 필요한 데이터 범위 좁히기**

```mermaid
sequenceDiagram
    autonumber
    participant U as curl
    participant H as HTTP 창구
    participant Q as 쿼리 처리기
    participant M as MergeTree
    U->>H: POST / (SQL, user, query_id)
    H->>Q: 인증 후 SQL 전달
    Q->>Q: 파싱 → 이름·타입 확정 → 실행 계획
    Q->>M: WHERE 조건과 필요한 열 목록
    M->>M: 파티션·정렬 키 목차로 읽을 granule 고르기
```

읽을 범위가 정해졌습니다. 다음에는 선택한 열과 블록만 읽습니다.

**그림 0-3b. 동작 흐름: 선택한 블록을 처리하고 결과 전송**

```mermaid
sequenceDiagram
    autonumber
    participant U as curl
    participant Q as 쿼리 처리기
    participant M as MergeTree
    participant D as 디스크 (part)
    participant L as system.query_log
    M->>D: 고른 granule의 필요한 열만 읽기
    D-->>Q: 압축 해제된 블록들
    Q->>Q: 여러 스레드가 블록을 집계 후 합침
    Q-->>U: 결과 (TSV, JSON 등)
    Q->>L: 읽은 행·바이트·시간·메모리 기록 (비동기)
```

- 4~6단계 덕분에 **전체를 다 읽지 않습니다.** 정렬 키 앞쪽 열 조건이면 읽는 행이 크게 줄고, 쓴 열만 읽기 때문에 바이트도 줄어듭니다.
- 10단계 기록은 몇 초 간격으로 디스크에 씁니다. 바로 보려면 `SYSTEM FLUSH LOGS`를 먼저 실행합니다(LAB의 `qlog` 함수가 해 줌).

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 서버 살아 있는지 | `curl http://127.0.0.1:8123/ping` → `Ok.` |
| 쿼리 보내기 (HTTP) | `curl -u lab:lab_password 'http://127.0.0.1:8123/' --data-binary 'SELECT 1'` |
| 쿼리 보내기 (Native) | `docker compose ... exec clickhouse clickhouse-client --query 'SELECT 1'` |
| 출력 형식 | `... FORMAT JSONEachRow`, `FORMAT CSV`, `FORMAT Pretty` |
| 테이블 목록·크기 | `SELECT name, engine, total_rows FROM system.tables WHERE database='lab'` |
| 테이블 정의 | `SHOW CREATE TABLE lab.events` |
| part 목록 | `SELECT name, rows FROM system.parts WHERE table='events' AND active` |
| 쿼리 기록 | `SELECT read_rows, read_bytes FROM system.query_log WHERE query_id='...'` |
| 쿼리별 설정 | URL `?max_threads=1` 또는 `SELECT ... SETTINGS max_threads=1` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　집계에 필요한 열 → 읽은 행 수와 바이트 수

1. **Skydive에 요청** “이 실습에서 ‘집계에 필요한 열’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 서버 띄우기’입니다.
3. **결과 확인** **읽은 행 수와 바이트 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** SELECT count() FROM events WHERE device = 'mobile'이 50만 행을 모두 읽은 이유는?

실행기 계획 · 출력 대조 7 / 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

기준 버전: ClickHouse 26.8.56.12(`compose.yaml`에 고정). 준비물은 Docker, curl, jq입니다(Ubuntu·Amazon Linux, Windows는 WSL2 안에서).

<!-- lab: skip reason="패키지 설치(준비 단계)" -->
```bash
# Ubuntu
sudo apt-get install -y curl jq
# Amazon Linux 2023
sudo dnf install -y jq   # curl은 기본 포함
```

### LAB 0-1. 서버 띄우기

저장소 루트에서 실행합니다. 첫 기동 때 [00_setup.sql](../sql/00_setup.sql)이 이벤트 50만 행을 만듭니다.

```bash
source databases/clickhouse/labs/env.sh   # chq, chj, newid, qlog, lab_up/lab_check/lab_down
lab_up                                    # docker compose up -d --wait + seed 확인
curl -s --noproxy '*' http://127.0.0.1:8123/ping
```

예상 출력:

<!-- lab: expect -->
```text
준비 완료: ClickHouse 26.8.56.12, lab.events 500000행
Ok.
```

`lab_up`은 `docker compose -f databases/clickhouse/compose.yaml up -d --wait clickhouse`를 실행하고 seed가 들어올 때까지 기다립니다.

Docker Hub에서 `429 Too Many Requests`가 나면 `docker login` 후 다시 받거나 잠시 뒤 재시도합니다.

### LAB 0-2. curl로 첫 쿼리

```bash
source databases/clickhouse/labs/env.sh   # chq, chj, newid, qlog 함수
chq "SELECT version(), timezone()"
chq "SELECT name, engine, total_rows, formatReadableSize(total_bytes) FROM system.tables WHERE database = 'lab'"
chj "SELECT 1 AS one, 'hello' AS s" | jq -c .
```

예상 출력:

<!-- lab: expect -->
```text
26.8.56.12	UTC
events	MergeTree	500000	11.27 MiB
{"one":1,"s":"hello"}
```

`chq`는 결과를 탭으로 구분한 텍스트(TSV)로, `chj`는 한 행에 JSON 하나로 돌려줍니다. 50만 행이 11 MiB밖에 안 되는 것은 열마다 압축하기 때문입니다([01](01-columns-and-types.md)).

### LAB 0-3. 테이블 정의와 part 보기

```bash
chq "SHOW CREATE TABLE events FORMAT TSVRaw" | head -20
chq "SELECT partition, name, rows, part_type FROM system.parts
     WHERE database = 'lab' AND table = 'events' AND active ORDER BY name"
```

예상 출력:

<!-- lab: expect -->
```text
CREATE TABLE lab.events
(
    `event_id` UInt64,
    `event_time` DateTime('UTC'),
    `event_date` Date MATERIALIZED toDate(event_time),
    `user_id` UInt32,
    `session_id` String,
    `event_type` LowCardinality(String),
    `country` LowCardinality(String),
    `device` LowCardinality(String),
    `revenue` Decimal(12, 2),
    `duration_ms` UInt32,
    `properties` Map(String, String)
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(event_time)
ORDER BY (event_type, event_date, user_id, event_time)
SETTINGS index_granularity = 8192
202601	202601_4_4_0	86545	Wide
202602	202602_6_6_0	77835	Compact
202603	202603_3_3_0	85045	Compact
202604	202604_2_2_0	83845	Compact
202605	202605_5_5_0	86245	Wide
202606	202606_1_1_0	80485	Compact
```

월별 파티션 6개에 part가 하나씩, 합계 50만 행입니다. part 이름 가운데 숫자(블록 번호)는 INSERT 처리 순서라 환경마다 다를 수 있습니다. `Wide`·`Compact`는 열을 파일 여러 개로 나눴는지 하나로 묶었는지의 차이입니다([01](01-columns-and-types.md)).

```bash
chq "SELECT count() AS parts, sum(rows) FROM system.parts WHERE database = 'lab' AND table = 'events' AND active"
```

예상 출력:

<!-- lab: expect -->
```text
6	500000
```

### LAB 0-4. 집계 쿼리

```bash
chq "SELECT event_type, count() AS n, sum(revenue) AS revenue
     FROM events GROUP BY event_type ORDER BY n DESC"
```

예상 출력:

<!-- lab: expect -->
```text
page_view	269761	0
add_to_cart	110148	0
search	100000	0
purchase	20091	2014073.39
```

seed는 고정된 규칙으로 만들기 때문에 이 숫자는 누구나 같습니다. 다르면 이전 볼륨이 남아 있는 것입니다([기존 환경 전환 안내](../../shared/compose-migration.md)).

### LAB 0-5. 쿼리가 실제로 읽은 양 보기

같은 모양의 쿼리를 **정렬 키 첫 열(`event_type`)** 조건과 **정렬 키에 없는 열(`device`)** 조건으로 실행해 비교합니다.

```bash
ID1=$(newid)
chq "SELECT country, count() FROM events WHERE event_type = 'purchase' GROUP BY country ORDER BY country" query_id=$ID1 use_query_condition_cache=0 >/dev/null
qlog $ID1

ID2=$(newid)
chq "SELECT country, count() FROM events WHERE device = 'mobile' GROUP BY country ORDER BY country" query_id=$ID2 use_query_condition_cache=0 >/dev/null
qlog $ID2
```

예상 출력:

<!-- lab: expect -->
```text
{"read_rows":65536,"read_bytes":"119.43 KiB","result_rows":5,"ms":5,"memory":"5.29 MiB"}
{"read_rows":500000,"read_bytes":"977.41 KiB","result_rows":5,"ms":5,"memory":"5.28 MiB"}
```

- `event_type` 조건: 정렬 키 목차로 purchase가 있는 granule만 골라 **65,536행(8 granule), 119 KiB** 만 읽었습니다. 시간(ms)·메모리는 장비마다 다릅니다.
- `device` 조건: 정렬 키에 없어서 **50만 행 전부(977 KiB)** 를 읽은 뒤 걸렀습니다.
- `use_query_condition_cache=0`은 26.8에서 기본으로 켜진 조건 캐시를 꺼서, 다시 실행해도 같은 숫자가 나오게 합니다([02](02-mergetree-parts-index.md)).

### LAB 0-6. 오류 메시지 읽기와 Native 클라이언트

```bash
chq "SELECT * FROM nope"; echo
docker compose -f databases/clickhouse/compose.yaml exec -T clickhouse \
  clickhouse-client --user lab --password lab_password --query "SELECT 'native-ok'"
```

예상 출력:

<!-- lab: expect -->
```text
Code: 60. DB::Exception: Unknown table expression identifier 'nope' in scope SELECT * FROM nope. Maybe you meant system.one?. (UNKNOWN_TABLE) (version 26.8.56.12 (official build))

native-ok
```

오류는 항상 `Code: 번호`와 이름(`UNKNOWN_TABLE`)으로 옵니다. 검색할 때는 이 이름을 씁니다. 자주 만나는 번호: 60 테이블 없음, 62 문법 오류, 241 메모리 한도 초과, 252 part가 너무 많음([07](07-operations.md)).

### 정리

이 강의는 아무것도 만들지 않았으므로 정리할 것이 없습니다. 서버는 다음 강의에서도 씁니다. 완전히 끄려면:

<!-- lab: skip reason="러너가 마지막에 lab_down 실행" -->
```bash
lab_down                                                        # 컨테이너·볼륨 삭제 (다음 lab_up 때 seed를 다시 만듦)
# docker compose -f databases/clickhouse/compose.yaml down      # 데이터 볼륨은 남기고 끄기만
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 한 행씩 자주 고치는 용도에 약함 | UPDATE·DELETE가 part를 다시 쓰는 작업이라 느리고 비동기 | 변경은 새 행 추가 + Replacing 엔진([05](05-engines-and-mv.md)) 또는 배치 mutation([04](04-insert-merge-mutation.md)) |
| primary key가 유일성을 보장하지 않음 | 같은 키 INSERT 두 번이면 두 행 | 중복 제거는 엔진·쿼리로 설계([02](02-mergetree-parts-index.md)) |
| 여러 문장 트랜잭션 없음 | 문장 사이에 실패하면 앞 문장 결과는 남음 | 한 번의 INSERT를 원자 단위로 설계, 재시도 시 중복 토큰([04](04-insert-merge-mutation.md)) |
| 작은 INSERT를 자주 하면 part가 쌓임 | merge가 못 따라가면 `TOO_MANY_PARTS`(252)로 INSERT 거부 | 수천 행 이상씩 묶거나 `async_insert=1` |
| query_log 기록이 바로 보이지 않음 | 방금 쿼리를 조회하면 빈 결과 | `SYSTEM FLUSH LOGS` 후 조회(`qlog`) |
| 실습 Compose는 단일 노드 | 복제·장애 조치는 실습 불가 | 다중 노드는 [심화 07](../advanced/07-distributed-and-recovery.md) |
| 이미지 태그 `26.8`은 패치가 바뀜 | 실행 시점마다 버전이 다를 수 있음 | `SELECT version()`을 실습 기록에 남김 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `curl: (7) Failed to connect` | `docker compose ... ps`로 컨테이너 상태, 다른 프로세스가 8123 포트를 쓰는지 |
| `Code: 516 ... Authentication failed` | 사용자·비밀번호(`lab` / `lab_password`), 이전 볼륨에 다른 계정이 남았는지 |
| `count()`가 500000이 아님 | 이전 볼륨 재사용 여부. [기존 환경 전환 안내](../../shared/compose-migration.md) |
| 프록시 환경에서 curl이 이상한 HTML 응답 | `--noproxy '*'`가 붙었는지(`chq`에는 포함) |
| 컨테이너가 바로 종료 | `docker compose -f databases/clickhouse/compose.yaml logs clickhouse` 마지막 줄 |

## 8. 더 보기

- [ClickHouse 소개와 열 지향 구조](https://clickhouse.com/docs/intro)
- [HTTP 인터페이스](https://clickhouse.com/docs/interfaces/http)
- [system.query_log](https://clickhouse.com/docs/operations/system-tables/query_log)
- [Docker 이미지 사용법](https://hub.docker.com/r/clickhouse/clickhouse-server)

## 확인 문제

1. `SELECT count() FROM events WHERE device = 'mobile'`이 50만 행을 모두 읽은 이유는?
2. 50만 행 테이블이 11 MiB밖에 안 되는 이유를 두 가지 말해 보세요.
3. 방금 실행한 쿼리를 `system.query_log`에서 찾았는데 안 나옵니다. 무엇을 먼저 해 볼까요?

<details><summary>답 보기</summary>

1. `device`는 정렬 키 `(event_type, event_date, user_id, event_time)`에 없어서 목차로 granule을 거를 수 없기 때문입니다. 모든 granule의 `device` 열을 읽은 뒤 조건을 검사합니다.
2. 열마다 따로 압축해서 같은 종류 값이 모여 압축이 잘 되고, `LowCardinality`처럼 반복 값이 많은 열을 작은 번호로 바꿔 저장하기 때문입니다.
3. 로그는 몇 초 간격으로 기록되므로 `SYSTEM FLUSH LOGS`를 실행한 뒤 다시 조회합니다. `type = 'QueryFinish'` 조건도 확인합니다.

</details>

---

[학습 순서](../learning-path.md) · [다음: 01 열 저장·자료형·압축 →](01-columns-and-types.md)
