# 02. 평소 처리량 70%가 한 구역 고장을 버틸 수 있을까요?

[← 앞 강의](01-burn.md) · [서비스 신뢰성 엔지니어링](../README.md) · [다음 강의 →](03-restore.md) · [관련 기초](../../../managed-cloud/aws-reliability/lessons/24-backlog.md) · [공식 참고 문서](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/rel_planning_for_recovery_objective_defined_recovery.html)

세 구역이 초당 100건씩 주문을 처리합니다. 초당 210건이 들어오면 평상시 여유는 90건입니다. 가장 큰 구역 한 곳을 잃는 순간 얼마나 밀릴까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 장애 구역 | 함께 멈출 범위 | 같은 장애에 영향을 받는 자원 묶음입니다. |
| 여유 처리량 | 남는 속도 | 가용 처리량에서 유입량을 뺀 값입니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 02-1. 논리 구조: 가장 큰 구역 제외**

```mermaid
flowchart LR
    A["구역별 처리 한도"] --> B["가장 큰 구역 제외"]
    B --> C["남은 처리 여유"]
```

## 3. 동작 흐름

**그림 02-2. 동작 흐름: 남은 처리 여유**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 가장 큰 구역 제외
    S->>P: zone 210
    P-->>S: margin=-10 decision=hold
    S->>P: zone 180
    P-->>S: margin=20 decision=fits
```

장애가 나기 전의 전체 처리량과 장애 뒤 두 구역의 처리량을 구분합니다. 두 번째 실행에서는 새 주문 유입만 줄입니다.

## 4. 기능 한눈에

| [실행 코드](../labs/sre_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `zone 210` | 가장 큰 구역 제외 |
| `zone 180` | 남은 처리 여유 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 남은 처리 여유

1. **Skydive에 요청** “평소 처리량 70%가 한 구역 고장을 버틸 수 있을까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 구역 크기가 60·100·40이면 어디를 뺄까요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `zone 210` 조건으로 시작한 뒤 `zone 180` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-02)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 02-1. 시작 조건

```bash
python3 platform-engineering/sre/labs/sre_lab.py zone 210
```

<!-- lab: expect match=exact -->
```text
margin=-10 decision=hold
```

### LAB 02-2. 비교 조건

```bash
python3 platform-engineering/sre/labs/sre_lab.py zone 180
```

<!-- lab: expect match=exact -->
```text
margin=20 decision=fits
```

처리 한도가 300에서 200으로 줄어듭니다. 210이면 초당 10건이 밀려 한 분에 600건이 됩니다. 유입을 180으로 줄이면 초당 20건을 추가 처리할 수 있어 밀린 600건을 없애는 데 최소 30초가 필요합니다.

## 6. 제약사항과 주의점

즉시 전환되고 재시도가 없다는 계산입니다. DB와 네트워크가 먼저 포화될 수도 있습니다. 합성 부하에서 중단 기준과 복구 순서를 정하고 실제 처리 한도를 측정합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 계산상 여유인데 큐가 늘어남 | 실패 요청이 재시도되어 유입 증가 | 원 요청과 재시도를 구분해 초당 건수를 합칩니다. |

## 확인 문제

<details>
<summary>구역 크기가 60·100·40이면 어디를 뺄까요?</summary>
<p>최악의 단일 구역 상실은 100을 제외한 경우입니다.</p>
</details>

<details>
<summary>여유가 0이면 적체가 사라질까요?</summary>
<p>새 유입만 처리하므로 기존 적체는 줄지 않습니다.</p>
</details>

<details>
<summary>완화 작업 한 가지는?</summary>
<p>중요도가 낮은 일괄 작업을 늦추고 결제 경로가 회복되는지 확인합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 5분 만에 응답이 돌아왔는데 왜 주문 접수를 미룰까요?](03-restore.md)
