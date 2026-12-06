# Sentry 심화 트랙

[← 기본 트랙(학습 순서)](../learning-path.md) · [코스 개요](../README.md)

기본 트랙 00~07에서 구성 요소별 동작을 직접 실행해 본 뒤 읽는 연구형 과제입니다. 각 과제는 독립 원장(앱이 실제로 한 일)과 관측 결과를 비교하고, 정상·결함 입력에서 모두 판정이 나오는 검증기(oracle)를 직접 만드는 방식입니다. 서술은 기본 트랙보다 설계 검증 중심이며, 실제 Sentry 프로젝트나 self-hosted 환경이 필요한 과제가 섞여 있습니다.

| 심화 | 주제 | 먼저 끝낼 기본 강의 | 필요한 환경 |
| --- | --- | --- | --- |
| [S01–S02](S01-S02-telemetry-contracts.md) | 텔레메트리 계약, 단위별 분모 | [00](../lessons/00-overview-first-event.md), [01](../lessons/01-data-model.md) | 없음(오프라인) |
| [S03–S04](S03-S04-sdk-ingestion.md) | 비동기 교차 오염 100건, 엔벌로프 파서, 가짜 시계 속도 제한 행렬 | [02](../lessons/02-sdk-pipeline.md), [03](../lessons/03-transport-rate-limits.md) | Node SDK |
| [S05–S06](S05-S06-grouping-releases.md) | 그룹화 혼동표, 아티팩트 교환, vA/vB × staging/prod 행렬 | [04](../lessons/04-grouping-sourcemaps-releases.md) | 시험 프로젝트(일부) |
| [S07–S08](S07-S08-tracing-sampling.md) | 3구간 트레이스 DAG 검증, 무작위 표본·결측 반례 | [05](../lessons/05-tracing-sampling.md) | Node SDK |
| [S09–S10](S09-S10-data-pipeline.md) | 선택 리비전의 신호별 그래프, 장애 3종 행렬 | [06](../lessons/06-ingestion-pipeline.md) | self-hosted(실행 시) |
| [S11–S12](S11-S12-operations-privacy.md) | 전체 egress 검사, SLO·독립 probe, 격리 복구 리허설 | [07](../lessons/07-operations-privacy.md) | self-hosted(실행 시) |
| [S13–S14](S13-S14-research-capstone.md) | 고정 리비전 소스 연구, 최소 반례, 작은 통합 단면 | 00~07 전체 | 과제마다 다름 |

전체 모듈 계획과 시간 배분은 [curriculum.md](../curriculum.md), 점수 기준은 [assessment.md](../assessment.md)에 있습니다.
