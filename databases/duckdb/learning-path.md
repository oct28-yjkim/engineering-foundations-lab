# DuckDB — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 서버 없이 주문 파일을 바로 조회하면 무엇을 읽을까?

**How much of an order file does a query read?**

**해설 / Reading**　입문 / Intro

도시별 매출에는 도시와 금액이 필요합니다. 열 단위로 저장한 Parquet 파일에서는 그 두 열만 읽을 수 있습니다. 긴 배송 메모까지 결과에 넣으면 읽는 양이 달라집니다.

Sales by city needs just two columns. A Parquet reader can skip the delivery notes. Returning those notes changes the amount of data read.

두 쿼리가 모두 열 줄을 돌려줘도 비용은 다를 수 있습니다. 결과 행 수와 파일에서 읽은 양을 따로 보세요.

Two queries can both return ten rows and do very different work. Compare bytes read as well as rows returned.

<a id="practice"></a>

**선택 과제 / Optional exercise**　기초 / Basic

열과 파일 필터를 바꿔 결과 합계와 읽은 범위를 비교한다.

Change the projection and file filter. Check the total and the scan.

[과제 자료 / Exercise material](lessons/04-external-data.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-query.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

DuckDB는 하나의 프로세스 안에서 저장·실행·트랜잭션이 모두 일어납니다. 그래서 이 코스는 **엔진 안의 계층을 하나씩** 파고듭니다: 저장(01) → 실행(02) → 트랜잭션(03) → 외부 파일(04) → 메모리(05) → 연동과 운영(06) → 파일 세대(07) → 커넥터(08).

모든 강의는 같은 틀입니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 정리 |
| 2 | 구조 | 엔진 안의 구성 요소와 파일 (다이어그램) |
| 3 | 동작 흐름 | 쿼리 하나가 실제로 처리되는 순서 (시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 주요 기능과 대표 명령 |
| 5 | LAB | 복사해서 실행하는 SQL·bash, 예상 결과 |
| 6 | 제약사항 | 무엇이 안 되고, 그때 무슨 일이 생기고, 어떻게 대비하나 |
| 7 | 문제 해결 | 증상별로 먼저 볼 것 |
| - | 확인 문제 | 접어 둔 답과 함께 |

## 2. 준비

먼저 [브라우저 실험 여섯 가지](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html)를 해 보세요. 조건을 바꾸기 전에 결과를 예측하고 선택한 열, 실제 연산자, 합계 중 하나를 근거로 남깁니다. [08강](lessons/08-connectors.md)에서 같은 여섯 주문을 Python으로 재현할 수 있습니다.

| 단계 | 문서 | 내용 |
| --- | --- | --- |
| 1 | [LAB 환경 준비](labs/README.md) | Ubuntu·Amazon Linux에 CLI(필수)와 Python 패키지(선택) 설치, 실습 데이터 생성 (약 10분) |

00~06강 로컬 LAB은 `lab_up`이 만든 `~/duckdb-lab`(`$DUCKDB_LAB`) 폴더에서 `duckdb shop.duckdb`로 연 프롬프트(SQL 블록) 또는 bash(bash 블록)에서 실행합니다. 자동 실행 대상 블록을 검증하려면 저장소 루트에서 `python3 scripts/lab_run.py databases/duckdb`를 실행합니다.

## 3. 강의

| 강의 | 계층 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-query.md) | 전체 구조 | 서버가 없는 DB는 어떻게 동작하나? | 첫 집계, 파일 직접 조회, 일부러 틀리기 | 2시간 |
| [01](lessons/01-storage.md) | 저장 | 100만 행은 파일 안에서 어떻게 나뉘고, 무엇을 안 읽나? | `pragma_storage_info`, 압축 비교, 정렬 전후 `Row Groups Scanned` | 4시간 |
| [02](lessons/02-execution.md) | 실행 | 쿼리는 어떤 연산자로 쪼개져 여러 코어에서 도나? | 실행 계획 읽기, build/probe, 스레드 1 vs 4 | 4시간 |
| [03](lessons/03-transactions.md) | 트랜잭션 | 누가 동시에 쓸 수 있고, 죽으면 무엇이 남나? | 쓰기 충돌, WAL 복구, 터미널 두 개 잠금 | 4시간 |
| [04](lessons/04-external-data.md) | 외부 파일 | CSV·Parquet를 가져오지 않고 어떻게 빠르게 읽나? | sniffer, 깨진 CSV 격리, hive 파티션 | 4시간 |
| [05](lessons/05-memory.md) | 메모리 | 메모리보다 큰 집계는 어떻게 끝나나? | 100MB 한도 spill 측정, OOM 재현 | 3시간 |
| [06](lessons/06-python-operations.md) | 연동·운영 | 실제로 쓰다 막히는 곳은 어디고 어떻게 고치나? | pandas 조인, 장애 6종 훈련, 백업·복원 | 5시간 |
| [07](lessons/07-objects-and-files.md) | 파일 세대 | 파일을 하나 더 쓰면 왜 합계가 늘어날까? | 두 세대 검산, 복원 | 선택 |
| [08](lessons/08-connectors.md) | 커넥터 | 어떤 데이터를 읽고 어느 쪽에 저장했을까? | WASM 비교, SQLite 연결, 분리 뒤 재조회 | 선택 |

00 → 01 → 02는 순서대로 합니다. 03~05는 관심 있는 것부터 해도 되고, 06에서 종합 훈련을 합니다. 기본 7강은 약 26시간(주 6시간이면 4~5주)입니다. 07과 08은 독립적으로 실습할 수 있습니다.

## 4. 완료 기준

| 강의 | 완료 증거 |
| --- | --- |
| 00 | 집계 결과 4행·3행, 메모리 DB 테이블이 재시작 후 사라진 것 |
| 01 | row group 9개, 열별 압축 방식, 정렬 전후 `9 / 9` → `4 / 9` |
| 02 | build 쪽 테이블과 pushdown된 필터를 실행 계획에서 짚기, 스레드별 real/user 시간 |
| 03 | `Conflict on update!`, 강제 종료 뒤 `1001 \| 424242`, 잠금 오류 속 PID |
| 04 | `reject_errors`의 잘못된 줄, `Scanning Files: 1/4` |
| 05 | spill 양(`total_bytes_spilled`)이 메모리 한도보다 큰 것, OOM 메시지와 해결 |
| 06 | 사건 6개 중 4개 이상의 증상·원인·조치·회복 확인 기록 |
| 07 | 누적 파일을 함께 읽었을 때와 완료 세대만 읽었을 때 차액 2,300 설명 |
| 08 | 원본 680과 표 730 비교, SQLite 분리 후 두 등급 합계 680 재확인 |

## 5. 마치고 다음으로

- 같은 열 지향 분석을 서버·분산으로 확장: [ClickHouse](../clickhouse/learning-path.md)
- 여러 대가 필요한 규모: [Apache Spark](../../data-processing/spark/learning-path.md)
- 트랜잭션 DB의 다른 설계(잠금 대기·MVCC·vacuum): [PostgreSQL](../postgresql/learning-path.md)

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [07. 파일을 하나 더 썼더니 매출이 왜 늘었을까?](lessons/07-objects-and-files.md)
- [08. 커넥터를 쓰면 데이터는 어디에 남을까?](lessons/08-connectors.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
