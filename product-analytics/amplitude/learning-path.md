# Amplitude — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 클릭은 세 번인데 구매 전환은 왜 한 번일까?

**Why can three clicks count as one conversion?**

**해설 / Reading**　입문 / Intro

한 사람이 두 세션에서 결제 버튼을 세 번 눌렀습니다. 클릭 수는 세 번, 방문은 두 번, 누른 사람은 한 명입니다.

One person clicks checkout three times across two sessions. That gives you three clicks, two visits and one user.

결제 완료를 한 번 기록했다면 어느 분모를 쓰느냐에 따라 해석이 달라집니다. 전환율 옆에 집계 단위를 적어 두세요.

One completed purchase means different things against each denominator. Label the unit alongside the conversion rate.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

동일 이벤트에서 사용자 기준과 세션 기준의 분모를 비교한다.

Recalculate the same funnel by user and by session.

[과제 자료 / Exercise material](lessons/04-analysis-semantics.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-event.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md) · [용어 사전](glossary.md)

## 1. 무엇을 배우는가

버튼 클릭 한 번이 차트의 숫자가 되기까지 **앱 호출 → SDK 큐·전송 → 수집 → 사용자 식별 → 차트 정의**의 다섯 단계를 지납니다. 강의마다 한 단계를 깊게 보고, 실제 Browser SDK를 로컬 기록 서버로 보내 그 단계의 동작을 눈으로 확인합니다. 마지막 강의에서는 숫자가 틀렸을 때 이 단계를 앞에서부터 짚어 원인을 찾습니다.

## 2. 첫 실행까지

1. [환경](environment.md)에서 필요한 도구(bash, python3, curl, Chrome)를 확인합니다. Amplitude 계정은 필요 없습니다.
2. 저장소 루트에서 `source product-analytics/amplitude/labs/env.sh && lab_up`을 실행합니다.
3. [00 강의 LAB 0-2](lessons/00-overview-first-event.md#lab-0-2-첫-이벤트-3개)로 첫 이벤트 3개를 보내고 `amp reqs`로 요청 1개를 확인합니다.

## 3. 강의 순서

| 순서 | 강의 | 이 단계에서 답할 질문 | 완료 확인 |
| --- | --- | --- | --- |
| 00 | [한눈에](lessons/00-overview-first-event.md) | 이벤트는 어디를 지나 차트가 되나? | 이벤트 3개 → 요청 1개 |
| 01 | [이벤트 계약](lessons/01-event-contracts.md) | 이 이벤트는 정확히 무엇이고 무엇의 분모인가? | `amp validate`로 위반 2개 찾기 |
| 02 | [SDK 전송](lessons/02-sdk-delivery.md) | SDK는 언제, 몇 번, 어떻게 보내나? | 응답 코드별 요청 수 설명 |
| 03 | [사용자 식별·세션](lessons/03-identity-sessions.md) | 이 이벤트는 누구의 것으로 세나? | `reset()`이 필요한 이유 설명 |
| 04 | [분석 정의](lessons/04-analysis-semantics.md) | 차트는 무엇을 세나? | 퍼널·리텐션 손 계산과 `amp oracle` 일치 |
| 05 | [품질·동의](lessons/05-quality-governance.md) | 줄어든 것은 행동인가 수집인가? | `amp ledger`로 누락 단계 지목 |
| 06 | [백필·한도 운영](lessons/06-backfill-operations.md) | 과거 데이터를 안전하게 넣으려면? | 재전송 시 중복 여부 예측 |
| 07 | [운영·장애 훈련](lessons/07-research-capstone.md) | 숫자가 틀렸을 때 어디부터 보나? | 사건 3개 진단·복구·검증 |

강의마다 LAB은 앞 강의의 환경을 그대로 씁니다. 한 번에 모두 돌려 보려면 `python3 scripts/lab_run.py product-analytics/amplitude`입니다.

## 4. 실제 프로젝트로 넘어가기

로컬 LAB이 SDK와 요청까지를 실물로 보여 준다면, 서버 쪽(중복 제거·병합·차트)은 실제 테스트 프로젝트에서 확인합니다.

1. Amplitude Free 플랜으로 **테스트 전용 프로젝트**를 만듭니다(월 이벤트 200만 건까지 0원). 회사 운영 프로젝트에는 보내지 않습니다.
2. [기본 LAB 1절](labs/README.md#1-실제-테스트-프로젝트로-보내기)의 웹 앱으로 이벤트 3개를 보내 User Lookup과 퍼널 `1 → 1 → 1`을 확인합니다.
3. [HTTP 보조 LAB](labs/http-lab.md)으로 고정 원장 10건을 보내 [LAB 4-4](lessons/04-analysis-semantics.md#lab-4-4-http-합성-원장-10건의-정답)의 정답(`4 → 3 → 2`)과 차트를 비교합니다.
4. 모바일 앱이 있으면 [모바일 LAB](labs/mobile-lab.md)으로 같은 계약을 iOS·Android SDK에서 확인합니다.

## 5. 더 깊게

[28주 심화 커리큘럼](curriculum.md)은 강의별 심화 모듈과 연구 과제, [평가](assessment.md)는 완료 기준, [소스 읽기](source-reading.md)는 SDK 소스 지도입니다. 기본 강의를 마친 뒤 필요한 부분만 골라 봅니다.
