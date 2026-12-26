# Databricks LAB 환경 — 내 PC의 작은 레이크하우스

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 테이블의 특정 버전을 읽을 때 어떤 파일이 포함되는지 트랜잭션 로그로 설명합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 파일 목록과 버전별 조회 결과를 비교합니다. 로컬 Delta 결과와 관리형 워크스페이스 기능은 구분합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 학습 순서](../learning-path.md) · [코스 개요](../README.md) · [검증 기록](validation.md)

강의 00~07의 LAB은 Databricks 계정 없이 내 PC에서 돌아갑니다(비용 $0). 실제 Databricks의 세 층을 각각 오픈 소스 구성 요소로 바꿔 띄웁니다.

| 층 | 실제 Databricks | 이 LAB | 주소 |
| --- | --- | --- | --- |
| 컨트롤 플레인(카탈로그·권한) | Unity Catalog 메타스토어 | Unity Catalog OSS 0.4.0 컨테이너 `efl-dbx-uc`, 권한 검사 켬 | 127.0.0.1:18080 |
| 컴퓨트 플레인 | SQL 웨어하우스·클러스터 | Spark Connect 서버(PySpark 4.1.1 + delta-spark 4.2.0 + unitycatalog-spark 0.4.1) | 127.0.0.1:15002, UI :4040 |
| 스토리지 | S3·ADLS·GCS | `lab-workspaces/databricks/warehouse`(spark_catalog 관리형), `…/storage`(UC 외부 테이블) | 로컬 폴더 |
| 클라이언트 | 노트북·SQL 편집기·Databricks Connect | `dsql`·`dpy`(Spark Connect 클라이언트) | — |

**그림 0-1. 물리 구조: LAB 한 대의 구성**

```mermaid
flowchart TB
    subgraph PC["내 PC (Ubuntu · WSL2)"]
        CLI["터미널<br/>dsql · dpy · dlog · ucapi"]
        SC["Spark Connect 서버<br/>Spark 4.1.1 + Delta 4.2.0"]
        UC["Unity Catalog OSS 0.4.0<br/>Docker 컨테이너"]
        WH[("warehouse 폴더<br/>spark_catalog 테이블")]
        ST[("storage 폴더<br/>main 카탈로그 외부 테이블")]
    end
    CLI -->|"gRPC :15002"| SC
    CLI -->|"REST :18080 (권한 조회)"| UC
    SC -->|"이름·권한·임시 자격 증명"| UC
    SC -->|"Parquet + _delta_log"| WH
    SC -->|"Parquet + _delta_log"| ST
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CLI ext
    class SC proc
    class UC ctrl
    class WH,ST store
```

Spark 세션에는 카탈로그가 두 개 있습니다. `spark_catalog`(기본, UC를 거치지 않는 Hive 방식 이름)과 `main`(UC 서버에 묻는 이름)입니다. 02·04~07강은 `spark_catalog`, 03강과 07강 LAB 7-2는 `main`을 씁니다.

## 준비물

| 항목 | 확인 명령 | 없으면 |
| --- | --- | --- |
| Java 17 또는 21 | `java -version` | Ubuntu `sudo apt-get install -y openjdk-21-jre-headless`, Amazon Linux `sudo dnf install -y java-21-amazon-corretto-headless` |
| Docker | `docker ps` | 공식 설치 안내. `sudo`가 필요하면 env.sh가 알아서 `sudo docker`를 씀 |
| Python 3.10+ · venv | `python3 -m venv --help` | Ubuntu `sudo apt-get install -y python3-venv` |
| jq · curl | `jq --version` | 패키지 관리자로 설치 |
| 메모리 · 디스크 | — | 여유 메모리 3GiB, 디스크 1.5GiB(Maven jar·venv·UC 이미지) |

## 시작·확인·정리

```bash
source data-processing/databricks/labs/env.sh
lab_up      # 처음엔 pip·Maven jar 내려받기로 2~4분, 다음부터 30초 안팎
lab_check   # Delta 테이블 생성·쓰기·count(=2)·삭제, UC 카탈로그 목록
lab_down    # Spark 서버 종료, efl.course=databricks 컨테이너 삭제, 작업 폴더·venv 삭제
```

`lab_up`은 두 번 불러도 안전합니다(이미 떠 있으면 건너뜀). 서버 로그는 `lab-workspaces/databricks/connect.log`에 있습니다.

## 명령 모음

| 명령 | 하는 일 | 실제 Databricks에서 같은 자리 |
| --- | --- | --- |
| `dsql "SQL; SQL"` | 세미콜론으로 나눈 문장을 차례로 실행하고, 첫 줄에 열 이름, 다음 줄부터 값을 세로 막대로 구분해 출력. 실패한 문장은 `ERROR [오류이름] …` | SQL 편집기, 노트북 `%sql` |
| `dsql --as 이메일 "SQL"` | 그 사용자의 UC 토큰으로 실행(권한 실습) | 다른 사용자로 로그인 |
| `dsql --param k=v` · `--cols a,b` | `:k` 자리에 값 넣기 · 일부 열만 출력 | 매개변수 위젯 |
| `dpy 파일.py` | venv Python으로 PySpark 스크립트 실행(`SparkSession.builder.remote(os.environ["DBX_REMOTE"])`) | Databricks Connect |
| `dlog 테이블폴더 [버전]` | `_delta_log` 커밋을 버전별 한 줄로 요약(add·remove·txn·metaData·protocol) | 없음(파일을 직접 열어야 함) |
| `dbx_tbl 스키마.테이블` | spark_catalog 테이블의 폴더 경로 | `DESCRIBE DETAIL`의 `location` |
| `dprof` | 마지막 데이터 스캔의 읽은 파일 수·바이트·행(Spark UI REST API) | 쿼리 프로필 |
| `ucapi [--as 이메일] GET 경로` | UC REST API 호출(`catalogs`, `permissions/table/…`, `temporary-table-credentials` 등) | 카탈로그 탐색기, `SHOW GRANTS` |
| `uc_user 이메일` | UC에 사용자 등록(SCIM) | 계정 콘솔 사용자 추가 |

