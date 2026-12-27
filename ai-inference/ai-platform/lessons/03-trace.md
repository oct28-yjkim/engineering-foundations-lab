# 03. 도구 호출 로그가 있는데 왜 상담 기록에는 빠져 있을까요?

[← 앞 강의](02-ledger.md) · [공용 AI 플랫폼 운영](../README.md) · [전체 연습](../curriculum.md) · [관련 기초](../../../ai-agents/mcp-gateway-registry/backend-onboarding.md) · [공식 참고 문서](https://opentelemetry.io/docs/concepts/context-propagation/)

books 팀과 help 팀에서 모두 요청 번호 42를 사용했습니다. 게이트웨이와 모델은 books에 기록됐지만 도구 기록 한 건은 help에 속합니다. 이 세 줄을 합쳐 하나의 요청이 끝났다고 말할 수 있을까요?

## 1. 쉬운 말로 먼저

| 용어 | 쉬운 말 | 실제 뜻 |
| --- | --- | --- |
| 추적 문맥 | 요청 연결 정보 | 서비스를 거치는 동안 관련 작업을 찾는 식별 정보입니다. |
| 스팬 | 작업 구간 | 추적에 속한 한 작업의 시작·종료와 속성을 나타냅니다. |

## 2. 구조

**물리 구조: 해당 없음** — Python 표준 라이브러리로 로컬에서 두 조건을 비교합니다. 계정, 클러스터, API 키가 필요 없습니다.

**그림 03-1. 논리 구조: 팀과 요청 번호로 묶기**

```mermaid
flowchart LR
    A["단계별 기록"] --> B["팀과 요청 번호로 묶기"]
    B --> C["누락 단계 확인"]
```

## 3. 동작 흐름

**그림 03-2. 동작 흐름: 누락 단계 확인**

```mermaid
sequenceDiagram
    participant S as 실습자
    participant P as 팀과 요청 번호로 묶기
    S->>P: trace 0
    P-->>S: books_missing=tool
    S->>P: trace 1
    P-->>S: books_missing=-
```

같은 번호라도 서로 다른 팀의 기록을 합치면 빠진 단계가 가려집니다. 먼저 팀별로 묶고 나서 누락 단계를 찾습니다.

## 4. 기능 한눈에

| [실행 코드](../labs/ai_platform_lab.py)의 인자 | 확인할 점 |
| --- | --- |
| `trace 0` | 팀과 요청 번호로 묶기 |
| `trace 1` | 누락 단계 확인 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 누락 단계 확인

1. **Skydive에 요청** “도구 호출 로그가 있는데 왜 상담 기록에는 빠져 있을까요? 두 조건의 차이를 내가 먼저 예측하게 해 줘. 도구가 필요 없는 질문도 실패로 볼까요? 답을 말하기 전에 내 실행 결과에서 근거를 찾아 줘.”
2. **직접 실습** `trace 0` 조건으로 시작한 뒤 `trace 1` 조건으로 다시 실행합니다.
3. **결과 확인** 두 결과에서 달라진 값을 짚어 보고 [준비 예제](../labs/basics.md#local-03)와 비교해 판단의 근거를 설명합니다.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소 루트](../../../foundations/preparation.md)에서 Python 3.9 이상을 사용해 실행합니다.

### LAB 03-1. 시작 조건

```bash
python3 ai-inference/ai-platform/labs/ai_platform_lab.py trace 0
```

<!-- lab: expect match=exact -->
```text
books_missing=tool
```

### LAB 03-2. 비교 조건

```bash
python3 ai-inference/ai-platform/labs/ai_platform_lab.py trace 1
```

<!-- lab: expect match=exact -->
```text
books_missing=-
```

첫 결과에서 books의 tool이 빠져 있습니다. 두 번째 실행은 같은 팀의 도구 기록을 추가합니다. 대시는 기대한 세 단계가 모두 보인다는 뜻입니다. 실제로 도구가 성공했는지, 승인 범위가 맞았는지는 결과 코드와 별도로 대조합니다.

## 6. 제약사항과 주의점

이 예제는 단계의 존재만 비교합니다. 샘플링·전송 지연으로 기록이 빠질 수도 있습니다. 실제 추적에서는 trace ID와 부모 스팬을 확인하고 인증된 조직 정보를 일치시킵니다.

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 단계가 다 있는데도 결과가 잘못됨 | 도구 호출은 기록됐지만 실행이 실패 | 민감한 입력 원문 없이 오류 분류와 완료 상태를 확인합니다. |

## 확인 문제

<details>
<summary>도구가 필요 없는 질문도 실패로 볼까요?</summary>
<p>요청 종류에 맞게 기대하는 단계 집합을 먼저 정합니다.</p>
</details>

<details>
<summary>팀 ID를 전파하면 접근 통제도 되나요?</summary>
<p>추적 문맥은 권한을 증명하지 않습니다. 각 호출에서 권한을 검증합니다.</p>
</details>

<details>
<summary>요청 ID를 메트릭 라벨로 모두 넣어도 될까요?</summary>
<p>종류가 계속 늘어납니다. 개별 ID는 제한된 추적 기록에서 찾고 지표는 집계합니다.</p>
</details>

[검증 기록](../labs/validation.md) · [추가 상황 풀기](../curriculum.md)
