# 02. 한 질문에 비용 기록이 세 번 왔습니다. 얼마를 정산할까요?

[← 앞 강의](01-fallback.md) · [공용 AI 플랫폼 운영](../README.md) · [다음 강의 →](03-trace.md) · [관련 기초](../../../ai-inference/litellm/lessons/04-virtual-keys-budgets.md) · [공식 참고 문서](https://prometheus.io/docs/practices/instrumentation/)

books 팀의 요청 42가 첫 시도에 2점, 두 번째에 6점을 소비했습니다. 두 번째 청구 이벤트가 재전송됩니다. help 팀에도 번호가 42인 별도 요청이 있습니다. 어떤 필드를 조합해야 중복 청구를 피할까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 논리 요청 | 사용자의 질문 한 건 | 모델을 다시 호출해도 같은 질문으로 추적하는 단위입니다. |
| 시도 ID | 호출 한 번의 번호 | 실제 과금이 일어날 수 있는 호출을 구분합니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 02-1. 논리 구조: 팀·요청·시도 키 대조**

```mermaid
flowchart LR
    A["공급자별 시도 기록"] --> B["팀·요청·시도 키 대조"]
    B --> C["팀별 사용액"]
```

## 3. 동작 흐름

**그림 02-2. 동작 흐름: 팀별 사용액**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 팀·요청·시도 키 대조
    S->>P: bill 0
    P-->>S: events=3 books=8 help=3
    S->>P: bill 2
    P-->>S: events=5 books=8 help=3
```

요청 번호가 같더라도 팀이 다르면 별도 원장에 적습니다. 같은 팀 안에서는 시도가 다른지, 같은 알림을 다시 받았는지 구별하세요.

## 4. 기능 한눈에

| [실행 코드](../labs/ai_platform_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `bill 0` | 팀·요청·시도 키 대조 |
| `bill 2` | 팀별 사용액 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 팀별 사용액

1. **Skydive에 요청** “한 질문에 비용 기록이 세 번 왔습니다. 얼마를 정산할까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 실패한 호출도 언제나 청구되나요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `bill 0` 조건으로 시작한 뒤 `bill 2` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-02)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 02-1. 시작 조건

```bash
python3 ai-inference/ai-platform/labs/ai_platform_lab.py bill 0
```

<!-- lab: expect match=exact -->
```text
events=3 books=8 help=3
```

### LAB 02-2. 비교 조건

```bash
python3 ai-inference/ai-platform/labs/ai_platform_lab.py bill 2
```

<!-- lab: expect match=exact -->
```text
events=5 books=8 help=3
```

같은 시도의 기록을 두 번 더 전달해도 books는 8점, help는 3점입니다. 요청 ID만으로 중복을 없애면 다른 팀의 사용과 두 번째 시도가 사라질 수 있습니다. 같은 키에 금액이 다르면 계산을 중단하고 대조합니다.

## 6. 제약사항과 주의점

시도별 금액이 확정됐다는 가정입니다. 정정·환불은 별도 거래로 설계해야 합니다. 공급자 정산서와 내부 원장의 차액을 팀·기간별로 확인합니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 재시도 뒤 팀 비용이 낮아짐 | 질문 번호 하나만 키로 사용 | 공급자별 호출 식별자와 팀 식별자를 보존했는지 봅니다. |

## 확인 문제

<details>
<summary>실패한 호출도 언제나 청구되나요?</summary>
<p>실제 청구 정책을 확인합니다. 여기서는 도착한 확정 비용만 더합니다.</p>
</details>

<details>
<summary>같은 시도에 6점과 7점이 오면요?</summary>
<p>충돌로 처리합니다. 마지막 값으로 조용히 덮지 않습니다.</p>
</details>

<details>
<summary>프로세스를 재시작하면 중복 방지가 유지될까요?</summary>
<p>여기서는 메모리만 씁니다. 장기 원장에는 고유 제약과 재처리 기록이 필요합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [다음 질문 · 도구 호출 로그가 있는데 왜 상담 기록에는 빠져 있을까요?](03-trace.md)
