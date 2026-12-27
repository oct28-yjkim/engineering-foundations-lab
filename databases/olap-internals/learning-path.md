# 15-721 OLAP 내부 구조 — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 워커를 늘려도 마지막 작업이 늦는 이유는?

**Why does the last worker hold up the query?**

**해설 / Reading**　기초 / Basic

주문 열 건 중 여덟 건이 같은 고객의 것입니다. 고객별로 작업을 나누면 기계를 늘려도 그 고객의 작업은 한곳에 몰릴 수 있습니다.

Eight of ten orders belong to one customer. Partitioning by customer can send all eight to a single worker even after you add workers.

평균 시간을 보면 이 편향이 가려집니다. 부분 합계를 먼저 만든 뒤 합칠 수 있는 집계라면 가장 무거운 작업의 크기가 어떻게 바뀌는지 보세요.

Averages can hide the skew. If partial aggregation is possible, check whether it reduces the largest task.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

키 분포를 바꾸고 가장 늦은 작업과 전체 소요 시간의 관계를 설명한다.

Vary the key distribution and compare the slowest worker with total runtime.

[과제 자료 / Exercise material](lessons/14-operators-and-skew.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md) · [용어 사전](glossary.md)

## 1. 이 코스의 위치

[CMU 15-445 DB 내부 구조](../db-internals/README.md)가 DBMS 하나를 바닥(페이지·버퍼 풀)부터 쌓았다면, 15-721은 그 위에서 **분석(OLAP) 엔진을 빠르게 만드는 기법**만 파고듭니다. 질문은 하나입니다. "같은 하드웨어에서 수억 행 집계를 어떻게 10배, 100배 빠르게 하나?"

| 앞 코스(15-445)에서 | 이 코스(15-721)에서 |
| --- | --- |
| 저장 모델(NSM·DSM)과 압축 기초 | Parquet·ORC 파일 속, FSST·FastLanes 같은 최신 인코딩 |
| 반복자·벡터화 실행 모델 | SIMD, 코드 생성, morsel 스케줄링 |
| 해시 조인 알고리즘 | 병렬 radix 조인, 해시 테이블 5종, WCOJ |
| Selinger·Cascades 소개 | unnesting, 적응형 최적화, 카디널리티 추정 오류 |
| 분산 DB 개요 | BigQuery·Photon·Snowflake·DuckDB·Yellowbrick·Redshift 설계 분석 |

## 2. 강의 구성 틀

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 |
| 2 | 구조 | 구성 요소 그림(mermaid) |
| 3 | 동작 흐름 | 시퀀스 다이어그램으로 처리 순서 |
| 4 | 기능 한눈에 | 시스템별 기법과 강의 포인트 |
| 5 | LAB | 복사해서 실행하는 bash, 예상 결과(실측) |
| 6 | 제약사항 | 무엇이 안 되고 어떻게 대비하나 |
| 7 | 문제 해결 | 증상별로 먼저 볼 것 |
| - | 확인 문제 | 접어 둔 답과 함께 |

## 3. 준비

| 단계 | 문서 | 내용 |
| --- | --- | --- |
| 1 | [LAB 환경 준비](labs/README.md) | DuckDB CLI·Python 패키지·Docker 설치, 실습 데이터 생성, ClickHouse 시작 (약 15분) |

모든 LAB은 저장소 루트에서 `source databases/olap-internals/labs/env.sh` 후 실행합니다. 강의 순서대로 하면 앞 강의가 만든 테이블(`rnd`, `refunds` 등)을 뒤 강의에서 재사용합니다.

## 4. 강의

