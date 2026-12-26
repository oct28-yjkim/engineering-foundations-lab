# 12. 클라우드 웨어하우스 — BigQuery, Databricks Photon, Snowflake

[학습 순서](../learning-path.md) · [← 11 비용 모델](11-cost-models.md) · [다음: 13 DuckDB·Yellowbrick·Redshift →](13-duckdb-yellowbrick-redshift.md)

[용어 사전](../glossary.md#12-클라우드-웨어하우스) · 원 강의 [#17 Google BigQuery/Dremel](https://www.youtube.com/watch?v=VOZax1tbvxw), [#18 Databricks Photon](https://www.youtube.com/watch?v=PwnUf6_0H0k), [#19 Snowflake](https://www.youtube.com/watch?v=NhWp1bTG0Cw) · 필수 논문 [Dremel: A Decade of Interactive SQL Analysis at Web Scale (VLDB 2020)](https://15721.courses.cs.cmu.edu/spring2024/papers/17-bigquery/p3461-melnik.pdf), [Photon (SIGMOD 2022)](https://15721.courses.cs.cmu.edu/spring2024/papers/18-databricks/sigmod_photon.pdf), [The Snowflake Elastic Data Warehouse (SIGMOD 2016)](https://15721.courses.cs.cmu.edu/spring2024/papers/19-snowflake/p215-dageville-snowflake.pdf)

여러 서버에서 매출을 나눠 계산하면 중간 결과를 옮기는 시간까지 걸립니다. BigQuery가 중간 결과를 교환하는 방식, Photon이 여러 행을 한꺼번에 계산하는 방식, Snowflake가 이미 읽은 데이터를 다시 쓰는 방식을 비교합니다.

이 강의를 마치면:

- 세 시스템에서 계산하는 곳과 데이터를 저장하는 곳을 구분하고, 공통점과 차이점을 말합니다.
- shuffle join과 broadcast join의 전송량을 계산해 BigQuery가 실행 중 전략을 바꾸는 근거를 이해합니다.
- consistent hashing이 웨어하우스 크기를 바꿀 때 캐시를 얼마나 지키는지, Photon식 배치 단위 적응이 왜 필요한지 측정합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Stage | 공정 단계 | 셔플 사이에 있는 실행 구간. 단계마다 워커 수를 따로 정할 수 있음 |
| Shuffle | 택배 분류 센터 | 키 해시로 행을 다시 나눠 같은 키를 같은 워커로 보냄 |
| Broadcast join | 작은 표를 전원에게 복사 | 작은 테이블 전체를 모든 노드에 보내 큰 테이블은 안 움직임 |
| 동적 재분할 | 너무 큰 상자를 쪼개 다시 배정 | 셔플 파티션이 쏠리면 실행 중에 더 잘게 나눔 |
| Capacitor | BigQuery 열 파일 형식 | Dremel 레코드 분해(repetition/definition level) 기반([02강](02-encoding-compression.md)) |
| Photon | Spark 안의 C++ 엔진 | Spark 실행기 안에서 여러 행을 묶어 계산하는 엔진. 실행기의 JVM이 JNI로 호출합니다. |
| Micro-adaptivity | 배치마다 맞춤 처리 | "이 배치는 전부 ASCII", "NULL 없음"이면 빠른 경로 사용 |
| Virtual warehouse | 빌려 쓰는 계산 팀 | Snowflake의 EC2 워커 묶음. 켜져 있는 시간만큼 과금 |
| Micro-partition | 작은 불변 파일 | Snowflake 저장 단위(비압축 50~500MB), min/max로 건너뛰기 |
| Consistent hashing | 원형 시계판에 자리 배정 | 워커를 늘리고 줄여도 이동하는 파일이 약 1/N |

## 2. 구조: 세 시스템의 실행 위치와 저장소 { #2-구조-세-시스템-한-장-비교 }

**그림 12-1a. 물리 구조: BigQuery에서 작업을 나누는 위치**

```mermaid
flowchart TB
    A["Dremel 루트·중간 서버"] -->|"작업 분배"| B["첫 단계 워커"]
    B -->|"중간 결과"| S["메모리 셔플 서비스"]
    S -->|"재분배"| C["다음 단계 워커"]
```

Capacitor 파일은 Colossus에 있습니다. 셔플 데이터가 메모리를 넘으면 Colossus도 사용합니다.

**그림 12-1b. 물리 구조: Databricks에서 Photon을 호출하는 위치**

```mermaid
flowchart TB
    S["Spark 드라이버 · Catalyst"] -->|"실행 계획"| E["executor JVM"]
    E -->|"JNI 호출"| P["Photon · C++ 벡터 연산"]
    P -->|"파일 읽기"| D[("Delta Lake · Parquet")]
```

파일은 S3, ADLS 또는 GCS에 두고 연산은 워커의 Photon이 처리합니다.

**그림 12-1c. 물리 구조: Snowflake에서 데이터를 읽는 위치**

```mermaid
flowchart TB
    C["Cloud services<br/>옵티마이저와 카탈로그"] -->|"실행 계획"| V["Virtual warehouse<br/>워커와 로컬 SSD 캐시"]
    V -->|"캐시에 없으면 읽기"| S[("S3의 마이크로 파티션")]
```

카탈로그는 FoundationDB를 사용합니다. 워커를 바꿔도 원본 데이터는 객체 저장소에 남습니다.

**그림 12-2. 논리 구조: 세 시스템이 공유하는 처리 계층**

```mermaid
flowchart LR
    SQL["SQL"] --> OPT["옵티마이저<br/>BigQuery 루트 · Catalyst · Cloud services"]
    OPT --> ST["stage·태스크로 나눈 계획"]
    ST --> EXE["벡터화 실행<br/>Dremel 워커 · Photon · warehouse"]
    EXE <--> SH["셔플·교환"]
    EXE --> FILE["열 지향 파일<br/>Capacitor · Parquet · micro-partition"]
    META["메타데이터<br/>파일 목록 · 통계"] -. "읽을 파일 줄이기" .-> ST
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class OPT,ST,EXE,SH proc
    class FILE,META store
```

| 항목 | BigQuery | Photon | Snowflake |
| --- | --- | --- | --- |
| 실행 | 벡터화, 단계마다 셔플 | pull 기반 벡터화 C++ kernel | push 기반 벡터화, 미리 컴파일된 primitive |
| 코드 생성 | 논문에 언급 없음 | **포기**(Spark Tungsten은 JVM 코드 생성) | 없음 |
| 셔플 | 모든 stage 사이, 별도 메모리 서비스 | Spark 셔플 | 필요할 때만 |
| 저장 | Capacitor(자체) | Delta Lake(Parquet + 트랜잭션 로그) | 자체 PAX 형식, 이후 Iceberg 지원 |
| 옵티마이저 | 휴리스틱 + 가벼운 비용 기반 | Catalyst(규칙 + 비용) + AQE | Cascades식 top-down |
| 적응 | 셔플 통계로 broadcast 전환, 재분할 | stage 단위(AQE) + 배치 단위 | 조인 알고리즘·집계 pushdown을 실행 중 결정 |

공통점은 [00강](00-overview.md)에서 본 "현대 OLAP의 기본"입니다. 공유 디스크(객체 저장소), 열 저장, 벡터화, 해시 조인, 그리고 **통계가 부족하다는 가정**입니다. 파일이 DB 바깥에서 올라오기 때문에 옵티마이저가 믿을 통계가 없습니다. 그래서 세 시스템 모두 실행 중 적응을 중요하게 다룹니다.

## 3. 동작 흐름: BigQuery 셔플이 "저장 지점"이 되는 법

**그림 12-3. 동작 흐름: BigQuery 셔플이 "저장 지점"이 되는 법**

```mermaid
sequenceDiagram
    autonumber
    participant C as 코디네이터
    participant S1 as stage 1 워커들
    participant SH as 셔플 서비스
    participant S2 as stage 2 워커들
    C->>S1: 테이블 A, B 스캔 + 셔플로 내보내기
    S1->>SH: 파티션별로 기록 (크기 히스토그램이 생김)
    SH-->>C: A는 생각보다 훨씬 작음, 파티션 7이 쏠림
    C->>C: 계획 변경: A는 broadcast, 파티션 7은 쪼갬
    C->>S2: 바뀐 계획으로 stage 2 시작 (워커 수도 다시 정함)
    Note over S1,SH: 워커가 죽어도 셔플에 남은 데이터에서 다시 시작
```

## 4. 기능 한눈에

| 시스템 | 기법 | 강의 포인트 |
| --- | --- | --- |
| BigQuery | 메모리 셔플 서비스 | MapReduce는 로컬 디스크에 셔플. Dremel은 별도 서비스로 분리해 장애·straggler 대응 |
| BigQuery | GoogleSQL(ZetaSQL) | Google이 SQL 방언 통일을 시도했지만 사실상 표준은 PostgreSQL 문법 |
| Photon | expression fusion | 연산자 융합(HyPer식) 대신 한 연산자 안의 표현식만 합침(예: BETWEEN의 비교 두 개) |
| Photon | position list | 필터 결과를 비트맵 대신 위치 목록으로. 희소할 때 유리 |
| Photon | 연산자 주입 | Catalyst의 물리 계획 단계에서 지원되는 연산자만 Photon으로 바꾸고, 경계에 행 형식 변환 노드 |
| Photon 대안 | Apache Gluten(Velox·ClickHouse 백엔드), DataFusion Comet | Spark 계획을 Substrait로 넘김 |
| Snowflake | 다층 캐시 + consistent hashing | 웨어하우스 크기를 바꿔도 캐시 대부분 유지, 재배치는 lazy |
| Snowflake | work stealing | 느린 워커가 맡은 파일을 다른 워커가 S3에서 직접 읽음 |
| Snowflake | adaptive aggregation pushdown | 부분 집계가 행을 줄이지 못하면 실행 중 끔 |
| 벤치마크 논쟁 | 2021 Databricks vs Snowflake TPC-DS 공방 | 공식 감사 결과와 블로그 벤치마크를 구분해서 읽기 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　컴퓨팅과 저장 자원의 배치 → 실제 읽기량과 비용 단위

1. **Skydive에 요청** “이 실습에서 ‘컴퓨팅과 저장 자원의 배치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 12-1. shuffle join vs broadcast join 전송량’입니다.
3. **결과 확인** **실제 읽기량과 비용 단위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 세 시스템의 공통 기법 네 가지는?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/olap-internals/labs/env.sh
```

### LAB 12-1. shuffle join vs broadcast join 전송량

노드 8개, 큰 테이블 500만 행, 작은 테이블 1만 행일 때 네트워크로 보내야 하는 행 수입니다.

```bash
olap shuffle
olap shuffle --small 1000000
```

예상 출력:

<!-- lab: expect -->
```text
큰 테이블 5,000,000행, 작은 테이블 10,000행, 노드 8개
  shuffle join   전송      4,383,750행
  broadcast join 전송         70,000행  → broadcast가 유리
  손익분기: 작은 쪽이 약 714,286행(= 큰 쪽 / (노드 수 - 1))보다 작으면 broadcast
큰 테이블 5,000,000행, 작은 테이블 1,000,000행, 노드 8개
  shuffle join   전송      5,250,000행
  broadcast join 전송      7,000,000행  → shuffle가 유리
  손익분기: 작은 쪽이 약 714,286행(= 큰 쪽 / (노드 수 - 1))보다 작으면 broadcast
```

두 번째 명령(작은 쪽 100만 행)에서는 shuffle이 유리하다고 바뀝니다. 셔플은 두 테이블의 (N−1)/N을 옮기고, broadcast는 작은 쪽을 N−1개 노드에 복사합니다. 실행 전에는 "작은 쪽"의 크기를 모르므로(통계 부족), BigQuery는 셔플에 쌓인 실제 크기를 보고 전략을 바꿉니다.

### LAB 12-2. 웨어하우스를 4대에서 5대로 늘리면 캐시는?

파일 10,000개를 워커에 배정하는 세 가지 방법입니다. 워커가 바뀌어 다른 워커로 옮겨진 파일은 로컬 SSD 캐시를 잃습니다.

```bash
olap hashing
```

예상 출력:

<!-- lab: expect -->
```text
파일 10,000개, 워커 4 → 5개
  mod N                이동  8,018개 (80.2%)  새 워커 몫 2,026  최대/최소 부하 2026/1971
  consistent hashing   이동  1,910개 (19.1%)  새 워커 몫 1,910  최대/최소 부하 2468/1693
  rendezvous(HRW)      이동  2,029개 (20.3%)  새 워커 몫 2,029  최대/최소 부하 2029/1932
  이상적인 이동 비율: 1/5 = 20.0%
```

`hash(파일) mod 워커수`는 워커 하나만 늘려도 80%의 캐시를 버립니다. Snowflake식 consistent hashing은 새 워커가 가져갈 몫(약 20%)만 옮깁니다. 대신 부하가 고르지 않을 수 있어(2468 vs 1693) 실제로는 가상 노드를 여러 개 씁니다. rendezvous hashing은 [13강](13-duckdb-yellowbrick-redshift.md)의 Yellowbrick이 쓰는 방식입니다.

### LAB 12-3. Photon식 배치 단위 적응: ASCII 빠른 경로

Photon은 배치마다 "이 문자열들이 전부 ASCII인가"를 확인해, 그렇다면 바이트 단위의 빠른 대문자 변환을 씁니다. 다국어 문자열은 UTF-8 해석이 필요해 느립니다. DuckDB에서 같은 현상을 봅니다.

```bash
dq "CREATE OR REPLACE TABLE strs AS
    SELECT 'product_name_' || i AS ascii_s, '상품이름_' || i AS korean_s
    FROM range(5000000) t(i)"
for c in ascii_s korean_s; do
  echo -n "$c: "; dqt "SET threads = 1; SELECT sum(length(upper($c))) FROM strs" | tail -1
done
```

예상 출력:

<!-- lab: expect -->
```text
ascii_s: Run Time (s): real 0.296 user 0.251289 sys 0.018073
korean_s: Run Time (s): real 0.492 user 0.448943 sys 0.040088
```

같은 행 수, 비슷한 글자 수인데 한국어 문자열이 약 2배(실행마다 2~2.5배) 느립니다. Photon 논문은 이런 데이터 특성(ASCII 여부, NULL 유무, 배치가 얼마나 비었는지)을 배치마다 확인해 경로를 바꾸는 것을 micro-adaptivity라고 부릅니다. 통계를 미리 모르는 데이터 레이크에서 특히 유용합니다.

### LAB 12-4. micro-partition 건너뛰기

Snowflake는 파일마다 열별 min/max를 카탈로그에 기록해 둡니다. Parquet의 row group 통계로 같은 효과를 봅니다(날짜순으로 쌓인 `sales.parquet`).

```bash
dq "EXPLAIN ANALYZE SELECT count(*), sum(price) FROM 'data/sales.parquet'
    WHERE sale_date BETWEEN DATE '2025-03-01' AND DATE '2025-03-07'" | grep -E 'Total Time|Row Groups'
```

예상 출력:

<!-- lab: expect -->
```text
│ Total Time: 0.0069s │
│ Row Groups Scanned: 2 / 41                                              │
```

41개 중 2개만 읽었습니다. Snowflake의 자동 클러스터링은 이렇게 "자주 거는 조건 순서로 파일을 정렬해 두는 작업"을 백그라운드에서 해 줍니다([01강](01-storage-layout.md)에서 정렬 순서가 건너뛰는 양을 바꾸는 것을 봤습니다).

## 6. 제약사항

| 제약 | 왜 | 대응 |
| --- | --- | --- |
| 통계 부족 | 파일이 DB 밖에서 올라옴 | 실행 중 적응(셔플 통계, 배치 단위 확인) |
| 셔플 비용 | 네트워크·메모리 사용, 모든 stage 사이면 더 큼 | 필요할 때만 셔플(Snowflake), broadcast 전환 |
| JVM 경계 | Spark 행 형식 ↔ Photon 열 형식 변환 비용 | 가능한 많은 연산자를 Photon으로, 변환 노드 최소화 |
| 벤더 종속 | Photon·Snowflake 엔진은 독점 | Iceberg·Delta 같은 개방형 테이블 형식 + 다른 엔진 |
| 벤치마크 비교 | 하드웨어가 숨겨진 클라우드라 공정 비교 어려움 | 같은 비용(시간 × 시간당 요금)으로 비교, TPC 공식 감사 결과 확인 |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| LAB 12-3 시간 차이가 작음 | 문자열이 반복되어 사전 압축됨 | `i`를 그대로 붙여 값이 모두 다르게 만들었는지 확인([13강](13-duckdb-yellowbrick-redshift.md) LAB 13-2 참고) |
| LAB 12-4에서 Row Groups Scanned가 41/41 | `data/sales.parquet`가 날짜순인지 | `olap_data`로 다시 생성(정렬된 상태로 내보냄) |
| `olap shuffle` 옵션 오류 | `olap shuffle --help` | `--big`, `--small`, `--nodes`만 지원 |

## 확인 문제

1. 세 시스템의 공통 기법 네 가지는?
2. BigQuery가 모든 stage 사이에 셔플을 두는 대가와 이득은?
3. LAB 12-1에서 손익분기가 "큰 쪽 / (노드 수 − 1)"인 이유는?
4. Snowflake가 파일 배정에 mod N 대신 consistent hashing을 쓰는 이유를 LAB 12-2 숫자로 설명하세요.
5. Databricks가 Photon을 별도 서비스가 아니라 executor JVM 안 라이브러리로 만든 이유는?

<details><summary>답</summary>

1. 공유 디스크(객체 저장소 위 컴퓨트·저장 분리), 열 저장 형식, 벡터화 실행, 해시 조인입니다(여기에 실행 중 적응을 더할 수 있습니다).
2. 대가는 데이터 이동과 셔플 서비스 자원입니다. 이득은 셔플이 저장 지점 역할을 해서 다음 stage의 계획·워커 수를 실측 통계로 바꿀 수 있고, 워커가 죽어도 셔플에서 다시 읽어 이어 갈 수 있다는 점입니다.
3. 셔플은 큰 쪽의 약 (N−1)/N을 옮기고 broadcast는 작은 쪽을 N−1번 복사합니다. 작은 쪽 × (N−1) < 큰 쪽 × (N−1)/N 근처가 경계라, 대략 작은 쪽 < 큰 쪽 / (N−1)이면 broadcast가 유리합니다(작은 쪽 셔플 비용까지 따지면 조금 더 넓어짐).
4. 워커를 4대에서 5대로 늘릴 때 mod N은 80%의 파일이 다른 워커로 옮겨져 로컬 캐시를 잃지만, consistent hashing은 19%만 옮깁니다. 크기를 자주 바꾸는 탄력적 웨어하우스에서 캐시를 지키는 것이 핵심입니다.
5. 기존 Spark 클러스터·API·메모리 관리자·셔플을 그대로 쓰면서, 지원하는 연산자만 점진적으로 바꿔 끼울 수 있기 때문입니다. 지원하지 않는 연산자는 기존 Spark 경로로 돌아갑니다.

</details>
