# Sentry: Zero to Hero, 텔레메트리 계약에서 운영 증명까지

[전체 지도](../../STUDY_GUIDE.md) › [관측](../README.md) › Sentry

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

목표는 SDK를 설치하는 사람이 아니라 **어떤 신호가 어떤 경로에서 사라지거나 변형되었는지 설명하고, 오류 탐지·개인정보·비용·복구를 함께 설계하는 엔지니어**입니다. 14개 모듈, 명목상 28주·주 12시간입니다. 기간보다 가설, 반례, 원시 증거, 소스 추적, 복구 검증으로 진도를 결정합니다.

Sentry를 하나의 버전 번호로 고정하지 않습니다. SDK·runtime·bundler·OpenTelemetry 설정, Sentry/self-hosted·Relay·Snuba·Symbolicator, Kafka·ClickHouse·PostgreSQL 및 이미지 digest가 각각 다를 수 있습니다. 실험 시점의 버전과 기능 설정을 manifest에 기록하고 같은 revision의 구현을 읽습니다. SaaS의 배포 revision을 알 수 없다면 관측 날짜·SDK 버전·프로젝트 설정·API 응답 계약을 기록하고 서버 내부 구현은 확인 불가로 남깁니다. [소스 읽기와 버전 정책](source-reading.md)

## 기본 LAB 입구

