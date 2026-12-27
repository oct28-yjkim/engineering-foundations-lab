# 03. 신규 버전 오류가 0건이어도 왜 배포를 보류할까요?

[← 앞 강의](02-fleet.md) · [GitOps와 지속적 배포](../README.md) · [전체 연습](../curriculum.md) · [관련 기초](../../../managed-cloud/gcp-reliability/lessons/17-canary.md) · [공식 참고 문서](https://argo-rollouts.readthedocs.io/en/stable/features/analysis/)

서점 결제의 후보 버전을 점검합니다. 최소 요청 50건, 허용 오류율 3%라는 연습 기준을 정했습니다. 관측이 전혀 없는 상태와 요청 100건이 들어온 상태에서 각각 어떤 결정을 내려야 할까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 카나리 | 일부 요청에 시험 | 신규 버전에 한정된 트래픽을 보냅니다. |
| AnalysisRun | 분석 실행 기록 | 지표 검사 결과에 따라 배포 진행 여부를 정할 때 사용합니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 03-1. 논리 구조: 표본과 오류율 검사**

```mermaid
flowchart LR
    A["후보 요청 집계"] --> B["표본과 오류율 검사"]
    B --> C["진행·보류·중단"]
```

## 3. 동작 흐름

**그림 03-2. 동작 흐름: 진행·보류·중단**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 표본과 오류율 검사
    S->>P: canary 0
    P-->>S: candidate=0 errors=0 decision=pause
    S->>P: canary 100
    P-->>S: candidate=100 errors=5 decision=abort
```

오류율을 나누기 전에 후보에 실제로 전달된 요청이 있는지 봅니다. 표본이 부족할 때와 결함이 확인된 때의 조치를 구분하세요.

## 4. 기능 한눈에

| [실행 코드](../labs/gitops_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `canary 0` | 표본과 오류율 검사 |
| `canary 100` | 진행·보류·중단 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 진행·보류·중단

1. **Skydive에 요청** “신규 버전 오류가 0건이어도 왜 배포를 보류할까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 49건 모두 성공하면요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `canary 0` 조건으로 시작한 뒤 `canary 100` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-03)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 03-1. 시작 조건

```bash
python3 platform-engineering/gitops/labs/gitops_lab.py canary 0
```

<!-- lab: expect match=exact -->
```text
candidate=0 errors=0 decision=pause
```

### LAB 03-2. 비교 조건

```bash
python3 platform-engineering/gitops/labs/gitops_lab.py canary 100
```

<!-- lab: expect match=exact -->
```text
candidate=100 errors=5 decision=abort
```

기존 명령은 실패 수를 요청 20건당 한 건으로 정합니다. 이제 실패 수를 직접 정해 보세요. 49건 중 0건이 실패한 경우와 50건 중 1건이 실패한 경우 중 어느 쪽을 승인하시겠습니까?

The default command sets one failure per 20 requests. Override the failure count. Which run would you approve, zero failures out of 49 or one out of 50?

### LAB 03-3. 표본과 오류를 분리하기 / Separate sample size from failures

```bash
python3 platform-engineering/gitops/labs/gitops_lab.py canary 49 --errors 0
python3 platform-engineering/gitops/labs/gitops_lab.py canary 50 --errors 1
python3 platform-engineering/gitops/labs/gitops_lab.py canary 100 --errors 3
python3 platform-engineering/gitops/labs/gitops_lab.py canary 100 --errors 4
```

<!-- lab: expect match=exact -->
```text
candidate=49 errors=0 decision=pause
candidate=50 errors=1 decision=advance
candidate=100 errors=3 decision=advance
candidate=100 errors=4 decision=abort
```

49건에서는 표본이 모자랍니다. 50건 중 1건은 2%로 통과합니다. 100건 중 3건은 기준을 충족하고 4건부터 중단합니다.

The first run lacks enough samples. One failure in 50 is 2% and passes. At 100 requests, three failures pass and four stop the rollout.

<details markdown="1">
<summary>실패가 2건이면 몇 건부터 통과할까요? / With two failures, how many requests do we need?</summary>

66건에서는 약 3.03%, 67건에서는 약 2.99%입니다. 반올림 전 비율을 기준으로 67건부터 통과합니다.

At 66 requests the rate is about 3.03%. At 67 it is about 2.99%. Compare the unrounded rate to the threshold.

</details>

## 6. 제약사항과 주의점

요청 수만 검사하면 특정 시간대나 고객군이 빠질 수 있습니다. 최소 관측 시간과 대표 경로를 별도로 정합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 전체 성공률은 높은데 후보가 중단됨 | 기존 버전 요청이 전체 분모의 대부분 | 버전별 오류 수와 요청 수를 각각 확인합니다. |

## 확인 문제

<details>
<summary>49건 모두 성공하면요?</summary>
<p>최소 50건을 채울 때까지 보류합니다.</p>
</details>

<details>
<summary>왜 오류율보다 표본 수부터 볼까요?</summary>
<p>관측이 없는 경우와 오류가 없는 경우를 구분하기 위해서입니다.</p>
</details>

<details>
<summary>배포 중단은 데이터 복구까지 뜻할까요?</summary>
<p>기록된 주문은 남습니다. 재처리 키와 금액을 별도로 검산해야 합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [추가 상황 풀기](../curriculum.md)
