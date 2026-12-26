# RAG 40. 글자로 풀면 망가지는 요금표를 이미지로 검색할 수 있을까요?

[← 39편](39-raptor.md) · [RAG 60편 목차](../README.md) · [41편 →](41-original.md)

표를 글자로 풀었더니 ‘서울 부산 3000 5000’만 남았습니다. 어느 금액이 부산 요금인지 확인하려면 글자뿐 아니라 배치가 필요합니다. 페이지 이미지를 그대로 찾는 방식은 어디까지 해결할까요?

**8부 · 여러 자료를 연결하는 검색　|　멀티모달 검색 · ColPali** · [실습 결과 바로 보기](#rag-results)

## 1. 페이지 검색과 셀 읽기를 나눕니다 { #1-쉬운-말로-먼저 }

ColPali는 문서 페이지 이미지를 여러 벡터로 표현하고 질문의 토큰과 이미지 영역 사이의 유사도를 이용합니다. 표의 모양과 배치도 페이지 검색의 단서가 됩니다. 관련 페이지가 1위라는 사실만으로 올바른 행과 금액을 읽었다고 볼 수는 없습니다.

## 2. 구조

**그림 40-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["페이지 이미지 저장소"] --- Y["이미지 임베딩 인덱스"]
    X --- Z["표 판독기"]
    end
```

**그림 40-2. 논리 구조: 페이지와 셀 각각 채점**

```mermaid
flowchart LR
    A["요금표 질문"] --> B["OCR 텍스트에서 검색"]
    A --> C["페이지 이미지에서 검색"]
    B --> D["페이지와 셀 각각 채점"]
    C --> D
```

## 3. 동작 흐름

같은 PDF와 질문에 정답 페이지, 행 이름, 열 이름, 금액을 적습니다. 먼저 페이지를 찾았는지 보고 맞는 페이지 안에서 올바른 열을 읽었는지 확인합니다. 두 단계의 오류를 섞으면 어디를 개선해야 할지 알기 어렵습니다.

**그림 40-3. 동작 흐름: 셀 값과 원본 대조**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 멀티모달 검색
    participant C as 결과
    A->>B: 후보 페이지 검색
    B->>B: 지역과 열 이름 확인
    B->>C: 셀 값과 원본 대조
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　페이지와 셀을 찾은 위치 → 요금을 읽는 데 필요한 증거

1. **Skydive에 요청** “이 실습에서 ‘페이지와 셀을 찾은 위치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `page True cell False full False`인지 확인하세요. “**요금을 읽는 데 필요한 증거**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 금액만 맞았는데 왜 원문 위치가 필요할까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

페이지 4의 부산 기본료가 5000원인 가상 표입니다. 이미 얻은 세 결과를 채점합니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
gold = (4, "부산", "기본료", 5000)
for row in [(4, "서울", "기본료", 3000), (3, "부산", "기본료", 5000), gold]:
    print("page", row[0] == gold[0], "cell", row[:3] == gold[:3],
          "full", row == gold)
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
page True cell False full False
page False cell False full False
page True cell True full True
```

첫 행은 페이지를 찾았지만 서울을 읽었습니다. 두 번째는 금액이 같아도 페이지가 달라 검증에 실패합니다. 이 코드는 두 검색 모델을 실행하는 대신 결과를 판정합니다.

</details>

## 5. 제약과 점검 방법

스캔 해상도와 회전, 표가 두 쪽에 걸친 사례를 따로 모으세요. 이미지 벡터 저장량과 OCR 추출 비용을 같은 문서 수에서 비교합니다. 질문이 어느 기준일의 요금인지 확인하는 일도 남습니다.

## 확인 문제

<details>
<summary>금액만 맞았는데 왜 원문 위치가 필요할까요?</summary>
<p>다른 지역에도 우연히 같은 금액이 있을 수 있습니다. 행과 열까지 확인해야 적용한 조건을 설명할 수 있습니다.</p>
</details>

## 더 읽기

[영수증 숫자 검산](../../ai-engineering/lessons/09-receipt.md) · [ColPali](https://arxiv.org/abs/2407.01449)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>요금표의 페이지·셀·금액을 따로 검증한 결과</summary>

정답은 4쪽 부산 행의 기본료 5,000원입니다. 저장한 판독 결과를 대상으로 페이지, 셀 위치, 금액까지 모두 일치하는지 차례로 검사했습니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 4쪽 서울 기본료 | `page True cell False full False` | 쪽은 맞지만 부산이 아닌 서울 행을 읽어 셀 검사에서 실패합니다. |
| 3쪽 부산 기본료 | `page False cell False full False` | 5,000원은 맞아도 다른 쪽의 셀을 인용했습니다. |
| 4쪽 부산 기본료 | `page True cell True full True` | 페이지와 행·열, 금액까지 모두 맞습니다. |

마지막 행의 금액만 3,000원으로 바꾸면 page와 cell은 참이고 full만 거짓이 됩니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 39편](39-raptor.md) · [RAG 60편 목차](../README.md) · [41편 →](41-original.md)
