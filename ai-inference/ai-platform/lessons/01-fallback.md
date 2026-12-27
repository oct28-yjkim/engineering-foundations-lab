# 01. 가장 싼 모델이 살아 있는데 왜 요청을 보류할까요?

[공용 AI 플랫폼 운영](../README.md) · [다음 강의 →](02-ledger.md) · [관련 기초](../../../ai-inference/litellm/lessons/03-routing-fallback.md) · [공식 참고 문서](https://modelcontextprotocol.io/specification/latest/basic/authorization)

서점 상담 팀은 주 모델과 예비 모델만 승인했습니다. 주 모델이 중단됐고 예비 모델의 예상 비용은 6점입니다. 별도 외부 모델은 1점에 동작합니다. 남은 예산이 5점이면 어디로 보낼까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 대체 경로 | 다음 선택지 | 주 모델을 이용할 수 없을 때 시도할 후보입니다. |
| 비용 상한 | 사용할 수 있는 양 | 예제가 요청 하나에 정한 가상 점수의 한도입니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 01-1. 논리 구조: 가용성과 잔액 대조**

```mermaid
flowchart LR
    A["팀별 허용 목록"] --> B["가용성과 잔액 대조"]
    B --> C["모델 선택 또는 보류"]
```

## 3. 동작 흐름

**그림 01-2. 동작 흐름: 모델 선택 또는 보류**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 가용성과 잔액 대조
    S->>P: fallback 5
    P-->>S: choice=hold
    S->>P: fallback 6
    P-->>S: choice=backup
```

주 모델은 멈췄고 외부 모델과 예비 모델은 둘 다 응답합니다. 팀이 허용한 후보만 남긴 다음 잔액과 비교하세요.

## 4. 기능 한눈에

| [실행 코드](../labs/ai_platform_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `fallback 5` | 가용성과 잔액 대조 |
| `fallback 6` | 모델 선택 또는 보류 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 모델 선택 또는 보류

1. **Skydive에 요청** “가장 싼 모델이 살아 있는데 왜 요청을 보류할까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 승인 목록이 비어 있다면요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `fallback 5` 조건으로 시작한 뒤 `fallback 6` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-01)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 01-1. 시작 조건

```bash
python3 ai-inference/ai-platform/labs/ai_platform_lab.py fallback 5
```

<!-- lab: expect match=exact -->
```text
choice=hold
```

### LAB 01-2. 비교 조건

```bash
python3 ai-inference/ai-platform/labs/ai_platform_lab.py fallback 6
```

<!-- lab: expect match=exact -->
```text
choice=backup
```

먼저 허용 목록을 순회하므로 외부 모델은 후보에 들어오지 않습니다. 남은 5점으로는 예비 모델을 쓸 수 없어 보류합니다. 6점이면 예비 모델까지 선택할 수 있습니다. 주 모델이 돌아오면 비용과 가용성을 다시 확인합니다.

## 6. 제약사항과 주의점

가격은 가상 점수입니다. 동시에 들어온 요청이 같은 잔액을 볼 수 있습니다. 실제 운영에서는 예약과 정산을 분리하고 동시 차감을 시험합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 대체 모델도 선택되지 않음 | 가격 정보가 없거나 예산 부족 | 모델별 허용·가용·비용 조건을 따로 기록합니다. |

## 확인 문제

<details>
<summary>승인 목록이 비어 있다면요?</summary>
<p>요청을 보류합니다. 임의의 외부 모델을 추가하지 않습니다.</p>
</details>

<details>
<summary>더 싼 모델을 항상 먼저 고를까요?</summary>
<p>이 코드는 승인된 순서를 따릅니다. 가격은 통과 조건입니다.</p>
</details>

<details>
<summary>모델 사용 승인이 도구 호출 승인도 뜻하나요?</summary>
<p>도구의 대상과 동작별 권한을 별도로 확인합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 한 질문에 비용 기록이 세 번 왔습니다. 얼마를 정산할까요?](02-ledger.md)
