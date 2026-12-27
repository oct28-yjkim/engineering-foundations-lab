# 02. 복제본을 여섯 개로 늘렸는데 왜 다섯 개만 실행될까요?

[← 앞 강의](01-placement.md) · [Kubernetes 운영 심화](../README.md) · [다음 강의 →](03-drain.md) · [관련 기초](../../../ai-inference/cloud-gpu-serving/lessons/02-autoscaling.md) · [공식 참고 문서](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)

주문 API의 복제본 네 개가 같은 CPU 요청량을 갖습니다. 요청량 대비 평균 사용률이 90%이고 목표는 60%입니다. 부하를 분산하려면 몇 개가 더 필요할까요? 노드에는 한 자리만 남았습니다.

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| HPA | 개수 조절기 | 관측 지표와 목표를 비교해 워크로드의 목표 복제본 수를 조절합니다. |
| Pending | 아직 실행 준비 중 | 배치되지 않았거나 컨테이너 시작을 준비하는 등 실행 전인 파드의 단계입니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 02-1. 논리 구조: 목표 복제본 계산**

```mermaid
flowchart LR
    A["CPU 사용률"] --> B["목표 복제본 계산"]
    B --> C["추가 배치 가능 수"]
```

## 3. 동작 흐름

**그림 02-2. 동작 흐름: 추가 배치 가능 수**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 목표 복제본 계산
    S->>P: scale 1
    P-->>S: desired=6 unscheduled=1
    S->>P: scale 2
    P-->>S: desired=6 unscheduled=0
```

늘려야 할 복제본 수를 먼저 구합니다. 늘릴 자리 수만 바꾸면 어떤 숫자가 유지되는지 찾아보세요.

## 4. 기능 한눈에

| [실행 코드](../labs/kubernetes_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `scale 1` | 목표 복제본 계산 |
| `scale 2` | 추가 배치 가능 수 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 추가 배치 가능 수

1. **Skydive에 요청** “복제본을 여섯 개로 늘렸는데 왜 다섯 개만 실행될까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 노드 두 대가 꼭 필요할까요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `scale 1` 조건으로 시작한 뒤 `scale 2` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-02)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 02-1. 시작 조건

```bash
python3 platform-engineering/kubernetes/labs/kubernetes_lab.py scale 1
```

<!-- lab: expect match=exact -->
```text
desired=6 unscheduled=1
```

### LAB 02-2. 비교 조건

```bash
python3 platform-engineering/kubernetes/labs/kubernetes_lab.py scale 2
```

<!-- lab: expect match=exact -->
```text
desired=6 unscheduled=0
```

현재 수에 사용률 비율을 곱해 올림하면 ceil(4 × 90 ÷ 60) = 6입니다. 기존 네 개 외에 두 자리가 필요합니다. 두 번째 실행은 새 노드에서 한 자리를 추가로 확보한 상황입니다. 목표 수는 그대로이고 배치되지 못한 수만 줄어듭니다.

## 6. 제약사항과 주의점

모든 지표가 있고 차이가 허용 범위를 벗어난 한 차례의 계산입니다. 실제로는 안정화 시간과 증감 한도도 작용합니다. HPA의 desiredReplicas, 실제 Ready 수, 스케줄링 이벤트를 같은 시각에 비교합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 목표 수가 늘지 않음 | CPU 요청량 또는 지표 누락 | 먼저 HPA 조건과 지표 수집 상태를 확인합니다. |

## 확인 문제

<details>
<summary>노드 두 대가 꼭 필요할까요?</summary>
<p>부족한 것은 두 파드를 놓을 공간입니다. 한 노드에 둘 다 들어갈 수도 있습니다.</p>
</details>

<details>
<summary>여유가 세 자리면 일곱 개가 실행될까요?</summary>
<p>목표가 여섯이라 한 자리는 남습니다.</p>
</details>

<details>
<summary>노드 증설이 끝나도 대기한다면 무엇을 볼까요?</summary>
<p>해당 파드의 요청량과 새 노드의 라벨, taint, 볼륨 구역을 확인합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 한 번은 퇴거됐는데 두 번째 파드는 왜 기다릴까요?](03-drain.md)
