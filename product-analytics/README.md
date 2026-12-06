# 제품 분석 — 사용자 행동 이벤트

[전체 지도](../STUDY_GUIDE.md) › 제품 분석

처음 시작하면 [전체 학습 지도](../STUDY_GUIDE.md)에서 원하는 코스의 **순서·설명·실습·지원 범위**를 선택합니다.

이 경로는 **사용자가 앱에서 무엇을 했는지**를 이벤트로 수집해 전환·유지·사용자 식별을 분석하는 학습입니다. [관측](../observability/README.md)이 "시스템이 정상인가"를 묻는다면, 제품 분석은 "사용자가 기대한 행동을 했는가"를 묻습니다. 같은 SDK 수집 문제가 있어도 목적과 지표가 다르므로 Amplitude를 서버/APM 모니터링 제품으로 쓰지 않습니다. Amplitude는 CNCF Landscape에 없는 상용 SaaS라 관측 범주와 분리했습니다.

| 코스 | 다루는 내용 | 첫 문서 |
| --- | --- | --- |
| [Amplitude](amplitude/README.md) | 웹·모바일 SDK 수집, identity, funnel·retention 검산, 누락·중복 진단 | [학습 순서](amplitude/learning-path.md) |

## Amplitude 시작점

**앱 호출 → SDK 큐·전송 → 수집 → 사용자 식별 → 차트 정의**를 강의 8개(00~07)로 나눠 보고, 실제 Browser SDK를 로컬 기록 서버로 보내 각 단계를 실측합니다. Amplitude 계정 없이 시작할 수 있습니다.

- [학습 순서](amplitude/learning-path.md) · [00 강의: 첫 이벤트](amplitude/lessons/00-overview-first-event.md) · [용어 사전](amplitude/glossary.md)
- [기본 LAB](amplitude/labs/README.md): 로컬 SDK 실측 명령, 실제 테스트 프로젝트로 보내는 웹 앱과 사건
- [환경](amplitude/environment.md) · [운영 지침](amplitude/operations.md) · [28주 심화](amplitude/curriculum.md) · [소스 읽기](amplitude/source-reading.md) · [평가](amplitude/assessment.md) · [검증 기록](amplitude/labs/validation.md)

## 다른 카테고리와의 연결

| 카테고리 | 연결되는 주제 |
| --- | --- |
| [관측](../observability/README.md) | 같은 앱의 오류·trace(Sentry)와 행동 이벤트를 함께 해석 |
| [이벤트 스트리밍](../streaming/README.md) | 이벤트 수집 파이프라인의 유실·중복·재처리 |
| [데이터베이스](../databases/README.md) | 이벤트 집계 저장소(ClickHouse·DuckDB)에서 직접 검산 |

[전체 카테고리 지도](../STUDY_GUIDE.md#카테고리-지도)