**정상 기능 → 동작 원리 → 관측 → 제약 → 진단·복구** 순서로 시작합니다. 합성 요청·오류 하나가 SDK에서 화면까지 도착하는 정상 흐름을 먼저 확인하고 수집 누락과 실제 앱 결함을 나눕니다. [제품별 기본 LAB 카드](operations.md#basic-lab)에서 정상 결과·직접 볼 지표·자주 만나는 사건 2개·회복 검산과 환경 제공 범위를 확인합니다.

자체 데이터센터에서 서버·스위치·앱의 지표·로그·트레이스를 함께 감시하는 기반은 [온프레미스 모니터링](../onprem-monitoring/README.md)에 있습니다. 그 코스의 OTel trace_id를 Sentry 이벤트에 같이 남기면 오류 하나에서 인프라 지표·로그로 이어 갈 수 있습니다.

[공통 LAB 계약](../../foundations/lab-contract.md)을 적용하며 **28주 심화 과정을 먼저 마칠 필요는 없습니다.** 실행 환경이나 수동 준비가 필요한 단계는 준비/미실행으로 구분하고, 아래 심화 커리큘럼은 기본 LAB 이후 필요한 부분부터 확장합니다.

## 읽는 순서

1. 필요하면 [공통 기초](../../foundations/systems-foundations.md)에서 OS·확률·분산 시스템을 복습하고 [실험 방법](../../foundations/experiment-method.md)을 적용합니다. HTTP와 JavaScript/runtime의 비동기 실행은 별도로 보충할 선수 지식입니다.
2. [실제 운영 실습](operations.md)에서 오류율 분모·p95·ingestion outcomes의 baseline을 확보하고, [28주 커리큘럼](curriculum.md)과 [환경 준비](labs/local-lab.md)를 연결합니다.
3. [텔레메트리 계약과 의미](lessons/01-telemetry-contracts.md): S01–S02.
4. [SDK·Envelope·수집 제어](lessons/02-sdk-ingestion.md): S03–S04.
5. [그룹화·심볼리케이션·릴리스](lessons/03-grouping-releases.md): S05–S06.
6. [추적·비동기 문맥·샘플링](lessons/04-tracing-sampling.md): S07–S08.
7. [수집 파이프라인·저장 일관성](lessons/05-data-pipeline.md): S09–S10.
8. [개인정보·보안·운영·복구](lessons/06-operations-privacy.md): S11–S12.
9. [소스 연구·최소 캡스톤](lessons/07-research-capstone.md): S13–S14.
10. [소스 지도](source-reading.md)와 [평가·구술 리뷰](assessment.md)로 증거를 정리합니다.

28주 과정 뒤에는 [Supabase·Sentry 보안·관측 앱 캡스톤](../../capstones/secure-observable-app.md)으로 확장할 수 있습니다. 이는 별도 8주 통합 프로젝트이며 S14의 작은 단면과 구별합니다.

Kafka나 ClickHouse 전체 과정을 먼저 끝낼 필요는 없습니다. S09에서 필요한 partition·consumer offset·배치·컬럼 저장 개념부터 학습하고, 필요할 때 [Kafka 과정](../../streaming/kafka/README.md)과 [ClickHouse 과정](../../databases/clickhouse/README.md)을 참조합니다.

## 제공되는 것과 직접 구현할 것

| 표시 | 범위 | 제공 상태 |
| --- | --- | --- |
| `OPS-BASELINE` | 실제 project의 지표·event·trace·수집 상태 triage | [운영 runbook](operations.md) 제공; baseline·두 사건·회복 증거가 실무 gate |
| `OFFLINE` 선택 부록 | 합성 fixture, 계약 검토, 확률 계산 | [샘플링 oracle](labs/sampling-oracle.mjs)은 원리 보조 자료이며 운영 gate를 대체하지 않음 |
| `SDK-LAB` | 고정 버전 실제 SDK + 메모리 transport, scope·hook·Envelope 검사 | [입문 예제와 실행 순서](labs/sdk-walkthrough.md) 제공; loopback 수신기·전체 앱 계측은 확장 |
| `PROJECT-LAB` | 사용 권한이 있는 별도 시험 프로젝트의 그룹화·조회·알림 검증 | 계정·DSN·토큰·외부 송신·업로드 자동 설정 없음 |
| `SELF-HOST-DESIGN` | 격리 self-hosted의 파이프라인·장애·백업·업그레이드 | 설계와 검증 기준 제공; 전체 스택 Compose 및 HA 환경 미제공 |

SDK-LAB과 오프라인 계산은 저장소 루트에서 `python3 scripts/lab_run.py observability/sentry`로 한 번에 실행해 예상 출력과 비교합니다([LAB 표준](../../foundations/lab-standard.md)). Sentry 서버·DSN·계정은 쓰지 않습니다.

처음에는 제공 SDK 예제로 이벤트 처리 경계를 익히고, 실제 프로젝트의 읽기 전용 baseline으로 이어갑니다. 프로젝트가 없으면 SDK 관문까지만 완료로 기록하며 서버 수집·운영 관문은 미완료로 남깁니다. 실제 전송·실패 주입은 합성 데이터와 격리 대상·보존·비용·권한을 확인한 뒤 수동 수행합니다.

## 반드시 구별할 경계

- `event_id`, error event, issue, envelope, trace, span은 같은 단위가 아닙니다. issue 수로 오류 발생 횟수를 계산하지 않습니다.
- SDK capture 호출, transport 수락, Relay의 HTTP 응답, 저장, 검색 가능, issue 갱신, 알림 전달은 별도 상태입니다.
- 에러, trace/span, 로그, Replay, application metric은 서로 다른 필터·샘플링·개인정보 경로를 가질 수 있습니다.
- client-side head sampling으로 보내지 않은 데이터는 서버에서 복원할 수 없습니다. 저장된 trace만으로 모집단 SLO를 계산하려면 포함 확률과 결측 가정을 먼저 검증해야 합니다.
- `beforeSend` 하나로 모든 첨부파일·프로파일·Replay·로그의 비밀정보가 제거된다고 가정하지 않습니다.
- self-hosted는 SaaS 기능·규모·지원·보안 운영이 동일하다는 뜻이 아닙니다. 공식 배포의 기능 차이와 선택한 revision을 확인합니다.
- 일부 설정을 내보내는 JSON 백업은 전체 이력·파일·분산 저장소의 복구 증거가 아닙니다.

각 모듈의 수량·시간 목표는 학습용 입력 또는 검증 기준이며, 실제 시스템에서 측정한 성능이나 보장 수치가 아닙니다. 설계만 한 과제는 실행 미검증으로 표시합니다. [공식 self-hosted 안내](https://develop.sentry.dev/self-hosted/)
