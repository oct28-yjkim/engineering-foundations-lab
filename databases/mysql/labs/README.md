# MySQL 실습 — 실제 엔진 관측과 트러블슈팅

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** NULL과 0이 집계에 미치는 영향에서 출발해 MySQL이 값을 읽고 잠그는 과정을 봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 같은 표에서 COUNT(*), COUNT(금액), AVG(금액)를 계산하고 어떤 주문이 분모에서 빠졌는지 확인합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[트랙](../README.md) · [운영 runbook](../operations.md) · [선택 원리 부록](offline.md) · [검증 기록](validation.md)

기본은 실제 MySQL을 준비해 정상 상태를 측정하고 [운영 runbook](../operations.md)의 잠금·MDL·느린 쿼리 사건을 진단하는 경로입니다. 모든 명령은 저장소 루트에서 실행합니다. 환경이 없으면 설계/원리 학습만 수행하고 운영 완료는 보류합니다. 모형 코드는 마지막 선택 부록에 보존합니다.

## 0. 빠른 시작: env.sh와 공통 러너

강의의 `sql` 블록은 [env.sh](env.sh)의 함수로 실행합니다. 저장소 루트에서 시작합니다.

```bash
source databases/mysql/labs/env.sh
lab_up          # compose up --wait 후 임시 초기화 서버가 끝날 때까지 기다림
my_lab_schema   # 개인 schema efl_lab을 새로 만듦(강의마다 처음 상태로)
myl <<< "SELECT VERSION(), DATABASE();"
lab_check       # 엔진·InnoDB·쓰기 확인
lab_down        # 컨테이너와 볼륨 삭제
```

| 함수 | 하는 일 |
| --- | --- |
| `my` | 컨테이너 안 Unix socket으로 `mysql` 클라이언트 실행(비밀번호는 컨테이너 환경변수에서 읽음) |
| `myl` | `my --table efl_lab`, 강의의 `sql` 블록을 이걸로 실행 |
| `my_lab_schema` | `efl_lab` schema를 지우고 다시 만듦 |
| `lab_up` / `lab_check` / `lab_down` | 준비 / 확인 / 정리 |
| `myr` | `my -N -r --batch efl_lab`, 머리글 없이 값만 받아 셸 변수에 담을 때 |
| `mysh` | 컨테이너 안에서 셸 명령 실행(데이터 디렉터리 확인·`mysqldump` 등) |
| `my2_fresh` | 두 번째 서버(복제본) `replica`를 새로 만들고 접속 가능할 때까지 기다림. 강의 05·06에서 사용 |
| `my2` / `my2l` | 복제본에 `mysql` 클라이언트 실행 / 표 형식 |
| `mycp` | 컨테이너 안 파일을 호스트로 복사(`docker compose cp`). 바이트 분석용 |
| `ibf` | [innodb_files.py](innodb_files.py) 실행. `space`·`page`·`rows`·`sdi`(.ibd), `redo`, `dblwr`, `binlog`(binlog·relay log) |

강의 전체를 한 번에 검증하려면 공통 러너를 씁니다. 러너는 `lab_up`, 강의마다 `my_lab_schema`, `sql` 블록 실행과 예상 출력 비교, `lab_check`(아래 `engine_lab.py --run-local` 포함), `lab_down` 순서로 돕니다.

```bash
python3 scripts/lab_run.py databases/mysql
```

## 1. MySQL 8.4.11 단일 노드 준비

[Compose](../compose.yaml)는 Docker Official Image `mysql:8.4.11`을 사용합니다. 별도 Docker 엔진·Compose v2·이미지 다운로드 네트워크와 디스크가 필요합니다. Python SQL connector나 호스트의 `mysql` client 설치는 필요하지 않고, Docker CLI가 PATH에서 실행 가능해야 합니다.

