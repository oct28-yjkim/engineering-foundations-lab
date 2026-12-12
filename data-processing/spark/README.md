# Apache Spark — 주문 여섯 건으로 시작하는 분산 처리

[전체 지도](../../STUDY_GUIDE.md) › [데이터 처리·Lakehouse](../README.md) › Apache Spark

고객별 주문 금액을 구하는 일은 간단해 보입니다. 그런데 같은 고객의 주문이 어제 파일에도, 오늘 파일에도 있다면 어떨까요? 두 파일을 따로 더한 뒤 고객별로 다시 합쳐야 합니다. 파일이 서로 다른 컴퓨터에 있다면 어느 쪽에서 합칠지도 정해야 하죠.

[00강에서 주문 여섯 건을 더해 봅니다.](lessons/00-overview-first-job.md) 계산은 눈으로 확인할 수 있을 만큼 작게 두고, Spark가 일을 나누고 모으는 과정을 살펴봅니다. [학습 순서](learning-path.md)에 따라 한 대의 컴퓨터로 시작해, 같은 작업을 여러 프로세스에서 실행하고 결과를 파일에 쓰는 데까지 이어 갑니다.

Spark는 실행 엔진이고, Parquet은 파일 형식, Delta Lake는 별도의 테이블 계층, Databricks는 Spark를 포함한 관리형 플랫폼입니다. Photon·Unity Catalog·관리형 권한과 복구는 [Databricks 코스](../databricks/README.md)에서 다룹니다.

## 강의

모든 강의는 [강의 표준](../../foundations/lesson-standard.md)의 여덟 칸(쉬운 말 → 구조 → 동작 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)을 따릅니다. 용어는 [용어 사전](glossary.md)에 모았습니다.

| 강의 | 다루는 것 | 대표 LAB(실측) |
| --- | --- | --- |
| [00 개요·첫 작업](lessons/00-overview-first-job.md) | 드라이버·실행기·클러스터 관리자, PySpark 프로세스 구조 | Python 아래 JVM 1개, 첫 집계, 제공 runner 정답 |
| [01 실행 모델](lessons/01-execution-model.md) | 지연 실행, 작업·스테이지·태스크, 계보, 캐시, 재시도 | action 전후 작업 수, `take`가 만드는 작업 2개, 재시도가 남긴 부수 효과 2줄 |
| [02 SQL·Catalyst](lessons/02-sql-catalyst.md) | 네 단계 계획, NULL·ANSI, codegen, UDF | LEFT JOIN이 INNER로 바뀌는 최적화, UDF 4종 비용(내장 대비 최대 약 6배) |
| [03 셔플·조인·AQE](lessons/03-shuffle-joins.md) | 셔플, 조인 전략, AQE 합치기·스큐 분할, 솔팅 | 셔플 파티션 200 → 1, 스큐 파티션 1개 → 2조각, 솔팅 후 결과 동일 |
| [04 메모리·I/O](lessons/04-memory-io.md) | 통합 메모리, 스필, Parquet 파일 배치 | 512MB 힙의 통합 메모리 127.2MB, 정렬 스필, 행 그룹 건너뛰기로 읽은 행 40만 → 약 12만 |
| [05 Structured Streaming](lessons/05-structured-streaming.md) | 마이크로 배치, 워터마크, 체크포인트, 출력 모드 | 늦은 이벤트 포함·버림, foreachBatch 재실행 중복과 멱등 쓰기 |
| [06 운영·배포](lessons/06-operations.md) | standalone 클러스터, 배포 모드, Connect, 이벤트 로그 | master·worker 2개, 실행기 강제 종료 후 정답 완료, History Server, Connect 클라이언트 |
| [07 연구·캡스톤](lessons/07-research-capstone.md) | 고정 태그 소스 읽기, 가설·대조군, 오라클 대조 | 소스의 스큐 판정식으로 예측·검증, 말뭉치 중복 제거·분할 누수 검사 |
| [08 테이블·쓰기](lessons/08-tables-writes.md) | 출력 파일 수, 출력 커미터·`_SUCCESS`, static·dynamic 덮어쓰기, 관리형·외부 테이블, 버킷 | 태스크 4 × 날짜 3 = 파일 12개, 실패한 쓰기는 빈 폴더, static 덮어쓰기가 지운 날짜 2개, 버킷 조인 `Exchange` 2 → 0 |

