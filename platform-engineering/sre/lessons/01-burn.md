# 01. 한 시간 오류율이 높아도 지금 당직자를 깨워야 할까요?

[서비스 신뢰성 엔지니어링](../README.md) · [다음 강의 →](02-reserve.md) · [관련 기초](../../../managed-cloud/gcp-reliability/lessons/20-slo.md) · [공식 참고 문서](https://sre.google/workbook/alerting-on-slos/)

30일 기준 요청 성공률 목표가 99.9%입니다. 앞선 55분에 11,000건 중 180건이 실패했습니다. 마지막 5분은 1,000건입니다. 최근에도 문제가 진행 중인지 두 구간으로 판단해 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 오류 예산 | 허용 실패 비중 | 여기서는 100%에서 99.9%를 뺀 0.1%입니다. |
| 소진 속도 | 허용치의 몇 배인지 | 관측 오류율을 허용 오류율로 나눕니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 01-1. 논리 구조: 각 구간의 예산 소진 속도**

```mermaid
flowchart LR
    A["시간대별 실패 건수"] --> B["각 구간의 예산 소진 속도"]
    B --> C["즉시 호출 여부"]
```

## 3. 동작 흐름

**그림 01-2. 동작 흐름: 즉시 호출 여부**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 각 구간의 예산 소진 속도
    S->>P: alert 1
    P-->>S: hour=15.08 five_min=1.00 decision=wait
    S->>P: alert 20
    P-->>S: hour=16.67 five_min=20.00 decision=page
```

시간당 실패 건수에는 마지막 5분도 들어갑니다. 앞의 180건에 최근 실패를 한 번만 더하세요.

## 4. 기능 한눈에

| [실행 코드](../labs/sre_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `alert 1` | 각 구간의 예산 소진 속도 |
| `alert 20` | 즉시 호출 여부 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 즉시 호출 여부

1. **Skydive에 요청** “한 시간 오류율이 높아도 지금 당직자를 깨워야 할까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 오류가 줄면 사고를 닫아도 될까요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `alert 1` 조건으로 시작한 뒤 `alert 20` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-01)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 01-1. 시작 조건

```bash
python3 platform-engineering/sre/labs/sre_lab.py alert 1
```

<!-- lab: expect match=exact -->
```text
hour=15.08 five_min=1.00 decision=wait
```

### LAB 01-2. 비교 조건

```bash
python3 platform-engineering/sre/labs/sre_lab.py alert 20
```

<!-- lab: expect match=exact -->
```text
hour=16.67 five_min=20.00 decision=page
```

한 시간에는 마지막 5분도 포함됩니다. 첫 조건은 181 ÷ 12,000 ÷ 0.001로 약 15.08배지만 최근은 1배입니다. 둘째는 약 16.67배와 20배입니다. 두 값이 모두 14.4배를 초과할 때만 즉시 호출합니다. 30일간 트래픽이 균등하면 한 시간에 예산 2%를 쓰는 속도입니다.

## 6. 제약사항과 주의점

트래픽이 없거나 구간별 수집이 끊기면 정상이라고 판정할 수 없습니다. 지표 누락을 따로 감지하고 조용한 서비스는 합성 요청과 함께 봅니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 대시보드와 값이 다름 | 각 분의 오류율을 단순 평균 | 실패 합계와 전체 요청 합계를 구간마다 먼저 계산합니다. |

## 확인 문제

<details>
<summary>오류가 줄면 사고를 닫아도 될까요?</summary>
<p>호출 보류와 사고 종료는 다른 결정입니다. 복구와 누적 영향까지 확인합니다.</p>
</details>

<details>
<summary>왜 14.4배인가요?</summary>
<p>30일 × 24시간 × 0.02 = 14.4입니다. 관찰 기간을 바꾸면 다시 계산합니다.</p>
</details>

<details>
<summary>어느 구간이 0건이라면요?</summary>
<p>분모가 없어 unknown으로 남기고 계측부터 확인합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 평소 처리량 70%가 한 구역 고장을 버틸 수 있을까요?](02-reserve.md)