이 구성은 `engineering-foundations-mysql-lab` project의 기본 service `mysql`(hostname `efl-mysql-lab`, server_id `8411`)과, 강의 05·06에서만 `my2_fresh`로 켜는 profile `replica` service(hostname `efl-mysql-replica`, server_id `8412`, 메모리 1GB 추가)입니다. 기존 PostgreSQL/ClickHouse/Kafka/OpenSearch와 network·volume을 공유하지 않습니다. **호스트 포트를 전혀 열지 않으며**, 로컬 Docker exec로 컨테이너 안의 Unix socket에 연결합니다. Docker daemon 접근 권한 자체는 강력한 관리자 권한이므로 격리된 개인 개발 환경에서만 사용합니다.

root 비밀번호 `local_mysql_root_not_for_production`은 공개된 학습용 dummy입니다. 실제 비밀이 아니며 운영·공유 호스트·개인정보에는 사용할 수 없습니다. root는 실습 편의를 위한 고권한 계정이고 앱 권한 설계가 아닙니다. 호스트 포트가 없다고 다른 컨테이너·Docker 관리자·로컬 사용자로부터 완전한 보안 격리가 생기지는 않습니다.

```bash
docker version
docker compose -f databases/mysql/compose.yaml config --quiet
docker compose -f databases/mysql/compose.yaml up -d --wait
docker compose -f databases/mysql/compose.yaml ps
docker compose -f databases/mysql/compose.yaml logs --tail=60 mysql
python3 -B databases/mysql/labs/engine_lab.py --help
python3 -B databases/mysql/labs/engine_lab.py --run-local
```

`up`은 이미지·컨테이너·network·named volume을 생성합니다. Docker를 원격 context로 연결해 둔 환경에서 위 명령을 그대로 실행하지 말고 먼저 `docker context show`와 `docker context inspect`로 개인 로컬 대상을 확인합니다. 아래 runner의 guard가 수동 Docker 명령까지 대신 보호하지는 않습니다.

Compose에는 memory 1GB·CPU 2개·buffer pool 128MiB·최대 연결 30개를 작은 fixture의 출발 예산으로 둡니다. 이는 production sizing 권장값이나 최소 실행 보장이 아닙니다. 초기화/OOM 실패는 로그와 Docker VM 예산을 먼저 확인합니다. 엔진이 꺼져 있으면 중단하고 사용자가 환경을 준비합니다. runner는 Docker Desktop을 시작하거나 host 설정을 바꾸지 않습니다.

## 2. runner의 대상·쓰기 제한

`--help`와 인자 없는 실행은 subprocess를 시작하지 않습니다. `--run-local`에서만 다음을 수행합니다.

1. Docker/Compose/MySQL 연결 override 환경변수를 제거하고 기본 Docker 설정의 저장된 context를 읽습니다. 사용자가 환경변수로 지정한 다른 context/host/config를 따라가지 않습니다. Unix socket 또는 허용된 로컬 Windows named pipe만 받고 TCP/SSH endpoint를 거부합니다.
2. 이후 명령은 검사한 `--host`, 저장소 내 고정 Compose 파일·project·service를 명시합니다. 이는 로컬 전송/실수 방지이며 Docker 관리자나 위조된 서버에 대한 인증 경계는 아닙니다.
3. 컨테이너 안의 고정 shell 명령이 root password를 읽고 MySQL Unix socket client를 실행합니다. host argv에 비밀번호를 넣지 않고 SQL은 stdin으로 전달합니다. 임의 host/database/SQL 인자는 없습니다.
4. 서버 version/hostname/server_id/InnoDB 및 durability/binlog/GTID 설정을 읽기 전용으로 확인합니다. 일치하지 않으면 DB를 생성하지 않습니다.
5. 매번 `efl_mysql_<UUID>` 새 DB 하나만 만듭니다. 기존 DB를 재사용하거나 삭제하지 않고, 같은 이름이 이미 있으면 실패합니다. 모든 DDL/DML은 새 DB의 합성 fixture에만 수행합니다.

