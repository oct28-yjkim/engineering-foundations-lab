# 13. 야간 장애 알림 라우팅

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 서비스 신뢰성 엔지니어링](../../../platform-engineering/sre/README.md)

공통 DB 장애로 30개 서비스가 각각 분당 4건씩 10분간 알립니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

알림을 영향 범위와 공통 의존성별로 묶고 주 담당자에게 알립니다. 개별 증상은 사건 화면에서 조회하게 합니다.

## 규모 계산

원본은 1,200건입니다. 첫 알림과 5분 후 한 번만 갱신하면 첫 10분의 요청은 두 번이지만 원본은 유지합니다.

## 대안 비교

너무 넓게 묶으면 다른 원인을 숨깁니다. 별도 지역이나 고객군에만 생긴 실패는 독립적으로 분리합니다.

</details>

## 조건이 바뀌면

> 언제 두 번째 호출을 보내겠습니까?
>
> When would you deliberately send a second page?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>담당자가 3분 안에 확인하지 않으면 대체 담당자에게 인계합니다. 동일 사건 ID를 유지해 중복 대응을 피합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>담당자가 제한 시간 안에 응답하지 않거나 영향 범위가 커지면 다시 호출합니다. 같은 증상이 반복되면 기존 장애 기록에 추가합니다.</p>
<p lang="en">I’d page again if nobody acknowledges the incident in time or the impact grows. I’d attach repeated symptoms to the existing incident.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 공유 클러스터의 자원 격리](14-tenants.md)
