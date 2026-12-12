# Apache Hadoop — 한 파일을 여러 컴퓨터에 나눠 저장하면

[전체 지도](../../STUDY_GUIDE.md) › [데이터 처리·Lakehouse](../README.md) › Apache Hadoop

서버 세 대에 파일을 나눠 두었습니다. 그중 한 대를 껐는데도 파일을 처음부터 끝까지 읽을 수 있습니다. 그런데 꺼진 서버를 다시 켜 보니, 그동안 다른 두 대 사이에서 데이터가 오갔습니다. 누가 무슨 일을 한 걸까요?

[첫 실습](lessons/00-overview-first-job.md)에서는 노트북 한 대에 작은 서버 일곱 대를 띄우고 세 줄짜리 파일을 넣습니다. 이 중 실제로 데이터를 저장하는 서버는 세 대입니다. 파일이 어디에 저장됐는지 [01강](lessons/01-hdfs-architecture.md)에서 찾아보고, [02강](lessons/02-hdfs-replication-failure.md)에서는 그중 한 대를 멈춰 놓고 나머지 서버들이 빈자리를 채우는 과정을 지켜봅니다.

실습에는 Docker와 여유 메모리 약 6GB가 필요합니다. [실습 환경](labs/README.md)에서 준비물을 확인하고 [학습 순서](learning-path.md)를 따라가세요. 00~07강 모두 같은 환경을 씁니다.

## 강의

HDFS에서 파일을 나눠 저장하는 방법을 봤다면 [Ceph의 사본 배치](../../distributed-storage/ceph/lessons/03-crush.md)도 살펴보세요. 같은 서버에 디스크를 하나 더 달았을 때 두 시스템이 저장 위치를 고르는 방식을 비교해 볼 수 있습니다.

모든 강의는 [강의 표준](../../foundations/lesson-standard.md)의 여덟 칸(쉬운 말 → 구조 → 동작 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)을 따릅니다. 용어는 [용어 사전](glossary.md)에 모았습니다.

| 강의 | 다루는 것 | 대표 LAB(실측) |
| --- | --- | --- |
| [00 개요·첫 작업](lessons/00-overview-first-job.md) | HDFS·YARN·MapReduce 프로세스 배치, 랙 2개 클러스터 | 노드별 데몬, 랙 토폴로지, 첫 wordcount와 JobHistory |
| [01 HDFS 구조](lessons/01-hdfs-architecture.md) | 이름 공간, 블록·블록 파일·체크섬 파일, 하트비트·블록 보고 | 6.9MB 파일 = 블록 7개, `.meta` 8,199바이트, 이름 바꿔도 블록 ID 그대로, 블록 크기 따라 바뀌는 파일 체크섬 |
| [02 HDFS 복제·장애](lessons/02-hdfs-replication-failure.md) | 쓰기 파이프라인, 랙 배치 정책, 죽은 노드 판정, 손상 복제본 | DataNode에서 쓰면 첫 복제본이 자기 자신, 같은 랙 읽기, 노드 정지 후 60초 판정과 재복제 |
| [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) | fsimage·edits·체크포인트, 안전 모드, 작은 파일 문제, HA 구조 | `put` 한 번이 남기는 edits 연산, fsimage 읽기, 작은 파일 1,000개 = 객체 +2,003개, HAR |
| [04 YARN 자원](lessons/04-yarn-resources.md) | ResourceManager·NodeManager·AM, Capacity Scheduler, 최소 할당 올림 | 700MB 요청 → 768MB 컨테이너, 큐별 최대 동시 컨테이너, `user-limit-factor` 효과, 로그 모으기 |
| [05 MapReduce](lessons/05-mapreduce.md) | 맵·셔플·정렬·리듀스, 컴바이너, 파티셔너, 스필, 재시도 | 컴바이너로 셔플 16MB → 2.7KB, 정렬 버퍼 축소로 스필 1.5배, 실패 시도 1번 후 정답 |
| [06 Spark on YARN](lessons/06-spark-on-yarn.md) | Spark 드라이버·실행기와 YARN 컨테이너 대응, client·cluster 모드, 지역성 | 컨테이너 3개 = 3,072MB 계산 일치, MapReduce와 같은 결과, 블록 10개 → 태스크 10개 `NODE_LOCAL` |
| [07 운영·장애 훈련](lessons/07-operations-incidents.md) | 아침 점검, 쿼터, 휴지통·스냅샷, 디커미션, 안전 모드 | 6바이트 파일이 10MB 공간 쿼터에 막히는 이유, 디커미션 후 되돌리기, 랙 규칙 때문에 멈춘 손상 복제본 복구 |

## LAB 시작

