# Apache Kafka 심화 트랙

[← 기본 트랙(학습 순서)](../learning-path.md) · [코스 개요](../README.md)

기본 트랙 00~07에서 구성 요소별 동작을 직접 확인한 뒤 읽는 심화 강의입니다. 프로토콜과 보장 조건을 더 엄밀하게 다루고, Java 클라이언트·Streams·Connect를 직접 구현하는 과제와 소스 코드 추적이 들어 있습니다. 서술 방식은 기본 트랙보다 설계 검증 중심입니다.

| 심화 | 주제 | 먼저 끝낼 기본 강의 |
| --- | --- | --- |
| [01](01-log-storage.md) | 이벤트 로그와 저장 구조 (K01–K02) | [01](../lessons/01-topic-partition-log.md) |
| [02](02-producer-replication.md) | 생산자(producer) 상태와 복제된 로그 (K03–K04) | [02](../lessons/02-producer.md), [03](../lessons/03-replication-isr.md) |
| [03](03-consumer-groups.md) | 소비 위치, 처리 완료, 그룹 소유권 (K05–K06) | [04](../lessons/04-consumer-group.md) |
| [04](04-transactions.md) | 전달 의미와 트랜잭션 구현 과제 (K07–K08) | [05](../lessons/05-transactions.md) |
| [05](05-kraft-operations.md) | KRaft 제어 상태와 운영 복구 (K09–K10) | [06](../lessons/06-kraft-controller.md), [07](../lessons/07-operations.md) |
| [06](06-streams-connect.md) | Streams·Connect·CDC (K11–K12) | 00~07 전체 |
| [07](07-research-capstone.md) | 소스 연구와 통합 캡스톤 (K13–K14) | 00~07 전체 |

전체 모듈 계획은 [curriculum.md](../curriculum.md)에 있습니다.
