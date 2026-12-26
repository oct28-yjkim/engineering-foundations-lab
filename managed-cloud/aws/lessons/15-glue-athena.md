# AWS 15. Glue 카탈로그·크롤러·ETL + Athena — S3 로그를 표로 읽고 Parquet로 바꾸기

[← AWS 14](14-ecs-fargate.md) · [AWS 코스](../README.md) · [대응표: 분석](../../shared/service-map/08-analytics.md#glue-catalog) · [다음: AWS 16 Route 53 Resolver →](16-route53-resolver.md)

같은 날짜의 접근 로그를 조회해도 파일 형식에 따라 Athena가 읽는 데이터양이 달라집니다. S3의 날짜별 JSON 로그를 Glue Data Catalog에 등록하고 Parquet로 변환합니다. 두 형식에 같은 SQL을 실행해 과금 기준인 스캔 바이트를 비교합니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| Data Catalog | "S3 어느 폴더가 어떤 열을 가진 표인지" 적어 둔 메타데이터 저장소. Athena·EMR·Redshift Spectrum이 같이 씀 |
| 데이터베이스·테이블 | 카탈로그 안의 이름 묶음과 표 정의(위치·형식·열·파티션) |
| 크롤러 | S3 파일을 읽어 형식과 열, 파티션을 파악한 뒤 카탈로그에 표를 등록하거나 갱신합니다. |
| 파티션 | `dt=2026-12-01` 같은 폴더. 쿼리에서 조건을 주면 그 폴더만 읽음 |
| Glue ETL 잡 | 서버 없이 도는 Spark 작업. DPU(4 vCPU·16GB) 시간으로 과금 |
| Athena | S3의 파일을 SQL로 조회합니다. 이 실습에서는 읽은 데이터양에 따라 TB당 $5로 계산합니다. |
| Parquet | 데이터를 열 단위로 압축해 저장하는 파일 형식입니다. 조회에 필요한 열만 읽을 수 있습니다. |

## 2. 구조

**그림 15-1. 논리 구조: 원본 → 카탈로그 → 변환 → 쿼리**

```mermaid
flowchart LR
    RAW["S3 raw/access/dt=YYYY-MM-DD/*.json"] --> CR["크롤러"]
    CR --> CAT["Glue Data Catalog<br/>db.access (JSON)"]
    CAT --> ATH["Athena 쿼리"]
    CAT --> JOB["Glue ETL 잡 (Spark)<br/>JSON → Parquet"]
    JOB --> CUR["S3 curated/access/<br/>dt=…/*.parquet"]
    JOB --> CAT2["db.access_parquet<br/>(잡이 카탈로그 갱신)"]
    CAT2 --> ATH
    ATH --> OUT["S3 athena/ (결과)"]
```

**그림 15-2. 물리 구조: 데이터와 실행 엔진의 위치**

```mermaid
flowchart TB
    subgraph REG["리전 us-east-1"]
        subgraph BKT["S3 버킷 (내 계정)"]
            RAW[("raw/access/dt=…/*.json")]
            CUR[("curated/access/dt=…/*.parquet")]
            OUT[("athena/ 결과")]
        end
        subgraph MANAGED["AWS 관리 영역 (VPC 밖, 서버 안 보임)"]
            CRAWL["크롤러 실행"]
            SPARK["Glue Spark 작업자<br/>DPU 단위 과금"]
            ENGINE["Athena 엔진<br/>스캔량 과금"]
        end
        CAT[("Glue Data Catalog<br/>계정·리전 단위")]
    end
    CRAWL -->|"샘플 읽기"| RAW
    CRAWL -->|"테이블 등록"| CAT
    SPARK -->|"읽기"| RAW
    SPARK -->|"Parquet 쓰기"| CUR
    ENGINE -->|"스키마 조회"| CAT
    ENGINE -->|"스캔"| CUR
    ENGINE -->|"결과 쓰기"| OUT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CRAWL,SPARK,ENGINE proc
    class RAW,CUR,OUT,CAT store
```

## 3. 동작 흐름

**그림 15-3. 동작 흐름: Athena 쿼리 한 번과 파티션 가지치기**

```mermaid
sequenceDiagram
    autonumber
    participant U as 나
    participant A as Athena
    participant C as Glue Catalog
    participant S as S3
    U->>A: SELECT status, count(*) ... WHERE dt='2026-12-03'
    A->>C: 테이블 위치·형식·파티션 목록 조회
    C-->>A: s3://…/raw/access/, JSON, 파티션 dt=…
    A->>S: dt=2026-12-03 폴더만 읽기 (파티션 가지치기)
    S-->>A: JSON 전체 열 → 스캔 바이트 큼
    A-->>U: 결과 + DataScannedInBytes
    Note over U,S: Parquet 표에서는 status 열만 읽어 스캔 바이트가 몇 분의 1로 줄어듦
```

## 4. 실습 비용

| 리소스 | 요금(us-east-1) | 공식 요금 |
| --- | --- | --- |
| 크롤러 | **DPU-시간당 $0.44**, 초 단위·최소 10분 → 실행 1번 약 $0.07~0.15 | [Glue 요금](https://aws.amazon.com/glue/pricing/) |
| ETL 잡 Glue 5.0, G.1X 2개 | **DPU-시간당 $0.44**, 최소 1분 → 약 3분이면 $0.04 (요금표상 Glue 6.0 이상은 $0.308, Flex는 더 쌈) | 같은 페이지 |
| Data Catalog | 객체 100만 개·요청 100만 건까지 무료 | 같은 페이지 |
| Athena | **TB당 $5**, 쿼리당 최소 10MB → 쿼리 10번에 1센트 미만 | [Athena 요금](https://aws.amazon.com/athena/pricing/) |
| S3 | 실습 데이터 수 MB → 0원에 가까움 | [S3 요금](https://aws.amazon.com/s3/pricing/) |

전체 약 **$0.15~0.30**. 크롤러를 일정(schedule)으로 돌려 두면 실행마다 최소 10분이 과금되니 실습 뒤 일정을 걸지 마세요.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　원본 스키마와 변환 단계 → 카탈로그에 등록된 열과 조회 결과

1. **Skydive에 요청** “이 실습에서 ‘원본 스키마와 변환 단계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 15-1. 샘플 접근 로그를 날짜 폴더로 올리기’입니다.
3. **결과 확인** **카탈로그에 등록된 열과 조회 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 같은 쿼리를 JSON 표와 Parquet 표에 실행했을 때 스캔 바이트가 다른 이유 두 가지는?

실행기 계획 · 기본 제외 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
lab_save LAKE_BUCKET "$PREFIX-lake-$ACCOUNT_ID"
lab_save GLUE_DB "${PREFIX}_lake"
export ATHENA_OUT="s3://$LAKE_BUCKET/athena/"
```

### LAB 15-1. 샘플 접근 로그를 날짜 폴더로 올리기

<!-- lab: paid tier=cloud -->
```bash
aws s3 mb "s3://$LAKE_BUCKET"
aws s3api put-bucket-tagging --bucket "$LAKE_BUCKET" --tagging "TagSet=[{Key=LabId,Value=$LAB_ID}]"
aws s3api put-public-access-block --bucket "$LAKE_BUCKET" \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

python3 - "$LAB_DIR/raw" <<'EOF'
import json, os, random, sys
from datetime import datetime, timedelta
random.seed(7)
root = sys.argv[1]
paths = ["/", "/login", "/api/orders", "/api/items", "/health"]
for d in range(3):
    day = datetime(2026, 12, 1) + timedelta(days=d)
    folder = os.path.join(root, f"dt={day:%Y-%m-%d}")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "part-0.json"), "w") as f:
        for i in range(20000):
            ts = day + timedelta(seconds=i * 4)
            st = random.choices([200, 301, 404, 500, 503], [85, 4, 6, 3, 2])[0]
            f.write(json.dumps({"ts": ts.isoformat() + "Z", "method": random.choice(["GET", "POST"]),
                "path": random.choice(paths), "status": st, "bytes": random.randint(200, 50000),
                "latency_ms": random.randint(2, 900), "user_agent": "efl-lab/1.0 (synthetic)",
                "request_id": f"{d}-{i:06d}"}) + "\n")
print("생성 완료:", root)
EOF
aws s3 sync "$LAB_DIR/raw" "s3://$LAKE_BUCKET/raw/access/"
aws s3 ls "s3://$LAKE_BUCKET/raw/access/" --recursive --human-readable --summarize | tail -3
```

### LAB 15-2. Glue 역할 · 데이터베이스 · 크롤러

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/glue-trust.json" <<'EOF'
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Principal": { "Service": "glue.amazonaws.com" }, "Action": "sts:AssumeRole" }] }
EOF
lab_save GLUE_ROLE_ARN "$(aws iam create-role --role-name "$PREFIX-glue" \
  --assume-role-policy-document "file://$LAB_DIR/glue-trust.json" --tags "Key=LabId,Value=$LAB_ID" \
  --query Role.Arn --output text)"
aws iam attach-role-policy --role-name "$PREFIX-glue" --policy-arn arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole
cat > "$LAB_DIR/glue-s3.json" <<EOF
{ "Version": "2012-10-17", "Statement": [
  { "Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"], "Resource": "arn:aws:s3:::$LAKE_BUCKET/*" },
  { "Effect": "Allow", "Action": "s3:ListBucket", "Resource": "arn:aws:s3:::$LAKE_BUCKET" } ] }
EOF
aws iam put-role-policy --role-name "$PREFIX-glue" --policy-name lake-bucket --policy-document "file://$LAB_DIR/glue-s3.json"
sleep 10    # 새 역할이 전파될 시간

aws glue create-database --database-input "Name=$GLUE_DB,Description=efl lab"
aws glue create-crawler --name "$PREFIX-raw" --role "$GLUE_ROLE_ARN" --database-name "$GLUE_DB" \
  --targets "{\"S3Targets\":[{\"Path\":\"s3://$LAKE_BUCKET/raw/access/\"}]}" \
  --schema-change-policy UpdateBehavior=UPDATE_IN_DATABASE,DeleteBehavior=LOG \
  --recrawl-policy RecrawlBehavior=CRAWL_EVERYTHING --tags "LabId=$LAB_ID"
aws glue start-crawler --name "$PREFIX-raw"
crawler_state() { aws glue get-crawler --name "$1" --query Crawler.State --output text; }
sleep 30; wait_for "크롤러" READY crawler_state "$PREFIX-raw"      # 보통 1~3분
aws glue get-crawler --name "$PREFIX-raw" --query 'Crawler.LastCrawl.[Status,ErrorMessage]' --output text
aws glue get-tables --database-name "$GLUE_DB" \
  --query 'TableList[].[Name,StorageDescriptor.Location,length(PartitionKeys)]' --output table
aws glue get-partitions --database-name "$GLUE_DB" --table-name access --query 'Partitions[].Values' --output text
```

크롤러는 마지막 폴더 이름(`access`)을 테이블 이름으로, `dt=` 폴더를 파티션 열로 잡습니다.

### LAB 15-3. Athena로 JSON 표 쿼리

<!-- lab: paid tier=cloud -->
```bash
athena "SELECT dt, status, count(*) AS n FROM $GLUE_DB.access WHERE dt = '2026-12-03' GROUP BY dt, status ORDER BY n DESC"
athena "SELECT path, approx_percentile(latency_ms, 0.95) AS p95 FROM $GLUE_DB.access GROUP BY path ORDER BY p95 DESC"
```

첫 쿼리는 하루 폴더만(약 3분의 1), 두 번째는 전체를 읽습니다. 출력 첫 줄의 `스캔:` 바이트를 적어 두세요.

### LAB 15-4. Glue ETL 잡: JSON → Parquet (카탈로그 자동 갱신)

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/to_parquet.py" <<'EOF'
import sys
from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext

args = getResolvedOptions(sys.argv, ["JOB_NAME", "db", "bucket"])
glue = GlueContext(SparkContext.getOrCreate())
job = Job(glue); job.init(args["JOB_NAME"], args)

src = glue.create_dynamic_frame.from_catalog(database=args["db"], table_name="access",
                                             transformation_ctx="src")   # 북마크 기준
src = src.drop_fields(["user_agent"])                                     # 쓰지 않는 열 버리기
sink = glue.getSink(connection_type="s3", path=f"s3://{args['bucket']}/curated/access/",
                    enableUpdateCatalog=True, updateBehavior="UPDATE_IN_DATABASE",
                    partitionKeys=["dt"], transformation_ctx="sink")
sink.setFormat("glueparquet", compression="snappy")
sink.setCatalogInfo(catalogDatabase=args["db"], catalogTableName="access_parquet")
sink.writeFrame(src)
job.commit()
EOF
aws s3 cp "$LAB_DIR/to_parquet.py" "s3://$LAKE_BUCKET/scripts/to_parquet.py"

aws glue create-job --name "$PREFIX-to-parquet" --role "$GLUE_ROLE_ARN" --glue-version 5.0 \
  --command "Name=glueetl,ScriptLocation=s3://$LAKE_BUCKET/scripts/to_parquet.py,PythonVersion=3" \
  --worker-type G.1X --number-of-workers 2 --timeout 15 \
  --default-arguments "{\"--db\":\"$GLUE_DB\",\"--bucket\":\"$LAKE_BUCKET\",\"--job-bookmark-option\":\"job-bookmark-enable\",\"--TempDir\":\"s3://$LAKE_BUCKET/tmp/\"}" \
  --tags "LabId=$LAB_ID"
RUN=$(aws glue start-job-run --job-name "$PREFIX-to-parquet" --query JobRunId --output text)
job_state() { aws glue get-job-run --job-name "$PREFIX-to-parquet" --run-id "$RUN" --query JobRun.JobRunState --output text; }
wait_for "ETL 잡" SUCCEEDED job_state      # 시작 대기 포함 2~5분
aws glue get-job-run --job-name "$PREFIX-to-parquet" --run-id "$RUN" \
  --query 'JobRun.[JobRunState,ExecutionTime,DPUSeconds,ErrorMessage]' --output text
aws s3 ls "s3://$LAKE_BUCKET/curated/access/" --recursive --human-readable --summarize | tail -3
```

`DPUSeconds`(또는 `ExecutionTime × 작업자 수`)가 과금 기준입니다. 같은 잡을 한 번 더 돌리면 **잡 북마크** 덕분에 새 파일이 없어서 거의 바로 끝납니다.

### LAB 15-5. 스캔 바이트 비교와 새 파티션

<!-- lab: paid tier=cloud -->
```bash
athena "SELECT status, count(*) FROM $GLUE_DB.access         WHERE dt = '2026-12-03' GROUP BY status"
athena "SELECT status, count(*) FROM $GLUE_DB.access_parquet WHERE dt = '2026-12-03' GROUP BY status"

# 새 날짜 폴더가 생기면? 카탈로그에 파티션이 없어서 Athena는 못 봄
aws s3 cp "s3://$LAKE_BUCKET/raw/access/dt=2026-12-03/part-0.json" "s3://$LAKE_BUCKET/raw/access/dt=2026-12-04/part-0.json"
athena "SELECT count(*) FROM $GLUE_DB.access WHERE dt = '2026-12-04'"      # 0
athena "MSCK REPAIR TABLE $GLUE_DB.access"                                   # 또는 크롤러 재실행·파티션 프로젝션
athena "SELECT count(*) FROM $GLUE_DB.access WHERE dt = '2026-12-04'"      # 20000
```

Parquet 쪽 스캔 바이트가 몇 분의 1 이하로 나오면 성공입니다. 매일 폴더가 생기는 로그는 13에서 쓴 **파티션 프로젝션**이 크롤러·MSCK보다 싸고 확실합니다.

## 6. GCP·Azure에서 같은 일

| 할 일 | GCP | Azure |
| --- | --- | --- |
| 카탈로그 | BigQuery 데이터셋 + BigLake 외부 테이블, Dataplex 카탈로그 | Microsoft Purview, Fabric OneLake 카탈로그 |
| 자동 스키마 탐지 | 외부 테이블 `--autodetect`, Dataplex discovery | Synapse·Fabric 자동 추론 |
| 서버리스 SQL | BigQuery (스캔 TB당 과금 또는 슬롯) | Synapse 서버리스 SQL 풀(처리 TB당), Fabric SQL 엔드포인트 |
| 서버리스 Spark ETL | Dataproc Serverless, Dataflow | Synapse Spark, Fabric 데이터 엔지니어링 |
| 파티션 | Hive 파티션 `--hive_partitioning_mode=AUTO` | `filepath()` 함수, Delta 파티션 |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: GCS의 dt= 폴더를 BigQuery 외부 테이블로 (Hive 파티션 자동 인식)
bq mk --dataset --location=asia-northeast3 lake
bq mkdef --source_format=NEWLINE_DELIMITED_JSON --autodetect \
  --hive_partitioning_mode=AUTO --hive_partitioning_source_uri_prefix=gs://BUCKET/raw/access \
  "gs://BUCKET/raw/access/*" > /tmp/access_def.json
bq mk --external_table_definition=/tmp/access_def.json lake.access
bq query --use_legacy_sql=false --dry_run 'SELECT status, COUNT(*) FROM lake.access WHERE dt = "2026-12-03" GROUP BY status'
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: Synapse 작업 영역(서버리스 SQL 풀 기본 포함)
az synapse workspace create -g efl-lab -n efl-syn --storage-account efllake --file-system lake \
  --sql-admin-login-user sqladmin --sql-admin-login-password 'ChangeMe-12345!' -l koreacentral
# 서버리스 SQL: SELECT ... FROM OPENROWSET(BULK 'https://efllake.dfs.core.windows.net/lake/raw/access/dt=*/*.json', FORMAT='CSV', ...)
```

BigQuery는 `--dry_run`으로 **실행 전에** 스캔 바이트를 알려 줍니다. Athena에는 이 기능이 없어서 작업 그룹의 "쿼리당 스캔 한도"로 사고를 막습니다.

## 7. 정리

<!-- lab: paid tier=cloud -->
```bash
bash managed-cloud/aws/labs/cleanup-services.sh   # 14~21 전체. 이 강의만: 아래
```

수동: 잡·크롤러 삭제 → `aws glue delete-database --name "$GLUE_DB"`(테이블 함께 삭제) → `aws s3 rb "s3://$LAKE_BUCKET" --force` → 역할 정책 분리·삭제.

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 크롤러 최소 10분 과금 | 자주 돌리면 비쌈. 형식이 고정이면 DDL로 표를 직접 만들고 파티션 프로젝션 |
| 크롤러의 표 쪼개기 | 폴더마다 스키마가 조금씩 다르면 표가 여러 개 생김 → `Grouping` 설정, 테이블 수준 지정 |
| 새 파티션은 자동 아님 | 크롤러·MSCK·`ALTER TABLE ADD PARTITION`·프로젝션 중 하나 필요 |
| 작은 파일 대량 | Firehose·Lambda가 만든 수 KB 파일 수만 개 → Athena·Glue 모두 느려짐. ETL에서 합치기 |
| JSON 열 이름 대소문자 | Athena(Hive)는 소문자로 다룸. 대소문자만 다른 키가 있으면 SerDe 오류 |
| Lake Formation | 켜져 있으면 IAM 권한만으로는 표 접근 불가. Lake Formation 권한 추가 필요 |
| 잡 북마크 | 소스 파일 수정 시각 기준. 같은 파일을 덮어쓰면 다시 읽지 않을 수 있음 |

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 크롤러 성공인데 표 없음 | `LastCrawl` 로그(CloudWatch `/aws-glue/crawlers`), 역할의 S3 권한, 경로 끝 `/` |
| Athena `HIVE_PARTITION_SCHEMA_MISMATCH` | 파티션마다 열 형식이 다름 → 크롤러 "파티션은 테이블 스키마 상속" 설정 |
| Athena `Access Denied` | 결과 위치(`ATHENA_OUT`) 쓰기 권한, KMS 암호화 버킷이면 키 권한 |
| ETL 잡 `FAILED` | `ErrorMessage`, CloudWatch `/aws-glue/jobs/error`, 스크립트 S3 경로 |
| Parquet 표가 안 생김 | `enableUpdateCatalog`·`setCatalogInfo`, 역할의 `glue:CreateTable` (AWSGlueServiceRole에 포함) |

**로컬에서 이어서 실습하기** · [AWS 25 S3 원본 버전과 매출 재처리](../../aws-reliability/lessons/25-s3-versions.md)

## 10. 확인 문제

1. 같은 쿼리를 JSON 표와 Parquet 표에 실행했을 때 스캔 바이트가 다른 이유 두 가지는?
2. 매시간 폴더가 생기는 로그에 크롤러를 매시간 돌리면 한 달 크롤러 비용은 최소 얼마인가요? 대안은?
3. Athena 작업 그룹에서 "쿼리당 스캔 한도"를 걸면 어떤 사고를 막을 수 있나요?
