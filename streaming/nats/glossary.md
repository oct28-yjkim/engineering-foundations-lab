# NATS 용어 사전 — 쉬운 말로

[전체 지도](../../STUDY_GUIDE.md) › [이벤트 스트리밍](../README.md) › [NATS](README.md) › 용어 사전

강의를 읽다 막히는 용어를 여기서 찾습니다. 첫 칸은 [용어 표준](../../foundations/terminology.md)의 한글 표기, "쉬운 말" 칸은 감을 잡기 위한 설명이고, 정확한 동작은 오른쪽 강의의 LAB으로 확인합니다.

## 서버와 Core NATS

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 서버 | nats-server | 연결을 받고 메시지를 서브젝트로 배달하는 프로세스. 기본 포트 4222 | [00](lessons/00-overview-first-message.md) |
| Core NATS | Core NATS | 저장하지 않고 지금 구독 중인 곳에만 전달하는 기본 층. 최대 한 번 | [00](lessons/00-overview-first-message.md) |
| JetStream | JetStream | 같은 서버 안의 저장·재전달 층. `-js`로 켬 | [00](lessons/00-overview-first-message.md) |
| 서브젝트 | subject | 점으로 나눈 메시지 주소. 대소문자 구분 | [01](lessons/01-architecture-subjects.md) |
| 토큰 | token | 서브젝트를 점으로 나눈 한 조각 | [01](lessons/01-architecture-subjects.md) |
| 와일드카드 | wildcard | 구독에만 쓰는 `*`(토큰 하나)와 `>`(끝의 토큰 하나 이상) | [01](lessons/01-architecture-subjects.md) |
| sublist | sublist | 서버 메모리의 서브젝트 트리. 계정마다 하나 | [01](lessons/01-architecture-subjects.md) |
| 발행 · 구독 | publish · subscribe | 서브젝트로 보내기 · 서브젝트를 받겠다고 등록하기 | [00](lessons/00-overview-first-message.md) |
| flush | flush | `PING`을 보내 `PONG`을 기다림. 서버가 앞 명령을 처리했다는 확인일 뿐 상대 처리 완료가 아님 | [01](lessons/01-architecture-subjects.md) |
| max_payload | max_payload | 메시지 하나의 최대 크기. 기본 1MiB | [01](lessons/01-architecture-subjects.md) |
| 헤더 | header | 본문과 별도의 키-값(`HPUB`/`HMSG`) | [01](lessons/01-architecture-subjects.md) |
| 팬아웃 | fan-out | 맞는 구독마다 메시지를 복사해 보냄 | [02](lessons/02-delivery-clients.md) |
| 큐 그룹 | queue group | 같은 그룹 이름의 구독자 중 한 명에게만 전달 | [02](lessons/02-delivery-clients.md) |
| 요청·응답 | request-reply | 응답 주소(inbox)를 붙여 묻고 응답 하나를 기다림 | [02](lessons/02-delivery-clients.md) |
| inbox | inbox | 클라이언트 전용 회신 서브젝트(`_INBOX.…`) | [02](lessons/02-delivery-clients.md) |
| no responders | no responders | 요청·JetStream 발행 서브젝트를 받을 구독이 없을 때 서버가 즉시 보내는 503 | [02](lessons/02-delivery-clients.md) |
| 느린 구독자 | slow consumer | 받는 속도를 처리가 못 따라가 대기열이 넘친 구독자. 클라이언트에서 버리거나 서버가 연결을 끊음 | [02](lessons/02-delivery-clients.md) |
| 대기열 한도 | pending limit | 클라이언트가 처리 전 메시지를 쌓아 두는 상한 | [02](lessons/02-delivery-clients.md) |
| drain | drain | 새 메시지를 막고 받은 것은 처리한 뒤 닫기 | [02](lessons/02-delivery-clients.md) |
| 재연결 | reconnect | 끊기면 서버 목록을 돌며 다시 접속하고 구독을 다시 등록 | [02](lessons/02-delivery-clients.md), [05](lessons/05-raft-recovery.md) |

## 스트림과 발행

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 스트림 | stream | 정해진 서브젝트 메시지를 순번과 함께 저장하는 JetStream 객체 | [03](lessons/03-streams-publishing.md) |
| 순번 | sequence | 스트림에 저장될 때 1부터 붙는 번호 | [03](lessons/03-streams-publishing.md) |
| PubAck | PubAck | JetStream 발행에 대한 저장 확인 `{stream, seq, duplicate}` | [03](lessons/03-streams-publishing.md) |
| 메시지 ID | Nats-Msg-Id | 중복 제거에 쓰는 발행자 지정 ID 헤더 | [03](lessons/03-streams-publishing.md) |
| 중복 제거 창 | duplicate window | 메시지 ID를 기억하는 시간. 기본 2분 | [03](lessons/03-streams-publishing.md) |
| 보존 정책 | retention | limits · interest · workqueue. 메시지를 언제 지우는지 정함 | [03](lessons/03-streams-publishing.md) |
| 버림 정책 | discard | 한도에 닿았을 때 오래된 것 삭제(old) 또는 새것 거부(new) | [03](lessons/03-streams-publishing.md) |
| 서브젝트별 한도 | max_msgs_per_subject | 서브젝트마다 최근 N개만 남김. KV history의 바탕 | [03](lessons/03-streams-publishing.md) |
| 블록 파일 | block file | 메시지를 붙여 쓰는 스트림 저장 파일(`msgs/1.blk`) | [03](lessons/03-streams-publishing.md) |
| 동기화 주기 | sync_interval | 블록 파일 fsync 주기. 기본 2분 | [03](lessons/03-streams-publishing.md) |
| purge | purge | 스트림 설정은 두고 메시지만 지움 | [03](lessons/03-streams-publishing.md) |

