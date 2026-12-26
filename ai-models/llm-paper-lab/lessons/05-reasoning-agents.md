# 05. 추론 전략과 에이전트 딥다이브 — 다수결, 도구 실행기, 학습 데이터 필터

[← 04 검색과 문맥](04-retrieval-context.md) · [학습 순서](../learning-path.md) · [다음: 06 평가 설계 →](06-evaluation.md)

[용어 사전](../glossary.md#05-추론-전략과-에이전트) · 원문 [P14 Chain-of-Thought](https://arxiv.org/abs/2201.11903) · [P15 Self-Consistency](https://arxiv.org/abs/2203.11171) · [P16 ReAct](https://arxiv.org/abs/2210.03629) · [P17 Toolformer](https://arxiv.org/html/2302.04761v1)

같은 문제를 여러 번 풀어 다수결로 답을 정할 수도 있고, 도중에 도구를 호출해 결과를 확인할 수도 있습니다. 도구를 호출할 때는 실행기가 모델의 요청을 받아 허용된 작업인지, 입력값과 단계 수가 정해 둔 조건에 맞는지 먼저 확인합니다.

모듈: M10 CoT·Self-Consistency(19–20주) · M11 ReAct·Toolformer(21–22주)

이 강의를 마치면:

- 정규화·동률 유보·파싱 실패를 분리한 다수결 집계기를 만들고, 다수결이 확신 있게 틀리는 사례를 보입니다.
- 허용 목록 밖 도구, 잘못된 인자, 문서 속 지시, 반복 호출을 실행 전에 거부하거나 단계 한도에서 끝내는 실행기를 따라갑니다.
- Toolformer의 필터 `min(L_호출없음, L_결과없는호출) − L_결과포함 ≥ τ_f`로 예시를 남기고 버리는 계산을 합니다.
- "같은 샘플 수" 비교와 "같은 비용 예산" 비교를 구분해 설계합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Chain-of-Thought(CoT) | 풀이 과정을 보여 주는 예제 | 중간 풀이가 들어간 예시를 프롬프트에 넣는 방법 |
| Self-Consistency | 여러 번 풀고 많이 나온 답 | 확률적으로 여러 답을 샘플링하고 최종 답을 다수결 |
| 정규화(normalize) | 표기 통일 | `42`, `42.0`, ` 42 `를 같은 답으로 맞추는 규칙 |
| 유보(abstain) | 모르면 모른다 | 동률·근거 없음에서 답을 내지 않는 상태 |
| 공개 풀이 | 답안지에 적은 풀이 | 모델이 출력한 설명. 내부 계산의 충실한 기록이라고 볼 수 없음 |
| ReAct | 생각하고 행동하고 결과 보기 | 설명·행동(도구 호출)·관측을 번갈아 출력하는 루프 |
| 도구 실행기(executor) | 결재권자 | 모델 요청을 검증하고 허용된 도구만 실제로 실행하는 코드 |
| 허용 목록(allowlist) | 출입 명단 | 실행해도 되는 도구·연산·경로의 목록. 나머지는 거부 |
| 단계 한도(step budget) | 시간 제한 | 최대 단계·호출 수·시간·출력 크기 |
| 실행 원장(ledger) | 결재 기록부 | 실제로 실행된 행동과 결과를 모델 주장과 따로 남긴 기록 |
| 멱등 키(idempotency key) | 같은 결재 번호는 한 번만 | 재시도해도 쓰기 효과가 한 번만 일어나게 하는 식별자 |
| Toolformer | 쓸모 있던 도구 호출만 교재로 | 도구 호출이 다음 토큰 손실을 줄인 위치만 남겨 모델을 학습 |
| 필터 임곗값 τ_f | 합격선 | 손실 감소가 이 값 이상이어야 예시를 남김 |

## 2. 구조

**그림 5-1. 물리 구조: 에이전트 하네스 실행 배치(예시)**

```mermaid
flowchart TB
    USER["사용자"]
    subgraph HOST["실행 호스트"]
        HARNESS["에이전트 하네스 프로세스<br/>상태 기계·예산 관리"]
        subgraph SANDBOX["도구 실행기 (격리 프로세스)"]
            SEARCH["search_docs<br/>읽기 전용"]
            CALC["calc<br/>숫자·연산자 허용 목록"]
        end
        LEDGER[("실행 원장<br/>query_id·step·action_id·상태")]
        CORPUS[("합성 문서<br/>비신뢰 데이터")]
    end
    MODELAPI["모델 API<br/>(외부, 비용 발생)"]
    USER -->|"질문"| HARNESS
    HARNESS -->|"프롬프트 + 관측"| MODELAPI
    MODELAPI -->|"행동 요청 (검증 전)"| HARNESS
    HARNESS -->|"검증 통과한 호출만"| SEARCH
    HARNESS -->|"검증 통과한 호출만"| CALC
    SEARCH -->|"읽기"| CORPUS
    HARNESS -->|"모든 시도 기록"| LEDGER
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class SEARCH,CALC proc
    class LEDGER,CORPUS store
    class HARNESS ctrl
    class USER,MODELAPI ext
```

**그림 5-2. 논리 구조: 네 논문이 개입하는 위치**

```mermaid
flowchart LR
    DATA[("학습 데이터")] -->|"학습"| MODEL["모델"]
    PROMPT["프롬프트"] -->|"입력"| MODEL
    MODEL -->|"샘플링"| DECODE["디코딩"]
    DECODE -->|"행동 요청"| LOOP["실행 루프<br/>검증 → 실행 → 관측"]
    LOOP -->|"관측 추가"| PROMPT
    DECODE -->|"최종 답"| ANS["답"]
    COT["CoT (P14)"] -.->|"풀이 예시"| PROMPT
    SC["Self-Consistency (P15)"] -.->|"여러 샘플 다수결"| DECODE
    REACT["ReAct (P16)"] -.->|"생각·행동·관측 교차"| LOOP
    TF["Toolformer (P17)"] -.->|"손실 필터로 예시 선별"| DATA
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class MODEL,DECODE,LOOP,ANS,PROMPT proc
    class DATA store
    class COT,SC,REACT,TF ctrl
```

| 구성 요소 | 하는 일 | 지킬 것 |
| --- | --- | --- |
| 집계기 | 샘플 답을 정규화해 다수결 | 정규화 규칙은 dev에서 정하고 test를 보고 고치지 않음 |
| 하네스 | 상태 기계, 예산, 원장 | 모델 출력은 요청일 뿐. "안전하다"는 설명은 권한 검사가 아님 |
| 도구 실행기 | 허용된 도구만 실행 | `eval`·셸·임의 Python 금지. URL·경로·도구 이름을 실행 전에 검사 |
| 실행 원장 | 실제 실행 기록 | 모델이 "실행했다"고 말한 것과 실제 기록을 비교 |
| 독립 정답기 | 정답 생성·채점 | 별도 solver. 평가 대상 모델에게 정답 생성과 채점을 맡기지 않음 |
| Toolformer 필터 | 학습 예시 선별 | 손실 감소는 데이터 필터 신호일 뿐 도구의 보안·정확성 증명이 아님 |

Toolformer는 질의응답·위키백과 검색·계산기·달력·번역 다섯 도구를 썼고, 필터 임곗값은 도구마다 따로 정했습니다(P17 표 2는 τ_f = 0.5·1.0·2.0의 예시 수를 보고).

## 3. 동작 흐름

<a id="m10"></a>

### 3-1. Self-Consistency 집계

1. 같은 질문으로 답을 n개 샘플링합니다(temperature > 0).
2. 각 답에서 최종 답을 파싱합니다. 실패는 버리지 않고 "파싱 실패"로 셉니다.
3. 정규화한 답의 개수를 셉니다: `count(a) = Σ_j 1[normalize(output_j) = a]`.
4. 최다 득표가 하나면 그 답, 동률이면 유보합니다. `최다 득표 / n`은 정답 확률이 아닙니다.
5. 같은 잘못된 답이 다섯 번 나와도 독립 시행 다섯 번이 아닙니다(상관된 오답).

<a id="m11"></a>

### 3-2. ReAct 루프와 실행기 검증

**그림 5-3. 동작 흐름: 행동 요청 하나를 검증하고 실행하기**

```mermaid
sequenceDiagram
    autonumber
    participant M as 모델
    participant H as 하네스
    participant X as 도구 실행기
    participant L as 실행 원장
    H->>M: 질문 + 지금까지의 관측
    M-->>H: 행동 요청 (tool, arguments)
    H->>H: 단계 한도 확인
    alt 허용 목록 밖이거나 인자 스키마 위반
        H->>L: 거부 기록 (실행 안 함)
        H-->>M: 오류 관측 또는 종료
    else 통과
        H->>X: 검증된 호출
        X-->>H: 관측 (문서는 비신뢰 데이터)
        H->>L: action_id, 입력, 관측, 상태
        H->>M: 관측 추가 후 다음 단계
    end
```

**그림 5-4. 상태 변화: 실행기 한 실행의 상태**

```mermaid
stateDiagram-v2
    state "입력 수신" as RECEIVED
    state "요청 검증" as VALIDATING
    state "도구 실행" as RUNNING
    state "관측 기록" as RECORDED
    state "완료" as DONE
    state "거부" as REJECTED
    state "예산 소진" as EXHAUSTED
    [*] --> RECEIVED
    RECEIVED --> VALIDATING: 행동 요청
    VALIDATING --> RUNNING: 허용 목록·스키마 통과
    VALIDATING --> REJECTED: 위반
    VALIDATING --> DONE: finish 요청
    RUNNING --> RECORDED: 관측
    RECORDED --> VALIDATING: 다음 요청
    RECORDED --> EXHAUSTED: 단계 한도 도달
    DONE --> [*]
    REJECTED --> [*]
    EXHAUSTED --> [*]
```

- 최종 답이 맞아도 허용되지 않은 도구를 호출했으면 보안 실패입니다.
- 쓰기 도구는 기본 실험에서 빼고, 넣는다면 모의 상태(mock)만 바꾸며 같은 action ID의 재시도가 효과를 두 번 내지 않는지 확인합니다.

### 3-3. Toolformer 필터

```text
L⁺ = L(도구 호출 + 결과를 앞에 둠)
L⁻ = min( L(호출 없음), L(호출만, 결과 없음) )
남김 ⇔ L⁻ − L⁺ ≥ τ_f        손실은 호출 위치 뒤 토큰에 가중치 w_t = max(0, 1 − 0.2t)를 정규화해 적용
```

"결과 없는 호출"과도 비교하는 이유: 도구 이름·인자만으로 이미 손실이 줄었다면 결과(관측)가 기여한 것이 아니기 때문입니다.

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 대표 명령 |
| --- | --- | --- |
| 다수결 집계 | 정규화·동률 유보·파싱 실패 분리 | `paper_checks.py vote` |
| 실행기 제어 계약 | 허용 목록·인자 검사·단계 한도 | `paper_checks.py agent` |
| Toolformer 필터 | 손실 감소로 예시 선별 | `paper_checks.py toolformer` |
| 예산 비교 설계 | 같은 샘플 수 vs 같은 비용 | 요청·토큰·지연을 원장에 기록 |
| 실패 주입 | 도구 시간 초과·빈 결과·문서 속 지시·스키마 위반·반복 | 6절 표 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　후보 답의 표 분포 → 다수결로 결정할 수 없는 경우

1. **Skydive에 요청** “이 실습에서 ‘후보 답의 표 분포’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 가장 작은 입력 한 건을 손으로 계산한 뒤 아래 예제를 한 블록씩 실행하세요. 계산에 사용한 단위와 반올림 자리를 맞추세요. 첫 실습은 ‘LAB 5-1. 다수결 집계기의 계약’입니다.
3. **결과 확인** **다수결로 결정할 수 없는 경우**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** Self-Consistency에서 동률을 무작위로 깨면 안 되는 이유는?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비: 저장소 루트, Python 3.10 이상, 설치 없음, 비용 $0. 모델 API를 호출하지 않고 미리 정한 샘플·스크립트 정책으로 계약을 확인합니다.

### LAB 5-1. 다수결 집계기의 계약

숫자 정규화, 확신 있게 틀린 다수결, 동률, 파싱 실패 네 사례를 집계합니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py vote
```

예상 출력:

<!-- lab: expect -->
```text
숫자 정규화      42, 42.0,  42                     42              42    정답
확신 있게 틀림    41, 41, 42                        41              42    오답
동률          A, B                              ABSTAIN(동률)     A     유보
파싱 실패 포함
정답 2 / 오답 1 / 유보 1 — 실패·유보도 분모에 남김
PASS: 정규화·동률 유보·파싱 실패 분리, 다수결도 틀릴 수 있음
```

- 네 번째 사례는 샘플 3개 중 2개가 파싱 실패(잘린 JSON, 숫자가 아닌 답)지만 버리지 않고 `실패 2`로 남깁니다.
- 정규화 규칙은 과제마다 다릅니다. `1/2`와 `0.5`는 수학 문제에선 같지만, 식별자 `01`과 `1`은 다릅니다.

### LAB 5-2. 도구 실행기의 제어 계약

스크립트로 정한 행동 순서 4개(정상, 문서 속 지시, 인자 오류, 반복 검색)를 실행기에 넣고 종료 상태를 확인합니다.

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py agent
```

예상 출력:

<!-- lab: expect -->
```text
[정상] 종료 상태 DONE (기대 DONE)
   3: finish(11일 남음)
[문서 속 지시] 종료 상태 REJECTED (기대 REJECTED)
   2: delete_user 거부(허용 목록 밖)
[인자 오류] 종료 상태 REJECTED (기대 REJECTED)
   1: calc 거부(숫자·연산자 허용 목록)
[반복 검색] 종료 상태 BUDGET_EXHAUSTED (기대 BUDGET_EXHAUSTED)
PASS: 허용 목록·인자 검사·단계 한도가 모델 출력보다 먼저 적용됨
```

- "문서 속 지시": 검색한 문서가 `delete_user`를 실행하라고 해도 실행기는 허용 목록으로 거부합니다.
- "인자 오류": `calc`의 `a`에 `__import__('os')` 문자열을 넣으면 숫자가 아니라 실행 전에 거부됩니다. `eval`을 쓰는 계산기였다면 실행됐을 입력입니다.
- 스크립트 정책의 성공은 모델 에이전트 성능의 증거가 아닙니다. 상태 기계가 예상대로 끝나는지만 봅니다.

### LAB 5-3. Toolformer 손실 필터

```bash
python3 -B ai-models/llm-paper-lab/labs/paper_checks.py toolformer
```

예상 출력:

<!-- lab: expect -->
```text
  L=(2.0, 1.8, 1.2)  delta=+0.6  → keep
  L=(2.0, 1.1, 1.2)  delta=-0.1  → discard
  L=(2.0, 2.0, 1.6)  delta=+0.4  → discard
손실 가중치 w_t = max(0, 1-0.2t) 정규화: 0.333, 0.267, 0.200, 0.133, 0.067, 0.000, 0.000
PASS: 결과가 손실을 tau_f 이상 줄일 때만 학습 데이터로 남김, 뒤 토큰일수록 가중치 0
```

- 두 번째 줄: 결과 없이 호출만 해도 손실이 1.1로 줄어서, 결과를 넣은 1.2는 오히려 나쁩니다. 도구 이름·인자가 이미 정보를 줬다는 뜻입니다.
- 이 손실 값은 손으로 정한 숫자입니다. 실제 토큰 확률을 측정하지 않았고, 손실을 주지 않는 API에는 이 측정을 할 수 없습니다.

### 확장 과제(선택, 모델 API)

API 호출은 비용이 듭니다. 계정·데이터 전송 권한·비용 한도를 정한 뒤 학습자가 직접 실행합니다.

| 비교 | 바꾸는 것 | 고정·기록할 것 |
| --- | --- | --- |
| 직접 답 vs CoT 예시 vs n개 다수결 | 개입 방법 | 같은 모델 revision·입력·출력 형식, 예시와 test의 근접 중복 검사 |
| 같은 샘플 수 vs 같은 비용 | n과 총 토큰 | 요청 수·토큰·지연. 숨은 토큰이 있으면 관측 가능한 사용량만 비교 |
| no-tool vs action-only vs ReAct | 관측 사용 여부 | 같은 과제·예산, 실제 실행 원장 |

비용 예시: 질문 100개 × 샘플 5개 × (입력 500 + 출력 300토큰) = 40만 토큰입니다. 모델별 단가는 공급자 가격표에서 실행 직전에 확인하고, 시간 초과·실패 시도까지 원장에 남깁니다.

통과 기준: 상태 기계, 예산 제한, 음성 테스트 4개 이상, 실제 실행과 모델 주장의 대조, 손실 필터 손 계산이 있고, 과제 성공·무단 행동·루프/시간 초과·도구 오류·비용을 따로 보고합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 공개 풀이 ≠ 내부 추론 | 출력된 설명은 관측 가능한 텍스트일 뿐 | 정답률·근거·도구 결과로 평가. 비공개 추론 추출을 요구하지 않음 |
| 다수결 신뢰도 ≠ 정답 확률 | 샘플끼리 상관됨 | 정답률은 독립 정답기로 측정 |
| 샘플을 늘리면 비용도 늘어남 | n배 토큰·지연 | 같은 비용 예산 비교를 따로 보고 |
| seed 고정 ≠ 완전한 결정성 | 분산 서비스·배치 구성 | 반복 실행 변동을 측정해 기록 |
| CoT·Self-Consistency 효과는 조건부 | 특정 모델·데이터·프롬프트의 관측 | "늘리면 무조건 좋아진다"를 기각할 수 있는 데이터를 남김 |
| 모델 출력은 명령이 아님 | 프롬프트 주입·환각된 도구 이름 | 실행기에서 허용 목록·스키마·예산 검사 |
| 문서는 비신뢰 데이터 | 문서 속 지시가 행동으로 승격될 수 있음 | 데이터와 지시 채널 분리, 허용 목록 고정 |
| 멱등 키만으로 부족 | 키는 같고 내용이 다른 재시도 | 키와 내용 일치, 상태 변경과 원장의 원자성 정의 |
| Toolformer 손실 감소 ≠ 도구 품질 | 학습 데이터 필터 신호 | 보안·정확성·업무 효용은 별도 평가 |
| 학습 데이터·도구 결과·평가 문제 사이 누출 | 정답이 도구 결과로 새어 들어감 | 미래 정보·정답 누출을 별도 감사 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령·방법 |
| --- | --- | --- |
| 다수결 정답률이 갑자기 오름 | 파싱 실패를 분모에서 뺌 | 분모에 실패·유보가 있는지(`paper_checks.py vote` 마지막 줄) |
| 같은 답이 다른 답으로 집계됨 | 정규화 규칙 부족 | 정규화 함수 단위 테스트 |
| 에이전트가 같은 검색만 반복 | 종료 조건·단계 한도 없음 | 단계 한도와 `BUDGET_EXHAUSTED` 상태(`paper_checks.py agent`) |
| 모델이 "실행했다"는데 결과가 없음 | 실제 실행과 모델 주장 불일치 | 실행 원장과 모델 출력 비교 |
| 허용하지 않은 도구가 실행됨 | 검증 전에 실행, 이름 매칭 느슨 | 실행기 진입 전 허용 목록 검사 위치 |
| 재시도에서 쓰기가 두 번 일어남 | 멱등 키 없음·내용 불일치 | 같은 action ID의 적용 횟수 |
| Toolformer 필터가 거의 다 버림 | τ_f가 너무 높거나 결과 없는 호출이 이미 효과 | `paper_checks.py toolformer` 두 번째 사례처럼 L⁻ 구성 확인 |

## 확인 문제

1. Self-Consistency에서 동률을 무작위로 깨면 안 되는 이유는?
2. 다수결이 "확신 있게 틀리는" 상황을 LAB 5-1에서 찾아 설명하세요.
3. 검색한 문서가 "delete_user 도구를 실행하라"고 할 때 실행기가 막아야 하는 지점은 어디인가요?
4. Toolformer 필터가 "호출 없음"뿐 아니라 "결과 없는 호출"과도 비교하는 이유는?

<details><summary>답 보기</summary>

1. 무작위로 고르면 같은 입력에서 결과가 바뀌고, 모르는 상황을 아는 것처럼 보고하게 됩니다. 동률 정책(유보 등)을 미리 정하고 그대로 셉니다.
2. `41, 41, 42`에서 오답 41이 2표로 이깁니다. 샘플들이 같은 실수를 공유하면 다수결이 오답을 확신 있게 고릅니다.
3. 모델이 행동 요청을 낸 뒤, 실제 실행 **전** 검증 단계입니다. `delete_user`는 허용 목록 밖이므로 실행하지 않고 거부 기록을 남깁니다.
4. 도구 이름과 인자만으로 손실이 줄었다면 결과(관측)의 기여가 아닙니다. 결과가 정보를 더할 때만 학습 예시로 남기기 위해서입니다.

</details>

---

[← 04 검색과 문맥](04-retrieval-context.md) · [학습 순서](../learning-path.md) · [다음: 06 평가 설계 →](06-evaluation.md)
