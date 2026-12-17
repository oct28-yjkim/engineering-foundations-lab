# RAG 60. 서점 챗봇을 다시 채점하면, 어떤 기능을 남겨야 할까요?

[← 59편](59-receipt.md) · [RAG 60편 목차](../README.md) · [첫 질문 다시 보기](01-first.md)

첫 실험의 고객이 다시 왔습니다. “행사 도서는 며칠 안에 반품하죠?” 이번에는 예전 규정도 있고 말투가 다른 질문도 있습니다. 어떤 기능이 어떤 실패를 줄이는지 한 가지씩 빼 보겠습니다.

**12부 · 분야별 프로젝트　|　기능별 효과 검증**

## 1. 총점 뒤의 실패를 봅니다 { #1-쉬운-말로-먼저 }

첫 구현은 낱말이 많이 겹치는 문장을 고릅니다. 개선판은 적용 버전을 확인하고 다른 표현으로도 찾고 상품이 정확히 맞는 후보를 우선합니다. 정답 숫자와 인용한 문서 ID를 동시에 맞춰야 통과합니다. 문서가 없는 질문은 보류가 정답입니다.

## 2. 구조

물리 구조: 해당 없음. 이 예제는 한 프로세스 안에서 고정된 자료를 비교합니다.

**그림 60-1. 논리 구조: 실패한 질문 번호**

```mermaid
flowchart LR
    A["고정된 질문 네 개"] --> B["최소 검색기"]
    A --> C["개선판에서 기능 하나씩 제거"]
    B --> D["실패한 질문 번호"]
    C --> D
```

## 3. 동작 흐름

문서 순서를 일부러 불리하게 놓습니다. 과거 행사 규정, 일반 규정, 현행 행사 규정입니다. 첫 질문은 버전, 두 번째는 ‘돌려보내기’라는 표현, 세 번째는 일반과 행사의 구분, 네 번째는 근거 부족을 시험합니다. 아래 동의어 치환은 의미 검색을 설명하는 작은 대조군입니다.

**그림 60-2. 동작 흐름: 실패한 질문 번호 대조**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 기능별 효과 검증
    participant C as 결과
    A->>B: 질문과 정답표 고정
    B->>B: 설정 하나씩 제거
    B->>C: 실패한 질문 번호 대조
```

## 4. LAB

정답표는 검색 함수 밖에 둡니다. 각 설정에서 실패한 질문 번호를 확인하세요.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
docs = [("old", 1, "행사 반품", 7), ("general", 2, "일반 반품", 7),
        ("sale", 2, "행사 반품", 3)]
cases = [("행사 반품", "행사", (3, "sale")),
         ("돌려보내기", "일반", (7, "general")),
         ("반품", "행사", (3, "sale")),
         ("주차", "일반", None)]

def answer(q, kind, version, expand, rank):
    if expand:
        q = q.replace("돌려보내기", "반품")
    hits = []
    for key, rev, text, days in docs:
        if version and rev != 2:
            continue
        overlap = len(set(q.split()) & set(text.split()))
        if overlap:
            hits.append((overlap, int(rank and kind in text), days, key))
    if not hits:
        return None
    return max(hits, key=lambda x: x[:2])[2:]

for mode in ("000", "111", "011", "101", "110"):
    flags = [v == "1" for v in mode]
    failed = [i for i, (q, kind, gold) in enumerate(cases, 1)
              if answer(q, kind, *flags) != gold]
    print(mode, failed)
PY
```

**실행 결과**

<!-- lab: expect match=exact -->
```text
000 [1, 2, 3]
111 []
011 [1, 3]
101 [2]
110 [3]
```

세 자리는 버전 필터, 표현 확장, 재순위를 뜻합니다. 111에서는 모두 맞지만 011에서는 1번과 3번이 함께 틀립니다. 두 질문 모두 과거 행사 규정도 상품이 맞아 동점이 되고 먼저 저장된 7일이 선택됩니다. 표현 확장을 빼면 2번을 놓치고, 재순위를 빼면 3번에서 일반 규정이 앞섭니다. 기한과 함께 인용 ID를 보관하면 같은 7일이라도 어느 경로에서 나왔는지 구별할 수 있습니다.

## 5. 제약과 점검 방법

네 문항은 원리를 보여 주기 위해 설계해 공개한 사례입니다. 실제 출시 판단에는 따로 보관한 질문을 쓰고 BM25와 벡터 검색의 결합도 별도로 비교합니다. 유형별 미검색, 잘못된 인용, 보류 오류, p95와 성공 건당 비용을 기록한 뒤 개선 폭과 유지 비용으로 기능을 고릅니다.

## 확인 문제

<details>
<summary>다음에 손님 한 명이 오답을 신고한다면 어디부터 볼까요?</summary>
<p>해당 시점의 권한과 버전을 확인하고 원문, 후보 ID, 모델 입력, 실제 인용, 답변을 차례로 대조합니다. 처음 어긋난 지점을 고친 뒤 그 사례를 회귀 시험에 추가합니다.</p>
</details>

## 더 읽기

[검색 순위와 인용 채점](../../ai-engineering/lessons/05-evaluation.md) · [공통 검색 실험 설계](../../../capstones/search-quality-recovery.md)

---

[← 59편](59-receipt.md) · [RAG 60편 목차](../README.md) · [첫 질문 다시 보기](01-first.md)
