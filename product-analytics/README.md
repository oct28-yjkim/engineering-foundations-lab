# 제품 분석 — 사용자 행동 이벤트

[전체 지도](../STUDY_GUIDE.md) › 제품 분석

처음 시작하면 [전체 학습 지도](../STUDY_GUIDE.md)에서 원하는 코스의 **순서·설명·실습·지원 범위**를 선택합니다.

이 경로는 **사용자가 앱에서 무엇을 했는지**를 이벤트로 수집해 전환·유지·사용자 식별을 분석하는 학습입니다. [관측](../observability/README.md)이 "시스템이 정상인가"를 묻는다면, 제품 분석은 "사용자가 기대한 행동을 했는가"를 묻습니다. 같은 SDK 수집 문제가 있어도 목적과 지표가 다르므로 Amplitude를 서버/APM 모니터링 제품으로 쓰지 않습니다. Amplitude는 CNCF Landscape에 없는 상용 SaaS라 관측 범주와 분리했습니다.

| 코스 | 다루는 내용 | 첫 문서 |
| --- | --- | --- |
| [Amplitude](amplitude/README.md) | 웹·모바일 SDK 수집, identity, funnel·retention 검산, 누락·중복 진단 | [학습 순서](amplitude/learning-path.md) |

## Amplitude 시작점

회사의 웹·모바일 SDK 경로에 맞춰 **정상 행동 → SDK 전송 → 수집 확인 → identity와 차트 검산 → 누락·중복·수치 불일치의 진단·복구**를 기본으로 합니다. CPU 원리 모형이나 HTTP 직접 전송이 SDK의 lifecycle·queue·storage 검증을 대신하지 않습니다.

- [기본 LAB](amplitude/labs/README.md): 고정 버전 웹 SDK 앱과 단계별 사건, 모바일 수동 실습
- [환경 준비](amplitude/environment.md): 허가된 합성 데이터 테스트 프로젝트·region·버전·관측 범위
- [운영 지침](amplitude/operations.md): 수집 오류·identity·funnel/retention·품질·확장 제약
- [28주 커리큘럼](amplitude/curriculum.md): 14모듈·7강, 공개 SDK 내부 동작과 분석 계약 연구
- [소스 지도](amplitude/source-reading.md) · [평가](amplitude/assessment.md) · [실제 검증 범위](amplitude/labs/validation.md)

실행 앱·절차를 제공했다는 것과 실제 SaaS 검증을 마쳤다는 것은 다릅니다. 회사 계정·키·사용자 데이터에는 접근하지 않으며, native 모바일 앱과 Amplitude 서버는 포함하지 않습니다. 웹 LAB도 승인한 테스트 프로젝트를 사용자가 명시적으로 선택하기 전에는 SDK를 로드하지 않습니다.

## 다른 카테고리와의 연결

| 카테고리 | 연결되는 주제 |
| --- | --- |
| [관측](../observability/README.md) | 같은 앱의 오류·trace(Sentry)와 행동 이벤트를 함께 해석 |
| [이벤트 스트리밍](../streaming/README.md) | 이벤트 수집 파이프라인의 유실·중복·재처리 |
| [데이터베이스](../databases/README.md) | 이벤트 집계 저장소(ClickHouse·DuckDB)에서 직접 검산 |

[전체 카테고리 지도](../STUDY_GUIDE.md#카테고리-지도)
