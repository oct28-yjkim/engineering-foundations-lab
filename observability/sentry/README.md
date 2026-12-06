# Sentry: 오류 하나가 화면에 뜨기까지, SDK부터 self-hosted 파이프라인까지

[전체 지도](../../STUDY_GUIDE.md) › [관측](../README.md) › Sentry

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 강의 순서·준비물·LAB 범위를 한 장에 정리했습니다.

Sentry는 앱 안의 SDK가 오류·트레이스·로그를 모아 보내고, 서버가 이를 이슈로 묶어 보여 주는 관측 도구입니다. 이 코스의 목표는 SDK를 설치하는 데서 멈추지 않고, **신호 하나가 SDK → Relay → Kafka → 소비자(consumer) → 저장소를 지나며 어디서 바뀌고, 어디서 버려지고, 어디서 조용히 사라지는지 설명하고 직접 확인하는 것**입니다.

기준 버전은 **`@sentry/node` 11.23.0**(Node.js 20.19 이상)과 **getsentry/self-hosted 26.11.0**입니다. 11.x는 스팬 스트리밍이 기본(`traceLifecycle: 'stream'`)이라 10.x 이전 예제의 트랜잭션 중심 설명과 다릅니다. 버전은 [labs/lab.yaml](labs/lab.yaml)에 고정합니다.

## 기본 트랙: 구성 요소별 딥다이브

모든 강의는 [강의 표준](../../foundations/lesson-standard.md)의 여덟 칸(쉬운 말 → 구조(물리·논리 그림) → 동작 흐름 → 기능 → LAB → 제약사항 → 문제 해결 → 확인 문제)을 따릅니다. LAB은 Sentry 계정 없이 메모리 트랜스포트와 127.0.0.1 가짜 Relay로 실행하며, 예상 출력은 실제 실행 결과입니다. [학습 순서](learning-path.md) · [용어 사전](glossary.md)

| 강의 | 구성 요소 | 대표 LAB |
| --- | --- | --- |
| [00](lessons/00-overview-first-event.md) | 전체 구조 + 첫 이벤트 | 메모리 트랜스포트, 가짜 Relay로 HTTP 요청 받기, DSN 분해 |
| [01](lessons/01-data-model.md) | 데이터 모델(이벤트·이슈·세션·스팬·로그·메트릭) | 엔벌로프 항목 세기, 세션 `errors`=1, `trace_id` 연결 |
| [02](lessons/02-sdk-pipeline.md) | SDK 내부(스코프·처리 순서·직렬화) | 요청 간 사용자 섞임 재현과 수리, 엔벌로프 바이트 길이 |
| [03](lessons/03-transport-rate-limits.md) | 전송·속도 제한·클라이언트 리포트 | 429·200+헤더·503 비교, `sampleRate`, flush 시간 초과 |
| [04](lessons/04-grouping-sourcemaps-releases.md) | 그룹화·소스 맵·릴리스 | 핑거프린트, esbuild 축소 코드 → 원본 줄, 틀린 맵 탐지 |
| [05](lessons/05-tracing-sampling.md) | 트레이싱·샘플링 | 스팬 트리, 트레이스 이어받기, 샘플러·`ignoreSpans`, 가중 계산 |
| [06](lessons/06-ingestion-pipeline.md) | 서버 파이프라인(self-hosted) | 26.11.0 구성 파일 분석, 소비자 정지 시 손실 계산 |
| [07](lessons/07-operations-privacy.md) | 운영·개인정보·복구 | 신호별 개인정보 누출 검사, 숨은 손실 찾기 |

## 심화 트랙과 운영

기본 트랙을 마친 뒤 필요한 부분부터 확장합니다.