| 강의 | 원 강의 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview.md) | #01 | 현대 OLAP 시스템은 어떤 부품으로 나뉘나? | 한 Parquet 파일을 두 엔진이 읽기, 실행 단계 보기 | 2시간 |
| [01](lessons/01-storage-layout.md) | #02 | 파일 안에서 무엇을 안 읽고 건너뛰나? | Parquet footer 열기, 정렬·row group 크기 실험 | 3시간 |
| [02](lessons/02-encoding-compression.md) | #02~03 | 압축된 채로 계산할 수 있나? | 인코딩 고르기, ClickHouse codec, Dremel shredding | 3시간 |
| [03](lessons/03-execution-models.md) | #04~05 | 한 행씩 vs 벡터씩, 무엇이 다른가? | 세 실행 모델 비교, 파이프라인 찾기 | 3시간 |
| [04](lessons/04-vectorization-simd.md) | #06 | SIMD는 실제로 얼마나 빨라지나? | CPU 플래그, branchless 선택도 실험 | 2시간 |
| [05](lessons/05-compilation.md) | #07 | 쿼리마다 코드를 만들면? | 해석 vs 생성 코드, ClickHouse JIT | 2시간 |
| [06](lessons/06-scheduling.md) | #08 | 코어 여러 개에 일을 어떻게 나누나? | 정적 분할 vs morsel, 스레드 수 | 2시간 |
| [07](lessons/07-hash-joins.md) | #09 | 조인 알고리즘보다 중요한 것은? | 해시 테이블 탐색 거리, 조인 알고리즘 5종, build 쪽 | 3시간 |
| [08](lessons/08-multiway-joins.md) | #10 | 중간 결과가 폭발하면? | 삼각형 쿼리, generic join, Amdahl | 2시간 |
| [09](lessons/09-udf-networking.md) | #11~12 | UDF와 결과 전송은 왜 느린가? | UDF 3방식, 결과 형식 7종, 시스템 호출 | 3시간 |
| [10](lessons/10-optimizer.md) | #13~15 | 옵티마이저는 계획을 어떻게 고르나? | 상관 서브쿼리 풀기, 조인 순서 끄기 | 3시간 |
| [11](lessons/11-cost-models.md) | #16 | 옵티마이저는 왜 틀리나? | 추정 vs 실제 행 수, 숨은 상관 | 2시간 |
| [12](lessons/12-cloud-warehouses.md) | #17~19 | BigQuery·Photon·Snowflake는 어떻게 다른가? | shuffle vs broadcast, consistent hashing | 3시간 |
| [13](lessons/13-duckdb-yellowbrick-redshift.md) | #20~22 | 임베디드, OS 우회, 컴파일 캐시 | DataFrame 직접 쿼리, THP, 정렬 키, 코덱 | 3시간 |

합계 약 36시간. 원 과정은 한 학기(약 14주) 동안 강의 + 논문 읽기 + 프로젝트로 진행합니다.

## 5. 추천 진행

| 주차 | 강의 | 함께 하면 좋은 것 |
| --- | --- | --- |
| 1 | 00~02 | [DuckDB](../duckdb/README.md) 01강, [ClickHouse](../clickhouse/README.md) 저장 강의 |
| 2 | 03~05 | 필수 논문 MonetDB/X100, HyPer 중 하나 읽기 |
| 3 | 06~08 | 필수 논문 Morsel-Driven 또는 Schuh 2016 |
| 4 | 09~11 | Leis 2015("How Good Are Query Optimizers") 읽기 |
| 5 | 12~13 | 관심 시스템 논문 하나를 골라 "최적화 3개만 고른다면?" 정리(원 과정 기말 과제) |

## 6. 원 과정과 이 코스의 차이

| 항목 | CMU 15-721 Spring 2024 | 이 코스 |
| --- | --- | --- |
| 강의 | 영상 22개(#00 소개 포함, #16 비용 모델은 영상 없음) | 14개 문서로 묶음. #16은 필수 논문 기준 |
| 실습 | 오픈소스 DBMS에 기능 구현 프로젝트(C++/Rust) | 실제 엔진(DuckDB·ClickHouse) 측정 + 표준 라이브러리 Python 축소판 |
| 읽기 | 강의마다 필수·선택 논문 | 강의 문서 상단에 필수 논문 링크 |
| 비용 | 대학 클러스터 | 노트북 또는 4 vCPU 클라우드 VM, 클라우드 비용은 [LAB 안내](labs/README.md#비용) 참고 |

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [14. 워커를 늘려도 마지막 조각이 늦는 이유](lessons/14-operators-and-skew.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
