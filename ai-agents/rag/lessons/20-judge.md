# RAG 20. AI가 채점한 답을 어디까지 믿을 수 있을까요?

[← 19편](19-claims.md) · [RAG 60편 목차](../README.md) · [21편 →](21-rewrite.md)

자동 채점기가 열 문항 중 여덟 문항을 사람과 똑같이 판정했습니다. 나머지 둘이 모두 잘못된 무료 반품을 통과시킨 경우라면 이 점수를 그대로 써도 될까요?

**4부 · 검색과 답변 평가　|　LLM 평가자와 RAGAS**

## 1. 채점자에게 제공할 자료 { #1-쉬운-말로-먼저 }

LLM을 평가자로 쓸 때는 질문, 실제 제공한 근거, 답변, 평가 기준을 분리합니다. ‘정확한가’와 ‘근거가 있는가’를 한꺼번에 묻지 않고 주장별 근거 위치와 판정을 받습니다. RAGAS 연구처럼 여러 평가 축을 구별하면 불일치의 원인을 찾기 좋습니다.

## 2. 구조

**그림 20-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["평가 표본 저장소"] --- Y["모델 평가기"]
    X --- Z["사람의 검토 화면"]
    end
```

**그림 20-2. 논리 구조: 불일치 검토 목록**

```mermaid
flowchart LR
    A["같은 답변 표본"] --> B["사람의 독립 판정"]
    A --> C["모델의 독립 판정"]
    B --> D["불일치 검토 목록"]
    C --> D
```

## 3. 동작 흐름

평가자에게 시스템 이름을 숨기고 순서를 섞습니다. 사람이 먼저 표시한 결과와 모델의 판정을 쌍으로 묶습니다. 사람이 탈락시켰는데 통과한 답과 그 반대의 답은 비용이 다를 수 있습니다.

**그림 20-3. 동작 흐름: 잘못 통과한 사례 검토**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as LLM 평가자와 RAGAS
    participant C as 결과
    A->>B: 동일 답변을 독립 채점
    B->>B: 판정 쌍 집계
    B->>C: 잘못 통과한 사례 검토
```

## 4. LAB

두 채점 기록을 넣고 잘못 통과한 문항 번호를 찾습니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
human = [1, 0, 1, 1, 0, 1, 0, 1, 1, 0]
judge = [1, 1, 1, 1, 0, 1, 1, 1, 1, 0]
pairs = list(zip(human, judge))
print(sum(a == b for a, b in pairs) / len(pairs))
print([i for i, pair in enumerate(pairs, 1) if pair == (0, 1)])
print(pairs.count((0, 1)) / human.count(0))
PY
```

**실행 결과**

<!-- lab: expect match=exact -->
```text
0.8
[2, 7]
0.5
```

전체 일치는 80%입니다. 그러나 사람이 탈락시킨 네 건 중 두 건을 모델이 통과시켰습니다. 총점만 보던 때와 달리 2번과 7번을 먼저 검토할 이유가 생겼습니다.

## 5. 제약과 점검 방법

숫자는 합성 채점 기록입니다. 실제 모델 평가 때는 평가 프롬프트와 모델 버전을 고정하고 순서를 바꿔도 판단이 유지되는지 확인하세요. 사람끼리도 다른 문항은 정답표부터 재검토합니다.

## 확인 문제

<details>
<summary>평가자 교체 후 점수가 올랐다면 서비스가 좋아졌을까요?</summary>
<p>동일한 답변을 두 평가자에게 다시 주어 기준 이동을 먼저 확인합니다. 서비스 변경 효과는 같은 평가자로 비교합니다.</p>
</details>

## 더 읽기

[검색 순위와 인용 채점](../../ai-engineering/lessons/05-evaluation.md) · [RAGAS](https://aclanthology.org/2024.eacl-demo.16/)

---

[← 19편](19-claims.md) · [RAG 60편 목차](../README.md) · [21편 →](21-rewrite.md)
