# CMU 15-721 — 분석(OLAP) 데이터베이스 내부 구조

[전체 지도](../../STUDY_GUIDE.md) › [데이터베이스](../README.md) › OLAP 내부 구조

> **처음이라면 [학습 순서](learning-path.md)부터 읽으세요.** 강의 14개를 같은 틀(쉬운 말 → 구조 → 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)로 정리했습니다.

Carnegie Mellon University의 **15-721 Advanced Database Systems**(Spring 2024, Andy Pavlo) 공개 강의를 한국어로 다시 엮은 코스입니다. [15-445 DB 내부 구조](../db-internals/README.md)의 다음 단계로, 분석 엔진을 빠르게 만드는 기법(열 저장, 인코딩, 벡터화, SIMD, 코드 생성, 병렬 조인, 옵티마이저)과 실제 시스템(BigQuery, Databricks Photon, Snowflake, DuckDB, Yellowbrick, Redshift)의 설계를 다룹니다.

- 원 강의: [YouTube 재생목록](https://www.youtube.com/playlist?list=PLSE8ODhjZXjYa_zX-KeMJui7pcN1rIaIJ) 22개 영상. 영상 영어 자막 전체를 읽고 정리했습니다. 강의마다 문서 상단에 원 영상과 필수 논문 링크가 있습니다.
- 강의 일정·논문: [15-721 Spring 2024 schedule](https://15721.courses.cs.cmu.edu/spring2024/schedule.html). #16 Cost Models는 영상이 없어 필수 논문 기준으로 정리했습니다.
- LAB: **DuckDB 2.0**과 **ClickHouse 26.8**에서 같은 데이터(매출 500만 행, 그래프 29만 간선)로 실제로 재고, 엔진 안을 들여다보기 어려운 부분은 표준 라이브러리만 쓰는 축소판 [olap.py](labs/README.md)로 재현합니다. 모든 LAB은 2026-12-06에 실제 실행해 예상 결과를 적었습니다.
- 선수: [15-445 DB 내부 구조](../db-internals/README.md)(또는 같은 수준의 DB 기초), SQL, bash. [DuckDB](../duckdb/README.md)·[ClickHouse](../clickhouse/README.md) 코스를 먼저 하면 LAB이 더 쉽습니다.
- 비용: 내 PC면 0원. 클라우드 VM이면 4 vCPU 기준 코스 전체 약 7달러([LAB 안내](labs/README.md#비용)).

## 강의

| 강의 | 주제 | 원 강의 | 핵심 키워드 |
| --- | --- | --- | --- |
| [00](lessons/00-overview.md) | 현대 OLAP 시스템 | #01 | 레이크하우스, shared-disk, 컴퓨트·저장 분리, 카탈로그 |
| [01](lessons/01-storage-layout.md) | 저장 레이아웃 | #02 | NSM·DSM·PAX, Parquet·ORC, zone map, row group |
| [02](lessons/02-encoding-compression.md) | 인코딩·압축 | #02~03 | 사전·RLE·비트 패킹·FOR, FSST, FastLanes, Dremel shredding |
| [03](lessons/03-execution-models.md) | 실행 모델 | #04~05 | iterator·materialization·vectorized, push·pull, selection vector |
| [04](lessons/04-vectorization-simd.md) | 벡터화·SIMD | #06 | AVX-512, compress·gather, branchless, ROF |
| [05](lessons/05-compilation.md) | 컴파일·코드 생성 | #07 | HyPer, LLVM, 적응형 실행, 컴파일 캐시 |
| [06](lessons/06-scheduling.md) | 스케줄링 | #08 | morsel, work stealing, NUMA, Umbra·SQLOS |
| [07](lessons/07-hash-joins.md) | 병렬 해시 조인 | #09 | radix partition, linear·Robin Hood·Cuckoo, build 쪽 |
| [08](lessons/08-multiway-joins.md) | 다중 조인(WCOJ) | #10 | 삼각형 쿼리, generic join, Hash Trie Join, Amdahl |
| [09](lessons/09-udf-networking.md) | UDF·네트워크 | #11~12 | Froid 인라인, Arrow, 결과 형식, kernel bypass |
| [10](lessons/10-optimizer.md) | 옵티마이저 | #13~15 | System R, Cascades, unnesting, adaptive QO |
| [11](lessons/11-cost-models.md) | 비용 모델 | #16 | 카디널리티, 독립 가정, JOB, 오차 증폭 |
| [12](lessons/12-cloud-warehouses.md) | 클라우드 웨어하우스 | #17~19 | BigQuery 셔플, Photon, Snowflake consistent hashing |
| [13](lessons/13-duckdb-yellowbrick-redshift.md) | DuckDB·Yellowbrick·Redshift | #20~22 | 임베디드, unified vector, THP, 컴파일 캐시, AZ64 |

[쉬운 용어 사전](glossary.md) · [LAB 안내](labs/README.md) · [학습 순서](learning-path.md)

## 빠른 시작

```bash
cd engineering-foundations-lab
source databases/olap-internals/labs/env.sh
lab_up                                 # 데이터 생성 + ClickHouse 시작·적재 (끝나면 lab_down)
olap models                            # 03강: 세 실행 모델 비교
olap wcoj                              # 08강: 이진 조인 vs generic join
```

## 다른 코스와의 연결

| 코스 | 연결되는 주제 |
| --- | --- |
| [DB 내부 구조(15-445)](../db-internals/README.md) | 선수 코스. 저장 모델·해시 조인·옵티마이저 기초 |
| [DuckDB](../duckdb/README.md) | 13강의 주인공. 저장(row group)·실행(vector) 실습을 더 깊게 |
| [ClickHouse](../clickhouse/README.md) | LAB의 서버형 엔진. MergeTree·granule·codec |
| [PostgreSQL](../postgresql/README.md) | 행 저장 OLTP와의 비교, JIT(05강), 옵티마이저(10~11강) |
| [eBPF](../../observability/ebpf/README.md) | 09강 커널 우회·eBPF 프록시 연구 |

## 원 과정과 이 코스의 차이

| 항목 | CMU 15-721 | 이 코스 |
| --- | --- | --- |
| 실습 | 오픈소스 DBMS에 기능을 구현하는 학기 프로젝트 | 실제 엔진에서 측정 + Python 축소판으로 원리 재현 |
| 논문 | 강의마다 필수·선택 논문 읽고 리뷰 제출 | 필수 논문 링크와 핵심 결론을 본문에 요약 |
| 범위 | 영상 22개 | 14개 강의로 묶음(같은 주제 영상을 합침) |

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [14. 워커를 늘려도 마지막 조각이 늦는 이유](lessons/14-operators-and-skew.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
