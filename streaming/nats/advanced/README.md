# NATS 심화 트랙

[← 기본 트랙(학습 순서)](../learning-path.md) · [코스 개요](../README.md)

기본 트랙 [00~07](../learning-path.md#3-기본-트랙-구성-요소별-딥다이브)에서 구성 요소별 구조·동작 흐름·LAB을 직접 확인한 뒤 읽는 심화 강의입니다. 모듈마다 가설을 세우고 반례를 만들어 독립 원장으로 검산하는 연구형 과제와 소스 추적이 들어 있습니다. 모듈 번호(NT01~NT14)와 시간 계획은 [28주 커리큘럼](../curriculum.md), 채점 기준은 [평가 기준](../assessment.md)에 있습니다.

| 심화 | 주제 | 먼저 끝낼 기본 강의 |
| --- | --- | --- |
| [01](01-architecture-subjects.md) | 메시지를 보냈다는 말의 여러 의미, 서브젝트 계약 (NT01–NT02) | [01](../lessons/01-architecture-subjects.md) |
| [02](02-delivery-clients.md) | 전달 패턴과 업무 실행 의미, 경계가 명확한 클라이언트 (NT03–NT04) | [02](../lessons/02-delivery-clients.md) |
| [03](03-streams-publishing.md) | 보관 기간과 저장 사실, PubAck 유실과 중복 제거 범위 (NT05–NT06) | [03](../lessons/03-streams-publishing.md) |
| [04](04-consumers-ack.md) | 상태 기계로서의 소비자(consumer), 커밋 경계와 업무 중복 (NT07–NT08) | [04](../lessons/04-consumers-ack.md) |
| [05](05-raft-recovery.md) | 합의 그룹 단위 장애 분석, 기대 상태를 되찾는 복구 (NT09–NT10) | [05](../lessons/05-raft-recovery.md) |
| [06](06-security-operations.md) | 인증된 연결의 거부 작업, 증명 가능한 운영 한계 (NT11–NT12) | [06](../lessons/06-security-operations.md) |
| [07](07-source-research.md) | 편의 API의 계약, 2주 미니 연구 (NT13–NT14) | [07](../lessons/07-source-research.md) |

기본 트랙 LAB 도구(`nt`, `mon`, `cluster_up` 등, [labs/env.sh](../labs/env.sh))를 심화 과제의 실험에도 그대로 씁니다. 선택 부록인 [원리 모형](../labs/offline.md)은 서버 없이 상태 전이를 손으로 검산할 때만 씁니다.
