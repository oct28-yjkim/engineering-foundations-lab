# Apache Spark — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 조인을 했더니 데이터는 왜 다른 컴퓨터로 이동할까?

**Why does a join move data between machines?**

**해설 / Reading**　기초 / Basic

주문은 날짜별로, 고객은 지역별로 나뉘어 있습니다. 고객 번호로 연결하려면 같은 번호를 비교할 수 있는 곳에 모아야 합니다.

Orders are split by date and customers by region. A join on customer ID needs matching keys to meet.

고객 표가 작으면 작업자마다 복사해 큰 주문 표의 재분배인 셔플을 피할 수 있습니다. 대신 각 작업자가 사본을 담을 공간이 필요합니다.

Broadcasting a small customer table can avoid shuffling orders. Each worker needs memory for its copy.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

같은 입력에서 조인 방식과 셔플을 비교하고 결과 행 수도 검산한다.

Compare shuffle traffic and row counts for two join strategies.

[과제 자료 / Exercise material](lessons/03-shuffle-joins.md) · [원리 더 읽기 / Further reading](lessons/01-execution-model.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md) · [용어 사전](glossary.md)

## 1. 무엇을 배우는가

첫날에는 [00강](lessons/00-overview-first-job.md)의 실습 0-2까지 따라가 보세요. 고객 `a`의 주문 금액은 10, 빈칸, 10입니다. 결과에 찍힌 `a 3 20`에서 3은 무엇을 세고 20은 무엇을 더한 값일까요? 두 숫자를 설명할 수 있다면 이번에는 그 계산이 언제 시작됐는지 살펴볼 차례입니다.

01~03강에서는 계산을 시작하는 시점과 고객별로 기록을 모을 때 일어나는 데이터 이동을 봅니다. 04~06강에서는 메모리가 부족할 때, 새 주문이 늦게 들어올 때, 계산하던 서버가 멈출 때 각각 어떤 일이 생기는지 확인합니다. 07강에서 관찰한 동작을 소스 코드와 대조하고, [08강](lessons/08-tables-writes.md)에서 날짜별로 저장한 결과 파일이 예상보다 많아진 이유를 찾아봅니다.

## 2. 진행 방법

1. [00 강의](lessons/00-overview-first-job.md)의 LAB 0-1로 환경을 준비합니다(`source data-processing/spark/labs/env.sh && lab_up`). 이후 모든 강의는 같은 터미널에서 이어 갑니다.
2. 각 강의는 `1. 쉬운 말로 먼저 → 2. 구조(물리·논리 그림) → 3. 동작 흐름 → 4. 기능 → 5. LAB → 6. 제약 → 7. 문제 해결 → 확인 문제` 순서입니다. LAB 전에 1~3을 읽고, 예상 출력을 보기 전에 결과를 먼저 예측합니다.
3. LAB 블록은 복사해 그대로 실행합니다. 블록 아래 **예상 출력**은 이 코스를 만들 때 실제로 실행한 결과이고, **출력 예시**는 시간처럼 환경마다 다른 값입니다.
4. 강의 03·04·07의 일부 LAB은 같은 강의 앞 LAB이 만든 데이터를 다시 씁니다. 강의 안에서는 순서대로 실행합니다.
5. 06 강의는 별도 프로세스(master·worker·History Server·Connect)를 띄우므로 강의 끝의 정리 블록이나 `lab_down`으로 멈춥니다.

## 3. 강의 → LAB → 완료 증거

| 순서 | 강의 | 핵심 LAB | 완료 증거 |
| --- | --- | --- | --- |
| 00 | [개요·첫 작업](lessons/00-overview-first-job.md) | 0-2 첫 집계, 0-3 프로세스 구조, 0-4 제공 runner | NULL 그룹을 포함한 집계 정답, Python 아래 JVM 1개 |
| 01 | [실행 모델](lessons/01-execution-model.md) | 1-1 작업·스테이지 수, 1-2 `take`, 1-6 재시도·누산기 | 스테이지 3개(태스크 2·4·3), 부수 효과 2줄과 정확한 합계 |
| 02 | [SQL·Catalyst](lessons/02-sql-catalyst.md) | 2-1 네 단계 계획, 2-2 NULL 조인, 2-3 ANSI, 2-5 UDF | LEFT → INNER 변환 근거, 4·5·6행, UDF 4종 같은 결과 |
| 03 | [셔플·조인·AQE](lessons/03-shuffle-joins.md) | 3-2 전략 3종, 3-4 합치기, 3-5 스큐 분할, 3-6 솔팅 | 셔플 바이트 비교, 200 → 1 태스크, 스큐 분할 전후 같은 합계 |
| 04 | [메모리·I/O](lessons/04-memory-io.md) | 4-1 통합 메모리, 4-2 스필, 4-4 파일 배치, 4-5 행 그룹 | 계산값 = 실측값, 스필 있음/없음, 읽은 행 40만 → 10만 → 약 12만 |
| 05 | [Structured Streaming](lessons/05-structured-streaming.md) | 5-1 워터마크, 5-2 체크포인트, 5-4 재실행 | 늦은 이벤트 포함·버림 기록, 덧붙이기 중복 vs 멱등 쓰기 |
| 06 | [운영·배포](lessons/06-operations.md) | 6-1 클러스터, 6-3 실행기 강제 종료, 6-4 History Server, 6-5 Connect | 실행기 손실 후 정답 완료, 끝난 앱의 작업 조회, JVM 없는 클라이언트 |
| 07 | [연구·캡스톤](lessons/07-research-capstone.md) | 7-1 소스 읽기, 7-2 가설 실험, 7-3 캡스톤 뼈대 | 소스 커밋 = 실행 버전, 예측대로 분할 0/1, 오라클과 같은 결과 |
| 08 | [테이블·쓰기](lessons/08-tables-writes.md) | 8-1 출력 파일 수, 8-2 커밋, 8-3 덮어쓰기, 8-5 버킷 | 파일 수 예측 = 실측(12·3·24), static이 지운 날짜 2개, 버킷 조인 `Exchange` 0 |

전체 LAB을 한 번에 검증하려면 저장소 루트에서 `python3 scripts/lab_run.py data-processing/spark`를 실행합니다(약 10분, `lab_up` → 모든 블록 → `lab_check` → `lab_down`).

## 4. 어디까지 제공되는가

- 모든 LAB은 한 호스트에서 돌아갑니다. YARN·HDFS 위의 Spark는 [Hadoop 06 강의](../hadoop/lessons/06-spark-on-yarn.md)에서 다룹니다. 다중 호스트 장애, Kubernetes, 외부 셔플 서비스, 클라우드 객체 저장소, Kafka·Delta 연결은 이 코스 LAB 범위 밖입니다.
- 06 강의의 실행기 강제 종료는 같은 호스트의 프로세스 하나를 멈추는 것입니다. 노드 전체 손실·네트워크 분할과 같지 않습니다.
- 07 강의는 소스를 읽기만 합니다. 소스 빌드와 upstream 테스트는 [소스·논문 지도](source-reading.md)의 BUILD 단계(선택)입니다.

## 5. 마치고 다음으로

강의마다 `예측 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 28주 심화 경로는 [커리큘럼](curriculum.md), 운영 진단 연습은 [운영 관측·진단](operations.md), 완료 판정은 [평가](assessment.md)를 봅니다.

[다음 코스: Databricks](../databricks/learning-path.md)
