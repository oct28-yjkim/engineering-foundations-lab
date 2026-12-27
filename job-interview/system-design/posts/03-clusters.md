# 03. 클러스터 100곳의 공통 변경

[시스템 설계 문제 목록](../README.md) · [관련 과정 · GitOps와 지속적 배포](../../../platform-engineering/gitops/README.md)

클러스터별 변경과 확인에 4분이 걸립니다. 시범 2곳 뒤에 최대 10곳씩 병렬로 적용합니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

클러스터, 구역, 목표 개정, 실제 개정, 마지막 성공 시각을 기록합니다. 시범 그룹에 서로 다른 장애 구역을 넣고 결과가 확인된 뒤 다음 묶음을 엽니다.

## 규모 계산

시범 한 묶음과 나머지 98곳의 열 묶음으로 최소 44분입니다. 검토 시간과 재시도는 별도입니다.

## 대안 비교

일괄 변경은 빠르지만 실패 범위가 큽니다. 중앙에서 목표를 정하고 각 클러스터가 반영 결과를 보고하도록 설계합니다.

</details>

## 조건이 바뀌면

> 배포 실패와 보고 누락은 어떻게 구분합니까?
>
> How do you distinguish a failed rollout from a missing report?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>세 번째 묶음에서 한 곳의 응답이 끊기면 새 작업을 멈춥니다. 해당 클러스터의 실제 버전을 읽고 완료된 곳은 중복 실행하지 않습니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>마지막 보고 시각과 적용 버전을 함께 보겠습니다. 보고가 오래되면 상태를 미확인으로 표시하고 다음 배포를 보류합니다.</p>
<p lang="en">I’d check the last heartbeat and the applied version together. If the heartbeat is stale, I’d mark the cluster as unknown and pause the next wave.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 하루 10TB의 로그 수집](04-logs.md)
