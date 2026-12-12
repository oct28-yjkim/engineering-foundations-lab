# 05 메시징·이벤트 — EventBridge(+Scheduler) · SNS · SQS · Kinesis Data Streams · Data Firehose · MSK

주문 한 건을 작업자 한 곳에서 처리할지, 여러 서비스에 동시에 알릴지, 나중에 다시 읽을지에 따라 메시지를 전달하고 보관하는 방법이 달라집니다.

[← 04 데이터](04-data.md) · [대응표 목록](README.md) · [다음: 06 보안·신원·거버넌스 →](06-security-governance.md)

●● 많이 씀 · ● 씀 · 표시 없음 = 비교용 참고

| AWS | GCP | Azure | 한 줄 선택 기준 |
| --- | --- | --- | --- |
| ●● SQS | Pub/Sub(풀 구독)·Cloud Tasks | Service Bus 큐·Storage 큐 | 작업 하나를 소비자(consumer) 하나가 처리 |
| ●● SNS | Pub/Sub(푸시 구독) | Service Bus 토픽·Event Grid | 한 메시지를 여러 구독자에게 |
| ●● EventBridge | Eventarc·Cloud Scheduler | Event Grid·Logic Apps 스케줄 | AWS 서비스 이벤트·SaaS 이벤트 라우팅, 스케줄 |
| ● Kinesis Data Streams | Pub/Sub(순서 키)·Managed Kafka | Event Hubs | 순서 있는 대량 스트림, 여러 소비자가 다시 읽기 |
| ● MSK | Managed Service for Apache Kafka | Event Hubs(Kafka 프로토콜 호환) | Kafka 클라이언트·생태계 유지 |
| ● Data Firehose | Pub/Sub → BigQuery·Cloud Storage 구독 / Dataflow | Event Hubs Capture·Stream Analytics | 스트림을 S3·검색 엔진에 버퍼링 적재 |

**그림 5-1. 논리 구조: SNS 팬아웃·Kinesis 스트림·Firehose 전달 경로**

```mermaid
flowchart LR
    P["생산자"] --> SNS["SNS 토픽"]
    SNS --> Q1["SQS 큐 A"] --> W1["워커 A"]
    SNS --> Q2["SQS 큐 B"] --> W2["워커 B"]
    App["앱 로그·이벤트"] --> KDS["Kinesis Data Streams<br/>샤드, 24시간~365일 보존"]
    KDS --> C1["실시간 소비자(Lambda)"]
    KDS --> FH["Data Firehose<br/>버퍼링·변환"] --> S3["S3"]
    CW["CloudWatch Logs"] -- "구독 필터" --> FH
    AWSsvc["AWS 서비스 이벤트"] --> EB["EventBridge 규칙"] --> Q1
```

<a id="sqs"></a>

## ●● SQS — 큐