## 소비자와 ACK

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 소비자 | consumer | 스트림을 어디까지 전달·확인했는지 서버가 기억하는 상태 | [04](lessons/04-consumers-ack.md) |
| durable | durable | 이름이 있어 클라이언트가 끊겨도 남는 소비자 | [04](lessons/04-consumers-ack.md) |
| pull · push | pull · push | 클라이언트가 요청해 가져옴 · 서버가 서브젝트로 계속 보냄 | [04](lessons/04-consumers-ack.md) |
| ACK | ack | 처리 완료 응답. NAK(다시), TERM(포기), in-progress(타이머 연장)도 있음 | [04](lessons/04-consumers-ack.md) |
| ack_floor | ack floor | 이 순번까지 빈틈없이 확인됨 | [04](lessons/04-consumers-ack.md) |
| 미확인 | ack pending | 전달했지만 ACK가 안 온 메시지 | [04](lessons/04-consumers-ack.md) |
| AckWait | AckWait | ACK를 기다리는 시간. 기본 30초 | [04](lessons/04-consumers-ack.md) |
| MaxDeliver | MaxDeliver | 최대 전달 횟수. 기본 무제한 | [04](lessons/04-consumers-ack.md) |
| BackOff | BackOff | 시간 초과 재전달 간격을 점점 늘리는 목록 | [04](lessons/04-consumers-ack.md) |
| advisory | advisory | `$JS.EVENT.ADVISORY.*`로 서버가 보내는 이벤트 | [04](lessons/04-consumers-ack.md) |
| 최소 한 번 | at-least-once | 잃지 않지만 중복될 수 있는 전달. 업무 키로 멱등 처리 | [04](lessons/04-consumers-ack.md) |

## 클러스터와 복구

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 클러스터 | cluster | 라우트로 연결된 서버 묶음 | [05](lessons/05-raft-recovery.md) |
| 라우트 | route | 클러스터 서버끼리의 연결(기본 6222). 피어마다 pool 3개 + `$SYS` 1개 | [05](lessons/05-raft-recovery.md) |
| Raft | Raft | 리더가 기록하고 과반이 받아 적으면 확정하는 합의 알고리즘 | [05](lessons/05-raft-recovery.md) |
| 메타 그룹 | meta group | 클러스터 전체 스트림·소비자 배치를 정하는 Raft 그룹 | [05](lessons/05-raft-recovery.md) |
| 복제본 | replica | 스트림 사본. 복제본 수 R1·R3·R5 | [05](lessons/05-raft-recovery.md) |
| 쿼럼 | quorum | 과반. R3이면 2 | [05](lessons/05-raft-recovery.md) |
| 리더 · 팔로워 | leader · follower | 쓰기를 받는 복제본 · 받아 적는 복제본 | [05](lessons/05-raft-recovery.md) |
| stepdown | stepdown | 리더가 스스로 물러나 다른 복제본에 넘김 | [05](lessons/05-raft-recovery.md) |
| 스냅샷 | snapshot | 스트림 메시지와 소비자 상태를 떠 둔 백업 파일 | [05](lessons/05-raft-recovery.md) |

## 보안·운영

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 계정 | account | 서브젝트 공간이 분리된 단위. 테넌트 격리의 기본 | [06](lessons/06-security-operations.md) |
| 권한 | permissions | 사용자별 발행·구독 서브젝트 allow·deny | [06](lessons/06-security-operations.md) |
| export · import | export · import | 계정 경계를 넘는 유일한 통로 | [06](lessons/06-security-operations.md) |
| 시스템 계정 | system account ($SYS) | 서버 내부 이벤트·관리용 계정 | [06](lessons/06-security-operations.md) |
| NKey · JWT | NKey · JWT | Ed25519 키 서명 인증 · 운영자가 서명한 계정·사용자 증명서 | [06](lessons/06-security-operations.md) |
| 모니터링 엔드포인트 | monitoring endpoint | 8222 포트의 `/varz` `/connz` `/jsz` `/healthz` 등 | [06](lessons/06-security-operations.md) |

## KV·Object Store

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 버킷 | bucket | KV·Object Store의 이름. 실제로는 스트림 `KV_<이름>`·`OBJ_<이름>` | [07](lessons/07-source-research.md) |
| revision | revision | KV 값의 버전. 버킷 스트림의 순번 | [07](lessons/07-source-research.md) |
| 비교 후 쓰기 | compare-and-set (CAS) | 기대 revision이 맞을 때만 쓰기 | [07](lessons/07-source-research.md) |
| 삭제 표식 | delete marker | 삭제를 나타내는 메시지. 이전 값은 history에 남음 | [07](lessons/07-source-research.md) |
| watch | watch | 키 변화를 실시간으로 받는 순서 보장 소비자 | [07](lessons/07-source-research.md) |
| TTL | TTL | 버킷 값의 유효 기간(스트림 `max_age`) | [07](lessons/07-source-research.md) |
| 조각 | chunk | Object Store가 파일을 나눈 메시지. 기본 128KiB | [07](lessons/07-source-research.md) |
| 다이제스트 | digest | 파일 전체의 SHA-256 | [07](lessons/07-source-research.md) |
