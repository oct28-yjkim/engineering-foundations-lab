# 00. Databricks 한눈에 — 컨트롤 플레인·컴퓨트·스토리지와 첫 Delta 테이블

[학습 순서](../learning-path.md) · [다음: 01 런타임과 실행 계층 →](01-lakehouse-runtime.md)

주문 세 건을 표에 넣었습니다. 김 씨의 두 주문은 1,200원과 500원, 이 씨의 주문은 800원입니다. 고객별로 더하면 김 씨 1,700원, 이 씨 800원이죠. 이 결과를 확인하고 나서 주문 표가 저장된 폴더를 열어 보면 뜻밖에도 데이터 파일이 두 개입니다.

**한 표가 여러 파일에 나뉘어 있다면 어느 파일을 읽어야 하는지 어떻게 알까요?** 실습에 쓰는 Delta 테이블에는 실제 주문을 담은 Parquet 파일과 함께 `_delta_log`라는 폴더가 있습니다. 여기에 표를 만들고 파일을 추가한 기록이 남습니다. 주문 세 건을 넣은 시점의 기록에 파일 이름 두 개가 나란히 등장하는지 찾아봅시다.

이 과정을 내 컴퓨터에서 따라갈 수 있도록 [실습 환경](../labs/README.md)을 준비했습니다. Databricks 계정 없이도 표의 이름을 관리하는 곳, 계산하는 곳, 파일이 저장된 곳을 각각 확인할 수 있습니다. 실제 관리형 서비스와 실습 환경이 어떻게 다른지도 함께 살펴보겠습니다.