| | AWS SQS | GCP Pub/Sub · Cloud Tasks | Azure Service Bus 큐 |
| --- | --- | --- | --- |
| 기반 | 표준 큐(최소 한 번 전달, 순서 보장 없음, 처리량 사실상 무제한) / FIFO 큐(순서·중복 제거, 메시지 그룹). 받은 메시지는 **가시성 타임아웃** 동안 숨겨지고, 삭제하지 않으면 다시 나타남. 재시도 초과 시 DLQ | Pub/Sub 구독(확인 기한, DLQ, 순서 키), Cloud Tasks(속도 제어하는 HTTP 작업) | 큐(세션으로 순서, 중복 감지, DLQ, 예약 메시지) |
| 제약 | 메시지 256KB(큰 건 S3 포인터), 보존 최대 14일. FIFO는 API당 초당 300건(일괄·고처리량 모드로 증가). 표준 큐는 **중복 가능** → 소비자는 멱등하게 | Pub/Sub 메시지 10MB, 보존 최대 31일 | Standard 티어 메시지 256KB(Premium 100MB) |
| 사용 사례 | 비동기 작업 큐, 서비스 사이 완충, 람다·ECS 워커 | 동일 | 업무 메시징(트랜잭션·세션) |
| 요금 | 표준 요청 백만 건당 $0.40(월 100만 건 무료) | 처리량 TiB 기준 | 티어별 |
| 공식 문서 | [SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/welcome.html) · [요금](https://aws.amazon.com/sqs/pricing/) | [Pub/Sub](https://cloud.google.com/pubsub/docs/overview) | [Service Bus](https://learn.microsoft.com/azure/service-bus-messaging/service-bus-messaging-overview) |

<a id="sns"></a>

## ●● SNS — 발행/구독

| | AWS SNS | GCP Pub/Sub | Azure Service Bus 토픽 · Event Grid |
| --- | --- | --- | --- |
| 기반 | 토픽에 발행하면 구독(SQS·Lambda·HTTP·이메일·SMS)에 밀어 줌. 구독별 **필터 정책**. SNS→SQS 팬아웃이 기본 패턴 | 토픽 + 구독(풀·푸시·BigQuery·Cloud Storage) | 토픽·구독(필터 규칙), Event Grid(이벤트 라우팅) |
| 제약 | 메시지 256KB, 저장하지 않음(구독이 실패하면 재시도 후 DLQ) | — | — |
| 사용 사례 | 경보 알림(CloudWatch 경보 → SNS → 이메일·채팅), 이벤트 팬아웃 | 동일 | 동일 |
| 요금 | 발행 백만 건당 $0.50, 이메일 10만 건당 $2.00 | 처리량 기준 | 작업 수 기준 |
| 공식 문서 | [SNS](https://docs.aws.amazon.com/sns/latest/dg/welcome.html) | [Pub/Sub 구독 유형](https://cloud.google.com/pubsub/docs/subscriber) | [Event Grid](https://learn.microsoft.com/azure/event-grid/overview) |

<a id="eventbridge"></a>

## ●● EventBridge — 이벤트 라우터·스케줄러

| | AWS EventBridge | GCP Eventarc · Cloud Scheduler | Azure Event Grid |
| --- | --- | --- | --- |
| 기반 | 이벤트 버스(기본 버스 = AWS 서비스 이벤트, 사용자·파트너 버스) + **규칙**(이벤트 패턴 → 대상). Scheduler(cron·일회성), Pipes(소스→변환→대상), 계정 간 버스 전달 | Eventarc(감사 로그·Pub/Sub 이벤트 → Cloud Run), Scheduler(cron) | 시스템 토픽(Azure 리소스 이벤트) + 구독 필터 |
| 제약 | 이벤트 256KB, 전달은 최소 한 번. 규칙당 대상 5개 | — | — |
| 사용 사례 | "EC2 상태 변경·GuardDuty 탐지 → 알림", 정기 배치 트리거, 계정 간 이벤트 집계 | 동일 | 동일 |
| 요금 | 사용자 이벤트 백만 건당 $1.00(AWS 서비스 이벤트 무료), Scheduler 월 1,400만 건 무료 | 이벤트 수 | 작업 수 |
| 공식 문서 | [EventBridge](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-what-is.html) | [Eventarc](https://cloud.google.com/eventarc/docs/overview) | [Event Grid](https://learn.microsoft.com/azure/event-grid/overview) |

<a id="kinesis"></a>

## ● Kinesis Data Streams — 순서 있는 스트림

| | AWS Kinesis Data Streams | GCP Pub/Sub(순서 키) · Managed Kafka | Azure Event Hubs |
| --- | --- | --- | --- |
| 기반 | 스트림 = **샤드** 묶음. 파티션 키 해시로 샤드가 정해지고 샤드 안에서 순서 보장. 소비자는 각자 위치(체크포인트)로 다시 읽기 가능. 용량 모드: 온디맨드 / 프로비저닝 | Pub/Sub는 순서 키별 순서, 재생은 스냅샷·seek. 파티션 기반이 필요하면 Managed Kafka | 파티션 기반 스트림, 소비자 그룹(consumer group), Capture로 저장소 적재 |
| 제약 | 샤드당 쓰기 초당 1MB·1,000건, 읽기 초당 2MB(소비자 공유, 향상된 팬아웃은 소비자별 2MB). 보존 기본 24시간, 최대 365일(추가 요금). 레코드 1MB(최근 10MB로 상향) | — | 티어별 처리량 단위·파티션 수 |
| 사용 사례 | 클릭·로그·IoT 수집, Lambda 실시간 처리, Firehose로 S3 적재 | 동일 | 동일 |
| 요금 | 온디맨드 **스트림 $0.04/시간** + GB당, 프로비저닝 **샤드 $0.015/시간** | 처리량 기준 | 처리량 단위 시간 |
| 공식 문서 | [Kinesis Data Streams](https://docs.aws.amazon.com/streams/latest/dev/introduction.html) · [요금](https://aws.amazon.com/kinesis/data-streams/pricing/) | [Pub/Sub 순서 지정](https://cloud.google.com/pubsub/docs/ordering) | [Event Hubs](https://learn.microsoft.com/azure/event-hubs/event-hubs-about) |

Kinesis와 MSK 중 고르는 기준: Kafka 클라이언트·커넥터 생태계가 필요하면 MSK, AWS 서비스 통합(Lambda·Firehose)과 운영 단순성이 우선이면 Kinesis입니다. 개념 비교는 [Kafka 코스](../../../streaming/kafka/README.md)와 [NATS 코스](../../../streaming/nats/README.md)에 있습니다.

<a id="firehose"></a>

## ● Data Firehose — 스트림을 저장소로 적재

| | AWS Data Firehose | GCP Pub/Sub → BigQuery·Cloud Storage 구독 | Azure Event Hubs Capture |
| --- | --- | --- | --- |
| 기반 | 소스(Direct PUT·Kinesis·MSK·CloudWatch Logs 구독 필터)에서 받아 **크기·시간 버퍼**가 차면 대상(S3·OpenSearch·Redshift·HTTP)에 씀. Lambda 변환, Parquet 변환, 동적 파티셔닝 | 구독 자체가 BigQuery 테이블·Cloud Storage 파일로 씀. 복잡한 변환은 Dataflow | Event Hubs가 Avro/Parquet로 스토리지에 주기 저장 |
| 제약 | 버퍼 때문에 **수십 초~수 분 지연**. 레코드 1,000KiB. 재처리는 S3 백업 접두사로 | — | — |
| 사용 사례 | CloudWatch Logs → 구독 필터 → Firehose → S3(장기 보관·Athena), 앱 로그 → OpenSearch | 로그 라우터 싱크로 대체 | 진단 설정으로 대체 |
| 요금 | 수집 GB당(직접 PUT 첫 500TB 약 $0.029/GB), 형식 변환·동적 파티셔닝 추가 | 처리량 + 대상 저장 | Capture 처리량 단위 |
| 공식 문서 | [Data Firehose](https://docs.aws.amazon.com/firehose/latest/dev/what-is-this-service.html) · [구독 필터](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/SubscriptionFilters.html) | [BigQuery 구독](https://cloud.google.com/pubsub/docs/bigquery) | [Capture](https://learn.microsoft.com/azure/event-hubs/event-hubs-capture-overview) |

<a id="msk"></a>

## ● MSK — 관리형 Kafka

| | AWS MSK | GCP Managed Service for Apache Kafka | Azure Event Hubs |
| --- | --- | --- | --- |
| 기반 | Provisioned(브로커 인스턴스·EBS, KRaft) / **Serverless**(파티션·처리량 과금) / Express 브로커. IAM 인증 또는 SASL/SCRAM·mTLS. MSK Connect로 커넥터 | 관리형 Kafka 클러스터(vCPU·메모리 지정), IAM 인증 | Kafka 프로토콜 호환 엔드포인트(브로커가 아니라 Event Hubs 네임스페이스). 파티션·처리량 단위 |
| 제약 | 브로커 수는 AZ 수의 배수. 스토리지는 늘리기만(계층형 스토리지로 완화). Serverless는 파티션·보존 한도. 클라이언트가 VPC 안에 있어야(멀티 VPC 연결은 별도) | 리전 단위 | **Kafka 기능 일부 미지원**(트랜잭션·압축 토픽 등 티어별 차이), 파티션 수 티어 한도 |
| 사용 사례 | 서비스 간 이벤트 스트림, CDC, 로그 파이프라인 | 동일 | Kafka 클라이언트를 그대로 쓰는 이벤트 수집 |
| 요금 | Serverless **클러스터 $0.75/시간 + 파티션 $0.0015/시간 + 수신 $0.10/GB**, Provisioned는 브로커 시간 | vCPU·메모리 시간 | 처리량 단위 시간 |
| 공식 문서 | [MSK](https://docs.aws.amazon.com/msk/latest/developerguide/what-is-msk.html) · [요금](https://aws.amazon.com/msk/pricing/) | [Managed Kafka](https://cloud.google.com/managed-service-for-apache-kafka/docs/overview) | [Event Hubs Kafka](https://learn.microsoft.com/azure/event-hubs/azure-event-hubs-apache-kafka-overview) |

Kafka 내부 동작(복제·ISR·KRaft·트랜잭션)은 리포의 [Kafka 코스](../../../streaming/kafka/README.md)에서 3노드 클러스터로 실습합니다.

## 확인 문제

1. SQS 표준 큐 소비자가 같은 주문을 두 번 처리했습니다. 원인과 설계 대책은?
2. Kinesis 샤드 4개 스트림에 파티션 키를 모두 같은 값으로 쓰면 어떤 일이 생기나요?
3. MSK를 Azure로 옮길 때 Event Hubs로 충분한지 판단하려면 무엇을 확인해야 하나요?
4. CloudWatch Logs를 S3로 장기 보관할 때 Firehose 대신 `create-export-task`를 쓰면 무엇이 다른가요?
