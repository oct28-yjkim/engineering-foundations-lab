# 00. 현대 OLAP 시스템 — 쿼리 하나가 지나가는 길

[학습 순서](../learning-path.md) · [다음: 01 저장 레이아웃 →](01-storage-layout.md)

매출 보고서를 만드는 프로그램을 바꾸려면 지금까지 쌓인 판매 내역도 전부 옮겨야 할까요? 파일 형식을 두 프로그램이 모두 읽을 수 있다면, 데이터를 제자리에 둔 채 계산만 다른 프로그램에 맡겨 볼 수 있습니다.

실습에서는 판매 내역 500만 건이 담긴 `sales.parquet` 파일 하나를 DuckDB와 ClickHouse로 각각 읽습니다. 수량과 단가를 곱해서 더한 값은 두 쪽 모두 반올림하면 7,502,225,515입니다. 답이 같다는 걸 확인하고 나면 더 재미있는 비교를 할 수 있습니다. **같은 파일을 읽고 같은 답을 내는 과정도 같을까요?**

두 엔진이 작업 순서를 적어 놓은 실행 계획을 펼쳐서 파일을 읽는 단계와 합계를 계산하는 단계를 찾아봅시다. 이 작은 실험에서 파일이 있는 폴더를 여러 컴퓨터가 함께 읽는 저장소로 바꾸면 저장과 계산을 따로 늘릴 수 있는 이유도 보입니다.

