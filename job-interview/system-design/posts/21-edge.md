# 21. 여러 리전의 API 사용량 제한

[시스템 설계 문제 목록](../README.md) · [관련 과정 · Go 인프라 프로그래밍](../../../platform-engineering/go/README.md)

팀 한 곳에 초당 900건을 허용하고 리전 세 곳에 똑같이 할당합니다. 실제 유입은 600·150·150건입니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

요청 주체별로 사용량을 구분하고 중앙 예산에서 각 리전에 짧은 기간의 몫을 내줍니다. 사용 기록과 만료를 남깁니다.

## 규모 계산

고정 균등 할당은 리전당 300건입니다. 전체는 900건이어도 첫 리전에서 300건이 거절됩니다.

## 대안 비교

중앙에서 매번 판정하면 정확하지만 왕복 지연이 생깁니다. 지역별 분배는 빠른 대신 남는 몫을 회수하는 절차가 필요합니다.

</details>

## 조건이 바뀌면

> 네트워크가 분리되면 사용량 초과를 어떻게 제한합니까?
>
> How do you bound overshoot during a partition?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>중앙과 연결이 끊겼을 때는 이미 받은 몫 안에서만 처리하고 만료 뒤의 정책을 기능별로 정합니다. 복구 후 중복 배정을 검산합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>리전별로 이미 배정받은 몫 안에서만 처리하겠습니다. 남은 몫을 다른 리전에 다시 배정하기 전에 기존 배정이 만료됐는지 확인합니다.</p>
<p lang="en">I’d let each region spend only its assigned tokens. Before reallocating unused tokens, I’d verify that the original grant has expired.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [프로젝트 선택](../../../capstones/README.md)
