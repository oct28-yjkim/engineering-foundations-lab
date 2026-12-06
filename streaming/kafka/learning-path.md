# Apache Kafka — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

Kafka는 생산자(producer), broker, 소비자(consumer), controller가 각자 맡은 일을 하며 협력하는 시스템입니다. 그래서 이 코스는 **구성 요소 하나씩 깊게 파고드는 기본 트랙**과, 그 위에서 프로토콜·Streams·Connect·소스 코드를 다루는 **심화 트랙**으로 나뉩니다.

기본 트랙의 모든 강의는 같은 틀로 되어 있습니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 정리 |
| 2 | 구조 | 구성 요소와 저장소, 서로의 연결 (다이어그램) |
| 3 | 동작 흐름 | 요청 하나가 실제로 처리되는 순서 (시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 주요 기능과 설정·명령 |
| 5 | LAB | 복사해서 실행하는 bash 명령, 실제로 실행해 확인한 예상 결과, 정리 명령 |
| 6 | 제약사항 | 무엇이 안 되고, 그때 무슨 일이 생기고, 어떻게 대비하나 |
| 7 | 문제 해결 | 증상별로 먼저 볼 것 |
| - | 확인 문제 | 접어 둔 답과 함께 |

막히는 용어는 [쉬운 용어 사전](glossary.md)에서 찾습니다.

## 2. 준비

| 항목 | 내용 |
| --- | --- |
| 실행 환경 | Docker Compose v2가 되는 Ubuntu·Amazon Linux·macOS, Windows는 WSL2 Ubuntu |
| 자원 | 여유 메모리 4GiB, 디스크 3GiB (broker 컨테이너 3개, 각 메모리 상한 1GiB) |
| 클러스터 | [compose.cluster.yaml](compose.cluster.yaml): Kafka 4.3.1 KRaft 3노드 (broker+controller 겸용), 복제 계수 3, min ISR 2 |
| 시작 | [00 강의 LAB 0-1](lessons/00-overview-first-message.md)에서 띄우는 방법과 셸 설정 세 줄을 익힘 |

00~05는 `kafka-1` 컨테이너 셸 안에서, 노드를 멈추는 06~07은 호스트 터미널에서 실행합니다.

## 3. 기본 트랙: 구성 요소별 딥다이브

| 강의 | 구성 요소 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-message.md) | 전체 구조 + 첫 메시지 | 메시지 하나가 어떤 구성 요소를 거쳐 저장되고 읽히나? | 3노드 클러스터 띄우기, 첫 produce/consume | 3시간 |
| [01](lessons/01-topic-partition-log.md) | Topic·Partition·로그 | 레코드는 디스크에 어떤 파일로 쌓이고 언제 지워지나? | key → 파티션, segment·index 파일, 보존·compaction | 5시간 |
| [02](lessons/02-producer.md) | 생산자 | 어느 파티션으로, 얼마나 모아서, 몇 곳에 저장되면 성공인가? | acks 비교, batch·linger, 멱등성, 압축 | 5시간 |
| [03](lessons/03-replication-isr.md) | 복제·ISR | broker가 죽어도 데이터가 남는 이유는? | broker 멈추기, min ISR 거절, 리더 되돌리기 | 5시간 |
| [04](lessons/04-consumer-group.md) | 소비자 그룹 | 여럿이 나눠 읽고, 어디까지 읽었는지 어떻게 기억하나? | 재조정(rebalance) 관찰, lag, 책갈피 되돌리기, share group | 5시간 |
| [05](lessons/05-transactions.md) | 트랜잭션 | "전부 반영 또는 전부 취소"는 어떻게 구현되나? | 트랜잭션 중 생산자 죽이기, fencing, commit/abort 표시 | 4시간 |
| [06](lessons/06-kraft-controller.md) | KRaft controller | 클러스터 메타데이터는 누가 어떻게 지키나? | 메타데이터 로그 읽기, controller 장애, 과반수 상실 | 4시간 |
| [07](lessons/07-operations.md) | 운영·장애 훈련 | 지금 건강한지 어떻게 판단하고, 자주 하는 작업은 어떻게 하나? | 건강 점검, lag 진단, 순차 재시작, 파티션 이동 | 5시간 |

00을 먼저 하고 01~05는 순서대로 진행합니다(앞 강의 개념을 이어 씀). 06, 07은 마지막에 합니다.

## 4. 심화 트랙

기본 트랙을 마친 뒤 필요한 주제를 고릅니다. 프로토콜 세부, Java 클라이언트 구현 과제, Streams·Connect·CDC, 소스 코드 추적을 다룹니다. [심화 트랙 안내](advanced/README.md)

## 5. 참고 문서

[운영 관측·진단 기준](operations.md) · [평가·완료 기준](assessment.md) · [소스 읽기](source-reading.md) · [단일 노드 smoke 실습](labs/local-lab.md) · [전체 모듈 계획](curriculum.md)