`sql` 언어로 표시된 강의 블록은 러너가 `dsql`로 실행합니다.

## 러너로 강의 전체 검증

```bash
python3 scripts/lab_run.py data-processing/databricks             # lab_up → 강의 00~07 → lab_down, 약 6분(첫 실행 +3분)
python3 scripts/lab_run.py data-processing/databricks 02 05       # 강의 일부만
python3 scripts/lab_run.py data-processing/databricks --no-up --no-down 06   # 이미 띄운 환경에서
python3 scripts/lab_run.py data-processing/databricks --mode unit # labs/test_dbx.py 단위 테스트
```

예상 출력과 비교할 때 바뀌는 값(저장소 경로 `<REPO>`, UUID, 시각, Parquet 파일 이름의 UUID, Spark 앱 ID)은 [lab.yaml](lab.yaml)의 masks와 공통 규칙이 가립니다. 리퀴드 클러스터링 경계처럼 실행마다 조금씩 다른 값은 강의에서 `expect match=regex`로 비교합니다.

## Delta 계약 SQL

[delta-contract.sql](delta-contract.sql)은 합성 이벤트 6개로 "중복 이벤트, 엔터티별 최신 버전, 같은 버전의 상충 값 거부, 삭제 표시(tombstone) 보존, 재실행 멱등, 늦게 온 옛 이벤트가 삭제를 되살리지 않음"을 한 번에 검사합니다. 로컬에서 그대로 돌아가고(02강 LAB 2-5), Databricks SQL 편집기에서도 매개변수 `lab_table`만 바꿔 실행할 수 있습니다.

```bash
dsql --param lab_table=spark_catalog.tx.efl_dbx_orders_run01 < data-processing/databricks/labs/delta-contract.sql
```

기대 결과: 물리 행 3개(A 버전 2·125, B 버전 2·삭제, C 버전 1·50), 활성 금액 합 175. 단일 쓰기 작업을 전제로 한 계약이며, 검사와 MERGE가 별도 문장이라 동시 쓰기 경쟁은 막지 못합니다(02강 LAB 2-4에서 충돌을 따로 재현).

## 선택: 실제 Databricks에서 실행

각 강의 끝의 `paid tier=cloud` 블록은 Databricks 작업 공간이 있을 때만 실행합니다. 러너는 `--include-paid`를 줄 때만 이 블록을 돌립니다.

| 작업 공간 | 비용 | 제한 |
| --- | --- | --- |
| [Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition) | $0 | 서버리스만, SQL 웨어하우스 1개(2X-Small), 하루 할당량 초과 시 그날 정지, 계정 콘솔 없음 |
| 유료(회사 학습용 등) | 서버리스 SQL 2X-Small 4 DBU/시간 × 단가(예시 $0.70 → 약 $2.8/시간) | 계정 관리자가 정한 예산·권한 |

```bash
# Databricks CLI 로그인 후(databricks auth login --host https://<작업공간>.cloud.databricks.com)
export DATABRICKS_WAREHOUSE_ID=<SQL 웨어하우스 ID>
source data-processing/databricks/labs/env.sh
dbx_cloud_sql "SELECT current_version()"   # Statement Execution API로 한 문장
dbx_cloud_stop                             # 웨어하우스 정지(유료 작업 공간 과금 중단)
```

운영 카탈로그·공유 스키마에는 쓰지 않습니다. 실습용 스키마 하나를 정하고, 끝나면 `DROP SCHEMA … CASCADE`와 `dbx_cloud_stop`으로 정리합니다.

## 로컬 LAB이 대신하지 못하는 것

| Databricks 기능 | 로컬에서 | 확인 방법 |
| --- | --- | --- |
| Photon | 없음(OSS Spark JVM 실행) | 01·05강 선택 블록, 쿼리 프로필 |
| UC 관리형 테이블·예측 최적화 | OSS 0.4.0은 관리형 테이블이 실험 단계라 외부 테이블로 실습 | Free Edition |
| 행 필터·열 마스크, 리니지, 감사 로그 | 없음 | 03강 선택 블록, `system.access.*` |
| Auto Loader(`cloudFiles`), Lakeflow 파이프라인 | 파일 스트림 소스, Spark 선언형 파이프라인으로 같은 원리 | 04강 선택 블록 |
| Lakeflow Jobs·번들 배포 | 스크립트 재실행으로 재시도를 흉내, YAML 검토 | 06강 선택 블록 |
| 시스템 테이블(`system.billing.*`) | 없음, 비용은 계산식으로 | 05강 선택 블록 |
