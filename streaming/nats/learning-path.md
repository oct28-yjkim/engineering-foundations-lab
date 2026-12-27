# NATS — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 한 번 보낸 메시지가 왜 두 번 처리될까?

**Why did one message trigger two deliveries?**

**해설 / Reading**　입문 / Intro

소비자는 주문을 저장했지만 처리 확인 응답인 ACK가 도착하지 않았습니다. 서버가 보는 것은 확인되지 않은 메시지 한 건입니다. 시간이 지나면 같은 메시지를 다시 보낼 수 있습니다.

A consumer saves an order, but the acknowledgement never arrives. The server sees one unacknowledged message and may redeliver it.

재전달을 막으려고 저장 전에 확인하면 이번에는 저장 실패를 놓칠 수 있습니다. 주문 번호로 실제 저장 결과를 확인해야 두 상황이 구별됩니다.

Acknowledging before saving creates a different risk if the write fails. Check the order ID in the database to see what actually happened.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

응답 시점을 바꿔 재전달 횟수와 소비자 확인 위치를 비교한다.

Change the acknowledgement timing and inspect redelivery and the acknowledgement floor.

[과제 자료 / Exercise material](lessons/04-consumers-ack.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-message.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

NATS는 하나의 서버 프로세스 안에 **Core**(서브젝트로 바로 전달)와 **JetStream**(저장·재전달·복제) 두 층이 있습니다. 이 코스는 구성 요소 하나씩 깊게 파고드는 **기본 트랙**과, 그 위에서 가설·반례·소스를 다루는 **심화 트랙**으로 나뉩니다.

기본 트랙의 모든 강의는 같은 틀입니다([강의 표준](../../foundations/lesson-standard.md)).

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 정리 |
| 2 | 구조 | 물리 구조(어디서 실행·저장되나)와 논리 구조(무엇이 무엇과 관계있나) 그림 |
| 3 | 동작 흐름 | 요청 하나가 처리되는 순서(시퀀스·상태 그림) |
| 4 | 기능 한눈에 | 주요 기능과 명령·설정 키 |
| 5 | LAB | 복사해서 실행하는 bash 명령과 실제로 실행해 확인한 예상 결과 |
| 6 | 제약사항 | 기본값·한도와 그 이유, 대처 |
| 7 | 문제 해결 | 증상별로 먼저 볼 것 |
| - | 확인 문제 | 접어 둔 답과 함께 |

막히는 용어는 [쉬운 용어 사전](glossary.md)에서 찾습니다.

## 2. 준비

| 항목 | 내용 |
| --- | --- |
| 실행 환경 | Ubuntu·Amazon Linux(x86_64·arm64), Windows는 WSL2 Ubuntu. bash·python3(venv)·curl·jq |
| 자원 | 메모리 여유 300MB(클러스터 3노드 포함), 디스크 100MB |
| 비용 | 없음. 처음 한 번 공식 릴리스(약 7MB)와 nats-py를 내려받음 |
| 시작 | [00 강의 LAB 0-1](lessons/00-overview-first-message.md#lab-0-1-서버-띄우기) |

```bash
source streaming/nats/labs/env.sh
lab_up && nats_reset
```

## 3. 기본 트랙: 구성 요소별 딥다이브

| 강의 | 구성 요소 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-message.md) | 전체 구조 + 첫 메시지 | Core와 JetStream은 무엇이 다르고 메시지는 어디에 남나? | 서버 띄우기, 첫 Core·JetStream 메시지, 저장 디렉터리 | 2시간 |
| [01](lessons/01-architecture-subjects.md) | Core 서버·프로토콜·서브젝트 | 서버는 무엇을 기준으로 누구에게 메시지를 주나? | 텍스트 프로토콜 직접 말하기, 와일드카드 표, `/connz` | 3시간 |
| [02](lessons/02-delivery-clients.md) | 전달 패턴·클라이언트 | 팬아웃·큐 그룹·요청 응답은 무엇을 보장하지 않나? | 큐 그룹 분배, 시간 초과 뒤에도 처리된 요청, 느린 구독자, drain | 4시간 |
| [03](lessons/03-streams-publishing.md) | 스트림·발행 | 저장됐다는 것과 언제까지 남는지는 어떻게 다른가? | PubAck·중복 제거 창, 한도·버림 정책, 보존 정책 3종, 재시작 | 5시간 |
| [04](lessons/04-consumers-ack.md) | 소비자(consumer)·ACK | 어디까지 처리됐는지, 왜 다시 오는지 어떻게 읽나? | ack_floor, NAK·TERM, MaxDeliver advisory, 중복 처리와 in-progress | 5시간 |
| [05](lessons/05-raft-recovery.md) | 클러스터·Raft·복구 | 서버 셋 중 몇 대가 살아야 쓸 수 있고, 지운 것은 어떻게 되살리나? | 리더 장애·과반 상실, 재연결, 백업 복원 | 5시간 |
| [06](lessons/06-security-operations.md) | 보안·운영 | 같은 서버의 다른 팀 데이터를 어떻게 격리하나? | 계정·권한·export/import, 계정 한도, 모니터링 | 4시간 |
| [07](lessons/07-source-research.md) | KV·Object Store·소스 | 편의 API 밑의 스트림은 어떻게 생겼나? | CAS·watch·purge·TTL, 파일 조각, 소스 상수 찾기 | 4시간 |

강의 하나의 LAB은 10초~1분이면 끝납니다. 강의마다 `nats_reset`으로 빈 서버에서 시작하므로 순서를 건너뛰어도 됩니다(05강은 `cluster_up`).

## 4. 심화 트랙

기본 트랙을 마친 뒤 [심화 트랙](advanced/README.md)에서 모듈 NT01~NT14의 가설 반증 실험, 업무 원장 설계, 소스 추적, 2주 미니 연구를 합니다. 시간 계획은 [28주 커리큘럼](curriculum.md), 채점은 [평가 기준](assessment.md), 장애 진단 절차는 [운영 관측·트러블슈팅](operations.md)에 있습니다. [8주 전달·복구 캡스톤](../../capstones/nats-delivery-recovery.md)은 별도 선택 과정입니다.

## 5. 어디까지 제공되는가

| 제공 | 내용 |
| --- | --- |
| 실측 LAB | 강의 00~07의 모든 bash 블록을 `python3 scripts/lab_run.py streaming/nats`로 실행해 예상 출력과 비교(GitHub Actions에서도 실행) |
| 정확성 검사 | [native.md](labs/native.md) 검사 10개(`lab_check`) |
| 한계 | 한 컴퓨터 안 3노드는 실제 가용 영역·네트워크 분할·전원 장애를 재현하지 않음. TLS·JWT(운영자 모드)는 설명만 |

각 LAB마다 `입력 → 예상 → 실제 결과 → 이유 → 제약`을 짧게 남기면 심화 트랙의 증거 기록으로 이어집니다.
