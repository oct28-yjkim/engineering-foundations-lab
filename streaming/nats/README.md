# NATS: Zero to Hero → Messaging, JetStream & Recovery Engineering

[전체 지도](../../STUDY_GUIDE.md) › [이벤트 스트리밍](../README.md) › NATS

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

Core NATS와 JetStream을 **라우팅·전달 보장·저장·복제·업무 부작용의 서로 다른 경계**로 이해하는 코스입니다. 서버 바이너리를 내 컴퓨터에서 직접 띄우고(Docker·클라우드 계정 불필요), 서브젝트 매칭부터 3노드 Raft 장애·백업 복원·계정 격리·KV까지 복사해 실행하는 LAB으로 확인합니다.

기준은 **nats-server 2.15.0**, Python 클라이언트 **nats-py 2.16.0**입니다(2026-12-06 기준 최신 패치는 서버 2.15.3, 클라이언트 2.17.0. LAB은 SHA256으로 고정한 2.15.0으로 실측). [서버 릴리스](https://github.com/nats-io/nats-server/releases/tag/v2.15.0), [Python 클라이언트 릴리스](https://github.com/nats-io/nats.py/releases/tag/v2.16.0)

## 읽는 순서

**기본 트랙**: 구성 요소별 딥다이브 8강. 모든 강의가 [강의 표준](../../foundations/lesson-standard.md)의 여덟 칸(쉬운 말 → 구조(물리·논리 그림) → 동작 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)으로 되어 있습니다. [학습 순서](learning-path.md) · [쉬운 용어 사전](glossary.md)

| 강의 | 구성 요소 | 대표 LAB |
| --- | --- | --- |
| [00](lessons/00-overview-first-message.md) | 전체 구조 + 첫 메시지 | 서버 띄우기, Core vs JetStream 첫 메시지, 저장 디렉터리 보기 |
| [01](lessons/01-architecture-subjects.md) | Core 서버·프로토콜·서브젝트 | bash `/dev/tcp`로 프로토콜 직접 말하기, 와일드카드 매칭 표 |
| [02](lessons/02-delivery-clients.md) | 전달 패턴·클라이언트 | 팬아웃 vs 큐 그룹, no responders vs 시간 초과, 느린 구독자, drain |
| [03](lessons/03-streams-publishing.md) | 스트림·발행 | 블록 파일, 중복 제거 창, discard old·new, 보존 정책 세 가지, 재시작 |
| [04](lessons/04-consumers-ack.md) | 소비자(consumer)·ACK | ack_floor, NAK·TERM, AckWait·MaxDeliver·advisory, in-progress |
| [05](lessons/05-raft-recovery.md) | 클러스터·Raft·복구 | 3노드 클러스터, 리더 장애·과반 상실, 클라이언트 재연결, 백업 복원 |
| [06](lessons/06-security-operations.md) | 보안·운영 | 계정 격리·export/import, 권한 위반, 계정 JetStream 한도, 모니터링 |
| [07](lessons/07-source-research.md) | KV·Object Store·소스 읽기 | CAS·watch·purge·TTL, 파일 조각 저장, 소스에서 기본값 찾기 |

**LAB 환경:** 강의의 bash 블록은 리포지토리 루트에서 실행합니다. [labs/env.sh](labs/env.sh)를 불러오면 `lab_up`(바이너리·가상 환경 준비), `nats_reset`(빈 단일 서버), `cluster_up`(3노드), 이 코스용 CLI `nt`([labs/ntcli.py](labs/ntcli.py)), 모니터링 조회 `mon`이 생깁니다.

```bash
source streaming/nats/labs/env.sh
lab_up && nats_reset
nt server
```

강의 00~07의 블록을 차례로 실행하고 예상 출력과 비교하려면 공통 러너를 씁니다([LAB 표준](../../foundations/lab-standard.md)). 전체 실행은 약 3분 걸리고 끝나면 `lab_down`까지 합니다.

```bash
python3 scripts/lab_run.py streaming/nats              # 강의 00~07 전체 + lab_check
python3 scripts/lab_run.py streaming/nats --mode smoke # lab_up → lab_check → lab_down
```

**심화 트랙**: 모듈 NT01~NT14의 가설·반례·독립 검산 과제와 소스 추적. [심화 트랙 안내](advanced/README.md)

참고: [28주 심화 커리큘럼](curriculum.md) · [운영 관측·트러블슈팅](operations.md) · [환경·안전 경계](environment.md) · [고정 소스 지도](source-reading.md) · [평가 기준](assessment.md) · [실습 안내](labs/README.md) · [검증 기록](labs/validation.md)

## 제공 환경과 실행 범위

| 범위 | 제공 | 이 환경이 증명하지 않는 것 |
| --- | --- | --- |
| 단일 서버 | `nats_reset` + `nt`로 Core·JetStream·KV·Object Store 전체(강의 00~04·06·07) | 전원 차단 내구성, 운영 TLS |
| 3노드 클러스터 | `cluster_up`으로 한 컴퓨터 안 n1~n3(강의 05) | 실제 가용 영역 장애, 네트워크 분할 |
| 정확성 검사 | [native.md](labs/native.md)의 검사 10개(`lab_check`) | 장애 시나리오 |
| 원리 모형(선택) | [offline.md](labs/offline.md) CPU 모형 4개 | 실제 소켓·디스크·Raft |
| 심화 과제 | [advanced/](advanced/README.md)의 설계·실험 명세 | 실행하지 않은 과제의 결과 |

외부 브로커, 조직 자격 증명, 클라우드 자원에 자동 연결하지 않습니다. LAB 서버는 127.0.0.1에만 바인딩합니다.

## 가장 중요한 구별

Core NATS는 저장하지 않는 최대 한 번(at-most-once) 전달입니다. JetStream은 저장과 소비자 상태를 더해 최소 한 번(at-least-once)을 제공하지만, 발행자 중복 제거와 소비자 ACK가 외부 DB의 트랜잭션을 대신하지는 않습니다. 같은 업무가 다시 실행돼도 결과가 같은지는 업무 키·고유 제약·커밋 경계로 따로 보장해야 합니다([04강 LAB 4-7](lessons/04-consumers-ack.md#lab-4-7-재전달을-업무-중복으로-만들지-않기)). [Core NATS](https://docs.nats.io/learn/core-nats/), [JetStream](https://docs.nats.io/concepts/jetstream)

서브젝트는 Kafka 파티션이 아니고, 큐 그룹은 Kafka 소비자 그룹(consumer group)과 같은 오프셋·재조정(rebalance) 모델이 아닙니다. 비교는 [Kafka 코스](../kafka/README.md)와 같은 작업·실패 조건·관측 지점에서 합니다. 과거 **NATS Streaming(STAN)** 자료를 JetStream의 설정이나 내구성 근거로 쓰지 않습니다.
