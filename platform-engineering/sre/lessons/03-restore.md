# 03. 5분 만에 응답이 돌아왔는데 왜 주문 접수를 미룰까요?

[← 앞 강의](02-reserve.md) · [서비스 신뢰성 엔지니어링](../README.md) · [전체 연습](../curriculum.md) · [관련 기초](../../../managed-cloud/gcp-reliability/lessons/14-recovery.md) · [공식 참고 문서](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/rel_planning_for_recovery_objective_defined_recovery.html)

장애 후 매분 읽기를 확인한 결과는 성공, 실패, 성공, 성공, 성공입니다. 복구 확인 목표는 6분 이내이고 잃어도 되는 데이터 구간은 최대 2분입니다. 장애 4분 전의 기록까지만 복원했다면 접수를 재개할까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| RTO | 시간 목표 | 서비스를 복구하기까지 허용하는 시간입니다. |
| RPO | 기록 시점 목표 | 장애 발생 전 어느 시점까지 데이터를 복원해야 하는지를 정합니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 03-1. 논리 구조: 연속 성공과 데이터 시점 대조**

```mermaid
flowchart LR
    A["복구 기록"] --> B["연속 성공과 데이터 시점 대조"]
    B --> C["접수 재개 판단"]
```

## 3. 동작 흐름

**그림 03-2. 동작 흐름: 접수 재개 판단**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 연속 성공과 데이터 시점 대조
    S->>P: restore 4
    P-->>S: confirmed_min=5 gap_min=4 resume=False
    S->>P: restore 2
    P-->>S: confirmed_min=5 gap_min=2 resume=True
```

실패가 나타나면 연속 성공 횟수를 다시 셉니다. 다섯 관측값은 고정하고 마지막으로 복원한 기록의 시점만 바꿉니다.

## 4. 기능 한눈에

| [실행 코드](../labs/sre_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `restore 4` | 연속 성공과 데이터 시점 대조 |
| `restore 2` | 접수 재개 판단 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 접수 재개 판단

1. **Skydive에 요청** “5분 만에 응답이 돌아왔는데 왜 주문 접수를 미룰까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 첫 성공을 복구 시각으로 잡으면요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `restore 4` 조건으로 시작한 뒤 `restore 2` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-03)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 03-1. 시작 조건

```bash
python3 platform-engineering/sre/labs/sre_lab.py restore 4
```

<!-- lab: expect match=exact -->
```text
confirmed_min=5 gap_min=4 resume=False
```

### LAB 03-2. 비교 조건

```bash
python3 platform-engineering/sre/labs/sre_lab.py restore 2
```

<!-- lab: expect match=exact -->
```text
confirmed_min=5 gap_min=2 resume=True
```

연속 세 번 성공한 사실은 5분째에 확인됩니다. 두 실행은 응답 기록이 같아도 복원 시점에 따라 결론이 갈립니다. 경계인 2분은 이 연습 기준을 만족합니다. 실제 재개 전에는 주문 ID와 결제 합계, 미처리 이벤트를 대조합니다.

## 6. 제약사항과 주의점

분 단위 모의 확인입니다. 복원 시점 차이가 실제 누락 건수와 일치하지 않을 수 있습니다. 마지막 연속 커밋과 원장 대조 결과를 사고 기록에 함께 남깁니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 헬스 체크만 성공 | 업무 데이터 검증 누락 | 대표 주문 조회와 원장 합계를 별도 조건으로 둡니다. |

## 확인 문제

<details>
<summary>첫 성공을 복구 시각으로 잡으면요?</summary>
<p>2분째 다시 실패한 기록을 놓칩니다.</p>
</details>

<details>
<summary>성공 두 번 뒤 관측이 끝나면요?</summary>
<p>이 규칙에서는 확인 시각이 정해지지 않습니다.</p>
</details>

<details>
<summary>복구 목표를 모두 만족하면 다른 점검이 필요할까요?</summary>
<p>이 모형은 시간만 검사합니다. 중복·누락과 기능별 일관성도 점검합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [추가 상황 풀기](../curriculum.md)
