# 공통 기초와 실험 방법

[전체 지도](../STUDY_GUIDE.md) › 공통 기초

두 개 이상의 영역이 함께 쓰는 기초 지식, 실험 방법, LAB 규격, 보고서 양식을 모은 곳입니다. 특정 제품 코스가 아니라 모든 코스의 **선수 지식과 작업 방식**에 해당합니다. AI 전용 선수 기초(수학·ML 진입)는 [AI 선수 기초](../ai-models/math/four-week-plan.md)에 있습니다.

## 문서

| 문서 | 읽는 시점 | 내용 |
| --- | --- | --- |
| [데이터/시스템 기초 8주](systems-foundations.md) | DB·스트리밍·검색·인프라의 선수 지식이 부족할 때 | SQL/자료구조 → OS/I/O → 확률/측정 → 분산 기초 |
| [실험 방법](experiment-method.md) | 첫 실험 전, 성능 주장 전 재확인 | 가설 → 독립 정답 → 한 변인 → 반복/오차 → 반증 |
| [기본 LAB 규격](lab-contract.md) | 제품 코스의 기본 LAB을 시작할 때 | 정상 기능 → 원리 → 관측 → 제약 → 사건 진단·복구 |
| [LAB 표준](lab-standard.md) | LAB을 만들거나 고칠 때 | `lab.yaml`, `lab_up`·`lab_down`·`lab_check`, 블록 마커, 공통 러너, CI |
| [LAB 운영 방침](lab-operations.md) | LAB을 추가·검증·폐기할 때 | 추가 기준, 검증 주기, 버전 고정, 깨진 LAB 처리, 폐기 절차 |
| [강의 표준](lesson-standard.md) | 강의를 쓰거나 고칠 때 | 5요소(개념·컴포넌트·흐름·제약·물리/논리 구조)와 딥다이브 순서, LAB 문서·용어 사전 형식 |
| [용어 표준](terminology.md) | 용어를 처음 쓸 때, 표기가 헷갈릴 때 | 한글 우선·첫 등장 1회 영문 병기 원칙과 통일안 |
| [다이어그램 표준](diagram-standard.md) | 그림을 그릴 때 | mermaid 유형별 템플릿, 물리/논리 구분, 캡션·색·범례 |
| [연구 읽기와 작은 엔진 구현](research-reading.md) | DB·Kafka 트랙 중후반 | 논문·설계 제안을 제품 보장과 구분해 재현 |

## 양식

| 양식 | 쓰는 곳 |
| --- | --- |
| [운영 실습·트러블슈팅 보고서](templates/incident-report.md) | 모든 제품의 운영 LAB |
| [실험 보고서](templates/experiment-report.md) | 성능·정확성 실험 |
| [설계 결정 기록](templates/design-review.md) | 설계 선택과 대안 비교 |
| [장애 실험 기록](templates/incident-review.md) | 장애 주입·복구 실험 |

## 다음으로

- [전체 학습 지도](../STUDY_GUIDE.md)에서 코스를 고릅니다.
- [운영 지도](../operations/README.md)에서 제품별 관측·진단 시작점을 확인합니다.
- 여러 코스를 마친 뒤에는 [통합 연구](../capstones/README.md)로 넘어갑니다.
