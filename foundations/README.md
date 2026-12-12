# 학습 가이드

처음에는 [전체 학습 지도](../STUDY_GUIDE.md)에서 궁금한 질문을 고르세요. 이미 배우고 싶은 기술이 있다면 **[학습자료 목록](catalog.md)**에서 과정 이름이나 강의 제목으로 검색할 수 있습니다.

## 학습자료는 어떻게 구성되나요?

| 찾는 것 | 어디에서 볼까요? |
| --- | --- |
| 분야와 과정 | [전체 학습 지도](../STUDY_GUIDE.md)에서 과정명을 누르면 학습 순서가, 질문을 누르면 첫 자료가 열립니다. |
| 강의 한 편 | [학습자료 목록](catalog.md#lessons)에서 분야와 과정을 고르세요. 개념과 구조를 읽고 예제를 확인한 뒤 다음 질문으로 넘어갑니다. |
| 공통 기초 | 명령 입력은 [실습 준비](preparation.md), 데이터와 서버 원리는 [데이터·시스템 기초](systems-foundations.md), AI 수학은 [기초 진단](../ai-models/math/diagnostic.md)에서 보충하세요. |
| 실행 조건과 결과 | [실습 환경과 비용](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/)에서 준비물을 보고, [검증 기록과 강의별 예외](catalog.md#labs)에서 실제 확인한 범위를 살펴보세요. |
| 자료 추가와 수정 | [자료 분류와 운영 기준](learning-management.md)에서 필수 정보와 등록 절차를 확인하고 [새 자료 등록 양식](registration-template.md)을 사용하세요. |

## 실습하는 순서

1. **[실습 준비](preparation.md)**에서 명령을 입력할 창을 확인하고 교재와 실습 파일을 내려받습니다.
2. **[실험 방법](experiment-method.md)**에서 무엇을 고정하고 어떤 조건을 바꿀지 정합니다.
3. **[보고서 양식](templates/README.md)**을 골라 측정값과 결론, 다시 확인할 점을 기록합니다.

<a id="양식"></a>

## 보고서 양식

| 양식 | 쓰는 곳 |
| --- | --- |
| [운영 실습·트러블슈팅 보고서](templates/incident-report.md) | 모든 제품의 운영 LAB |
| [실험 보고서](templates/experiment-report.md) | 성능·정확성 실험 |
| [설계 결정 기록](templates/design-review.md) | 설계 선택과 대안 비교 |
| [장애 실험 기록](templates/incident-review.md) | 장애 주입·복구 실험 |

## 명령은 어디에 입력하나요?

`cd`와 `pwd`는 터미널의 셸에, `SELECT`는 데이터베이스의 SQL 입력창에 입력합니다. [두 입력창 구별하기](preparation.md#명령은-어디에-입력하나요)에서 예시를 볼 수 있습니다.

## 강의에 나온 파일은 어디에 있나요?

[교재 내려받기와 폴더 이동](preparation.md#강의에-나온-파일은-어디에-있나요)을 따라 하세요. 이미 교재를 받았다면 `pwd`와 `ls`로 현재 위치부터 확인합니다.

<a id="같은-파일을-다루는데-왜-한-서버만-느릴까요"></a>

Linux에서 파일을 읽는 과정과 서버 성능이 궁금하다면 [운영체제](operating-systems/README.md)에서 시작하세요.

## 기초와 심화 학습

기초가 더 필요할 때 아래에서 한 가지를 골라 보세요. AI에 관심이 있다면 [수학 진단 12문항](../ai-models/math/diagnostic.md)을 풀어 보고 [수학 보충 계획](../ai-models/math/four-week-plan.md)에서 필요한 부분을 찾을 수 있습니다.

| 문서 | 읽는 시점 | 내용 |
| --- | --- | --- |
| [데이터/시스템 기초 8주](systems-foundations.md) | DB·스트리밍·검색·인프라의 선수 지식이 부족할 때 | SQL/자료구조 → OS/I/O → 확률/측정 → 분산 기초 |
| [기본 LAB 규격](lab-contract.md) | 제품 코스의 기본 LAB을 시작할 때 | 정상 기능 → 원리 → 관측 → 제약 → 사건 진단·복구 |
| [연구 읽기와 작은 엔진 구현](research-reading.md) | DB·Kafka 트랙 중후반 | 논문·설계 제안을 제품 보장과 구분해 재현 |

## 교재를 쓰거나 고칠 때

[분류와 운영 기준](learning-management.md)에서 자료 종류를 먼저 정하세요. [등록 양식](registration-template.md)에는 과정과 강의에 필요한 정보, 실습 조건, 게시 확인 항목을 나누어 두었습니다.

| 문서 | 읽는 시점 | 내용 |
| --- | --- | --- |
| [LAB 표준](lab-standard.md) | LAB을 만들거나 고칠 때 | `lab.yaml`, `lab_up`·`lab_down`·`lab_check`, 블록 마커, 공통 러너, CI |
| [LAB 운영 방침](lab-operations.md) | LAB을 추가·검증·폐기할 때 | 추가 기준, 검증 주기, 버전 고정, 깨진 LAB 처리, 폐기 절차 |
| [강의 표준](lesson-standard.md) | 강의를 쓰거나 고칠 때 | 5요소(개념·컴포넌트·흐름·제약·물리/논리 구조)와 딥다이브 순서, LAB 문서·용어 사전 형식 |
| [용어 표준](terminology.md) | 용어를 처음 쓸 때, 표기가 헷갈릴 때 | 한글 우선·첫 등장 1회 영문 병기 원칙과 통일안 |
| [다이어그램 표준](diagram-standard.md) | 그림을 그릴 때 | mermaid 유형별 템플릿, 물리/논리 구분, 캡션·색·범례 |

## 다음으로

- [전체 학습 지도](../STUDY_GUIDE.md)에서 코스를 고릅니다.
- [운영 지도](../operations/README.md)에서 제품별 관측·진단 시작점을 확인합니다.
- 여러 코스를 마친 뒤에는 [통합 연구](../capstones/README.md)로 넘어갑니다.