[용어 사전](../glossary.md) · [공식 문서: 아키텍처 개요](https://docs.databricks.com/aws/en/getting-started/high-level-architecture)

이 강의를 마치면:

- Databricks에서 SQL 한 줄이 어느 층을 거쳐 실행되는지 그림으로 설명합니다.
- 내 PC에 같은 세 층(Unity Catalog 서버, Spark Connect 서버, 저장 폴더)을 띄웁니다.
- 첫 Delta 테이블을 만들고, 테이블 폴더에서 데이터 파일과 커밋 기록을 직접 찾습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 작업 공간(workspace) | 회사 안 팀 사무실 | 노트북·작업·웨어하우스·권한이 모인 단위. URL 하나(`https://<이름>.cloud.databricks.com`) |
| 컨트롤 플레인(control plane) | 관리 사무소 | Databricks가 웹 화면, 작업 예약, Unity Catalog 같은 관리 서비스를 실행하는 영역 |
| 컴퓨트 플레인(compute plane) | 공장 작업장 | SQL·Spark를 실행하는 VM들. 클래식은 내 클라우드 계정, 서버리스는 Databricks 계정 안 |
| SQL 웨어하우스(SQL warehouse) | SQL 전용 작업반 | SQL만 받는 컴퓨트. 크기(2X-Small~4X-Large)를 고르면 켜지고 꺼짐 |
| 클러스터(cluster) | 범용 작업반 | 드라이버 1대 + 워커 N대의 Spark 실행 묶음. 노트북·작업에 붙여 씀 |
| Unity Catalog | 도서관 목록 카드 | `카탈로그.스키마.테이블` 이름과 위치·권한·소유자를 기록하는 카탈로그 서비스 |
| Delta Lake | 장부를 붙인 파일 폴더 | Parquet 파일 + `_delta_log` 커밋 기록으로 트랜잭션을 지원하는 테이블 형식 |
| 커밋(commit) | 장부에 한 줄 적기 | `_delta_log/00000000000000000001.json` 같은 번호 붙은 파일 하나. 적힌 순간 새 버전이 보임 |
| 레이크하우스(lakehouse) | 창고와 매장을 한 건물에 | 객체 스토리지의 개방형 파일 위에서 BI·ML·스트리밍을 같이 하는 구조 |
| Databricks Runtime(DBR) | 공장 표준 장비 세트 | Spark·Delta·Python 라이브러리를 묶은 실행 이미지. 18.x LTS = Spark 4.1.0 + Delta 4.2.0 |

## 2. 구조

| 층 | 실제 Databricks | 이 코스 LAB(내 PC) |
| --- | --- | --- |
| 컨트롤 플레인 | 웹 앱, 작업 스케줄러, Unity Catalog 메타스토어 | Unity Catalog OSS 0.4.0 컨테이너 `efl-dbx-uc` (127.0.0.1:18080) |
| 컴퓨트 플레인 | SQL 웨어하우스, 클러스터, 서버리스 컴퓨트 | Spark Connect 서버 프로세스 (127.0.0.1:15002, Spark 4.1.1 + Delta 4.2.0) |
| 스토리지 | S3·ADLS·GCS 버킷 | `lab-workspaces/databricks/warehouse`(관리형), `.../storage`(외부) 폴더 |
| 클라이언트 | 노트북, SQL 편집기, Databricks Connect | `dsql` 명령(Spark Connect 클라이언트) |

Databricks Connect도 Spark Connect 프로토콜로 원격 클러스터에 붙으므로, LAB의 `dsql → Spark Connect 서버` 경로는 실제 제품의 클라이언트 경로와 같은 모양입니다.

**그림 0-1. 물리 구조: 실제 Databricks(AWS 클래식) 배치**

```mermaid
flowchart TB
    USER["사용자 브라우저·BI 도구"]
    subgraph DBACC["Databricks 계정 (AWS 리전)"]
        WEB["웹 앱·REST API"]
        JOBS["작업 스케줄러"]
        UCMS[("Unity Catalog 메타스토어<br/>이름·권한·위치")]
    end
    subgraph CUST["고객 AWS 계정 · VPC"]
        DRV["드라이버 VM"]
        WRK["워커 VM N대"]
        S3[("S3 버킷<br/>Parquet + _delta_log")]
    end
    USER -->|"HTTPS"| WEB
    WEB -->|"쿼리 전달"| DRV
    JOBS -.->|"클러스터 시작·작업 실행"| DRV
    DRV -->|"권한·위치 조회"| UCMS
    DRV -->|"태스크 배정"| WRK
    WRK -->|"파일 읽기·쓰기"| S3
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class DRV,WRK proc
    class S3,UCMS store
    class WEB,JOBS ctrl
    class USER ext
```

서버리스 컴퓨트를 쓰면 드라이버·워커가 Databricks 계정 안에서 돌아가고, 서버리스 작업 공간은 기본 스토리지도 Databricks가 관리합니다. 컨트롤 플레인은 두 경우 모두 Databricks 계정에 있습니다.

**그림 0-2. 물리 구조: 이 코스 LAB 배치(내 PC 한 대)**

```mermaid
flowchart TB
    CLI["dsql · dpy<br/>Spark Connect 클라이언트"]
    subgraph HOST["내 PC (Ubuntu 24.04 · Amazon Linux 2023)"]
        subgraph DOCKER["Docker 컨테이너 efl-dbx-uc"]
            UC["Unity Catalog OSS 0.4.0<br/>:18080"]
            UCDB[("내장 H2 DB<br/>카탈로그·권한")]
        end
        SC["Spark Connect 서버 (JVM)<br/>:15002 · Spark UI :4040"]
        WH[("lab-workspaces/databricks/warehouse<br/>관리형 테이블")]
        ST[("lab-workspaces/databricks/storage<br/>외부 테이블·수집 파일")]
    end
    CLI -->|"gRPC SQL"| SC
    SC -->|"REST 이름·권한 조회"| UC
    UC -->|"기록"| UCDB
    SC -->|"Parquet·로그 쓰기"| WH
    SC -->|"Parquet·로그 쓰기"| ST
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class SC proc
    class WH,ST,UCDB store
    class UC ctrl
    class CLI ext
```

**그림 0-3. 논리 구조: 계정에서 파일까지 이름이 내려가는 길**

```mermaid
flowchart LR
    ACC["계정"] -->|"1:N"| META["메타스토어<br/>리전당 1개"]
    META -->|"1:N"| CAT["카탈로그 main"]
    CAT -->|"1:N"| SCH["스키마 sales"]
    SCH -->|"1:N"| TBL["테이블 orders"]
    SCH -->|"1:N"| VOL["볼륨<br/>일반 파일"]
    TBL -->|"위치"| DIR[("테이블 폴더")]
    DIR -->|"가짐"| LOG[("_delta_log<br/>커밋 JSON")]
    DIR -->|"가짐"| PQ[("Parquet 데이터 파일")]
    WS["작업 공간"] -.->|"연결"| META
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class DIR,LOG,PQ store
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 메타스토어 | 리전 하나에 하나. 그 리전의 작업 공간 여러 개가 같은 카탈로그를 공유 |
| 카탈로그·스키마 | 이름 공간이자 권한을 거는 단위(03 강의) |
| 테이블 폴더 | Parquet 파일과 `_delta_log`. 스토리지에 있는 진짜 데이터(02 강의) |
| SQL 웨어하우스·클러스터 | 이름을 폴더로 바꾸고, 파일을 읽어 계산하는 실행기(01 강의) |

## 3. 동작 흐름

**그림 0-4. 동작 흐름: SQL 편집기에서 SELECT 한 번**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자 (SQL 편집기)
    participant W as SQL 웨어하우스
    participant C as Unity Catalog
    participant S as 객체 스토리지
    U->>W: SELECT * FROM main.sales.orders
    W->>C: 테이블 main.sales.orders 정보와 권한 확인
    C-->>W: 위치 s3://…/orders, SELECT 허용, 임시 자격 증명
    W->>S: _delta_log 최신 커밋 읽기
    S-->>W: 버전 N에 살아 있는 Parquet 파일 목록
    W->>S: 그 Parquet 파일만 읽기
    W-->>U: 결과 행
```

- 2~3단계가 실패하면 파일을 한 번도 읽지 않고 `PERMISSION_DENIED`로 끝납니다.
- 4~5단계 때문에 폴더에 파일이 더 있어도 커밋에 없는 파일은 결과에 나오지 않습니다(02 강의).
- 웨어하우스가 꺼져 있으면 1단계 전에 시작 시간(서버리스 수 초, 클래식 수 분)이 붙습니다.

## 4. 기능 한눈에

| 하고 싶은 것 | Databricks에서 | LAB에서 |
| --- | --- | --- |
| SQL 실행 | SQL 편집기, 노트북 `%sql` | `dsql "SELECT …"` 또는 `dsql < 파일.sql` |
| Python으로 Spark 사용 | 노트북, Databricks Connect | `dpy 파일.py` (Spark Connect 클라이언트) |
| 테이블 정보 | `DESCRIBE DETAIL t`, 카탈로그 탐색기 | 같음 |
| 커밋 기록 | `DESCRIBE HISTORY t` | 같음 + `dlog 폴더`로 원본 JSON 요약 |
| 카탈로그 API | `/api/2.1/unity-catalog/…` | `ucapi GET catalogs` (같은 경로) |
| 실행 지표 | 쿼리 프로필 | `dprof` (Spark UI REST의 스캔 지표) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　제어 영역과 실행 환경의 역할 → 쿼리가 읽은 데이터와 반환한 결과

1. **Skydive에 요청** “이 실습에서 ‘제어 영역과 실행 환경의 역할’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 세 층 띄우기’입니다.
3. **결과 확인** **쿼리가 읽은 데이터와 반환한 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** SQL 웨어하우스는 컨트롤 플레인과 컴퓨트 플레인 중 어디에 속하나요? 서버리스일 때와 클래식일 때 그 VM은 누구의 클라우드 계정에서 돌아가나요?

실행기 계획 · 출력 대조 6 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

로컬 LAB은 계정·카드 없이 **비용 $0**입니다. 처음 `lab_up`은 venv 설치와 Maven jar 약 90MB 다운로드 때문에 2~3분 걸리고, 그다음부터는 약 30초입니다. 실제 Databricks에서도 해 보고 싶다면 [Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition)(무료, 서버리스만, SQL 웨어하우스 1개·2X-Small)에서 이 강의의 `sql` 블록을 SQL 편집기에 그대로 붙여 넣으면 됩니다.

`sql` 블록은 `dsql`로 실행합니다. 블록 내용을 그대로 붙여 넣으려면 `dsql <<'SQL'` 다음 줄에 붙여 넣고 마지막 줄에 `SQL`을 씁니다.

### LAB 0-1. 세 층 띄우기

저장소 루트에서 실행합니다. Java 17 또는 21, Docker, jq가 필요합니다.

<!-- lab: skip reason="러너가 entry.up으로 미리 실행" -->
```bash
source data-processing/databricks/labs/env.sh
lab_up
```

출력 예시:

```text
Spark 4.1.1
Unity Catalog: http://127.0.0.1:18080 (컨테이너 efl-dbx-uc), 저장 폴더: lab-workspaces/databricks/
```

세 층이 다 떠 있는지 봅니다.

```bash
docker ps --filter name=efl-dbx-uc --format '{{.Names}} {{.Status}}' | cut -d' ' -f1-2
ucapi GET catalogs | jq -r '.catalogs[].name'
dsql "SELECT version() AS spark_version"
```

예상 출력:

<!-- lab: expect -->
```text
efl-dbx-uc Up
main
unity
spark_version
4.1.1 c0690c763bafabd08e7079d1137fa0a769a05bae
```

`main` 카탈로그는 `lab_up`이 만들었습니다. Spark Connect 서버는 `main`이라는 이름을 Unity Catalog로 보내도록 설정되어 있습니다(03 강의).

### LAB 0-2. 첫 Delta 테이블

스키마 `shop`에 주문 테이블을 만들고 행 3개를 넣습니다. 카탈로그를 쓰지 않은 두 단계 이름(`shop.orders`)은 Spark 기본 카탈로그(`spark_catalog`)로 갑니다. 02 강의까지는 이 카탈로그로 Delta 자체를 봅니다.

```sql
DROP SCHEMA IF EXISTS shop CASCADE;
CREATE SCHEMA shop;
CREATE TABLE shop.orders (order_id STRING, customer STRING, amount BIGINT) USING DELTA;
INSERT INTO shop.orders VALUES ('o-1', 'kim', 1200), ('o-2', 'lee', 800), ('o-3', 'kim', 500);
SELECT customer, sum(amount) AS total FROM shop.orders GROUP BY customer ORDER BY customer;
```

예상 출력:

<!-- lab: expect -->
```text
customer | total
kim | 1700
lee | 800
```

### LAB 0-3. 테이블 폴더 열어 보기

테이블은 폴더입니다. `dbx_tbl`이 관리형 테이블의 폴더 경로를 알려 줍니다.

```bash
T=$(dbx_tbl shop.orders)
ls "$T"
ls "$T/_delta_log"
```

예상 출력:

<!-- lab: expect -->
```text
_delta_log
part-00000-698bcc98-a68f-42c9-a6c1-c44ed26e007b-c000.snappy.parquet
part-00001-552143ee-022b-48e8-bb4c-2893a4f998fa-c000.snappy.parquet
00000000000000000000.crc
00000000000000000000.json
00000000000000000001.crc
00000000000000000001.json
_staged_commits
```

- `part-…parquet`: 실제 행이 들어 있는 열 기반 파일입니다. 로컬 Spark가 두 태스크로 나눠 썼기 때문에 파일이 둘입니다.
- `_delta_log/…0.json`: 버전 0(테이블 생성), `…1.json`: 버전 1(INSERT). `.crc`는 그 버전의 파일 수·크기 요약입니다.
- `_staged_commits`: 카탈로그가 커밋을 관리하는 테이블(catalog-managed table)용 빈 폴더입니다. 이 테이블은 파일 시스템에 바로 커밋하므로 비어 있습니다.

커밋 파일 안을 사람이 읽는 형태로 봅니다.

```bash
dlog "$T"
```

예상 출력:

<!-- lab: expect -->
```text
v0: op=CREATE TABLE ; metaData cols=order_id,customer,amount ; protocol r1/w2
v1: op=WRITE ; add part-00000 rows=1 ; add part-00001 rows=2
```

버전 0은 스키마(`metaData`)와 읽기·쓰기 프로토콜 버전(`protocol`)만, 버전 1은 파일 두 개를 `add`했습니다. **테이블의 현재 상태 = 버전 0부터 모든 커밋의 `add`에서 `remove`를 뺀 파일 목록**입니다.

### LAB 0-4. 같은 사실을 SQL로 보기

```bash
dsql --cols name,location,numFiles,sizeInBytes,minReaderVersion,minWriterVersion "DESCRIBE DETAIL shop.orders"
```

예상 출력:

<!-- lab: expect -->
```text
name | location | numFiles | sizeInBytes | minReaderVersion | minWriterVersion
spark_catalog.shop.orders | file:<REPO>/lab-workspaces/databricks/warehouse/shop.db/orders | 2 | 1966 | 1 | 2
```

```bash
dsql --cols version,operation,operationMetrics "DESCRIBE HISTORY shop.orders"
```

예상 출력:

<!-- lab: expect -->
```text
version | operation | operationMetrics
1 | WRITE | {numFiles -> 2, numOutputRows -> 3, numOutputBytes -> 1966}
0 | CREATE TABLE | {}
```

`numFiles 2`와 `numOutputRows 3`이 LAB 0-3에서 본 파일 두 개, 행 세 개와 같습니다. Databricks의 카탈로그 탐색기 "기록" 탭도 같은 `_delta_log`를 읽어 보여 줍니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 로컬 LAB에는 Photon·서버리스·작업 스케줄러·웹 UI가 없음 | 모두 Databricks 독점 기능 | 개념과 Delta·UC 동작은 로컬에서, 독점 기능은 Free Edition 또는 문서로 확인(01·05·06 강의) |
| Free Edition은 서버리스만, SQL 웨어하우스 1개(2X-Small), 동시 작업 태스크 5개 | 무료 플랜 한도 | 실습 크기를 작게. 한도를 넘으면 그날 컴퓨트가 꺼짐 |
| 유료 작업 공간의 SQL 웨어하우스는 켜져 있는 시간만큼 DBU 과금 | 서버리스 2X-Small = 4 DBU/시간 | 자동 중지를 5~10분으로, 실습 뒤 `dbx_cloud_stop` |
| 메타스토어는 리전당 하나 | 카탈로그를 리전 안 작업 공간이 공유하는 구조 | 리전이 다르면 Delta Sharing 등으로 따로 연결 |
| 로컬 `spark_catalog`은 서버를 다시 켜면 테이블 이름이 사라짐(파일은 남음) | 메모리 카탈로그라서 | 강의마다 첫 블록에서 다시 만듦. 이름과 파일이 따로라는 점은 03 강의에서 다룸 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `lab_up`이 `FAIL: Java 17 또는 21 필요` | 기본 java가 다른 버전 | `java -version`, `ls /usr/lib/jvm` |
| `FAIL: Spark Connect 준비 안 됨` | Maven 다운로드 실패, 포트 15002 사용 중 | `tail -20 lab-workspaces/databricks/connect.log`, `ss -ltnp 'sport = :15002'` |
| `dsql`이 `ERROR [CONNECTION…]` | Spark Connect 서버가 꺼짐 | `pgrep -f SparkConnectServer`, 다시 `lab_up` |
| `ucapi`가 빈 출력 | UC 컨테이너가 꺼짐 | `docker logs --tail 20 efl-dbx-uc` |
| `TABLE_OR_VIEW_NOT_FOUND` | 서버 재시작으로 `spark_catalog` 이름이 사라짐 | 그 강의 첫 `sql` 블록부터 다시 실행 |

## 확인 문제

1. SQL 웨어하우스는 컨트롤 플레인과 컴퓨트 플레인 중 어디에 속하나요? 서버리스일 때와 클래식일 때 그 VM은 누구의 클라우드 계정에서 돌아가나요?
2. 테이블 폴더에 Parquet 파일이 5개 있는데 `DESCRIBE DETAIL`의 `numFiles`가 2입니다. 무엇으로 설명할 수 있나요?
3. 그림 0-4에서 권한이 없으면 몇 번 단계에서 멈추고, 그때 스토리지 읽기는 일어나나요?

<details><summary>답</summary>

1. 컴퓨트 플레인입니다. 서버리스면 Databricks 계정, 클래식이면 고객 계정의 VPC 안에서 돌아갑니다. 컨트롤 플레인은 둘 다 Databricks 계정입니다.
2. 현재 버전의 커밋 기록에 `add`로 살아 있는 파일이 2개뿐입니다. 나머지는 이전 버전에서 `remove`됐거나 커밋되지 않은 파일입니다(02 강의).
3. 2~3단계(Unity Catalog 확인)에서 멈춥니다. 위치와 자격 증명을 받지 못했으므로 스토리지 읽기는 일어나지 않습니다.

</details>

---

[학습 순서](../learning-path.md) · [다음: 01 런타임과 실행 계층 →](01-lakehouse-runtime.md)
