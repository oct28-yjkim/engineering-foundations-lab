# ClickHouse — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 집계에 열 하나를 더하면 무엇이 비싸질까?

**What makes one more column expensive?**

**해설 / Reading**　기초 / Basic

판매 수량 합계만 구할 때는 긴 상품 설명을 읽을 이유가 없습니다. 설명으로 묶어 집계하면 그 열까지 읽고 그룹 키도 보관해야 합니다.

Summing quantities can skip long descriptions. Grouping by description reads that column and keeps group keys in memory.

정렬 키를 이용해 일부 구간을 건너뛰면 읽은 행 수도 줄어듭니다. 열을 줄인 효과와 구간을 건너뛴 효과는 각각 읽은 바이트와 행 수로 구분해 보세요.

A sort key can also let the engine skip ranges. Compare rows and bytes read to separate skipping ranges from reading fewer columns.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

같은 결과를 내는 필터에서 읽은 데이터 범위와 정렬 키의 관계를 확인한다.

Compare scan ranges for two filters that return the same rows.

[과제 자료 / Exercise material](lessons/02-mergetree-parts-index.md) · [원리 더 읽기 / Further reading](lessons/01-columns-and-types.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

ClickHouse는 많은 행에서 필요한 열만 읽어 빠르게 집계하는 분석용 DB입니다. 이 코스는 **구성 요소 하나씩 깊게 파고드는 기본 트랙(00~07)** 과, 그 위에서 정확성 증명·소스·분산을 다루는 **심화 트랙**으로 나뉩니다.

기본 트랙의 모든 강의는 같은 틀입니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 정리 |
| 2 | 구조 | 구성 요소와 저장 형태 (다이어그램) |
| 3 | 동작 흐름 | SQL 하나가 처리되는 순서 (시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 주요 기능과 대표 SQL |
| 5 | LAB | 복사해서 실행하는 bash 명령, 실측 예상 출력, 정리 명령 |
| 6 | 제약사항 | 무엇이 안 되고, 그때 무슨 일이 생기고, 어떻게 대비하나 |
| 7 | 문제 해결 | 증상별로 먼저 볼 것 |
| - | 확인 문제 | 접어 둔 답과 함께 |

막히는 용어는 [쉬운 용어 사전](glossary.md)에서 찾습니다.

## 2. 준비

| 항목 | 내용 |
| --- | --- |
| OS | Ubuntu 22.04/24.04, Amazon Linux 2023. Windows는 WSL2 Ubuntu 안에서 |
| 도구 | Docker(Compose 포함), `curl`, `jq`, `python3` |
| 자원 | 2 vCPU·4 GiB 이상 권장 (03의 메모리 실험은 1 GiB 정도 씀) |
| 서버·공통 함수 | 저장소 루트에서 `source databases/clickhouse/labs/env.sh` 후 `lab_up`(끝나면 `lab_down`) ([LAB 도구](labs/README.md)) |

LAB **예상 출력**은 ClickHouse **26.8.56.12**에서 `python3 scripts/lab_run.py databases/clickhouse --fill`로 채운 실제 출력이고, 같은 러너가 매번 다시 비교합니다. 시간·메모리는 장비마다 달라 비교에서 가리고, 행 수·결과값은 seed가 고정이라 같습니다.

## 3. 기본 트랙: 구성 요소별 딥다이브

| 강의 | 주제 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-query.md) | 전체 구조 + 첫 쿼리 | SELECT 한 줄이 서버 안에서 어디를 거치나? | curl로 쿼리, query_log로 읽은 행 비교 | 2시간 |
| [01](lessons/01-columns-and-types.md) | 열 저장·자료형·압축 | 왜 쓴 열만 읽고, 타입이 크기와 정답을 바꾸나? | 열별 압축 크기, Decimal vs Float, LowCardinality | 4시간 |
| [02](lessons/02-mergetree-parts-index.md) | MergeTree part·granule·정렬 키 | 정렬 키는 어떻게 읽을 범위를 줄이고, 왜 중복을 못 막나? | part 이름 읽기, `EXPLAIN indexes=1`, 파티션·skip index | 5시간 |
| [03](lessons/03-query-execution.md) | 쿼리 실행 | SQL이 어떻게 여러 스레드의 pipeline이 되나? | EXPLAIN 4종, max_threads 비교, 메모리 한도 오류 | 5시간 |
| [04](lessons/04-insert-merge-mutation.md) | INSERT·merge·mutation | 쓰기는 왜 새 part이고, UPDATE는 왜 비동기인가? | part 증가와 merge, async insert, mutation, 중복 INSERT 제거 | 5시간 |
| [05](lessons/05-engines-and-mv.md) | 엔진 계열·Materialized View | merge가 대신 해 주는 일과 안 해 주는 일은? | Replacing·FINAL, Aggregating+MV, backfill, projection | 5시간 |
| [06](lessons/06-joins-and-aggregation.md) | JOIN·집계·근사 | JOIN은 왜 메모리를 쓰고, 근사 집계는 얼마나 틀리나? | 중복 키 JOIN, JOIN 알고리즘, Dictionary, uniq 오차 | 5시간 |
| [07](lessons/07-operations.md) | 운영·장애 훈련 | 장애를 system 테이블로 어떻게 좁히고 되돌리나? | part 폭증, 실패 mutation, TTL, 백업·UNDROP | 5시간 |

## 4. 심화 트랙

기본 트랙을 마친 뒤 필요한 주제부터 고릅니다. 정확성을 가설·불변식·반례로 증명하고, 소스와 다중 노드까지 다룹니다.

| 강의 | 주제 |
| --- | --- |
| [심화 01](advanced/01-foundations-and-types.md) | M01–M02 결과의 의미, 자료 표현, 비용 모델 |
| [심화 02](advanced/02-storage-and-pruning.md) | M03–M04 MergeTree 저장 구조와 읽기 범위 선택 |
| [심화 03](advanced/03-query-engine.md) | M05–M06 Analyzer·계획·Processor 실행 |
| [심화 04](advanced/04-joins-and-aggregation.md) | M07–M08 JOIN의 의미와 집계 상태의 비용 |
| [심화 05](advanced/05-ingestion-and-correctness.md) | M09–M10 적재 응답, 병합, 갱신의 정확성 |
| [심화 06](advanced/06-materialization-and-lifecycle.md) | M11–M12 집계 상태, MV, backfill, TTL |
| [심화 07](advanced/07-distributed-and-recovery.md) | M13–M14 분산 경계, 장애, 독립 복구 (다중 노드 별도 준비) |

함께 쓰는 자료: [SQL 연습 파일](README.md#실습-파일과-반복-규칙), [운영 실습](operations.md), [소스 읽기](source-reading.md), [28주 일정](curriculum.md), [평가](assessment.md).

## 5. 마치고 다음으로

- 기본 트랙 07까지 끝내면 단일 노드 ClickHouse를 운영하며 느린 쿼리·part 폭증·mutation 실패를 스스로 진단할 수 있습니다.
- 여러 노드 복제(Keeper, ReplicatedMergeTree, Distributed)는 [심화 07](advanced/07-distributed-and-recovery.md)에서 설계합니다. 이 저장소의 Compose는 단일 노드입니다.
- PostgreSQL → Kafka → ClickHouse를 잇는 과제는 [8주 실전 프로젝트](../../capstones/data-pipeline-pg-kafka-ch.md)입니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 접수 서버는 균등한데 왜 한 샤드만 바쁠까?](lessons/08-cluster-operations.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