- [심화 트랙 S01~S14](advanced/README.md): 텔레메트리 계약, 엔벌로프 파서, 가짜 시계 속도 제한 행렬, 그룹화 혼동표, 분산 트레이스 DAG 검증, 장애 행렬, 복구 리허설, 소스 연구. 원래 28주 과정의 연구형 과제입니다. [28주 커리큘럼](curriculum.md)
- [운영 실습](operations.md): 실제 프로젝트에서 오류율 분모·수집 상태를 보고 앱 장애와 수집 누락을 가르는 방법.
- [소스 읽기](source-reading.md) · [평가와 구술 리뷰](assessment.md)
- 확장 프로젝트: [Supabase·Sentry 보안·관측 앱 캡스톤](../../capstones/secure-observable-app.md)
- 인프라 관측과 잇기: 자체 데이터센터의 서버·스위치·앱 지표·로그·트레이스는 [온프레미스 모니터링](../onprem-monitoring/README.md)에서 다룹니다. 그 코스의 OTel `trace_id`를 Sentry 이벤트에 같이 남기면 오류 하나에서 인프라 지표·로그로 이어 갈 수 있습니다.

## LAB 범위

| 범위 | 이 코스에서 실행 | 준비물 |
| --- | --- | --- |
| SDK 동작(스코프·훅·엔벌로프·속도 제한·샘플링·소스 맵) | 강의 00~05·07 LAB, `lab_run`으로 자동 검증 | Node.js 20.19+, npm(약 30MB 다운로드) |
| self-hosted 구성 분석 | 06강 LAB(26.11.0 태그를 `git clone`해 파일만 읽음) | git, 약 2.3MB |
| 실제 서버 수집·그룹화·알림 | 실행하지 않음. [운영 실습](operations.md)·[실습 준비](labs/local-lab.md)의 절차로 직접 | 시험용 Sentry 프로젝트(SaaS 무료 플랜 또는 self-hosted) |
| self-hosted 설치·장애·복구 | 실행하지 않음. 06·07강의 설계 기준과 심화 S09~S12 | 4코어·Docker 메모리 14,000MB 이상 호스트 |

저장소 루트에서 `python3 scripts/lab_run.py observability/sentry`를 실행하면 모든 강의의 LAB 블록을 순서대로 실행하고 예상 출력과 비교합니다([LAB 표준](../../foundations/lab-standard.md)). 비용은 0원입니다. 실제 Sentry로 확장할 때 SaaS는 무료 플랜 한도 안에서 시험 프로젝트를 쓰고, self-hosted를 클라우드 VM에 띄우면 4vCPU·16GiB급 인스턴스 요금이 듭니다(예: AWS `m6i.xlarge` 미국 동부 온디맨드 시간당 약 0.19달러, 하루 약 4.6달러. 리전·시점마다 다르므로 [AWS 요금 페이지](https://aws.amazon.com/ec2/pricing/on-demand/)에서 확인).

## 반드시 구별할 경계

- `event_id`, 오류 이벤트, 이슈, 엔벌로프, 트레이스, 스팬, 세션은 같은 단위가 아닙니다. 이슈 수로 오류 횟수를 세지 않습니다([01강](lessons/01-data-model.md)).
- SDK capture, 트랜스포트 수락, Relay 200, Kafka 기록, 저장, 검색 가능, 이슈 갱신, 알림은 각각 다른 상태입니다([00강](lessons/00-overview-first-event.md), [06강](lessons/06-ingestion-pipeline.md)).
- SDK가 버린 것은 클라이언트 리포트에 개수가 남지만, 5xx 유실과 서버 소비자 손실은 Sentry 안에서 보이지 않습니다([03강](lessons/03-transport-rate-limits.md), [07강](lessons/07-operations-privacy.md)).
- 헤드 샘플링으로 보내지 않은 데이터는 서버에서 되살릴 수 없습니다([05강](lessons/05-tracing-sampling.md)).
- `beforeSend` 하나로 로그·스팬·메트릭·첨부의 개인정보까지 지워지지 않습니다([07강](lessons/07-operations-privacy.md)).
- self-hosted는 단일 호스트 구성이며 SaaS와 기능·규모·운영 보장이 같지 않습니다. 설정 JSON 내보내기는 전체 백업이 아닙니다([공식 self-hosted 안내](https://develop.sentry.dev/self-hosted/)).
