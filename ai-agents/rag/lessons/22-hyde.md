# RAG 22. 고객의 짧은 질문을 여러 방식으로 바꾸면 더 잘 찾을까요?

[← 21편](21-rewrite.md) · [RAG 60편 목차](../README.md) · [23편 →](../../ai-engineering/lessons/04-reranking.md)

고객은 “마음이 바뀌었어요”라고만 적었습니다. 규정에는 ‘단순 변심’이라고 쓰여 있습니다. 고객 표현을 규정에 나올 법한 말로 바꿔 검색해 봅니다.

**5부 · 검색어 개선과 재순위　|　Multi-Query와 HyDE** · [실습 결과 바로 보기](#rag-results)

## 1. 질문을 늘릴 때와 가상 문서를 만들 때 { #1-쉬운-말로-먼저 }

여러 질문으로 바꿔 각각 검색하는 방법을 Multi-Query라고 합니다. HyDE는 질문에 답할 법한 가상 문서를 생성하고 그 문서의 임베딩으로 실제 문서를 찾습니다. 가상 문장에 그럴듯하지만 틀린 숫자가 섞일 수 있으므로 최종 답의 출처는 실제 문서에서 골라야 합니다.

## 2. 구조

**그림 22-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["질문 생성 모델"] --- Y["임베딩 검색기"]
    Y --- Z["원문 저장소"]
    end
```

**그림 22-2. 논리 구조: 실제 근거만 전달**

```mermaid
flowchart LR
    A["마음이 바뀌었어요"] --> B["재작성 질문 여러 개"]
    A --> C["가상 문서로 검색"]
    B --> D["실제 근거만 전달"]
    C --> D
```

## 3. 동작 흐름

가상 문서에 14일이 잘못 들어갔다고 가정합니다. 검색기에는 그 문장으로 접근하되 생성기에 보낼 내용을 만들 때는 반환받은 원본 ID로 저장소를 다시 읽습니다. 아래는 임베딩 단계 대신 미리 정한 검색 결과로 이 경계를 검사합니다.

**그림 22-3. 동작 흐름: 원문만 근거로 전달**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as Multi-Query와 HyDE
    participant C as 결과
    A->>B: 검색 표현 확장
    B->>B: 실제 문서 ID 검색
    B->>C: 원문만 근거로 전달
```

## 4. LAB

가상의 숫자가 최종 근거에 들어왔는지 확인합니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
corpus = {"P2": "행사 도서 단순 변심 반품 3일", "P3": "배송 2일"}
draft = "단순 변심 반품은 14일 이내에 가능하다"
for hits in ([], ["P3", "P2"], ["P2"]):
    context = [corpus[k] for k in dict.fromkeys(hits)]
    print(context, any("14일" in x for x in context))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
[] False
['배송 2일', '행사 도서 단순 변심 반품 3일'] False
['행사 도서 단순 변심 반품 3일'] False
```

원문에서 아무것도 못 찾은 첫 경우에도 가상 답변을 대신 사용하지 않습니다. 두 번째에는 무관한 P3가 추가돼 순위 정리가 필요합니다.

</details>

## 5. 제약과 점검 방법

확장 질문이 원래 조건을 넓혀 버리면 잡음이 늘어납니다. 같은 평가 질문에 원문만, 재작성만, HyDE를 적용한 결과를 나란히 두고 놓친 정답과 추가 호출 시간을 함께 확인합니다.

## 확인 문제

<details>
<summary>가상 문장과 원문이 우연히 같아도 가상 문장을 인용할까요?</summary>
<p>검증할 수 있는 실제 원문과 버전을 인용합니다. 생성한 문장은 검색 과정의 중간 자료입니다.</p>
</details>

## 더 읽기

[HyDE](https://aclanthology.org/2023.acl-long.99/)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>가상 답변의 숫자가 실제 근거에 섞였는지 확인</summary>

가상 답변에 ‘14일’이라는 잘못된 숫자를 넣었습니다. 세 가지 검색 결과에서 실제 문서만 모은 뒤, 목록 뒤에 그 숫자가 섞였는지 표시했습니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 원문을 못 찾음 | `[] False` | 빈 목록입니다. 검색용으로 만든 문장을 근거로 채우지 않았습니다. |
| 배송과 행사 규정을 찾음 | `['배송 2일', '행사 도서 단순 변심 반품 3일'] False` | 실제 문서에는 2일과 3일만 있습니다. 배송 안내는 다음 단계에서 걸러야 합니다. |
| 행사 규정만 찾음 | `['행사 도서 단순 변심 반품 3일'] False` | 필요한 3일 규정만 남고 14일은 들어오지 않았습니다. |

세 줄의 False는 14일이 없다는 뜻입니다. 첫 줄처럼 14일이 없어도 답할 근거가 없는 경우를 구분하세요.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 21편](21-rewrite.md) · [RAG 60편 목차](../README.md) · [23편 →](../../ai-engineering/lessons/04-reranking.md)
