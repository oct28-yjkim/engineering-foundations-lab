# 06. 챗봇은 언제 재고를 조회하고 언제 멈출까요?

[← 05강](05-evaluation.md) · [과정 안내](../README.md) · [07강 →](07-approval.md)

“오늘 서울에서 다섯 개를 받을 수 있나요?” [기존 창고 예제](../../mcp-gateway-registry/lessons/00-virtual-tools.md)에서 `widget-a`는 서울에 7개, 부산에 2개 있습니다. 재고를 한 번 확인하면 답할 수 있는데 챗봇이 같은 질문을 계속 반복한다면 누가 멈춰야 할까요?

이번 실험에서는 모델이 제안할 행동을 미리 적습니다. 파이썬이 그 행동을 실제로 실행할지 결정하고, 어떤 이유로 멈췄는지 남깁니다.

[용어 사전](../glossary.md) · [AI Engineering from Scratch 14단계 01강](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/14-agent-engineering/01-the-agent-loop/docs/en.md) · [출처와 이용 조건](../sources.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 에이전트 루프 | 확인하고 다음 행동 고르기 | 행동을 선택하고 결과를 기록한 뒤 종료 여부를 정하는 반복입니다. |
| 관찰 | 창고에서 받은 답 | 이번 요청에서 조회한 수량입니다. |
| 단계 한도 | 남은 차례 | 조회와 종료 판단을 포함해 실행할 단계 수의 상한입니다. |

## 2. 구조

**그림 06-1. 물리 구조: 고정 행동 목록과 지역별 수량 조회**

```mermaid
flowchart TB
    subgraph PC["로컬 PC · Python 프로세스"]
    S["shop.py"] -->|"호출"| M["booking.py"]
    M -->|"지역과 품목 확인"| D[("가상 창고 두 곳")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class S,M proc
    class D store
```

**그림 06-2. 논리 구조: 조회 근거가 있는 경우만 답하기**

```mermaid
flowchart LR
    A["제안된 행동"] -->|"허용된 조회"| L["재고 조회"]
    L -->|"결과 기록"| O["수량"]
    O -->|"다음 단계에서 종료"| F["필요 수량과 비교"]
    A -->|"한도 초과 또는 허용 밖"| B["중단"]
```

`lookup`은 지점과 상품으로 수량을 읽고, `finish`는 직전 조회 결과로 답합니다. `reserve`는 이 조회 전용 프로그램이 수행할 수 있는 행동에 없습니다.

## 3. 동작 흐름

**그림 06-3. 동작 흐름: 같은 요청에 두 단계를 쓰는 경우**

```mermaid
sequenceDiagram
    autonumber
    participant P as 행동 목록
    participant A as 실행기
    participant S as 서울 창고
    P->>A: lookup
    A->>S: widget-a 조회
    S-->>A: 7개
    P->>A: finish
    Note over A: 7개가 5개 이상이므로 충분
```

단계 한도는 2입니다. 정상 경로는 조회와 종료에 각각 한 단계를 씁니다. 도구를 호출한 횟수는 한 번입니다. `finish`만 주어졌을 때 숫자를 지어내지 않고 멈추는지도 확인합니다.

## 4. 기능 한눈에

| 실습 코드 | 확인할 내용 |
| --- | --- |
| `loop(request, actions, limit=2)` | 미리 정한 행동을 순서대로 검사합니다. |
| `STOCK` | 도시와 상품 조합으로 조회하는 가짜 재고 도구입니다. |
| `calls` | 실제로 조회에 들어간 횟수입니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　질문에 포함된 상품 정보 → 재고 조회를 호출하거나 보류한 이유

1. **Skydive에 요청** “이 실습에서 ‘질문에 포함된 상품 정보’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 06-1. 도시만 바꾸고 요청하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `seoul result=enough calls=1`인지 확인하세요. “**재고 조회를 호출하거나 보류한 이유**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 수량이 0이면 관찰이 없다는 뜻일까요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비](../README.md#실습-준비)를 마친 뒤 저장소 최상위 폴더에서 실행합니다. [명령을 처리하는 코드](../labs/shop.py) · [이번 강의의 함수](../labs/booking.py)

### LAB 06-1. 도시만 바꾸고 요청하기

두 지역 모두 다섯 개를 요청하고 같은 두 단계를 실행합니다.

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py lookup
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
seoul result=enough calls=1
busan result=short calls=1
```

서울은 충분하고 부산은 부족합니다. `calls=1`은 두 단계 중 하나만 창고를 조회했다는 뜻입니다.

### LAB 06-2. 세 가지 중단 이유 구별하기

조회 없이 종료, 조회만 세 번, 예약 제안 세 가지를 비교합니다.

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py stop
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
finish result=no-evidence calls=0
lookup result=limit calls=2
reserve result=blocked calls=0
```

처음에는 관찰이 없어 `no-evidence`입니다. 두 번째는 두 번 조회한 뒤 세 번째 행동 직전에 한도를 만나 `limit`입니다. 마지막은 `blocked`로 끝나며 어떤 예약도 만들지 않습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 행동을 미리 지정 | 모델이 다음 행동을 생성하지 않습니다. | 실제 모델을 연결할 때에도 검증과 한도는 실행기에 둡니다. |
| 호출 횟수만 제한 | 한 번의 호출이 오래 걸릴 수 있습니다. | 전체 기한과 호출별 시간 제한도 별도로 측정합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 몇 개 있는지 묻는데 답이 없음 | 조회 전에 종료 제안 | `calls=0`과 종료 이유를 함께 확인합니다. |
| 조회를 두 번 하고도 답이 없음 | 두 번째 행동도 조회였음 | 단계가 소진되기 전에 finish가 있는지 봅니다. |

## 확인 문제

<details>
<summary>수량이 0이면 관찰이 없다는 뜻일까요?</summary>
<p>0개라는 결과와 조회하지 않은 상태는 다릅니다.</p>
</details>

<details>
<summary>두 단계를 쓰면 도구도 두 번 호출했나요?</summary>
<p>종료 판단에는 도구가 필요 없습니다.</p>
</details>

<details>
<summary>두 역할이 나눠 검산한다면요?</summary>
<p>조회 담당이 지역과 수량을 남기고 검산 담당은 요청한 지점과 수량이 일치하는지 대조합니다. 역할을 나눠도 요청 전체의 한도를 유지합니다.</p>
</details>

[MCP 첫 호출](../../mcp/lessons/00-overview-first-call.md)에서는 실제 도구와 연결합니다. 다음 강의에서는 수량을 읽는 일과 재고를 변경하는 일을 분리합니다.

---

[← 05강](05-evaluation.md) · [과정 안내](../README.md) · [07강 →](07-approval.md)
