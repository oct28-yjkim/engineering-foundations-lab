# 11. GPU 클러스터 할당

[시스템 설계 문제 목록](../README.md) · [관련 과정 · 공용 AI 플랫폼 운영](../../../ai-inference/ai-platform/README.md)

GPU 32개 중 추론에 12개를 예약했습니다. 학습 작업 한 건은 GPU 8개를 동시에 사용합니다.

**먼저 3분 동안** 처리 경로를 그리고 용량을 계산하세요. 단위와 가정을 적은 뒤 실패 시 멈출 동작 하나를 표시합니다.

<details markdown="1">
<summary>설계 예시와 계산 펼치기</summary>

## 요청의 흐름

대기열에서 팀별 할당량과 작업 크기를 확인한 뒤 같은 작업에 필요한 장치를 묶어 배정합니다. 추론의 최소 여유는 별도로 유지합니다.

## 규모 계산

20개가 남아 학습 두 건을 동시에 처리하고 4개가 남습니다. 노드 연결 조건이 맞지 않으면 이보다 적어집니다.

## 대안 비교

작은 작업을 먼저 넣으면 이용률은 높지만 큰 작업이 오래 기다립니다. 예약 시각을 정하고 그 전에 끝나는 작업만 빈자리에 넣습니다.

</details>

## 조건이 바뀌면

> 큰 훈련 작업이 계속 밀리지 않게 하려면 어떻게 합니까?
>
> How do you avoid starving large training jobs?

<details>
<summary>후속 질문을 풀 때 확인할 근거</summary>
<p>추론 예약이 20개로 늘면 학습 한 건만 가능합니다. 체크포인트 저장 시간과 중단 비용을 보고 재배치할 작업을 고릅니다.</p>
<p><strong>답변 예시 / Sample answer</strong></p>
<p>큰 작업에 필요한 GPU 묶음의 시작 시각을 예약하겠습니다. 그전에 끝낼 수 있는 작은 작업만 빈자리에 배치합니다.</p>
<p lang="en">I’d reserve a start time for the large job’s GPU group. I’d backfill only with jobs that can finish before then.</p>
</details>

[설계 결정 기록 양식](../../../foundations/templates/design-review.md) · [다음 문제 · 여러 팀이 함께 쓰는 오퍼레이터](12-operator.md)
