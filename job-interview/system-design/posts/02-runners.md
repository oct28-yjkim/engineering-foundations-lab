# 02. 개발자 500명의 빌드 대기열

[시스템 설계 문제 목록](../README.md) · [관련 과정 · GitOps와 지속적 배포](../../../platform-engineering/gitops/README.md)

각자 하루 두 번 빌드하고 8시간에 고르게 도착합니다. 한 작업은 평균 6분, 목표 점유율은 75%입니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

개발자가 누른 시점부터 실행 시작까지의 p95를 먼저 정합니다. PR 검증과 출시 작업은 대기열을 구분하고 실행 환경별 러너를 배정합니다.

## 규모 계산

필요한 평균 동시성은 1,000 × 6 ÷ 480 = 12.5입니다. 목표 점유율로 나눈 뒤 올리면 최소 17개입니다.

## 대안 비교

공용 풀은 유휴 시간을 줄이지만 긴 빌드가 급한 출시를 막을 수 있습니다. 출시용 최소 슬롯을 남기고 나머지를 공유합니다.

</details>

## 조건이 바뀌면

> 빌드가 몰릴 때 긴급 배포를 어떻게 보호하겠습니까?
>
> How would you protect urgent releases during a build surge?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>오전 한 시간에 절반이 몰리면 500 × 6 ÷ 60 ÷ 0.75를 올려 67개입니다. 새 러너 기동 시간과 대기열 길이로 증설 시점을 정합니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>긴급 배포용 실행기를 따로 확보하겠습니다. 평균 부하에는 17개면 되지만 한 시간에 500건이 오면 같은 점유율로 67개가 필요합니다.</p>
<p lang="en">I’d reserve runners for urgent releases. Seventeen cover the average load, but 500 builds in one hour would need 67 at the same utilization.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 클러스터 100곳의 공통 변경](03-clusters.md)
