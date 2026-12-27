# 03. 한 번은 퇴거됐는데 두 번째 파드는 왜 기다릴까요?

[← 앞 강의](02-scaling.md) · [Kubernetes 운영 심화](../README.md) · [전체 연습](../curriculum.md) · [관련 기초](../../../managed-cloud/gcp-reliability/lessons/10-node-upgrade.md) · [공식 참고 문서](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/)

노드 교체 전에 준비된 파드가 네 개입니다. 최소 세 개를 유지해야 하고 교체할 노드에는 두 개가 있습니다. 나머지 노드에 한 자리만 있을 때 첫 파드의 대체본이 준비된 다음에도 교체를 계속할 수 있을까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| PDB | 자발적 중단 한도 | 퇴거 API가 허용할 수 있는 중단 수를 제한합니다. |
| drain | 노드 비우기 | 새로운 일반 배치를 차단한 뒤 대상 파드를 내보내는 작업입니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 03-1. 논리 구조: 퇴거 전 여유 확인**

```mermaid
flowchart LR
    A["교체 대상 노드"] --> B["퇴거 전 여유 확인"]
    B --> C["대체 파드 준비"]
```

## 3. 동작 흐름

**그림 03-2. 동작 흐름: 대체 파드 준비**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 퇴거 전 여유 확인
    S->>P: drain 1
    P-->>S: moved=1 remaining=1
    S->>P: drain 2
    P-->>S: moved=2 remaining=0
```

대체본이 준비될 때마다 남은 자리를 하나씩 지워 보세요. 최소 준비 수가 회복돼도 새 자리가 계속 생기지는 않습니다.

## 4. 기능 한눈에

| [실행 코드](../labs/kubernetes_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `drain 1` | 퇴거 전 여유 확인 |
| `drain 2` | 대체 파드 준비 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 대체 파드 준비

1. **Skydive에 요청** “한 번은 퇴거됐는데 두 번째 파드는 왜 기다릴까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 최소 준비 수를 4로 높이면요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `drain 1` 조건으로 시작한 뒤 `drain 2` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-03)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 03-1. 시작 조건

```bash
python3 platform-engineering/kubernetes/labs/kubernetes_lab.py drain 1
```

<!-- lab: expect match=exact -->
```text
moved=1 remaining=1
```

### LAB 03-2. 비교 조건

```bash
python3 platform-engineering/kubernetes/labs/kubernetes_lab.py drain 2
```

<!-- lab: expect match=exact -->
```text
moved=2 remaining=0
```

이 실습의 작업자는 매번 퇴거 전에 대체 자리를 확인합니다. 한 자리면 첫 대체본이 그 자리를 차지하고 둘째는 원래 노드에 남습니다. 두 자리라면 하나씩 교체한 뒤 매번 준비 수가 네 개로 돌아옵니다. 둘을 한 번에 내보내면 순간 준비 수가 2로 줄 수 있습니다.

## 6. 제약사항과 주의점

대체 자리를 미리 확보하는 조건은 이 실습의 보수적인 운영 절차입니다. PDB는 노드 고장 자체를 막지 못합니다. 실제 퇴거 허용 수와 대체본의 배치 가능성을 별도로 검사합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 여유 공간이 있어도 퇴거 대기 | 다른 파드가 이미 준비 불가 | PDB의 disruptionsAllowed와 Ready 수를 대조합니다. |

## 확인 문제

<details>
<summary>최소 준비 수를 4로 높이면요?</summary>
<p>시작 시점에 퇴거 여유가 없습니다. 추가 복제본과 수용 공간부터 검토합니다.</p>
</details>

<details>
<summary>갑작스러운 노드 고장도 똑같이 처리되나요?</summary>
<p>고장은 퇴거 승인을 기다리지 않습니다. 사전에 여러 장애 구역으로 분산해야 합니다.</p>
</details>

<details>
<summary>교체 직후 무엇을 확인하나요?</summary>
<p>남은 파드 수, 대체본의 준비 상태와 실제 주문 성공률을 함께 확인합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [추가 상황 풀기](../curriculum.md)
