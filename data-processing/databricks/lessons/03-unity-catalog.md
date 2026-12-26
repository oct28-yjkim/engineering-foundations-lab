# 03. Unity Catalog 딥다이브 — 이름·권한·저장 위치를 한곳에서 관리한다

[← 02 Delta 트랜잭션](02-delta-transactions.md) · [학습 순서](../learning-path.md) · [다음: 04 수집과 스트리밍 →](04-ingestion-streaming.md)

[용어 사전](../glossary.md) · [공식 문서: Unity Catalog](https://docs.databricks.com/aws/en/data-governance/unity-catalog/) · [권한 참조](https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/privileges-reference)

<a id="d05"></a><a id="d06"></a>

테이블 읽기 권한을 거둬도 원본 파일을 직접 열 수 있다면 데이터가 그대로 노출됩니다. **Unity Catalog**가 `카탈로그.스키마.테이블` 이름에 연결해 둔 권한과 실제 저장소에 접근할 수 있는 권한을 함께 확인합니다.

이 강의를 마치면:

- 권한이 계층(카탈로그 → 스키마 → 테이블)으로 겹쳐야 읽기가 되는 것을 한 단계씩 확인합니다.
- 권한이 없는 사용자에게는 테이블 목록조차 보이지 않는 것을 봅니다.
- 자격 증명 발급(credential vending)이 읽기·쓰기를 어떻게 나누는지 API로 확인합니다.
- 스토리지 경로를 직접 읽으면 UC 권한을 우회할 수 있는 상황을 재현하고, 막는 방법을 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 메타스토어(metastore) | 도서관 본관 | 여러 작업 공간이 공유하는 Unity Catalog 저장소. 리전당 하나씩 두고 데이터의 위치와 권한을 관리합니다. |
| 보안 개체(securable) | 열쇠를 거는 문 | 권한을 붙일 수 있는 대상: 카탈로그·스키마·테이블·볼륨·외부 위치·스토리지 자격 증명 등 |
| 주체(principal) | 열쇠를 받는 사람 | 사용자·그룹·서비스 주체(service principal) |
| 권한(privilege) | 열쇠 종류 | `USE CATALOG`, `USE SCHEMA`, `SELECT`, `MODIFY`, `CREATE TABLE` 등 |
| 소유자(owner) | 문 주인 | 모든 권한 + 남에게 권한 부여 가능 |
| 관리형 테이블(managed table) | 도서관 서고 책 | UC가 정한 위치에 파일을 두고, DROP하면 파일도 정리 |
| 외부 테이블(external table) | 다른 건물 책을 목록에만 올림 | 내가 정한 경로(`LOCATION`). DROP해도 파일은 남음 |
| 외부 위치(external location) | 출입 허가된 건물 주소 | 스토리지 경로 + 그 경로용 스토리지 자격 증명 묶음 |
| 자격 증명 발급(credential vending) | 그때그때 주는 출입증 | UC가 권한을 확인하고 테이블 경로 전용 임시 키(STS 토큰·SAS 등)를 컴퓨트에 줌 |
| 접근 모드(access mode) | 작업장 출입 방식 | 클러스터가 UC 권한을 사용자별로 지키는 방식(표준·전용). UC를 쓰려면 둘 중 하나 |

## 2. 구조

| 구성 | 하는 일 | LAB에서 |
| --- | --- | --- |
| UC 서버 | 이름·권한·위치 저장, 자격 증명 발급, 감사 로그 | UC OSS 0.4.0 컨테이너, `/api/2.1/unity-catalog/…` |
| 신원 공급자(IdP)·SCIM | 사용자·그룹 동기화, 로그인 | `uc_user`(SCIM API로 사용자 등록), 토큰은 `dbx.py token`이 발급 |
| 컴퓨트의 UC 커넥터 | SQL 이름을 UC에 물어 위치·자격 증명 받기 | Spark의 `UCSingleCatalog`(카탈로그 이름 `main`) |
| 스토리지 | 실제 파일 | `lab-workspaces/databricks/storage/` |

**그림 3-1. 물리 구조: 권한 확인과 자격 증명이 오가는 곳**

```mermaid
flowchart TB
    USER["사용자 reader_a"]
    IDP["신원 공급자<br/>Entra ID·Okta"]
    subgraph CP["컨트롤 플레인 (Databricks 계정)"]
        UC["Unity Catalog 서비스"]
        AUD[("감사 로그<br/>system.access.audit")]
    end
    subgraph COMP["컴퓨트 플레인"]
        WH["SQL 웨어하우스·클러스터<br/>UC 커넥터"]
    end
    subgraph CLOUD["고객 클라우드 계정"]
        IAM["IAM 역할<br/>UC만 맡을 수 있게 신뢰"]
        S3[("S3 버킷<br/>테이블 폴더")]
    end
    IDP -.->|"SCIM 사용자·그룹 동기화"| UC
    USER -->|"SQL"| WH
    WH -->|"권한 확인·임시 자격 증명 요청"| UC
    UC -->|"AssumeRole 후 경로 전용 키"| IAM
    UC -.->|"기록"| AUD
    WH -->|"임시 키로 읽기"| S3
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class WH proc
    class S3,AUD store
    class UC,IAM ctrl
    class USER,IDP ext
```

LAB의 스토리지는 로컬 폴더라 자격 증명이 필요 없습니다. 그래서 UC가 쓰기 키를 거절해도 Spark가 폴더에 직접 쓸 수 있습니다(LAB 3-5). 클라우드에서는 버킷 정책이 "UC 역할만 접근 가능"이어야 같은 구멍이 막힙니다.

**그림 3-2. 논리 구조: 보안 개체 계층과 권한**

```mermaid
flowchart LR
    MS["메타스토어"] -->|"가짐"| CAT["카탈로그 main<br/>USE CATALOG"]
    CAT -->|"가짐"| SCH["스키마 sales<br/>USE SCHEMA · CREATE TABLE"]
    SCH -->|"가짐"| TBL["테이블 orders<br/>SELECT · MODIFY"]
    SCH -->|"가짐"| VOL["볼륨<br/>READ VOLUME"]
    MS -->|"가짐"| EXT["외부 위치<br/>s3://bucket/path"]
    EXT -->|"사용"| CRED["스토리지 자격 증명<br/>IAM 역할"]
    TBL -.->|"경로가 속함"| EXT
    GRP["그룹 analysts"] -.->|"권한 부여"| SCH
```

읽기에는 **세 권한이 모두** 필요합니다: 카탈로그 `USE CATALOG` + 스키마 `USE SCHEMA` + 테이블 `SELECT`. 상위 개체에 `SELECT`를 주면 그 아래 모든 테이블에 상속됩니다.

## 3. 동작 흐름

**그림 3-3. 동작 흐름: SELECT 한 번의 권한 확인**

```mermaid
sequenceDiagram
    autonumber
    participant U as reader_a (dsql --as)
    participant S as Spark (UC 커넥터)
    participant C as Unity Catalog
    participant F as 스토리지
    U->>S: SELECT * FROM main.sales.orders
    S->>C: GET tables/main.sales.orders (reader_a 토큰)
    alt USE CATALOG · USE SCHEMA · SELECT 모두 있음
        C-->>S: 위치 · 스키마 · table_id
        S->>C: POST temporary-table-credentials (READ)
        C-->>S: 경로 전용 임시 키
        S->>F: 키로 _delta_log와 Parquet 읽기
        S-->>U: 결과
    else 하나라도 없음
        C-->>S: 403 PERMISSION_DENIED
        S-->>U: 오류 (스토리지 접근 없음)
    end
```

**그림 3-4. 상태 변화: reader_a의 orders 접근**

```mermaid
stateDiagram-v2
    state "보이지 않음" as HIDDEN
    state "카탈로그만 들어감" as CAT_ONLY
    state "스키마까지 들어감" as SCH_ONLY
    state "읽기 가능" as READ
    [*] --> HIDDEN: 사용자 등록
    HIDDEN --> CAT_ONLY: USE CATALOG
    CAT_ONLY --> SCH_ONLY: USE SCHEMA
    SCH_ONLY --> READ: SELECT
    READ --> SCH_ONLY: SELECT 회수
```

## 4. 기능 한눈에

| 하고 싶은 것 | Databricks SQL | REST(LAB `ucapi`) |
| --- | --- | --- |
| 권한 부여 | `GRANT SELECT ON TABLE main.sales.orders TO reader_a` | `PATCH permissions/table/main.sales.orders` `{"changes":[{"principal":…,"add":["SELECT"]}]}` |
| 권한 회수 | `REVOKE SELECT ON TABLE … FROM reader_a` | 같은 PATCH에 `"remove"` |
| 권한 보기 | `SHOW GRANTS ON TABLE …` | `GET permissions/table/…` |
| 테이블 정보 | `DESCRIBE TABLE EXTENDED …` | `GET tables/main.sales.orders` |
| 외부 테이블 | `CREATE TABLE … LOCATION 's3://…'` | `POST tables` |
| 임시 자격 증명 | (컴퓨트가 자동) | `POST temporary-table-credentials` |
| 행·열 보호 | `ALTER TABLE … SET ROW FILTER`, `… ALTER COLUMN … SET MASK` | (Databricks 전용) |
| 감사 | `SELECT * FROM system.access.audit` | (Databricks 전용) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　카탈로그 계층과 사용자 권한 → 접근 가능한 테이블과 거절된 작업

1. **Skydive에 요청** “이 실습에서 ‘카탈로그 계층과 사용자 권한’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. 카탈로그에 외부 테이블 만들기(관리자)’입니다.
3. **결과 확인** **접근 가능한 테이블과 거절된 작업**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** reader&#95;a에게 테이블 SELECT만 주고 카탈로그·스키마 권한을 주지 않으면 읽을 수 있나요?

실행기 계획 · 출력 대조 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-table.md#lab-0-1-세-층-띄우기)처럼 `source data-processing/databricks/labs/env.sh`와 `lab_up`을 실행한 터미널에서 진행합니다. 관리자 명령은 그냥 `dsql`·`ucapi`, 다른 사용자는 `--as 이메일`로 실행합니다.

### LAB 3-1. 카탈로그에 외부 테이블 만들기(관리자)

```bash
dsql "DROP SCHEMA IF EXISTS main.sales CASCADE" && rm -rf "$DBX_STORAGE/sales"
ucapi PATCH permissions/catalog/main \
  '{"changes":[{"principal":"reader_a@lab.local","remove":["USE CATALOG"]},{"principal":"writer_a@lab.local","remove":["USE CATALOG"]}]}' > /dev/null
dsql "CREATE SCHEMA main.sales;
CREATE TABLE main.sales.orders (id INT, amount BIGINT) USING DELTA LOCATION '$DBX_STORAGE/sales/orders';
INSERT INTO main.sales.orders VALUES (1, 100), (2, 200);
SELECT * FROM main.sales.orders ORDER BY id"
ucapi GET tables/main.sales.orders | jq -c '{full_name: "\(.catalog_name).\(.schema_name).\(.name)", table_type, owner, storage_location}'
```

예상 출력:

<!-- lab: expect -->
```text
id | amount
1 | 100
2 | 200
{"full_name":"main.sales.orders","table_type":"EXTERNAL","owner":"admin","storage_location":"file://<REPO>/lab-workspaces/databricks/storage/sales/orders"}
```

UC에는 이름·종류(`EXTERNAL`)·소유자·위치만 있고 데이터는 `storage_location` 폴더에 있습니다. 이 OSS 서버는 관리형 테이블 기능이 실험 단계라 꺼져 있어서 외부 테이블로 실습합니다. Databricks에서는 `LOCATION` 없이 만들면 관리형 테이블입니다.

### LAB 3-2. 권한 없는 사용자

```bash
uc_user reader_a@lab.local
uc_user writer_a@lab.local
dsql --as reader_a@lab.local "SELECT * FROM main.sales.orders"
ucapi --as reader_a@lab.local GET catalogs
```

예상 출력:

<!-- lab: expect -->
```text
사용자 준비됨: reader_a@lab.local
사용자 준비됨: writer_a@lab.local
ERROR [UnknownException] HTTP 403 PERMISSION_DENIED: Access denied.
{"catalogs":[],"next_page_token":null}
```

reader_a는 쿼리가 거절됐을 뿐 아니라 카탈로그 목록에서도 `main`이 보이지 않습니다. UC는 권한이 없는 개체의 존재 자체를 숨깁니다.

### LAB 3-3. 권한을 한 층씩 주기

```bash
grant() { ucapi PATCH "permissions/$1" "{\"changes\":[{\"principal\":\"$2\",\"add\":[$3]}]}" > /dev/null; }
grant catalog/main reader_a@lab.local '"USE CATALOG"'
dsql --as reader_a@lab.local "SELECT * FROM main.sales.orders"
grant schema/main.sales reader_a@lab.local '"USE SCHEMA"'
dsql --as reader_a@lab.local "SELECT * FROM main.sales.orders"
grant table/main.sales.orders reader_a@lab.local '"SELECT"'
dsql --as reader_a@lab.local "SELECT * FROM main.sales.orders ORDER BY id"
ucapi GET permissions/table/main.sales.orders
```

예상 출력:

<!-- lab: expect -->
```text
ERROR [UnknownException] HTTP 403 PERMISSION_DENIED: Access denied.
ERROR [UnknownException] HTTP 403 PERMISSION_DENIED: Access denied.
id | amount
1 | 100
2 | 200
{"privilege_assignments":[{"principal":"reader_a@lab.local","privileges":["SELECT"]}]}
```

카탈로그와 스키마 권한만으로는 여전히 403이고, 테이블 `SELECT`까지 있어야 읽힙니다. Databricks에서는 같은 일을 `GRANT USE CATALOG ON CATALOG main TO …` 같은 SQL로 합니다.

### LAB 3-4. 읽기 키와 쓰기 키

컴퓨트는 읽기 전에 임시 자격 증명을 요청합니다. reader_a에게 쓰기용(`READ_WRITE`)을 요청하게 해 봅니다.

```bash
grant catalog/main writer_a@lab.local '"USE CATALOG"'
grant schema/main.sales writer_a@lab.local '"USE SCHEMA"'
grant table/main.sales.orders writer_a@lab.local '"SELECT","MODIFY"'
TID=$(ucapi GET tables/main.sales.orders | jq -r .table_id)
for who in reader_a writer_a; do
  for op in READ READ_WRITE; do
    r=$(ucapi --as $who@lab.local POST temporary-table-credentials "{\"table_id\":\"$TID\",\"operation\":\"$op\"}")
    echo "$who $op → $(echo "$r" | jq -r '.error_code // "발급"')"
  done
done
```

예상 출력:

<!-- lab: expect -->
```text
reader_a READ → 발급
reader_a READ_WRITE → PERMISSION_DENIED
writer_a READ → 발급
writer_a READ_WRITE → 발급
```

`MODIFY`가 없는 reader_a에게는 쓰기 키가 나오지 않습니다. 클라우드라면 reader_a의 Spark는 읽기 전용 키만 받으므로 S3에 쓰는 순간 `AccessDenied`가 납니다. (로컬 폴더라 키 값 자체는 비어 있습니다.)

### LAB 3-5. UC를 거치지 않는 길

reader_a로 INSERT를 시도하고, 테이블 이름 대신 경로로도 읽어 봅니다.

```bash
dsql --as reader_a@lab.local "INSERT INTO main.sales.orders VALUES (9, 999)"
dsql "SELECT count(*) AS rows_after_reader_insert FROM main.sales.orders"
grantx() { ucapi PATCH "permissions/$1" "{\"changes\":[{\"principal\":\"$2\",\"remove\":[$3]}]}" > /dev/null; }
grantx table/main.sales.orders reader_a@lab.local '"SELECT"'
dsql --as reader_a@lab.local "SELECT count(*) FROM main.sales.orders"
dsql --as reader_a@lab.local "SELECT count(*) AS by_path FROM delta.\`$DBX_STORAGE/sales/orders\`"
```

예상 출력:

<!-- lab: expect -->
```text
rows_after_reader_insert
3
ERROR [UnknownException] HTTP 403 PERMISSION_DENIED: Access denied.
by_path
3
```

이 결과가 이 강의의 핵심입니다.

1. **reader_a의 INSERT가 성공했습니다.** UC는 쓰기 키를 거절했지만(LAB 3-4), 로컬 폴더는 키 없이도 쓸 수 있어서 Spark가 그냥 썼습니다. UC 권한은 "키를 주느냐"로 집행되므로 **스토리지가 키 없는 접근을 막지 않으면 권한이 무의미**합니다.
2. **SELECT를 회수하자 이름으로는 403이지만 경로로는 읽힙니다.** `delta.\`경로\``는 카탈로그를 거치지 않기 때문입니다.

Databricks가 이 구멍을 막는 방법: 버킷 정책을 UC의 IAM 역할만 허용, 사용자·클러스터에 버킷 직접 권한(인스턴스 프로필 등)을 주지 않음, UC 접근 모드 클러스터·SQL 웨어하우스만 사용(경로 직접 접근도 외부 위치 권한으로 검사).

### LAB 3-6. 이름과 파일은 따로 산다

```bash
dsql "DROP TABLE main.sales.orders"
ucapi GET "tables?catalog_name=main&schema_name=sales" | jq -c '[.tables[].name]'
ls "$DBX_STORAGE/sales/orders" | head -2
```

예상 출력:

<!-- lab: expect -->
```text
[]
_delta_log
part-00000-cd4b01d3-18a9-4141-86e6-43734a226a3a-c000.snappy.parquet
```

외부 테이블을 DROP하면 UC의 이름만 사라지고 파일은 남습니다. 같은 경로로 `CREATE TABLE … LOCATION`을 다시 하면 기록까지 그대로 돌아옵니다. 관리형 테이블은 DROP하면 Databricks가 7일 안에 파일까지 지웁니다(그 사이 `UNDROP TABLE`로 되살릴 수 있음).

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 스토리지 직접 권한이 있으면 UC를 우회 | UC는 키 발급으로 집행 | 버킷은 UC IAM 역할만 신뢰. 사용자·클러스터 직접 권한 제거 |
| 권한 회수 전에 받은 결과·캐시·사본은 회수 안 됨 | 이미 전달된 데이터 | 민감 데이터는 사본 생성 자체를 제한, Delta Sharing 수신자 사본도 같음 |
| 접근 모드 "격리 없음" 클러스터는 UC 사용 불가 | 사용자별 권한 집행 불가 | 표준(공유)·전용 접근 모드만 |
| 행 필터·열 마스크는 Databricks 전용, 런타임·접근 모드 조건 있음 | OSS UC에 없음 | 정책 적용 후 직접 경로 읽기 경로까지 음성 테스트 |
| 메타스토어 관리자·소유자로 테스트하면 거절이 안 보임 | 소유자는 모든 권한 | 권한 테스트는 별도 사용자(`--as`)로, 허용·거부 둘 다 확인 |
| 이 LAB의 UC OSS 0.4.0 토큰 교환 API는 외부 IdP 공개키를 받다 멈출 수 있음 | 이벤트 루프 스레드에서 동기 대기(LAB 준비 중 재현) | LAB은 같은 형식의 토큰을 서버 서명 키로 발급(`dbx.py token`) |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `PERMISSION_DENIED` | 세 층 권한 중 하나 없음 | `SHOW GRANTS ON CATALOG/SCHEMA/TABLE …`, LAB `ucapi GET permissions/…` |
| 테이블이 목록에 없음 | 권한 없는 개체는 숨김 | 소유자 계정으로 존재 확인 후 권한 부여 |
| 권한을 줬는데도 거절 | 그룹 멤버십 동기화 지연, 다른 작업 공간 바인딩 | IdP·SCIM 동기화 시각, 카탈로그 작업 공간 바인딩 |
| 클라우드에서 `AccessDenied (S3)` | UC는 허용했지만 IAM 역할 신뢰·버킷 정책 문제 | 외부 위치 "연결 테스트", IAM 역할 신뢰 정책 |
| 같은 경로를 두 테이블이 가리킴 | 외부 위치 겹침 | 외부 위치·테이블 경로 목록 비교(UC는 겹침 생성을 거절) |

## 확인 문제

1. reader_a에게 테이블 `SELECT`만 주고 카탈로그·스키마 권한을 주지 않으면 읽을 수 있나요?
2. LAB 3-5에서 reader_a의 INSERT가 성공한 이유를 "자격 증명 발급"으로 설명하고, 클라우드에서 같은 시도가 실패하려면 무엇이 갖춰져야 하나요?
3. 외부 테이블과 관리형 테이블을 DROP했을 때 파일은 각각 어떻게 되나요?

<details><summary>답</summary>

1. 못 읽습니다. `USE CATALOG`와 `USE SCHEMA`도 있어야 합니다.
2. UC는 쓰기 키 발급을 거절했지만 로컬 폴더는 키 없이 쓸 수 있어 Spark가 직접 썼습니다. 클라우드에서는 버킷이 UC IAM 역할만 신뢰하고, reader_a의 컴퓨트에 다른 버킷 권한이 없어야 합니다. 그러면 읽기 전용 임시 키로는 쓰기가 실패합니다.
3. 외부 테이블은 이름만 지워지고 파일은 남습니다. 관리형 테이블은 이름과 함께 파일도 지워집니다(Databricks는 7일 동안 `UNDROP` 가능).

</details>

---

[← 02 Delta 트랜잭션](02-delta-transactions.md) · [학습 순서](../learning-path.md) · [다음: 04 수집과 스트리밍 →](04-ingestion-streaming.md)
