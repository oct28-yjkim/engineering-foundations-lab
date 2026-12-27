# 12. 여러 팀이 함께 쓰는 오퍼레이터

[시스템 설계 문제 목록](../README.md) · [관련 과정 · Go 인프라 프로그래밍](../../../platform-engineering/go/README.md)

관리할 앱 1,200개를 60초마다 모두 확인합니다. API 요청 한도는 초당 30건입니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

감시 이벤트를 키별로 묶고 조정할 때 최신 상태를 읽습니다. 쓰기 충돌은 다시 읽고 같은 키의 무한 재시도는 제한합니다.

## 규모 계산

앱마다 한 번씩 조회하면 평균 초당 20건입니다. 매번 상태 쓰기까지 하면 40건으로 초과합니다.

## 대안 비교

전수 확인은 누락 발견이 쉽고 이벤트 중심은 부하가 낮습니다. 변경이 없으면 쓰지 않고 정기 대조를 분산합니다.

</details>

## 조건이 바뀌면

> 재시작 직후 상태 조정 요청이 몰리면 어떻게 합니까?
>
> How do you prevent a reconciliation storm after restart?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>재시작 직후 1,200개가 동시에 들어오면 30건/s에서도 읽기만 40초가 필요합니다. 준비 상태를 동기화 진행도와 구분합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>같은 자원의 중복 요청을 합치고 동시 실행 수를 제한하겠습니다. 실패한 작업의 재시도 시각은 분산합니다.</p>
<p lang="en">I’d coalesce updates for the same resource and cap concurrency. I’d add jitter to retries so they don’t all fire together.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 야간 장애 알림 라우팅](13-alerts.md)
