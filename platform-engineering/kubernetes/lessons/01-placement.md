# 01. CPU가 1,800m 남았는데 800m 파드는 왜 대기할까요?

[Kubernetes 운영 심화](../README.md) · [다음 강의 →](02-scaling.md) · [관련 기초](../../../managed-cloud/shared/lessons/03-kubernetes.md) · [공식 참고 문서](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)

서점 검색 파드는 동쪽 구역에서 실행해야 합니다. 동쪽 노드 a에는 600m와 1,024MiB, 서쪽 노드 b에는 1,200m와 512MiB가 남았습니다. 새 파드는 메모리 768MiB를 요청합니다. 둘을 더한 표와 노드별 표 중 어디에서 배치 가능성을 읽을까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| requests | 예약량 | 스케줄러가 배치를 계산할 때 쓰는 요청량. 1,000m는 CPU 코어 한 개 분량입니다. |
| nodeSelector | 필수 표지 | 지정한 라벨과 일치하는 노드만 후보로 남깁니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 01-1. 논리 구조: 노드별 조건 검사**

```mermaid
flowchart LR
    A["파드 요청"] --> B["노드별 조건 검사"]
    B --> C["배치 후보"]
```

## 3. 동작 흐름

**그림 01-2. 동작 흐름: 배치 후보**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 노드별 조건 검사
    S->>P: fit 800
    P-->>S: a=cpu b=memory+zone
    S->>P: fit 600
    P-->>S: a=fit b=memory+zone
```

노드마다 CPU, 메모리, 구역을 세 칸으로 나눠 적습니다. 한 줄에서 세 칸이 동시에 통과하는지 보세요.

## 4. 기능 한눈에

| [실행 코드](../labs/kubernetes_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `fit 800` | 노드별 조건 검사 |
| `fit 600` | 배치 후보 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 배치 후보

1. **Skydive에 요청** “CPU가 1,800m 남았는데 800m 파드는 왜 대기할까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 구역 제약만 없애면 800m가 배치될까요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `fit 800` 조건으로 시작한 뒤 `fit 600` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-01)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 01-1. 시작 조건

```bash
python3 platform-engineering/kubernetes/labs/kubernetes_lab.py fit 800
```

<!-- lab: expect match=exact -->
```text
a=cpu b=memory+zone
```

### LAB 01-2. 비교 조건

```bash
python3 platform-engineering/kubernetes/labs/kubernetes_lab.py fit 600
```

<!-- lab: expect match=exact -->
```text
a=fit b=memory+zone
```

a는 CPU가 200m 부족합니다. b는 메모리와 구역이 모두 맞지 않습니다. 첫 번째 인자를 600으로 낮추면 a가 정확히 경계에 걸려 통과합니다. 이 변경은 원인을 확인하는 실험입니다. 실제 요청량을 바꾸기 전에는 혼잡 시간의 사용량과 응답 지연을 살펴야 합니다.

## 6. 제약사항과 주의점

남은 양은 노드 할당 가능량에서 기존 요청량을 뺀 값입니다. 초기화 컨테이너·오버헤드·볼륨 조건은 모형 밖입니다. 운영에서는 kubectl describe pod의 FailedScheduling 이벤트와 노드별 Allocated resources를 대조합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| CPU 사용률은 낮은데 계속 대기 | 예약된 자원이 많음 | 각 노드의 요청 합계와 구역 라벨을 따로 기록합니다. |

## 확인 문제

<details>
<summary>구역 제약만 없애면 800m가 배치될까요?</summary>
<p>b의 메모리가 여전히 256MiB 부족합니다.</p>
</details>

<details>
<summary>두 노드의 여유량은 언제 더해도 될까요?</summary>
<p>독립적으로 나눌 수 있는 여러 작업의 상한을 구할 때입니다. 개별 파드의 적합성은 따로 확인합니다.</p>
</details>

<details>
<summary>메모리 요청을 512MiB로 낮추고 구역 조건을 유지하면 b에 갈까요?</summary>
<p>구역 조건이 남아 있어 b는 여전히 탈락합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 복제본을 여섯 개로 늘렸는데 왜 다섯 개만 실행될까요?](02-scaling.md)