client는 option/login 파일·재접속·local infile·대화형 system command를 제한합니다. 선택한 8.4.11의 지원 옵션은 [공식 mysql client 옵션](https://dev.mysql.com/doc/refman/8.4/en/mysql-command-options.html)을 기준으로 하며, 다른 버전의 client에 임의 적용하지 않습니다.

고정 명령 수 16회와 각 subprocess timeout 30초를 제한합니다. 출력 크기 1MiB 검사는 **캡처 후 검증**이며 streaming 메모리 상한은 아닙니다. 각 SQL session의 lock wait와 일부 SELECT 실행 시간도 제한하지만 전체 서버 statement의 강제 취소 보장은 아닙니다. timeout으로 Docker client가 끝나도 서버 실행이 끝났거나 rollback됐다고 단정하지 않습니다.

실패하면 stage·신규 DB·생성 시도/확인 여부만 남기고 원시 stderr·SQL·비밀번호를 출력하지 않습니다. 실패/성공 DB 모두 보존하며 자동 cleanup은 없습니다. 재실행은 또 다른 DB를 생성하므로 namespace·용량·결과를 원장에 기록합니다. DDL은 implicit commit이 생길 수 있으므로 실패한 schema 초기화 전체가 transaction rollback된다고 가정하지 않습니다.

## 3. 합성 fixture와 SQL oracle

두 계정의 초기 잔액은 최소 단위 정수로 alpha=10000, beta=5000입니다. 주문은 다음과 같습니다.

| order_id | account_id | amount_cents | currency | tag |
| --- | --- | --- | --- | --- |
| 101 | 1 | 1200 | USD | x |
| 102 | 1 | 300 | NULL | x |
| 103 | 2 | 700 | USD | NULL |
| 104 | 2 | 900 | EUR | y |

아래는 **기대값**입니다. 실제 수행 여부는 [검증 기록](validation.md)에 따릅니다.

| 검사 | 통과 조건 |
| --- | --- |
| 행/NULL/중복/합계 | 주문 COUNT(*)=4, COUNT(currency)=3, DISTINCT currency=2, 금액 합계=3100 |
| `currency NOT IN ('USD', NULL)` | 결과 0건. NULL을 일반 값처럼 비교하면 틀림 |
| `NOT EXISTS` 반조인 | order_id=102,104. NULL currency를 포함하는 것이 명시한 equality 계약 |
| tag 그룹 | NULL=1,x=2,y=1 |
| 계정별 주문 합계 | alpha=1500,beta=1600 |
| 복합 index와 조회 | owner_code/balance_cents 선언·조회 결과 1/10000; JSON EXPLAIN 구조 확인 |
| 1250 이체 COMMIT | ID1=8750,ID2=6250, 총액=15000 |
| 추가 500 이체 후 ROLLBACK | transaction 안 8250/6750, rollback 후 8750/6250 |
| 중복 PK / 없는 FK / 음수 balance | 각각 오류 1062 / 1452 / 3819 및 기대 SQLSTATE |
| 최종 전체 상태 | 계정 2개·주문 4개와 모든 field 일치, InnoDB 확인 |

작은 fixture는 optimizer가 scan 또는 다른 index를 고를 수 있으므로 특정 plan·estimated cost·latency를 성공 조건으로 고정하지 않습니다. EXPLAIN JSON이 파싱된다는 사실도 성능 개선 증거가 아닙니다. 두 session이 아닌 단일 session transaction 검산만으로 MVCC·deadlock·실제 동시성 검증을 주장하지 않습니다.

## 4. 필수 운영 실습: 다중 세션·관측·회복

```bash
docker compose -f databases/mysql/compose.yaml exec mysql mysql --no-defaults --no-login-paths --protocol=socket --socket=/var/run/mysqld/mysqld.sock -uroot -p
```

위 명령은 비밀번호를 프롬프트에 입력합니다. 로컬 학습용 dummy만 사용하며 실제 secret을 shell history·스크립트에 넣지 않습니다. runner 출력의 DB를 확인하고 `USE`하되, 자동 검증 fixture는 결과 보존용으로 남겨 두고 강의의 새 실험 객체/DB를 따로 만듭니다.

두 터미널의 connection ID·isolation·autocommit·사건 순서를 기록합니다. [28주 커리큘럼](../curriculum.md)의 LOCAL-SESSIONS는 학습자가 직접 수행하는 과제입니다. 기다림은 sleep 시간 추측만으로 판정하지 않고 Performance Schema의 data_locks/data_lock_waits·metadata_locks와 session 상태를 대조합니다. 다른 세션을 임의 KILL하거나 공유 설정을 바꾸지 않습니다.

[운영 runbook](../operations.md)에 따라 정상 기준선과 서로 다른 사건 2개를 수행하고 지표의 단위/창·경쟁 가설·제한된 조치·회복 후 원장을 제출합니다. 정상 fixture runner의 PASS와 실제 진단 완료는 다른 관문입니다.

## 5. 보존과 재현

```bash
docker compose -f databases/mysql/compose.yaml images
docker image inspect mysql:8.4.11 --format '{{json .RepoDigests}}'
docker compose -f databases/mysql/compose.yaml stop
docker compose -f databases/mysql/compose.yaml start
```

stop/start는 named volume을 보존합니다. 기존 volume에는 환경변수 변경이 초기 계정/데이터를 다시 적용하지 않습니다. 비밀번호가 안 맞는다고 volume을 지우지 말고 실제 대상·초기화 이력·보존 여부를 먼저 확인합니다. 삭제 명령은 자동 제공하지 않으며 필요한 결과를 별도 보존하고 정확한 대상의 소유권을 확인한 뒤 결정합니다.

엄밀한 재현에는 git commit·image digest·서버/OS/아키텍처·SQL mode·charset/collation·isolation·durability/binlog·데이터 fingerprint를 기록합니다. `sync_binlog=1`과 `innodb_flush_log_at_trx_commit=1` 설정 확인은 장치의 실제 fsync 내구성이나 backup 존재를 증명하지 않습니다. GTID가 켜져 있어도 복제본은 `my2_fresh`를 실행해야 생깁니다.

기본 환경의 두 번째 서버로 비동기·반동기 복제와 복제 기반 PITR(강의 05·06)까지는 실측합니다. Group Replication/Router, CDC, backup 보관소, TLS 앱은 없습니다. [8주 연구](../../../capstones/mysql-transaction-recovery.md)에서 별도 구성하고 미검증 경계를 줄입니다. MariaDB·Aurora·관리형 MySQL에 그대로 적용하지 않습니다.

## 부록: 선택 오프라인 원리 모형

Python 3.10 이상 표준 라이브러리만 사용하며 서버·네트워크가 필요 없습니다. 필수 선행 과정이 아니고 실제 운영 검증을 대체하지 않습니다.

```bash
python3 -B databases/mysql/labs/offline_lab.py --lab all
python3 -B -m unittest discover -s databases/mysql/labs -p "test_*.py" -v
```

| 실험 | 검산할 질문 | 증명하지 않는 것 |
| --- | --- | --- |
| `index-lookup` | secondary key→PK, covering 논리 작업 | 실제 page·I/O·cache·optimizer 비용 |
| `read-view` | watermark·active ID·view별 가시성 | 전체 InnoDB·current read·purge 구현 |
| `deadlock` | record S/X·wait-for cycle | gap/next-key·MDL·victim 선택 |
| `commit-recovery` | durable marker·ACK 불확실성 | fsync·crash recovery·PITR |

covering lookup 생략은 정적 모형의 계약이며 실제 secondary index 읽기는 visibility 때문에 clustered record를 확인할 수 있습니다. runner mock도 실제 MySQL 실행 증거가 아닙니다. 기존 [검증 기록](validation.md)은 코드 검증의 과거 기록으로 유지합니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 주문 이력의 10번은 어느 파티션에 들어갈까?](../lessons/08-objects-and-partitions.md)
- [09. 복제 대기가 끝나지 않으면 주문 조회를 어디로 보낼까?](../lessons/09-routing-and-gtid.md)

[실습 준비와 실행](../../shared/db-practice/README.md) · [비교 과제](../../shared/db-practice/workbook.md) · [실측 기록](../../shared/db-practice/validation.md)