심화 자료: [28주 커리큘럼](curriculum.md)(모듈 SP01~SP14와 강의 대응), [운영 관측·진단](operations.md), [소스·논문 지도](source-reading.md), [평가](assessment.md).

## LAB 시작

LAB은 한 PC(Ubuntu·Amazon Linux·WSL2)에서 외부 계정·클라우드 비용 없이 실행합니다. 필요한 것은 Java 17 또는 21, Python 3.11 이상, 디스크 약 1GB(venv)입니다.

```bash
source data-processing/spark/labs/env.sh
lab_up && lab_check                          # PySpark 4.3.0 설치 + 제공 runner로 정답 확인
python3 scripts/lab_run.py data-processing/spark    # 강의 00~08의 LAB 블록 전체 실행·비교 후 lab_down
```

환경 함수와 도우미는 [실습 안내](labs/README.md)에 정리했습니다.

## 버전과 실행 범위

기준은 **Apache Spark/PySpark 4.3.0**(2026-10 출시), 소스는 태그 `v4.3.0`(`98bc0212c947`)입니다. Spark 4.0 계열은 2026-11-23에 지원이 끝났고 4.3은 2028-04까지 지원됩니다([endoflife.date](https://endoflife.date/apache-spark)). Spark 4.3은 Java 17/21/25, Python 3.11 이상을 지원합니다([공식 문서](https://spark.apache.org/docs/4.3.0/)). LAB은 Java 21에서 검증했습니다.

| 범위 | LAB에서 확인하는 것 | 이 범위로 증명하지 못하는 것 |
| --- | --- | --- |
| local[2] (00~05, 07, 08) | 실제 계획·작업·셔플·스필·스트리밍 재시작·재실행 | 노드 장애, 네트워크 분할, 원격 객체 저장소 |
| 한 호스트 standalone (06) | master·worker·실행기 프로세스 분리, 실행기 손실 후 재실행, 이벤트 로그, Connect | 다중 호스트, Kubernetes 자원 관리, 외부 셔플 서비스 |
| YARN·HDFS ([Hadoop 06 강의](../hadoop/lessons/06-spark-on-yarn.md)) | client·cluster 모드, 실행기 컨테이너 크기 계산, HDFS 블록 지역성(`NODE_LOCAL`) | 다중 호스트 YARN, 보안(Kerberos) |
| 소스 읽기 (07) | 실행 JAR와 같은 태그에서 규칙·기본값 확인 | 소스 빌드·upstream 테스트 실행 |

## 무엇과 연결하는가

- [Hadoop 코스](../hadoop/README.md)에서 같은 Spark를 YARN·HDFS 클러스터에 올립니다([06 강의](../hadoop/lessons/06-spark-on-yarn.md)). HDFS 블록·복제와 YARN 컨테이너·큐를 먼저 보고 싶다면 Hadoop 00~04를 먼저 봐도 됩니다.
- PostgreSQL의 실행 계획 읽기를 분산 계획과 셔플 비용으로 넓힙니다([02](lessons/02-sql-catalyst.md), [03](lessons/03-shuffle-joins.md)).
- Kafka의 오프셋·멱등 생산자(producer)를 Spark 체크포인트·`foreachBatch` 멱등 쓰기와 대조합니다([05](lessons/05-structured-streaming.md)).
- ClickHouse의 열 저장·정렬 키와 Parquet의 행 그룹 통계·열 가지치기를 비교합니다([04](lessons/04-memory-io.md)).
- [LLM 논문 실험](../../ai-models/llm-paper-lab/README.md)의 학습·평가 데이터 전처리에 07 캡스톤의 중복 제거·분할 누수 검사를 적용합니다.
