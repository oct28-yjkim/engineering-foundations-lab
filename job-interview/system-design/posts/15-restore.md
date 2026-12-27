# 15. 복구 훈련 자동화

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 서비스 신뢰성 엔지니어링](../../../platform-engineering/sre/README.md)

서비스 12개를 각각 25분에 복구할 수 있고 세 개를 병렬로 시험할 수 있습니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

격리한 복원 대상으로 사본을 읽고 무결성, 대표 조회, 연속 쓰기 시점을 확인합니다. 원본과 대상 계정이 다름을 실행 전에 검사합니다.

## 규모 계산

네 묶음이 필요해 최소 100분입니다. 공통 인증 서비스가 선행한다면 준비 시간을 추가합니다.

## 대안 비교

동시 실행을 늘리면 시간이 줄지만 공유 대역폭이 포화될 수 있습니다. 복구량과 실제 처리량을 같이 기록합니다.

</details>

## 조건이 바뀌면

> 복구한 시스템을 사용할 수 있음을 무엇으로 증명하겠습니까?
>
> What evidence proves that a restore is usable?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>배치 하나가 실패해도 성공한 증거는 보존합니다. 재실행 대상을 분리하고 데이터 시점이 목표에 못 미치면 실패로 기록합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>복구본에서 기준 주문을 읽고 격리된 쓰기를 시험하겠습니다. 데이터 시점과 실제 소요 시간도 각각 목표와 비교합니다.</p>
<p lang="en">I’d read a known order and test a write in isolation. Then I’d compare the restored data’s age and the elapsed recovery time with their targets.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 빌드 캐시 설계](16-buildcache.md)
