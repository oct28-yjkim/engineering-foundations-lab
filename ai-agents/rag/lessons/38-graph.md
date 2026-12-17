# RAG 38. 상담 기록 전체에서 반복되는 불만을 어떻게 찾을까요?

[← 37편](37-hops.md) · [RAG 60편 목차](../README.md) · [39편 →](39-raptor.md)

“이번 달 고객 불만에는 어떤 공통점이 있나요?” 상위 세 건이 모두 택배 지연입니다. 다른 상담에 흩어진 환불과 결제 문제를 놓치지 않으려면 무엇을 바꿔야 할까요?

**8부 · 여러 자료를 연결하는 검색　|　GraphRAG**

## 1. 한 건의 답을 찾는 질문과 전체를 훑는 질문 { #1-쉬운-말로-먼저 }

GraphRAG 연구의 전역 검색은 문서에서 개체와 관계를 추출해 그래프를 만들고, 서로 밀접한 집단의 요약을 미리 준비합니다. 질문이 들어오면 집단별 요약에서 부분 답변을 만들고 종합합니다. 개별 주문의 정확한 수량을 세는 문제와는 목적이 다릅니다.

## 2. 구조

**그림 38-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["상담 원본 저장소"] --- Y["그래프 인덱스"]
    Y --- Z["집단별 요약 저장소"]
    end
```

**그림 38-2. 논리 구조: 빠진 주제 찾기**

```mermaid
flowchart LR
    A["상담 기록 전체"] --> B["상위 세 문서 읽기"]
    A --> C["집단별 근거 모으기"]
    B --> D["빠진 주제 찾기"]
    C --> D
```

## 3. 동작 흐름

‘반송’과 ‘환불’이 같은 상담에서 연결되고 ‘결제’와 ‘승인’이 다른 묶음에서 이어집니다. 사람이 붙인 두 개체를 간선 하나로 보고 연결된 묶음을 찾아 보겠습니다. 실제 커뮤니티 탐지와 생성형 요약 대신 집단별 원문 범위를 검산합니다.

**그림 38-3. 동작 흐름: 종합한 주제와 원문 대조**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as GraphRAG
    participant C as 결과
    A->>B: 개체와 관계 추출
    B->>B: 집단별 근거 모으기
    B->>C: 종합한 주제와 원문 대조
```

## 4. LAB

첫 세 건만 읽었을 때와 전체 관계를 따라갔을 때를 비교합니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
pairs = [("배송", "택배"), ("택배", "지연"), ("배송", "지연"),
         ("반송", "환불"), ("결제", "승인")]
groups = []
for a, b in pairs:
    merged = {a, b}
    for group in groups.copy():
        if merged & group:
            merged.update(group)
            groups.remove(group)
    groups.append(merged)
for group in groups:
    print(sorted(group), [i for i, (a, b) in enumerate(pairs, 1) if a in group])
PY
```

**실행 결과**

<!-- lab: expect match=exact -->
```text
['배송', '지연', '택배'] [1, 2, 3]
['반송', '환불'] [4]
['결제', '승인'] [5]
```

배송 외에 두 묶음이 더 나타납니다. 요약문에 ‘결제 승인 문제가 있었다’고 적었다면 5번 원문에서 실제로 어떤 일이 있었는지 대조해야 합니다. 단순한 동시 등장만으로 인과관계를 말할 수 없습니다.

## 5. 제약과 점검 방법

‘고객’처럼 어디에나 나오는 단어 하나가 모든 묶음을 연결할 수 있습니다. 동명이인 통합, 관계 추출 오류, 작은 집단의 누락을 표본으로 점검합니다. 정확한 빈도는 중복을 제거한 원본 집계로 따로 계산합니다.

## 확인 문제

<details>
<summary>지난달 대비 환불 건수 증가는 어떻게 확인할까요?</summary>
<p>집단 요약은 주제를 찾는 데 쓰고 월별 건수는 같은 기준의 원본 기록을 집계해 비교합니다.</p>
</details>

## 더 읽기

[관계와 경로 탐색](../../../databases/neo4j/lessons/04-paths.md) · [GraphRAG](https://arxiv.org/abs/2404.16130)

---

[← 37편](37-hops.md) · [RAG 60편 목차](../README.md) · [39편 →](39-raptor.md)
