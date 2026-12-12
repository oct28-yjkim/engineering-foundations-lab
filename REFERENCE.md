---
search:
  exclude: true
---

# 실습 자료 찾기

[학습자료 목록](foundations/catalog.md) · [전체 학습 지도](STUDY_GUIDE.md) · [기술 글쓰기](foundations/README.md)

<a id="실습-환경과-심화-과정-안내"></a>
<a id="실습-환경과-compose-위치"></a>
<a id="실행할-파일을-명시하기"></a>
<a id="도구별-추가-준비"></a>

## 실습을 시작할 때

- [실습 준비](foundations/preparation.md)에서 교재를 받고 작업할 폴더를 확인합니다.
- [실습 환경과 비용](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/)에서 과정별 실행 환경을 누르면 설치 안내가 열립니다.
- [제품별 Compose 파일](foundations/preparation.md#제품별-compose-파일)에서 실행할 파일과 기존 데이터 이전 방법을 확인합니다.

<a id="시간-계획"></a>
<a id="목적별-권장-연결"></a>
<a id="공통-기초연구-문서는-언제-읽는가"></a>
<a id="공통-기초·연구-문서는-언제-읽는가"></a>

## 학습 순서를 정할 때

[전체 학습 지도](STUDY_GUIDE.md)에서 원하는 과정의 첫 강의를 선택하세요. 여러 과정을 이어서 공부한다면 각 과정의 주차별 계획을 참고하세요.

- [데이터·시스템 기초](foundations/systems-foundations.md)에서 SQL, 자료구조, 운영체제와 측정 기초를 보충할 수 있습니다.
- [연구 읽기와 구현](foundations/research-reading.md)에서는 논문의 아이디어를 직접 재현합니다.
- [수학 진단](ai-models/math/diagnostic.md)과 [수학 보충 계획](ai-models/math/four-week-plan.md)에서 AI 학습에 필요한 수학을 확인하세요.

## 학습 시간 계획

| 관심 분야 | 이어서 공부할 순서와 기간 |
| --- | --- |
| [운영체제](foundations/operating-systems/README.md) | POSIX·Linux 8주 → NUMA 4주 → 하드웨어 가속 12주 |
| [데이터베이스](databases/README.md) | 기초 8주 → PostgreSQL 28주 → ClickHouse 28주 → 프로젝트 8주로 총 72주입니다. [Kafka](streaming/README.md)까지 포함하면 100주입니다. |
| [서비스 네트워킹](service-network/curriculum.md) | 공통 기초부터 Envoy, Cilium Gateway API, Istio와 비교 프로젝트까지 총 28주 |
| [데이터 처리](data-processing/README.md) | Spark 28주 → Databricks 28주. 두 과정 뒤에 [Lakehouse 프로젝트](capstones/governed-lakehouse.md)를 선택할 수 있습니다. |
| [AI 모델 원리](ai-models/roadmap.md) | 수학 진단 뒤 ML, DL, LLM 순으로 진행합니다. 필요한 부분은 [수학 보충 계획](ai-models/math/four-week-plan.md)으로 돌아가세요. |

기본 실습만 진행해도 됩니다. 개별 과정의 심화 계획은 [전체 학습 지도](STUDY_GUIDE.md)에서 과정 이름을 눌러 확인하세요. 기간은 각 과정의 권장 학습량을 기준으로 잡았습니다. 이미 익힌 내용은 건너뛰어도 됩니다.

<a id="첫-실습-제품-관측과-트러블슈팅"></a>
<a id="저장소에-제공되는-것"></a>
<a id="함께-읽을-자료"></a>
<a id="문서를-읽는-규칙"></a>
<a id="제공-수준을-읽는-법"></a>

## 예제와 결과가 다를 때

[장애 진단](operations/README.md)에서 증상별로 확인할 기록을 찾을 수 있습니다. 직접 실행한 결과와 예제 분석을 구분하는 기준은 [기본 실습 순서](foundations/lab-contract.md)에서 확인하세요.

<a id="통합-연구로-넘어가기"></a>
<a id="오늘의-완료-기록"></a>

## 실습을 마친 뒤

[실험 방법](foundations/experiment-method.md)에 따라 결과를 비교하고 [오늘의 실습 기록](foundations/templates/README.md#오늘의-실습-기록)에 확인한 결과를 남기세요. 배운 내용을 직접 구현하려면 [실전 프로젝트](capstones/README.md)에서 주제와 필요한 도구를 확인합니다.
