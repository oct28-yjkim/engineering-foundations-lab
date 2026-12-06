# 10. 평가 — 무엇을 재는지부터 정하기

[← 이전: 09 추론](09-inference.md) · [학습 순서](../learning-path.md) · [다음: 11 데이터 →](11-data.md)

[용어 사전](../glossary.md#10-평가) · 원 강의 Lecture 12 "Evaluation" (Percy Liang) · [강의 자료(실행형 코드)](https://cs336.stanford.edu/lectures/?trace=lecture_12) · [영상 재생목록](https://www.youtube.com/watch?v=JuoVZkPBiKk&list=PLoROMvodv4rMqXOcazWaTUHhq-yembLCV) · 과제 [A4 data](https://github.com/stanford-cs336/assignment4-data)

**한 줄 요약:** 평가에는 정답이 하나가 아닙니다. 먼저 "무엇을 위한 평가인가(모델 개발 결정, 정책·연구, 구매 판단)"와 "무엇을 평가하나(모델 하나 vs 모델+도구 시스템)"를 정하고, 그다음 퍼플렉서티·시험형·대화형·에이전트·추론·안전 벤치마크 중 고릅니다. 모든 숫자는 학습-평가 겹침(오염)과 타당성 의심부터 해야 합니다.

이 강의를 마치면:

- 벤치마크 종류 6가지와 대표 예, 각각이 재는 것과 못 재는 것을 말합니다.
- 퍼플렉서티를 직접 계산하고, 왜 사전학습 개발에서 여전히 유용한지 설명합니다.
- Chatbot Arena식 쌍대 비교에서 Elo(Bradley-Terry) 점수를 직접 맞춥니다.
- 학습-평가 겹침, 데이터 품질, 타당성 문제를 점검표로 만듭니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 퍼플렉서티 | 다음 단어 맞히기에서 평균 몇 지선다처럼 헤매나 | exp(평균 교차 엔트로피). 낮을수록 좋음 |
| 시험형 벤치마크 | 객관식 시험 | MMLU·MMLU-Pro·GPQA·HLE. 정답 비교로 채점 |
| 대화형 평가 | 사람 심사위원 블라인드 시식 | Chatbot Arena(쌍대 투표), AlpacaEval·WildBench(LLM 심판) |
| 에이전트 벤치마크 | 실제 업무 과제 | SWE-bench(코드 수정), Terminal-Bench, 웹·도구 사용 과제 |
| 순수 추론 | 지식 없이 푸는 퍼즐 | ARC-AGI |
| 오염(contamination) | 시험 문제 유출 | 평가 문항이 학습 데이터에 섞임 |
| 타당성 | 자가 실제로 키를 재나 | 벤치마크 점수가 원하는 능력을 반영하는 정도 |
| Elo / Bradley-Terry | 바둑 승급 점수 | P(A가 B를 이김) = 1 / (1 + 10^((R_B − R_A)/400)) |

## 2. 구조: 평가 설계의 질문들

```mermaid
flowchart TB
    W["왜 평가하나?<br/>개발 결정 / 연구 / 구매 / 정책"] --> T["무엇을 평가하나?<br/>모델 vs 시스템(도구·프롬프트 포함)"]
    T --> M["어떤 지표?"]
    M --> P["퍼플렉서티<br/>(사전학습 개발)"]
    M --> E["시험형"]
    M --> C["대화형·선호"]
    M --> A["에이전트"]
    M --> R["추론"]
    M --> S["안전"]
    P & E & C & A & R & S --> V["검증: 오염, 문항 품질, 타당성, 분산"]
```

## 3. 동작 흐름: 시험형 벤치마크 한 문항

```mermaid
sequenceDiagram
    autonumber
    participant H as 평가 하네스
    participant M as 모델
    H->>H: 문항 + 보기 + few-shot 예시로 프롬프트 구성(형식이 점수를 바꿈)
    H->>M: 프롬프트
    alt 로그 확률 방식
        M-->>H: 보기 A~D 각각의 로그 확률 → 최대 선택
    else 생성 방식
        M-->>H: 사고 과정 + 답 → 정규식으로 답 추출
    end
    H->>H: 정답 비교, 문항 평균 정확도 ± 표준오차
```

## 4. 기능 한눈에

| 종류 | 예 | 재는 것 | 약점 |
| --- | --- | --- | --- |
| 퍼플렉서티 | 검증 세트 손실 | 분포 적합도, 매끄럽고 싸다 | 토크나이저가 다르면 비교 불가, 쓸모와 직결 안 됨 |
| 시험형 | MMLU-Pro, GPQA, HLE | 지식·추론 | 포화, 오염, 프롬프트 형식 민감 |
| 대화형 | Chatbot Arena, AlpacaEval | 사람·심판 선호 | 길이·말투 편향, LLM 심판 편향 |
| 에이전트 | SWE-bench, Terminal-Bench | 다단계 작업 수행 | 비용·분산 큼, 환경 의존 |
| 순수 추론 | ARC-AGI | 새로운 규칙 귀납 | 실제 업무와 거리 |
| 안전 | HarmBench, AIR-Bench | 거절·유해 출력 | 과잉 거절과의 균형 |

## 5. LAB (복사해 실행)

비용 0원.

### LAB 10-1. Arena식 Elo 맞추기

실제 Elo [1200, 1100, 1000, 950]인 모델 4개가 무작위로 3,000번 대결한 결과만 보고 점수를 복원합니다.

```bash
source ai-models/cs336/labs/env.sh
cs336 elo
```

예상 출력:

<!-- lab: expect -->
```text
실제 Elo   [1200.0, 1100.0, 1000.0, 950.0]
추정 Elo   [1183, 1103, 1003, 962] (대결 3000회)
```

순위는 정확하지만 점수에는 ±20 정도 잡음이 있습니다. Arena 순위표의 신뢰 구간이 겹치는 모델끼리는 "같은 수준"으로 읽어야 하는 이유입니다.

### LAB 10-2. 퍼플렉서티 직접 계산

03강 LAB 3-3의 체크포인트가 있으면 검증 손실에서 퍼플렉서티를 계산합니다. 없으면 숫자만 대입해 보세요.

```bash
python3 -c "
import math
for name, loss in [('내 CPU 모델 val', 2.425), ('A1 GPU 목표', 1.45), ('균등 분포(어휘 2000)', math.log(2000))]:
    print(f'{name:22s} 손실 {loss:.3f} → 퍼플렉서티 {math.exp(loss):7.1f}')
"
```

예상 출력:

<!-- lab: expect -->
```text
내 CPU 모델 val           손실 2.425 → 퍼플렉서티    11.3
A1 GPU 목표              손실 1.450 → 퍼플렉서티     4.3
균등 분포(어휘 2000)         손실 7.601 → 퍼플렉서티  2000.0
```

같은 데이터·같은 토크나이저 안에서만 비교하세요. 어휘가 다르면 토큰 하나의 의미가 달라 숫자를 직접 비교할 수 없습니다(바이트당 비트로 바꿔 비교).

### LAB 10-3. 오염 점검: n-gram 겹침

평가 문항이 학습 데이터에 있었는지 13-gram 겹침으로 확인하는 방법을 작은 예로 해 봅니다(GPT-3 논문의 방법).

```bash
python3 - <<'EOF'
def ngrams(t, n=13):
    w = t.lower().split(); return {tuple(w[i:i+n]) for i in range(len(w)-n+1)}
train = "once upon a time there was a little girl named lily who loved to play in the park with her dog every day"
evals = {"오염된 문항": "there was a little girl named lily who loved to play in the park with her dog . what did she love ?",
         "깨끗한 문항": "tom found a red ball under the old tree near the river and gave it to his sister after lunch"}
tr = ngrams(train)
for k, q in evals.items():
    g = ngrams(q); hit = len(g & tr)
    print(f"{k}: 13-gram {len(g)}개 중 {hit}개 겹침 → {'오염 의심' if hit else '깨끗'}")
EOF
```

예상 출력:

<!-- lab: expect -->
```text
오염된 문항: 13-gram 11개 중 5개 겹침 → 오염 의심
깨끗한 문항: 13-gram 8개 중 0개 겹침 → 깨끗
```

## 6. 제약사항

| 대상 | 제약 | 결과·대응 |
| --- | --- | --- |
| 공개 벤치마크 | 시간이 지나면 학습 데이터에 섞임 | 비공개 홀드아웃, 날짜 이후 문항(LiveBench류) |
| 포화 | 상위 모델이 90%대에 몰림 | 더 어려운 세트(MMLU → MMLU-Pro → HLE) |
| 프롬프트 형식 | 몇 % 포인트가 형식에 좌우 | 하네스·형식 고정, 공개 |
| LLM 심판 | 길이·자기 모델 선호 | 길이 보정, 여러 심판, 사람 표본 점검 |
| 문항 품질 | 오답 정답지, 모호한 문항 | 오류 감사(MMLU 정답 오류 사례) |
| 시스템 vs 모델 | 도구·프롬프트·샘플 수가 점수를 바꿈 | 비교 조건 명시 |

## 7. 문제 해결

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| 같은 모델인데 논문과 점수가 다름 | 프롬프트·few-shot·채점 방식 차이 | 같은 하네스 사용 |
| 벤치마크는 높은데 실제 사용감은 나쁨 | 타당성 문제, 과적합 | 실제 사용 로그 기반 평가 추가 |
| 순위가 자주 뒤바뀜 | 표본 적음, 분산 큼 | 표준오차·신뢰 구간 보고 |
| 퍼플렉서티 비교 결과가 이상함 | 토크나이저 다름 | 바이트당 비트(BPB)로 환산 |

## 8. 확인 문제

1. 퍼플렉서티가 사전학습 개발에서 여전히 쓰이는 이유 두 가지는?
2. 어휘가 다른 두 모델의 퍼플렉서티를 비교하면 안 되는 이유와 대안은?
3. Elo 점수 100점 차이는 승률 몇 %에 해당하나요?
4. LLM 심판 평가에서 흔한 편향 두 가지와 대응은?
5. "모델 평가"와 "시스템 평가"의 차이를 에이전트 벤치마크로 예를 들어 설명하세요.

<details><summary>정답 보기</summary>

1. 계산이 싸고 매끄러워(잡음이 적어) 작은 차이를 감지하며, 스케일링 법칙의 축으로 쓰기 좋습니다.
2. 토큰 하나가 담는 텍스트 양이 달라 손실의 단위가 다릅니다. 텍스트 바이트당 비트(또는 문자당 손실)로 환산합니다.
3. 1 / (1 + 10^(−100/400)) ≈ 64%.
4. 긴 답 선호, 자기(같은 계열) 모델 선호, 위치 편향. 길이 보정, 순서 바꿔 두 번 채점, 여러 심판·사람 점검.
5. SWE-bench 점수는 모델뿐 아니라 에이전트 틀(도구, 재시도 횟수, 프롬프트)에 크게 좌우됩니다. 모델을 비교하려면 틀을 고정하고, 제품을 비교하려면 시스템 전체를 잽니다.

</details>
