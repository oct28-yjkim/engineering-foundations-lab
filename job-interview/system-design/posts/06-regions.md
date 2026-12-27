# 06. 두 리전의 주문 접수

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 서비스 신뢰성 엔지니어링](../../../platform-engineering/sre/README.md)

평시 초당 6,000건을 양쪽에 같은 비율로 분배합니다. 한쪽이 멈춰도 결제 접수를 유지해야 합니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

주문 ID로 쓰기 책임을 정하고 다른 리전에는 변경 로그를 보냅니다. 쓰기 소유권 이전과 라우팅 전환을 별도 사건으로 다룹니다.

## 규모 계산

리전당 3,000건을 처리하다가 한쪽이 사라지면 6,000건을 받아야 합니다. 장애 중 목표 이용률 75%라면 각 리전에 8,000건/s가 필요합니다.

## 대안 비교

두 곳 모두 같은 재고를 갱신하면 충돌 정책이 필요합니다. 재고별 소유자를 정하면 일관성이 단순해지지만 원격 쓰기 지연이 늘어납니다.

</details>

## 조건이 바뀌면

> 두 리전이 같은 쓰기를 받지 않도록 어떻게 막겠습니까?
>
> What prevents both regions from accepting the same write?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>통신 단절 때 이전 소유자를 차단할 근거가 없으면 중복 결제 위험이 있는 쓰기는 보류합니다. 복귀 전 주문 ID와 금액을 대조합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>주문마다 쓰기 소유자를 정하고 저장소에서 이전 소유자의 쓰기를 거절하겠습니다. 소유권을 확인할 수 없으면 쓰기를 멈춥니다.</p>
<p lang="en">I’d assign one writer per order and have storage reject stale ownership tokens. If ownership is uncertain, I’d pause writes.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 전사 비밀값 교체](07-secrets.md)