[용어 사전](../glossary.md#00-현대-olap-시스템) · 원 강의 [#01 Modern Analytical Database Systems](https://www.youtube.com/watch?v=5J-I8Mj8tss) (69분) · 필수 논문 [Lakehouse (CIDR 2021)](https://15721.courses.cs.cmu.edu/spring2024/papers/01-modern/armbrust-cidr21.pdf)

이 강의를 마치면:

- 모놀리식 DW → 데이터 레이크 → 레이크하우스로 바뀐 이유를 "누가 파일 형식과 카탈로그를 쥐고 있나"로 설명합니다.
- SQL 한 줄이 파서 → 바인더 → 옵티마이저 → 물리 계획 → 스케줄러 → 실행 엔진을 지나는 순서를 DuckDB·ClickHouse 실행 계획으로 확인합니다.
- shared-nothing과 shared-disk가 장애·확장·비용에서 어떻게 다른지 표로 말합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| OLTP | 편의점 계산대 | 한 번에 몇 행을 넣고 고치는 업무 처리 |
| OLAP | 월말 결산 | 개별 거래 내역을 모아 기간별 매출이나 상품별 판매량을 계산하는 분석 작업 |
| 데이터 웨어하우스(DW) | 본사 기록 보관실 | 여러 업무 DB의 데이터를 모아 둔 분석용 DB |
| ETL | 이삿짐 포장·운반·정리 | 업무 DB에서 꺼내(Extract) 바꿔(Transform) DW에 넣기(Load) |
| 데이터 레이크 | 창고에 상자째 쌓기 | 스키마·승인 없이 S3에 파일을 그냥 올림 |
| 레이크하우스 | 창고 + 재고 장부 | 레이크 파일 위에 카탈로그·트랜잭션·통계를 얹은 것 |
| Shared-nothing | 각자 자기 서랍만 씀 | 노드마다 CPU·메모리·디스크를 갖고 데이터 일부를 책임 |
| Shared-disk | 공용 창고 하나 | 모든 노드가 같은 저장소(S3)를 읽고, 노드는 계산만 |
| 카탈로그 | 도서관 인덱스 카드 | 어떤 테이블이 어떤 파일·스키마·통계로 되어 있는지 기록 |
| 물리 계획 | 작업 지시서 | 어떤 알고리즘(해시 조인 등)으로 어떤 순서로 실행할지 정한 트리 |

## 2. 구조: 레이크하우스형 OLAP 시스템

**그림 0-1. 논리 구조: 레이크하우스형 OLAP 시스템의 구성 요소**

```mermaid
flowchart TB
    U["사용자 SQL / DataFrame / Arrow"] --> FE
    subgraph FE["프런트엔드"]
        P["파서"] --> B["바인더<br/>(카탈로그로 이름 확인)"] --> O["옵티마이저"]
    end
    O --> PL["물리 계획 (DAG)"]
    PL --> S["스케줄러<br/>(태스크를 워커에 배정)"]
    S --> W1["워커 1<br/>실행 엔진 + 로컬 캐시"]
    S --> W2["워커 2"]
    S --> W3["워커 N"]
    W1 & W2 & W3 <--> OS[("객체 저장소 S3<br/>Parquet·ORC 파일")]
    CAT[("카탈로그<br/>스키마·파일 목록·통계")] -.-> B
    CAT -.-> O
    W1 & W2 & W3 <-.중간 결과 교환.-> W2
```

**그림 0-2. 물리 구조: 클라우드에 놓인 코디네이터·워커·저장소**

```mermaid
flowchart TB
    CL["클라이언트"] --> CO["코디네이터 노드<br/>파서 · 옵티마이저 · 스케줄러"]
    CO --- CAT[("카탈로그 서비스<br/>별도 DB")]
    subgraph WK["워커 VM 여러 대"]
        W1["워커 1<br/>로컬 NVMe 캐시"]
        W2["워커 2"]
        W3["워커 N"]
    end
    CO --> W1
    CO --> W2
    CO --> W3
    W1 <-- "셔플 (네트워크)" --> W2
    W1 -- "HTTP range 요청" --> S3[("객체 저장소<br/>다른 서비스 · 다른 장애 영역")]
    W2 --> S3
    W3 --> S3
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CL ext
    class CO ctrl
    class W1,W2,W3 proc
    class CAT,S3 store
```

| 부품 | 하는 일 | 이 코스에서 |
| --- | --- | --- |
| 파일 형식 | 디스크 위 데이터 배치와 압축 | [01](01-storage-layout.md), [02](02-encoding-compression.md) |
| 실행 엔진 | 연산자를 벡터 단위로 돌림 | [03](03-execution-models.md), [04](04-vectorization-simd.md), [05](05-compilation.md) |
| 스케줄러 | 태스크를 코어·노드에 나눔 | [06](06-scheduling.md) |
| 조인 | 가장 비싼 연산자 | [07](07-hash-joins.md), [08](08-multiway-joins.md) |
| 프런트엔드 | UDF, 결과 전송 프로토콜 | [09](09-udf-networking.md) |
| 옵티마이저 | 계획 고르기, 비용 추정 | [10](10-optimizer.md), [11](11-cost-models.md) |
| 실제 시스템 | BigQuery·Photon·Snowflake·DuckDB·Yellowbrick·Redshift | [12](12-cloud-warehouses.md), [13](13-duckdb-yellowbrick-redshift.md) |

## 3. 동작 흐름: SQL 한 줄의 여행

**그림 0-3a. 동작 흐름: SQL에서 물리 계획 만들기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant F as 파서·바인더
    participant O as 옵티마이저
    participant S as 스케줄러
    C->>F: SELECT region, sum(...) FROM sales JOIN stores ...
    F->>F: 토큰 → 구문 트리, 카탈로그로 테이블·열·타입 확인
    F->>O: 논리 계획
    O->>O: 필터 내리기, 조인 순서, 해시 조인 선택 (통계가 없으면 추정이 틀림)
    O->>S: 물리 계획(트리 또는 DAG)
```

물리 계획이 정해지면 실행할 작업을 워커에 나눠 줍니다.

**그림 0-3b. 동작 흐름: 계획을 나눠 실행하고 결과 합치기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant S as 스케줄러
    participant W as 워커들
    participant St as S3
    S->>W: 파이프라인을 태스크로 쪼개 배정
    W->>St: 필요한 파일의 필요한 열·row group만 바이트 범위로 읽기
    W->>W: 스캔 → 필터 → 조인 build/probe → 부분 집계
    W-->>S: 부분 결과 교환·합치기
    S-->>C: 최종 결과
```

강의에서 강조하는 포인트 세 가지입니다.

1. **계획은 트리보다 DAG가 낫다.** 서브쿼리 결과를 두 곳에서 재사용하려면 부모가 둘인 노드가 필요하지만, 많은 시스템은 아직 트리만 씁니다.
2. **레이크 파일에는 통계가 없을 수 있다.** 누군가 S3에 파일을 올렸을 뿐이라 옵티마이저 추정이 틀리기 쉽고, 그래서 실행 중에 계획을 고치는 **적응형 실행**이 중요해집니다([10강](10-optimizer.md)).
3. **중간 결과는 S3에 두지 않는다.** 느리고 요청마다 돈이 듭니다. 워커의 메모리·로컬 디스크에 두고, 쿼리가 끝나면 버립니다. Snowflake 분석에 따르면 쿼리가 만드는 중간 데이터 양은 입력 크기나 실행 시간과 거의 상관이 없습니다.

## 4. 기능 한눈에: 세대별 비교

**세대별 대표 시스템과 저장 위치**

| 세대 | 대표 | 저장 |
| --- | --- | --- |
| 모놀리식 DW (2000s) | Teradata, Vertica, Greenplum, Netezza, MonetDB | shared-nothing |
| 데이터 레이크 (2010s) | Hadoop/HDFS, S3 + Hive | 분산 파일 |
| 레이크하우스 (2020s) | Databricks, Snowflake, BigQuery | shared-disk (S3) |
| 조합형(composable) | Velox, Arrow, DataFusion, Calcite | 무관 |

**파일 형식과 핵심 차이**

| 세대 | 형식·카탈로그 | 강의에서 짚은 점 |
| --- | --- | --- |
| 모놀리식 DW (2000s) | 자체 형식, DB가 독점 | Vertica·Greenplum은 PostgreSQL 포크, Netezza는 FPGA로 순차 스캔 가속 |
| 데이터 레이크 (2010s) | Parquet·ORC, 수동 카탈로그 | 승인 없이 파일부터 올림. 파일을 카탈로그에 알려야 쿼리 가능 |
| 레이크하우스 (2020s) | Parquet + Delta/Iceberg 카탈로그 | 증분 갱신·트랜잭션·통계를 자동화. "마케팅 용어" 측면도 있음 |
| 조합형(composable) | 표준 형식 공유 | 부품끼리 타입(32/64비트 정수, decimal) 불일치가 골칫거리 |

| 비교 | Shared-nothing | Shared-disk |
| --- | --- | --- |
| 데이터 위치 | 노드 로컬 디스크, 키로 분할 | 객체 저장소, 노드는 캐시만 |
| 노드 추가 | 데이터 재분배 필요(느림) | 카탈로그의 파일→워커 배정만 바꿈 |
| 장애 | 복제본 관리도 DB 몫 | 내구성은 S3가 책임 |
| 장점 | 로컬 I/O라 빠를 수 있음 | 운영 단순, 계산·저장 따로 과금, S3 개선을 공짜로 얻음 |
| 현황 | 원조(1980s Stonebraker 용어) | 최근 10년 OLAP 대부분. Yellowbrick도 전환 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 데이터에 대한 엔진 선택 → 공유된 데이터 파일과 달라진 실행 절차

1. **Skydive에 요청** “이 실습에서 ‘같은 데이터에 대한 엔진 선택’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 실습 데이터와 서버 준비’입니다.
3. **결과 확인** **공유된 데이터 파일과 달라진 실행 절차**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** shared-nothing 클러스터에 노드 1대를 추가할 때와 shared-disk에서 추가할 때, 각각 무엇을 옮겨야 하나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

모든 LAB은 **저장소 루트**에서 bash로 실행합니다. 처음 한 번 [LAB 환경 준비](../labs/README.md)를 끝내 두세요.

### LAB 0-1. 실습 데이터와 서버 준비

```bash
source databases/olap-internals/labs/env.sh
lab_up           # 아래 세 단계를 차례로(이미 했으면 건너뜀)
                 #  olap_data    DuckDB: sales 500만 행 등 4개 테이블 + Parquet 내보내기 (약 5초)
                 #  olap_up      ClickHouse 26.8 서버 (Docker)
                 #  olap_ch_load 같은 Parquet 파일을 ClickHouse 테이블로 적재
```

예상 출력:

<!-- lab: expect -->
```text
edges	292419
products	10000
sales	5000000
stores	200
```

### LAB 0-2. 한 파일, 두 엔진 (shared-disk 축소판)

```bash
ls -lh "$OLAP_WORK/data/"*.parquet
dq "SELECT count(*), round(sum(price * qty)) FROM 'data/sales.parquet'"
chq "SELECT count(), round(sum(price * qty)) FROM file('olap/sales.parquet')"
```

두 엔진이 **같은 Parquet 파일**을 읽어 같은 답(5000000, 7502225515)을 냅니다. 파일은 그대로 두고 계산 엔진만 바꾸는 것, 이것이 레이크하우스의 출발점입니다. 실제 서비스에서는 `$OLAP_WORK/data` 자리에 S3 버킷이 옵니다.

### LAB 0-3. 쿼리가 지나가는 단계 보기 (DuckDB)

```bash
dq "SET explain_output = 'all';
EXPLAIN SELECT s.region, round(sum(f.price * f.qty)) AS revenue
FROM sales f JOIN stores s USING (store_id)
WHERE f.status = 'paid'
GROUP BY s.region ORDER BY revenue DESC" | grep -E '^╭─' | sed 's/[─╭╮┬┴]//g'
```

출력이 세 덩어리로 나옵니다.

| 덩어리 | 무엇 | 확인할 것 |
| --- | --- | --- |
| 1번째 | 최적화 전 논리 계획 | `Filter`가 `Comparison Join` **위**에 있음(SQL 그대로) |
| 2번째 | 최적화 후 논리 계획 | 필터가 sales 스캔 안(`Filters: status = 'paid'`)으로 내려감 |
| 3번째 | 물리 계획 | `Comparison Join`이 `Hash Join`, `Aggregate`가 `Hash Group By`로 바뀜 |

필터 위치를 보려면 `| grep -E '^╭─'`를 빼고 전체를 봅니다.

### LAB 0-4. 같은 쿼리를 ClickHouse의 단계로 보기

```bash
Q="SELECT s.region, round(sum(f.price * f.qty)) AS revenue
FROM sales f JOIN stores s USING (store_id) WHERE f.status = 'paid'
GROUP BY s.region ORDER BY revenue DESC"
chq "EXPLAIN AST $Q" | head -8          # 파서 결과: 구문 트리
chq "EXPLAIN PLAN $Q"                    # 논리·물리 계획 단계(Expression, Aggregating, Join, ReadFromMergeTree)
chq "EXPLAIN PIPELINE $Q" | head -20     # 실행 엔진이 실제로 띄우는 처리기와 병렬도(× 4)
```

`EXPLAIN PIPELINE`에서 `AggregatingTransform × 4`, `MergeTreeSelect(...) × 4`처럼 **× 4**가 보입니다. 4코어에 같은 연산자 인스턴스를 4개 띄운다는 뜻이고, [06강](06-scheduling.md)의 병렬 실행이 이것입니다. `BuildRuntimeFilter`는 조인 build 쪽에서 만든 필터를 probe 쪽 스캔에 미리 거는 장치입니다([10강](10-optimizer.md)의 적응형 기법).

### LAB 0-5. OLTP식 질문 vs OLAP식 질문

```bash
dqt "SELECT * FROM sales WHERE sale_id = 4242424"
dqt "SELECT status, count(*), round(avg(price), 2) FROM sales GROUP BY status"
```

| 질문 | 읽는 양 | 예상 시간(4코어) |
| --- | --- | --- |
| 한 행 찾기 | row group 하나(zone map으로 나머지 건너뜀) | 약 0.005초 |
| 전체 집계 | 500만 행 × 2열 | 약 0.015~0.05초 |

인덱스가 없어도 `sale_id`가 정렬된 채 들어가 있어서 한 행 찾기가 빠릅니다. 정렬 순서가 왜 중요한지는 [01강](01-storage-layout.md)에서 측정합니다.

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| S3 요청은 건당 지연(수십 ms)과 비용 | 작은 파일 수만 개면 요청 수에 묻힘 | 파일을 수백 MB 단위로 합치고 row group 통계로 건너뛰기 |
| 레이크 파일에 통계 없음 | 조인 순서·메모리 예측이 틀림 | 적응형 실행, 카탈로그(Iceberg 등)에 통계 기록 |
| 조합형 부품 간 타입 차이 | decimal 자릿수·정수 폭 변환에서 오류 | Arrow·Substrait 같은 공통 표현 사용 |
| shared-disk 첫 읽기는 원격 | 캐시가 비면 느림(cold) | 측정할 때 첫 실행과 반복 실행을 구분 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `olap_up`이 실패 | `docker compose version`, 포트 18123 사용 중인지(`ss -ltn`) |
| `chq`가 `Couldn't connect` | `docker ps`로 컨테이너 Healthy 여부 |
| `file('olap/...')`에서 파일 없음 | `olap_data`를 먼저 했는지, `$OLAP_WORK/data`에 Parquet이 있는지 |
| DuckDB가 `Could not set lock` | 다른 터미널에서 `olap.duckdb`를 열어 둔 DuckDB를 닫기 |

## 확인 문제

1. 데이터 레이크와 레이크하우스의 차이를 "카탈로그"라는 말을 넣어 한 문장으로 설명하세요.
2. shared-nothing 클러스터에 노드 1대를 추가할 때와 shared-disk에서 추가할 때, 각각 무엇을 옮겨야 하나요?
3. LAB 0-3에서 필터가 조인 아래로 내려가면 무엇이 줄어드나요?
4. 중간 결과를 S3에 저장하지 않는 이유 두 가지는?

<details><summary>답</summary>

1. 레이크는 파일만 쌓인 상태라 누가 어떤 파일이 어떤 테이블인지 카탈로그에 직접 알려야 하고, 레이크하우스는 카탈로그·트랜잭션·통계 관리까지 자동으로 붙인 것입니다.
2. shared-nothing은 기존 노드의 데이터 일부를 새 노드로 실제로 복사해야 하고, shared-disk는 카탈로그에서 "어느 워커가 어느 파일을 맡나" 배정만 바꿉니다(데이터는 S3에 그대로).
3. 조인으로 들어가는 sales 행 수(500만 → 약 475만)와 그만큼의 해시 probe·복사 비용이 줄어듭니다.
4. 느리고(원격 왕복), 요청·저장마다 돈이 들며, 쿼리가 끝나면 필요 없는 일회성 데이터라 S3의 내구성이 필요 없습니다.

</details>
