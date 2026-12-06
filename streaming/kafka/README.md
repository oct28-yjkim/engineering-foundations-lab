# Apache Kafka: Zero to Hero, 로그에서 장애 복구까지

[전체 지도](../../STUDY_GUIDE.md) › [이벤트 스트리밍](../README.md) › Apache Kafka

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

Kafka를 설정하거나 연결하는 수준에서 출발해, **한 이벤트가 producer·broker·replica·consumer·외부 DB를 통과할 때 순서와 중복, 가시성, 복구 경계를 설명하는 수준**을 목표로 합니다. 14개 모듈을 명목상 28주, 주 12시간으로 구성했습니다. 학습 기간보다 실제 결과·반례·소스 추적·복구 증거로 진도를 판단합니다.

기준은 **Apache Kafka 4.3.1, KRaft**입니다. broker와 client 버전, 이미지 digest, feature level은 실험마다 기록합니다. 최신 문서나 과거 ZooKeeper 기반 설명을 현재 설정에 그대로 적용하지 않습니다. [공식 Docker 안내](https://kafka.apache.org/43/getting-started/docker/)

## 기본 LAB 입구

**정상 기능 → 동작 원리 → 관측 → 제약 → 진단·복구** 순서로 시작합니다. topic의 정상 produce/consume과 ID 원장을 만든 다음 offset·lag·요청 지연으로 처리 경계를 확인합니다. [제품별 기본 LAB 카드](operations.md#basic-lab)에서 정상 결과·직접 볼 지표·자주 만나는 사건 2개·회복 검산과 환경 제공 범위를 확인합니다.

[공통 LAB 계약](../../foundations/lab-contract.md)을 적용하며 **28주 심화 과정을 먼저 마칠 필요는 없습니다.** 실행 환경이나 수동 준비가 필요한 단계는 준비/미실행으로 구분하고, 아래 심화 커리큘럼은 기본 LAB 이후 필요한 부분부터 확장합니다.

## 읽는 순서

**기본 트랙**: 구성 요소별 딥다이브 8강. 3노드 KRaft 클러스터([compose.cluster.yaml](compose.cluster.yaml))에서 복사해 실행하는 bash LAB과 실제 실행으로 확인한 예상 출력이 들어 있습니다. [학습 순서](learning-path.md) · [쉬운 용어 사전](glossary.md)

| 강의 | 구성 요소 |
| --- | --- |
| [00](lessons/00-overview-first-message.md) | 전체 구조 + 첫 메시지 |
| [01](lessons/01-topic-partition-log.md) | Topic·Partition·로그 저장 |
| [02](lessons/02-producer.md) | Producer |
| [03](lessons/03-replication-isr.md) | 복제·ISR·리더 선출 |
| [04](lessons/04-consumer-group.md) | Consumer·Consumer Group·Share Group |
| [05](lessons/05-transactions.md) | 트랜잭션·정확히 한 번 |
| [06](lessons/06-kraft-controller.md) | KRaft controller |
| [07](lessons/07-operations.md) | 운영·장애 훈련 |

**LAB 환경:** 강의의 bash 블록은 저장소 루트의 호스트 터미널에서 실행합니다. [labs/env.sh](labs/env.sh)를 불러오면 `lab_up`(3노드 기동)·`lab_check`(쓰기·읽기 한 바퀴)·`lab_down`(컨테이너·볼륨 삭제)과, 명령을 kafka-1 컨테이너 안에서 실행하는 `kafka-*.sh` 함수가 생깁니다.

```bash
source streaming/kafka/labs/env.sh
lab_up
```

강의 00~07의 블록을 차례로 실행하고 예상 출력과 비교하려면 공통 러너를 씁니다([LAB 표준](../../foundations/lab-standard.md)). 전체 실행은 약 13분 걸리고 끝나면 `lab_down`까지 합니다.

```bash
python3 scripts/lab_run.py streaming/kafka              # 전체 강의
python3 scripts/lab_run.py streaming/kafka --mode smoke # lab_up → lab_check → lab_down
```

**심화 트랙**: 프로토콜 세부, Java 구현 과제, Streams·Connect·CDC, 소스 연구. [심화 트랙 안내](advanced/README.md)

참고: [28주 커리큘럼](curriculum.md) · [운영 관측·트러블슈팅](operations.md) · [버전별 소스 읽기](source-reading.md) · [평가와 구술 리뷰](assessment.md)

## 제공 환경과 추가 구현 과제

| 표시 | 실행 범위 | 제공 여부 |
| --- | --- | --- |
| `LOCAL` | 단일 combined broker/controller, topic·producer·consumer CLI와 기본 oracle | Compose와 `labs/scripts` 제공 |
| `BUILD` | Java producer/consumer, transaction, Streams, 프로파일링·회귀 테스트 | 구현 요구사항과 oracle 제공; 완성 Java 애플리케이션은 미제공 |
| `CLUSTER-DESIGN` | 다중 broker·controller, 복제 장애·quorum·리더 전환 | 별도 격리 클러스터를 추가 구축하는 과제 |
| `INTEGRATION-DESIGN` | Connect·Debezium·PostgreSQL·ClickHouse E2E | 계약·실험·검증 기준 제공; CDC 배포 환경은 미제공 |

단일 노드에서 ACK가 왔다는 사실로 replica 장애 내성이나 클러스터 가용성을 증명할 수 없습니다. Java/클러스터/통합 과제를 수행하지 못했으면 “설계 완료, 실행 미검증”으로 남깁니다. 4.3에는 일반 consumer group 외에 별도 소비 모델도 있지만 이 과정의 기본은 partition ownership 기반 `KafkaConsumer`입니다. Share Consumer 보장을 혼합하지 않습니다.

## 빠른 시작

모든 명령은 저장소 루트에서 실행합니다. 데이터베이스 Compose와 별도의 파일입니다.

```bash
docker compose -f streaming/kafka/compose.yaml up -d --wait
docker compose -f streaming/kafka/compose.yaml exec -T kafka bash /lab/scripts/00-inspect.sh
docker compose -f streaming/kafka/compose.yaml exec -T kafka bash /lab/scripts/01-smoke.sh
```

내부 CLI/컨테이너 client는 `kafka:19092`, host에서 실행하는 Java client는 `localhost:9092`를 사용합니다. bootstrap 연결 뒤 broker가 돌려주는 advertised 주소도 client에서 접근 가능해야 합니다. `/lab`에는 `labs` 디렉터리가 마운트됩니다.

- [`00-inspect.sh`](labs/scripts/00-inspect.sh): 버전·클러스터 상태 읽기.
- [`01-smoke.sh`](labs/scripts/01-smoke.sh): 실행별 새 topic과 정확성 oracle을 사용하는 기본 실습.
- [`02-observe.sh`](labs/scripts/02-observe.sh): topic/group 상태 관찰. 인수와 출력은 [실습 안내](labs/local-lab.md) 참조.

교재의 직접 명령은 별도 `k01-...-exp1` 같은 실험 topic을 생성합니다. 재실행할 때 새 suffix로 분리하고 기존 topic을 자동 삭제하지 않습니다. 테스트 데이터가 이미 있는 topic의 offset을 새 실험 기준선으로 오해하지 않습니다. `docker compose down`과 `down -v`는 다릅니다. 볼륨 삭제는 이 시작 절차에 포함되지 않습니다.

## 반드시 구별할 개념

- partition offset은 파일 byte 위치도, 업무 event_id도 아닙니다. offset 차이는 항상 사용자 레코드 수가 아닙니다.
- producer의 `send()` 반환, ACK, transaction commit, consumer 처리, offset commit, 외부 DB commit은 서로 다른 경계입니다.
- partition 내부의 로그 순서와 여러 partition의 전역 순서, 처리 완료 순서는 다릅니다.
- idempotent producer는 임의 애플리케이션 재전송을 business key로 제거하는 기능이 아닙니다.
- Kafka transaction은 임의 PostgreSQL/ClickHouse 쓰기를 자동으로 포함하지 않습니다.
- consumer lag는 데이터 정확성·신선도·업무 처리 완료를 단독으로 증명하지 않습니다.
- replication, MirrorMaker, 백업, 애플리케이션의 재처리 가능 기간은 같은 보장이 아닙니다.

각 실험은 가설 → 예상 불변식 → 실행 → 원시 증거 → 실패 반례 → 설계 결정으로 작성합니다. 이 자료의 처리량·RPO·RTO 숫자는 입력 규모나 학습용 목표이며 측정 결과를 주장하는 값이 아닙니다.

## 벤치마크 재현 LAB

[벤치마크 재현 LAB](labs/benchmark.md): perf-test로 목표 처리량별 지연 곡선과 포화점, `acks=all` vs `acks=1`을 3노드 클러스터에서 잽니다. OpenMessaging Benchmark 워크로드와의 대응 포함. 공식 벤치마크 소개와 결과 읽는 법은 [DB 벤치마크 지도](../../databases/benchmarks/README.md)에 있습니다.
