# 14. 공유 클러스터의 자원 격리

[시스템 설계 문제 목록](../README.md) · [관련 과정 · Kubernetes 운영 심화](../../../platform-engineering/kubernetes/README.md)

CPU 100개 중 시스템에 12개를 남기고 여덟 팀에 최소 8개씩 보장합니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

네임스페이스 경계와 권한을 분리하고 사용량과 요청량을 함께 집계합니다. 보장 용량과 초과 사용 정책을 각각 관리합니다.

## 규모 계산

기본 수요는 64개이고 공유 여유는 24개입니다. 한 팀이 여유 전부를 쓰면 다른 팀의 순간 증설은 어렵습니다.

## 대안 비교

고정 한도는 예측이 쉽고 유휴 자원을 빌려주면 활용도가 높습니다. 사용량 상한만으로 예약이 보장되지는 않습니다.

</details>

## 조건이 바뀌면

> 할당량과 용량 보장은 어떻게 다릅니까?
>
> How do you distinguish a quota from a capacity guarantee?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>시험 팀이 일시에 40개를 요구하면 기본 몫을 제외한 추가 32개가 필요합니다. 공유 여유를 넘는 8개는 대기로 돌립니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>할당량은 팀이 요청할 수 있는 상한입니다. 실제 배치 가능 여부는 해당 조건에 맞는 노드의 여유 자원으로 확인합니다.</p>
<p lang="en">A quota caps what a team can request. I’d check free capacity on eligible nodes before promising that a workload can actually run.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 복구 훈련 자동화](15-restore.md)
