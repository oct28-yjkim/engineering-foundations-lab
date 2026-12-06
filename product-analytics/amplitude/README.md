# Amplitude — 클릭 한 번이 차트의 숫자가 되기까지

[전체 지도](../../STUDY_GUIDE.md) › [제품 분석](../README.md) › Amplitude

> **처음이면 [학습 순서](learning-path.md)부터** 읽고 [00 강의](lessons/00-overview-first-event.md)의 LAB으로 첫 이벤트를 보냅니다.

Amplitude는 앱이 보낸 이벤트를 사용자별로 묶어 퍼널·리텐션을 계산하는 **제품 분석 SaaS**입니다. 이 코스는 **앱 호출 → SDK 큐·전송 → 수집 → 사용자 식별 → 차트 정의**의 각 단계에서 숫자가 어떻게 바뀌고 어디서 틀어지는지를, 실제 Browser SDK를 로컬에서 돌려 확인합니다. 서버 모니터링(관측)과 달리 "사용자가 기대한 행동을 했는가"를 셉니다.

## 강의

| 강의 | 다루는 것 | 대표 LAB |
| --- | --- | --- |
| [00 한눈에](lessons/00-overview-first-event.md) | 전체 구조, 첫 이벤트 3개 | 이벤트 3개가 요청 1개로 나가는 것 확인 |
| [01 이벤트 계약](lessons/01-event-contracts.md) | 이름·속성·타입·사용자 속성 시점 | 트래킹 플랜으로 이름·타입 위반 찾기 |
| [02 SDK 전송](lessons/02-sdk-delivery.md) | 큐·배치·플러시·재시도, 응답 코드별 반응 | 500·429·413·400에서 SDK 동작 비교 |
| [03 사용자 식별·세션](lessons/03-identity-sessions.md) | 디바이스 ID·사용자 ID·Amplitude ID, 로그아웃, 세션 | `setUserId(undefined)` vs `reset()` |
| [04 분석 정의](lessons/04-analysis-semantics.md) | 총수·고유·퍼널·리텐션, 순서·창·시간대 | 같은 데이터로 전환율 25% → 0% |
| [05 품질·동의](lessons/05-quality-governance.md) | 품질 원장, opt-out, 금지 속성 | 철회 직전 큐 이벤트가 나가는 것 확인 |
| [06 백필·한도 운영](lessons/06-backfill-operations.md) | Batch API, 429, 재개, 새 사용자 날짜 | 새 `insert_id` 재전송이 두 배가 되는 것 |
| [07 운영·장애 훈련](lessons/07-research-capstone.md) | 진단 순서, 사건 3개, SDK 소스 읽기 | 중복 계측·전송 실패·정의 차이 |

[용어 사전](glossary.md)

## LAB 구성

| 구성 | 하는 일 | 필요한 것 |
| --- | --- | --- |
| [env.sh](labs/env.sh) | `lab_up`·`lab_down`·`lab_check`, `amp_sdk`·`amp_mode`·`amp` | bash, python3, curl, Chrome |
| [sdk/harness.mjs](labs/sdk/harness.mjs) | 실제 `@amplitude/analytics-browser` 2.47.2를 헤드리스 Chrome에서 실행 | 패키지는 `lab_up`이 npm 레지스트리에서 받아 SHA-1 확인 |
| [capture_server.py](labs/capture_server.py) | SDK 요청을 기록하고 정한 상태 코드(200·500·429·413·400·끊김)로 응답 | python3 표준 라이브러리 |
| [amp.py](labs/amp.py) | 요청·이벤트·결과 코드 읽기, 트래킹 플랜 검사, 정답 계산(퍼널·리텐션) | python3 표준 라이브러리 |
| [http_lab.py](labs/http_lab.py) | 고정 합성 원장 10건, 선택 시 테스트 프로젝트로 1회 전송 | (전송 시) 테스트 프로젝트 API 키 |
| [browser/](labs/browser/index.html) | 실제 테스트 프로젝트로 보내는 웹 앱 | 테스트 프로젝트 API 키 |

기본 LAB은 외부로 아무것도 보내지 않아 **비용 0원**입니다. 실제 프로젝트로 보내는 선택 실습도 Amplitude Free 플랜(월 이벤트 200만 건) 안의 합성 이벤트 3~10건이라 0원입니다. 한 번에 확인하려면 저장소 루트에서:

```bash
python3 scripts/lab_run.py product-analytics/amplitude              # 모든 강의 LAB 실행·비교
python3 scripts/lab_run.py product-analytics/amplitude --mode unit  # 도구 단위 테스트
```

## 더 보기

- [기본 LAB 안내](labs/README.md) · [HTTP 보조 LAB](labs/http-lab.md) · [모바일 LAB](labs/mobile-lab.md) · [검증 기록](labs/validation.md)
- [환경·권한](environment.md) · [운영 지침](operations.md) · [소스 읽기](source-reading.md) · [28주 심화 커리큘럼](curriculum.md) · [평가](assessment.md)

## 다른 코스와 연결

- [Sentry](../../observability/sentry/README.md): 전환율이 떨어졌을 때 앱 오류 때문인지 계측 누락 때문인지 함께 봅니다.
- [PostgreSQL](../../databases/postgresql/README.md): 결제 원장과 분석 이벤트의 차이를 ID·시각·취소 정의로 대조합니다.
- [Kafka](../../streaming/kafka/README.md) · [ClickHouse](../../databases/clickhouse/README.md): 수집 파이프라인의 중복·지연·재처리를 직접 만들어 봅니다.

공식 문서: [Amplitude 시작](https://amplitude.com/docs/data/data-get-started) · [Browser SDK 2](https://amplitude.com/docs/sdks/analytics/browser/browser-sdk-2) · [HTTP V2](https://amplitude.com/docs/apis/analytics/http-v2) · [SDK 소스](https://github.com/amplitude/Amplitude-TypeScript)
