# 20. PR마다 만드는 개발 환경

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 개발자 셀프서비스](../../../platform-engineering/self-service/README.md)

하루 120개 PR이 고르게 생성되고 평균 환경 수명이 6시간입니다. 한 환경은 메모리 2GiB를 씁니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

PR과 개정별로 소유자를 기록하고 종료 이벤트와 정기 만료 검사로 자원을 정리합니다. 공용 데이터는 읽기 전용 참조로 관리합니다.

## 규모 계산

평균 환경 수는 120 × 6 ÷ 24 = 30개, 메모리는 60GiB입니다. 업무 시간 집중을 반영한 상한이 필요합니다.

## 대안 비교

즉시 생성은 편하지만 유휴 비용이 큽니다. 변경 경로나 요청 버튼으로 무거운 의존성만 선택할 수 있습니다.

</details>

## 조건이 바뀌면

> 정리 이벤트가 사라지면 어떻게 합니까?
>
> What happens if the cleanup event is lost?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>종료 이벤트가 누락되면 만료 후보를 다시 읽고 연장 여부를 확인합니다. 다른 PR의 환경은 삭제 범위에서 제외합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>미리 보기 환경에 만료 시각과 소유자를 기록하겠습니다. 주기적으로 만료된 자원을 찾아 삭제하고 다시 조회해 확인합니다.</p>
<p lang="en">I’d tag each preview with an owner and an expiry time. A periodic sweep removes expired resources and checks that they’re gone.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 여러 리전의 API 사용량 제한](21-edge.md)
