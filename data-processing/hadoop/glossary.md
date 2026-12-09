# Hadoop 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의 `## 1. 쉬운 말로 먼저` 표에서 모은 용어입니다. 표기는 [용어 표준](../../foundations/terminology.md)을 따르고, 프로세스 이름(NameNode, DataNode, ResourceManager, NodeManager, ApplicationMaster)과 설정 키는 원문 그대로 둡니다. 표준에 없는 용어는 [Amazon EMR 한국어 문서](https://docs.aws.amazon.com/ko_kr/emr/latest/ReleaseGuide/emr-hadoop.html)의 표기(예: YARN 컨테이너)를 따릅니다. 같은 용어가 여러 강의에 나오면 처음 정의한 강의를 적었습니다.

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Hadoop | — | HDFS·YARN·MapReduce·Common(공통 라이브러리)을 묶은 Apache 프로젝트. 3.5.0은 2026-04-02 출시 | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| HDFS | — | Hadoop 분산 파일 시스템. 파일을 블록으로 잘라 여러 서버 디스크에 복제본으로 저장 | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| 블록 | block | HDFS 파일을 자른 단위. 기본 128MB(`dfs.blocksize`). 마지막 블록은 남은 크기만큼만 차지 | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| 복제본 | replica | 같은 블록을 다른 서버에 둔 사본. 기본 3개(`dfs.replication`), 이 LAB은 2개 | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| NameNode | — | 어떤 파일이 어떤 블록으로, 블록이 어느 서버에 있는지 메모리에 들고 있는 HDFS 관리 프로세스 | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| DataNode | — | 블록을 실제 디스크에 저장하고 읽기·쓰기를 처리하는 HDFS 워커 프로세스 | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| YARN | — | 클러스터의 메모리·CPU를 애플리케이션에 나눠 주는 자원 관리 계층(Yet Another Resource Negotiator) | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| ResourceManager | — | 클러스터 전체 자원을 보고 어느 노드에 컨테이너를 줄지 정하는 YARN 관리 프로세스 | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| NodeManager | — | 노드마다 하나. 받은 컨테이너를 실제로 띄우고 자원 사용을 감시 | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| 컨테이너 | container | YARN이 나눠 준 "메모리 N MB + vCPU M개" 묶음과 그 안에서 도는 프로세스. Docker 컨테이너와 다른 개념 | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| ApplicationMaster | — | 애플리케이션마다 하나. 필요한 컨테이너를 ResourceManager에 요청하고 태스크를 지휘 | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| MapReduce | — | 입력을 조각마다 처리하는 맵 태스크와, 키별로 모아 합치는 리듀스 태스크로 된 일괄 처리 모델 | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| 게이트웨이 노드 | gateway | 데이터를 저장하지 않고 `hdfs`·`yarn`·`spark-submit` 명령만 실행하는 클라이언트 서버. 이 LAB의 `client` | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| 랙 | rack | 같은 네트워크 스위치에 묶인 서버 무리. HDFS는 복제본을 다른 랙에도 두어 랙 전체 장애에 대비 | [00 Hadoop 개요](lessons/00-overview-first-job.md) |
| 이름 공간 | namespace | 디렉터리 트리, 파일 이름, 권한, 파일 → 블록 목록. NameNode 메모리에 있음 | [01 HDFS 구조](lessons/01-hdfs-architecture.md) |
| 블록 ID | block ID | 블록마다 붙는 64비트 번호. 새 클러스터의 첫 블록은 1073741825(2^30 + 1)부터 | [01 HDFS 구조](lessons/01-hdfs-architecture.md) |
| 블록 풀 | block pool | `BP-번호-IP-시각` 형식 ID. 여러 NameNode가 한 DataNode를 나눠 쓰는 페더레이션용 구분 | [01 HDFS 구조](lessons/01-hdfs-architecture.md) |
| 블록 파일 | block file | DataNode 디스크의 `blk_<ID>` 파일. 사용자 데이터 바이트가 그대로 들어 있음 | [01 HDFS 구조](lessons/01-hdfs-architecture.md) |
| 체크섬 파일 | checksum file (.meta) | `blk_<ID>_<세대>.meta`. 512바이트마다 CRC32C 4바이트 + 헤더 7바이트 | [01 HDFS 구조](lessons/01-hdfs-architecture.md) |
| 세대 스탬프 | generation stamp | 블록이 다시 쓰이거나 복구될 때 올라가는 번호. 오래된 복제본을 가려냄 | [01 HDFS 구조](lessons/01-hdfs-architecture.md) |
| 하트비트 | heartbeat | DataNode가 3초마다 NameNode에 보내는 신호. 명령(복제·삭제)을 돌려받는 통로 | [01 HDFS 구조](lessons/01-hdfs-architecture.md) |
| 블록 보고 | block report | DataNode가 가진 블록 전체 목록을 NameNode에 보내는 것. 시작 시와 6시간마다 | [01 HDFS 구조](lessons/01-hdfs-architecture.md) |
| 입력 분할 | input split | 맵 태스크 하나가 처리하는 입력 범위. 기본적으로 블록 하나([05 강의](lessons/05-mapreduce.md)) | [01 HDFS 구조](lessons/01-hdfs-architecture.md) |
| 파일 체크섬 | file checksum | `hdfs dfs -checksum`. 기본은 블록별 MD5를 다시 MD5 한 값이라 블록 크기에 따라 달라짐 | [01 HDFS 구조](lessons/01-hdfs-architecture.md) |
| 복제 계수 | replication factor | 파일마다 정하는 복제본 수. 기본 `dfs.replication`, 바꾸려면 `hdfs dfs -setrep` | [02 HDFS 복제·장애](lessons/02-hdfs-replication-failure.md) |
| 쓰기 파이프라인 | write pipeline | 클라이언트 → DataNode1 → DataNode2로 패킷(64KB)을 흘려 보내고, 확인(ack)은 거꾸로 돌아오는 방식 | [02 HDFS 복제·장애](lessons/02-hdfs-replication-failure.md) |
| 배치 정책 | placement policy | 기본 정책: 첫 복제본은 쓰는 노드(아니면 임의), 둘째는 다른 랙, 셋째는 둘째와 같은 랙의 다른 노드 | [02 HDFS 복제·장애](lessons/02-hdfs-replication-failure.md) |
| 랙 인식 | rack awareness | 노드가 어느 랙에 있는지 스크립트로 알려 줘서 배치·읽기 순서에 쓰는 기능 | [02 HDFS 복제·장애](lessons/02-hdfs-replication-failure.md) |
| 네트워크 거리 | network distance | 같은 노드 0, 같은 랙 2, 다른 랙 4. 읽을 때 가까운 복제본부터 | [02 HDFS 복제·장애](lessons/02-hdfs-replication-failure.md) |
| 죽은 노드 | dead node | 하트비트가 `2 × recheck-interval + 10 × heartbeat.interval` 동안 없으면 판정. 기본 10분 30초 | [02 HDFS 복제·장애](lessons/02-hdfs-replication-failure.md) |
| 복제 부족 블록 | under-replicated | 살아 있는 복제본이 복제 계수보다 적은 블록. NameNode가 다시 복제할 목록 | [02 HDFS 복제·장애](lessons/02-hdfs-replication-failure.md) |
| 복제 과잉 블록 | over/excess | 복제본이 복제 계수보다 많은 블록. 죽었던 노드가 돌아오면 생김. 남는 것을 지움 | [02 HDFS 복제·장애](lessons/02-hdfs-replication-failure.md) |
| 손상 복제본 | corrupt replica | 체크섬이 맞지 않는 복제본. 다른 정상 복제본으로 새 복제본을 만든 뒤 지움 | [02 HDFS 복제·장애](lessons/02-hdfs-replication-failure.md) |
| 유실 블록 | missing block | 정상 복제본이 하나도 없는 블록. 파일을 읽으면 오류. 자동 복구 불가 | [02 HDFS 복제·장애](lessons/02-hdfs-replication-failure.md) |
| fsimage | — | 어느 시점의 이름 공간 전체(디렉터리·파일·블록 ID 목록·권한)를 담은 파일. `fsimage_<트랜잭션 ID>` | [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) |
| edits | edit log | fsimage 이후의 변경을 순서대로 적은 로그. `edits_<시작>-<끝>`(닫힌 구간), `edits_inprogress_<시작>`(쓰는 중) | [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) |
| 트랜잭션 ID | txid | 이름 공간을 바꾸는 연산마다 1씩 증가하는 번호 | [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) |
| seen_txid | — | 재시작할 때 여기까지 edits가 있어야 한다는 확인용 숫자 | [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) |
| 체크포인트 | checkpoint | fsimage + edits를 합쳐 새 fsimage를 만드는 것. Standby NameNode나 Secondary NameNode가 주기적으로 수행 | [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) |
| 안전 모드 | safe mode | 읽기만 되고 이름 공간 변경·복제는 막힌 상태. 시작 직후 블록의 99.9%가 보고될 때까지 | [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) |
| Secondary NameNode | — | HA가 아닐 때 체크포인트만 대신 해 주는 프로세스. 이름과 달리 대기 NameNode가 아님 | [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) |
| Standby NameNode | — | HA 구성에서 edits를 따라 읽으며 메모리를 맞춰 두는 두 번째 NameNode. 장애 시 Active로 전환 | [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) |
| JournalNode | — | HA에서 edits를 다수결(3대 중 2대)로 저장하는 프로세스. Active만 쓸 수 있음(QJM) | [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) |
| ZKFC | — | ZooKeeper Failover Controller. NameNode 상태를 보고 ZooKeeper 잠금으로 Active를 정함 | [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) |
| 작은 파일 문제 | small files | 블록보다 훨씬 작은 파일이 많아 NameNode 객체 수와 맵 태스크 수가 폭증하는 문제 | [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) |
| HAR | Hadoop Archive | 여러 파일을 `part-*` 파일 몇 개와 인덱스로 묶은 읽기 전용 보관 형식. `har://`로 그대로 읽음 | [03 NameNode 메타데이터](lessons/03-namenode-metadata.md) |
| 스케줄러 | scheduler | 어느 큐·애플리케이션에 자원을 줄지 정하는 RM 안의 부품. 기본 Capacity Scheduler | [04 YARN](lessons/04-yarn-resources.md) |
| 큐 | queue | 자원을 나눠 쓰는 단위. `root.default`, `root.etl`처럼 트리 구조 | [04 YARN](lessons/04-yarn-resources.md) |
| 용량 | capacity | 큐가 보장받는 몫(부모 대비 %). 다른 큐가 비면 이보다 더 쓸 수 있음 | [04 YARN](lessons/04-yarn-resources.md) |
| 최대 용량 | maximum-capacity | 다른 큐가 비어 있어도 넘을 수 없는 상한(%) | [04 YARN](lessons/04-yarn-resources.md) |
| 사용자 한도 배수 | user-limit-factor | 사용자 한 명이 큐 용량의 몇 배까지 쓸 수 있는지. 기본 1이면 최대 용량이 커도 큐 용량에서 멈춤. LAB 2 | [04 YARN](lessons/04-yarn-resources.md) |
| 최소 할당 | minimum-allocation | 컨테이너 메모리 요청을 이 값의 배수로 올림. 기본 1024MB, LAB 256MB | [04 YARN](lessons/04-yarn-resources.md) |
| DRF | Dominant Resource Fairness | `DominantResourceCalculator`. 메모리·vCPU 중 더 많이 쓴 비율로 사용량을 계산 | [04 YARN](lessons/04-yarn-resources.md) |
| 로그 모으기 | log aggregation | 끝난 컨테이너 로그를 HDFS(`/app-logs`)로 옮겨 `yarn logs`로 보게 하는 기능 | [04 YARN](lessons/04-yarn-resources.md) |
| 선점 | preemption | 보장 용량보다 덜 받은 큐를 위해 다른 큐의 컨테이너를 끝내는 기능. 이 LAB은 꺼짐 | [04 YARN](lessons/04-yarn-resources.md) |
| 맵 태스크 | map task | 입력 분할 하나를 읽어 `(키, 값)` 쌍을 내보내는 태스크 | [05 MapReduce](lessons/05-mapreduce.md) |
| 리듀스 태스크 | reduce task | 같은 키의 값을 모두 받아 합치는 태스크. 출력 파일 `part-*` 하나를 씀 | [05 MapReduce](lessons/05-mapreduce.md) |
| 파티셔너 | partitioner | 키 → 리듀스 번호. 기본 `hash(키) mod 리듀스 수` | [05 MapReduce](lessons/05-mapreduce.md) |
| 셔플 | shuffle | 리듀스 태스크가 모든 맵의 자기 파티션 조각을 HTTP로 가져오는 단계 | [05 MapReduce](lessons/05-mapreduce.md) |
| 정렬 | sort | 맵 출력과 리듀스 입력을 키 순서로 정렬. 리듀서는 같은 키가 연달아 온다고 믿고 처리 | [05 MapReduce](lessons/05-mapreduce.md) |
| 스필 | spill | 맵 출력 정렬 버퍼(`mapreduce.task.io.sort.mb`, 기본 100MB)가 80% 차면 디스크에 쓰는 것. 여러 개면 나중에 병합 | [05 MapReduce](lessons/05-mapreduce.md) |
| 컴바이너 | combiner | 맵 쪽에서 미리 돌리는 작은 리듀서. 합·최댓값처럼 결합·교환 법칙이 성립할 때만 | [05 MapReduce](lessons/05-mapreduce.md) |
| 카운터 | counter | 프레임워크·사용자가 세는 숫자. `Map output records`, `Reduce shuffle bytes` 등 | [05 MapReduce](lessons/05-mapreduce.md) |
| Hadoop Streaming | — | 표준 입력·출력을 쓰는 아무 프로그램(Python 등)을 매퍼·리듀서로 쓰는 도구 | [05 MapReduce](lessons/05-mapreduce.md) |
| 태스크 시도 | task attempt | 실패하면 같은 태스크를 다른 시도 번호로 다시 실행. 기본 최대 4번 | [05 MapReduce](lessons/05-mapreduce.md) |
| 투기 실행 | speculative execution | 유난히 느린 태스크의 사본을 다른 노드에서 돌려 먼저 끝난 쪽을 씀. 기본 켜짐 | [05 MapReduce](lessons/05-mapreduce.md) |
| 출력 커미터 | output committer | 태스크 결과를 임시 폴더에 쓰고 성공한 시도만 최종 폴더로 옮기는 부품. `_SUCCESS` 생성 | [05 MapReduce](lessons/05-mapreduce.md) |
| Spark on YARN | — | Spark가 실행기 자리를 YARN ResourceManager에 요청해 받는 배포 방식(`--master yarn`) | [06 Spark on YARN](lessons/06-spark-on-yarn.md) |
| client 모드 | client mode | 드라이버가 `spark-submit`을 실행한 프로세스 안에서 돎. 결과를 바로 화면에 출력. 대화형·개발용 | [06 Spark on YARN](lessons/06-spark-on-yarn.md) |
| cluster 모드 | cluster mode | 드라이버가 YARN ApplicationMaster 컨테이너 안에서 돎. 제출한 터미널이 끊겨도 계속됨. 운영 배치용 | [06 Spark on YARN](lessons/06-spark-on-yarn.md) |
| Spark ApplicationMaster | — | 실행기 컨테이너를 RM에 요청하는 Spark의 AM. cluster 모드면 드라이버도 여기 들어 있음 | [06 Spark on YARN](lessons/06-spark-on-yarn.md) |
| 메모리 오버헤드 | memoryOverhead | 실행기 JVM 힙 밖에서 쓰는 메모리(스레드 스택, 네트워크 버퍼, Python 워커). 기본 max(384MB, 힙의 10%) | [06 Spark on YARN](lessons/06-spark-on-yarn.md) |
| spark.yarn.archive | — | Spark JAR 묶음을 HDFS에 한 번 올려 두고 매번 업로드하지 않게 하는 설정 | [06 Spark on YARN](lessons/06-spark-on-yarn.md) |
| 스테이징 폴더 | staging | 제출할 때 앱 파일(Python 파일, 설정, JAR)을 올리는 HDFS 폴더. `/user/<사용자>/.sparkStaging/<앱 ID>` | [06 Spark on YARN](lessons/06-spark-on-yarn.md) |
| 데이터 지역성 수준 | locality level | PROCESS_LOCAL(같은 실행기 메모리) → NODE_LOCAL(같은 노드 디스크) → RACK_LOCAL(같은 랙) → ANY | [06 Spark on YARN](lessons/06-spark-on-yarn.md) |
| 이벤트 로그 | event log | 작업·스테이지·태스크 이벤트를 JSON 줄로 남긴 파일. History Server와 이 LAB 도구가 읽음 | [06 Spark on YARN](lessons/06-spark-on-yarn.md) |
| maxPartitionBytes | — | 파일을 읽을 때 파티션 하나의 최대 바이트(`spark.sql.files.maxPartitionBytes`, 기본 128MB) | [06 Spark on YARN](lessons/06-spark-on-yarn.md) |
| 이름 쿼터 | name quota | 폴더 아래 파일·폴더 수 한도. **폴더 자신도 1개로 셈** | [07 운영·장애 훈련](lessons/07-operations-incidents.md) |
| 공간 쿼터 | space quota | 폴더 아래 블록이 쓰는 디스크 바이트 한도. **복제본까지 곱해서** 셈 | [07 운영·장애 훈련](lessons/07-operations-incidents.md) |
| 휴지통 | trash | `hdfs dfs -rm`이 파일을 `/user/사용자/.Trash/Current`로 옮김. `fs.trash.interval`(이 LAB 60분) 뒤 비움 | [07 운영·장애 훈련](lessons/07-operations-incidents.md) |
| 스냅샷 | snapshot | 폴더의 읽기 전용 시점 사본. 블록을 복사하지 않고 메타데이터만 기록 → 만들 때 비용 거의 0 | [07 운영·장애 훈련](lessons/07-operations-incidents.md) |
| 디커미션 | decommission | DataNode를 빼기 전에 그 노드의 블록을 다른 노드로 복제한 뒤 빼는 절차 | [07 운영·장애 훈련](lessons/07-operations-incidents.md) |
| 유지 보수 모드 | maintenance | 몇 시간 내 돌아올 노드. 최소 복제본(기본 1)만 남아 있으면 재복제하지 않음 | [07 운영·장애 훈련](lessons/07-operations-incidents.md) |
| 밸런서 | balancer | 노드 디스크 사용률 차이가 임계값(%)보다 크면 블록을 옮겨 고르게 함 | [07 운영·장애 훈련](lessons/07-operations-incidents.md) |
| 랙당 최대 복제본 | max replicas per rack | 배치 정책이 계산하는 한도. 복제 2·랙 2이면 랙마다 1개 | [07 운영·장애 훈련](lessons/07-operations-incidents.md) |
