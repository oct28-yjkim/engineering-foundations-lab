# Apache Hadoop — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 데이터 노드 하나가 멈추면 누가 복제본을 다시 만들까?

**Who replaces a missing block replica?**

**해설 / Reading**　기초 / Basic

파일 한 조각의 사본이 세 대 중 한 대에서 사라졌습니다. 두 대가 남아 읽기에 성공해도 목표 사본 수는 아직 회복되지 않았습니다.

One of three block replicas disappears. A successful read from another replica does not tell you whether redundancy has recovered.

HDFS에서 NameNode는 배치 정보를 관리하고 DataNode가 실제 블록을 복사합니다. 읽기가 돌아온 시각과 세 번째 사본이 생긴 시각을 구분하세요.

In HDFS the NameNode coordinates placement and DataNodes copy the block. Record when reads resume and when the third replica returns.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

복구 전후 블록 위치와 사본 수를 확인해 읽기 가능 여부를 판정한다.

Check block locations and replica counts across recovery.

[과제 자료 / Exercise material](lessons/02-hdfs-replication-failure.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-job.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md) · [용어 사전](glossary.md)

## 1. 무엇을 배우는가

처음에는 종이에 ‘파일’과 ‘계산’ 두 칸만 그려 보세요. [00강](lessons/00-overview-first-job.md)에서 단어를 센 뒤 첫 칸에 입력 파일과 결과 파일의 경로를 적어 봅니다. 두 번째 칸에는 입력을 읽는 작업과 횟수를 합치는 작업이 각각 몇 번 실행됐는지 적습니다. 이렇게 하면 파일을 어떻게 나눠 저장했는지와 계산을 어떻게 나눠 맡겼는지를 구분하기 쉽습니다.

앞부분인 01~03강은 파일을 저장하는 **HDFS**를 다룹니다. 파일 이름을 바꾸거나 서버 한 대가 사라졌을 때 무엇이 바뀌는지 살펴봅니다. 04강에서는 계산에 쓸 메모리와 CPU를 나눠 주는 **YARN**을 만납니다. 05~06강에서 **MapReduce**와 **Spark**로 같은 단어를 세면, 계산 방법을 바꿔도 첫 칸의 입력 경로는 그대로 쓸 수 있습니다. 07강에서는 파일을 읽을 수 있는데도 복구가 끝나지 않는 경우를 다룹니다.

## 2. 진행 방법

1. [00 강의](lessons/00-overview-first-job.md)의 LAB 0-1로 클러스터를 띄웁니다(`source data-processing/hadoop/labs/env.sh && lab_up`). 이후 모든 강의는 같은 터미널, 같은 클러스터에서 이어 갑니다.
2. 각 강의는 `1. 쉬운 말로 먼저 → 2. 구조(물리·논리 그림) → 3. 동작 흐름 → 4. 기능 → 5. LAB → 6. 제약 → 7. 문제 해결 → 확인 문제` 순서입니다. LAB 전에 1~3을 읽고, 예상 출력을 보기 전에 결과를 먼저 예측합니다.
3. LAB 블록은 저장소 루트에서 복사해 그대로 실행합니다. **예상 출력**은 이 코스를 만들 때 실제로 실행한 결과입니다. 블록 ID·애플리케이션 ID·IP, 그리고 `/rack1`의 두 노드 중 어느 쪽에 복제본이 갈지는 실행마다 다릅니다.
4. 02·07 강의는 노드를 멈추거나 블록 파일을 깨뜨립니다. 블록 아래의 회복 확인(`hwait_repl`)까지 실행해야 다음 LAB이 정상 상태에서 시작합니다.
5. 06 강의는 Spark 이미지(약 800MB)를 처음 한 번 받습니다.
6. 다 끝나면 `lab_down`으로 컨테이너와 볼륨을 지웁니다. 중간에 쉬려면 `docker compose -f data-processing/hadoop/labs/compose.yaml stop`(데이터 유지).

## 3. 강의 → LAB → 완료 증거

| 순서 | 강의 | 핵심 LAB | 완료 증거 |
| --- | --- | --- | --- |
| 00 | [개요·첫 작업](lessons/00-overview-first-job.md) | 0-2 노드별 데몬, 0-3 랙, 0-4 wordcount | 워커마다 DataNode·NodeManager, `/rack1` 2대·`/rack2` 1대, 결과 파일 위치 |
| 01 | [HDFS 구조](lessons/01-hdfs-architecture.md) | 1-2 블록 7개, 1-3 블록 파일, 1-4 이름 바꾸기, 1-5 체크섬 | 블록 수·`.meta` 크기 계산 = 실측, `mv` 전후 같은 블록 ID |
| 02 | [HDFS 복제·장애](lessons/02-hdfs-replication-failure.md) | 2-2 쓰는 노드 우선, 2-5 손상 복제본, 2-6 노드 정지 | 죽은 노드 판정 약 60초(계산값 60초), 재복제 후 복제 부족 0 |
| 03 | [NameNode 메타데이터](lessons/03-namenode-metadata.md) | 3-2 edits 연산, 3-3 fsimage, 3-4 재시작·안전 모드, 3-5 작은 파일 | `put` 한 번의 연산 목록, 작은 파일 1,000개의 객체 수 |
| 04 | [YARN 자원](lessons/04-yarn-resources.md) | 4-3 etl 큐, 4-4 default 큐, 4-5 로그 모으기 | 700MB → 768MB 올림, 큐별 최대 동시 컨테이너 3개·6개의 이유 |
| 05 | [MapReduce](lessons/05-mapreduce.md) | 5-2·5-3 컴바이너, 5-5 스필, 5-6 재시도 | 셔플 바이트 16MB → 2.7KB, 실패 1번 후 정답 |
| 06 | [Spark on YARN](lessons/06-spark-on-yarn.md) | 6-3 client 모드, 6-4 결과 대조, 6-5 cluster 모드 | 컨테이너 3,072MB 계산 일치, MapReduce와 같은 결과, `NODE_LOCAL` 태스크 |
| 07 | [운영·장애 훈련](lessons/07-operations-incidents.md) | 7-2 쿼터, 7-3 스냅샷, 7-4 디커미션, 7-6 복구 멈춤 | 6바이트 파일이 쿼터에 막힌 이유, 디커미션 무손실, 손상 복제본 손 복구 |

전체 LAB을 한 번에 검증하려면 저장소 루트에서 `python3 scripts/lab_run.py data-processing/hadoop`을 실행합니다(약 15분, 이미지 캐시가 있을 때. `lab_up` → 모든 블록 → `lab_check` → `lab_down`).

## 4. 어디까지 제공되는가

- 모든 노드는 한 호스트의 컨테이너입니다. "노드 정지"는 컨테이너 정지이고, 디스크 고장·스위치 장애·네트워크 분할과 같지 않습니다.
- NameNode HA(JournalNode·ZKFC), Kerberos, Ranger, 이레이저 코딩, HDFS 페더레이션은 그림과 설명만 있습니다.
- Hive·HBase·Oozie 같은 Hadoop 생태계 도구는 다루지 않습니다. SQL은 [Spark 코스](../spark/README.md), 테이블 형식은 [Databricks 코스](../databricks/README.md)에서 다룹니다.

## 5. 마치고 다음으로

강의마다 `예측 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. Spark를 이미 배웠다면 [06 강의](lessons/06-spark-on-yarn.md)부터 다시 보고 [Spark 08 강의](../spark/lessons/08-tables-writes.md)로 넘어가세요.

[다음 코스: Spark](../spark/learning-path.md)