LAB은 한 PC(Ubuntu·Amazon Linux·WSL2)의 Docker로 실행합니다. 외부 계정이 필요 없고 비용은 $0입니다. 필요한 것은 Docker(Compose v2), 메모리 여유 약 6GB, 디스크 약 2GB(이미지 apache/hadoop:3.5.0 약 800MB, 06 강의의 apache/spark:4.3.0 약 800MB), curl, jq입니다.

```bash
source data-processing/hadoop/labs/env.sh
lab_up && lab_check                           # 컨테이너 7개 기동 + HDFS 쓰기·읽기 + wordcount
python3 scripts/lab_run.py data-processing/hadoop    # 강의 00~07의 LAB 블록 전체 실행·비교 후 lab_down (약 15분)
```

환경 함수(`hx`, `hon`, `hjmx`, `yrm`, `ywatch`, `hwait_repl` 등)와 도구는 [실습 안내](labs/README.md)에 정리했습니다. 검증 기록은 [labs/validation.md](labs/validation.md)에 있습니다.

## 버전과 실행 범위

기준은 **Apache Hadoop 3.5.0**(2026-04-02 출시, [릴리스 공지](https://hadoop.apache.org/release/3.5.0.html))과 Docker 공식 이미지 `apache/hadoop:3.5.0`(다이제스트 고정, Java 17)입니다. 06 강의는 **Apache Spark 4.3.0**(`apache/spark:4.3.0-java17`)을 쓰며, 그 배포본에 들어 있는 Hadoop 클라이언트도 3.5.0이라 서버와 버전이 같습니다.

| 범위 | LAB에서 확인하는 것 | 이 범위로 증명하지 못하는 것 |
| --- | --- | --- |
| 한 호스트 Docker 클러스터(00~07) | 실제 Hadoop 데몬, 블록 파일, 랙 배치, 노드 정지·재복제, 디커미션, YARN 큐·컨테이너, MapReduce·Spark 작업 | 물리 디스크·스위치 장애, 다중 호스트 네트워크 지연·분할 |
| 랙 2개(`/rack1` 2대, `/rack2` 1대) | 랙 정책과 그 부작용(작은 랙 몰림, 복구 멈춤) | 랙 3개 이상의 배치 |
| 단일 NameNode | fsimage·edits·체크포인트·안전 모드 | HA(JournalNode·ZKFC) 전환은 그림과 설명만 |
| 보안 꺼짐(simple 인증) | 권한 비트·사용자 이름 | Kerberos, 전송 암호화, Ranger |

## 비용 가이드

| 실행 방법 | 구성 | 시간당 비용(2026-12 기준) |
| --- | --- | --- |
| 이 코스 LAB | 노트북·PC의 Docker | **$0** |
| Amazon EMR(서울) | m5.xlarge 3대(프라이머리 1 + 코어 2), 온디맨드 | EC2 $0.236 + EMR $0.048 = 대당 $0.284 → **약 $0.85/h** + EBS 약 $0.03/h |
| Amazon EMR(버지니아 북부) | 같은 구성 | EC2 $0.192 + EMR $0.048 = 대당 $0.240 → **약 $0.72/h** + EBS |

EMR 금액은 AWS 가격 목록 API(`pricing.us-east-1.amazonaws.com`의 ElasticMapReduce·AmazonEC2 오퍼, 2026-12-01 유효)에서 확인했습니다. 강의 LAB을 EMR에서 그대로 돌리면 2~3시간에 약 $2~3이 듭니다. 클러스터를 끄지 않으면 하루 약 $20이 나가므로 실습 뒤 반드시 종료하세요. 이 코스는 EMR 실습을 포함하지 않습니다.

## 무엇과 연결하는가

- [Spark 코스](../spark/README.md)는 한 PC의 `local[2]`·Standalone으로 실행 원리를 다룹니다. 이 코스 [06 강의](lessons/06-spark-on-yarn.md)가 같은 Spark를 YARN·HDFS 위에 올렸을 때 달라지는 것(컨테이너 크기, 드라이버 위치, 데이터 지역성)을 잇고, 출력 파일 커밋은 [Spark 08 강의](../spark/lessons/08-tables-writes.md)에서 이어집니다.
- [Databricks 코스](../databricks/README.md)의 Delta 테이블은 HDFS 대신 객체 저장소에 같은 "파일 + 트랜잭션 로그" 방식을 씁니다. 03 강의의 fsimage·edits와 Delta 로그를 비교해 보세요.
- [DB 내부 구조](../../databases/db-internals/README.md)의 WAL·체크포인트는 03 강의 edits·fsimage와 같은 생각입니다.
- [Kafka 코스](../../streaming/kafka/README.md)의 복제·ISR과 02 강의의 쓰기 파이프라인·복제 부족을 대조합니다.
- 07 강의의 아침 점검 지표(JMX)는 [온프레미스 모니터링](../../observability/onprem-monitoring/README.md)의 수집 대상입니다.
