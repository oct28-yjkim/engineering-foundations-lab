# Amplitude 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md) · [용어 표준](../../foundations/terminology.md)

강의에서 처음 정의한 용어를 주제별로 모았습니다. 첫 칸은 본문에서 쓰는 한글 표기이고, API·설정 이름은 원문 그대로 둡니다.

## 기본

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 이벤트 | event | `event_type` + 시각 + 누가 + 속성. 일기 한 줄 | [00](lessons/00-overview-first-event.md) |
| 이벤트 속성 | event property | 그 이벤트 순간의 값(`price`) | [00](lessons/00-overview-first-event.md), [01](lessons/01-event-contracts.md) |
| 사용자 속성 | user property | 사용자에게 붙는 값(`plan`). 이후 이벤트에만 적용 | [01](lessons/01-event-contracts.md) |
| SDK | SDK | 앱 안에서 이벤트를 모아 HTTP로 보내는 라이브러리 | [00](lessons/00-overview-first-event.md) |
| 프로젝트 | project | 이벤트가 들어가는 Amplitude 단위. API 키로 구분 | [00](lessons/00-overview-first-event.md) |
| 리전 | region | US(`api2.amplitude.com`)·EU(`api.eu.amplitude.com`) | [00](lessons/00-overview-first-event.md) |
| 기록 서버 | capture server | 이 코스 LAB의 `capture_server.py`. 요청을 저장만 함 | [00](lessons/00-overview-first-event.md) |

## 이벤트 계약

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 이벤트 계약 | event contract | 호출 시점·이름·필수 속성·타입·소비 차트를 적은 약속 | [01](lessons/01-event-contracts.md) |
| 트래킹 플랜 | tracking plan | 프로젝트의 이벤트 계약 목록(Amplitude Data) | [01](lessons/01-event-contracts.md) |
| `insert_id` | insert ID | 같은 이벤트를 다시 보내도 한 번만 남기는 고유 ID(7일) | [01](lessons/01-event-contracts.md), [02](lessons/02-sdk-delivery.md) |
| `$identify` | identify event | 사용자 속성만 바꾸는 특수 이벤트(`$set`) | [01](lessons/01-event-contracts.md) |
| 소스 | source | 웹·모바일·서버처럼 이벤트를 보내는 곳 | [01](lessons/01-event-contracts.md) |

## SDK 전송

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 타임라인·플러그인 | timeline, plugin | `track()` 이벤트가 지나가는 before → enrichment → destination 단계 | [02](lessons/02-sdk-delivery.md) |
| 큐 | queue | 보내기 전 이벤트를 모아 둔 목록 | [02](lessons/02-sdk-delivery.md) |
| 배치 | batch | 요청 하나에 담는 이벤트 묶음(`flushQueueSize`, 기본 30) | [02](lessons/02-sdk-delivery.md) |
| 플러시 | flush | 기다리지 않고 큐를 지금 보내기 | [02](lessons/02-sdk-delivery.md) |
| 재시도 | retry | 실패한 배치를 같은 `insert_id`로 다시 보내기(기본 시도 5회) | [02](lessons/02-sdk-delivery.md) |
| 결과 코드 | result code | `track().promise`의 `code`. 200·0·400·413·500 | [02](lessons/02-sdk-delivery.md) |

## 사용자 식별

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 디바이스 ID | device ID | 이 브라우저·기기의 ID. 웹 기본은 UUID | [03](lessons/03-identity-sessions.md) |
| 사용자 ID | user ID | 로그인한 사람의 안정적인 내부 ID | [03](lessons/03-identity-sessions.md) |
| Amplitude ID | Amplitude ID | 서버가 배정하는 분석상 한 사람. 사용자 ID 우선 | [03](lessons/03-identity-sessions.md) |
| 병합 | merge | 익명으로 쓰던 기기의 이벤트를 로그인한 사용자로 합침 | [03](lessons/03-identity-sessions.md) |
| `reset()` | reset | 사용자 ID 해제 + 새 디바이스 ID. 로그아웃에 사용 | [03](lessons/03-identity-sessions.md) |
| 세션 | session | 한 번 방문. 웹 기본 30분 비활동이면 끊김 | [03](lessons/03-identity-sessions.md) |

## 분석 정의

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 총수 | event totals | 이벤트 건수 | [04](lessons/04-analysis-semantics.md) |
| 고유 사용자 | uniques | 이벤트를 한 Amplitude ID 수. 합칠 때 합집합 | [04](lessons/04-analysis-semantics.md) |
| 퍼널 | funnel | 단계별로 다음 단계까지 간 사람의 집합 | [04](lessons/04-analysis-semantics.md) |
| 전환 창 | conversion window | 1단계부터 마지막 단계까지 허용하는 시간 | [04](lessons/04-analysis-semantics.md) |
| 리텐션 | retention | Day 0 코호트 중 N일째 돌아온 비율 | [04](lessons/04-analysis-semantics.md) |
| 코호트 | cohort | 조건으로 고른 사용자 집합 | [04](lessons/04-analysis-semantics.md) |
| 정답 집합 | oracle | 작은 입력에서 손으로 구한 기대 결과 | [04](lessons/04-analysis-semantics.md), [07](lessons/07-research-capstone.md) |

## 품질과 동의

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 품질 원장 | quality ledger | 앱 호출·건너뜀·전송·수락·거부 단계별 건수 | [05](lessons/05-quality-governance.md) |
| Observe | Observe | 들어온 이벤트를 트래킹 플랜과 비교하는 화면 | [05](lessons/05-quality-governance.md) |
| 스키마 설정 | schema settings | 플랜 밖 데이터를 표시(Mark)할지 막을지(Block) | [01](lessons/01-event-contracts.md), [05](lessons/05-quality-governance.md) |
| opt-out | opt-out | 새 이벤트를 SDK가 버리는 상태(code 0) | [05](lessons/05-quality-governance.md) |
| 동의 관리 도구 | consent management platform (CMP) | 사용자의 동의 상태를 정해 앱에 알려 주는 도구 | [05](lessons/05-quality-governance.md) |

## 백필과 한도

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 백필 | backfill | 과거 이벤트를 나중에 보내기. 취소 불가 | [06](lessons/06-backfill-operations.md) |
| Batch API | Batch Event Upload API | `POST /batch`. 요청 20MB·2,000건 | [06](lessons/06-backfill-operations.md) |
| HTTP V2 | HTTP V2 API | `POST /2/httpapi`. 1MB, 사용자·디바이스당 초당 30건 | [02](lessons/02-sdk-delivery.md), [06](lessons/06-backfill-operations.md) |
| 파티션 | partition | 겹치지 않게 나눈 백필 작업 단위 | [06](lessons/06-backfill-operations.md) |
| 미확정 | unknown | 보냈지만 응답을 못 받은 상태 | [06](lessons/06-backfill-operations.md) |

## 운영과 진단

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 관측 지점 | observation point | 단계별로 숫자를 보는 곳(앱 로그·Network·Ingestion Debugger·User Lookup·차트) | [07](lessons/07-research-capstone.md) |
| Ingestion Debugger | Ingestion Debugger | 프로젝트가 받은 요청·오류를 보는 화면 | [07](lessons/07-research-capstone.md) |
| User Lookup | User Lookup | 사용자 한 명의 이벤트를 시간순으로 보는 화면 | [03](lessons/03-identity-sessions.md), [07](lessons/07-research-capstone.md) |
| 기준선 | baseline | 정상일 때 같은 입력의 결과 | [07](lessons/07-research-capstone.md) |
