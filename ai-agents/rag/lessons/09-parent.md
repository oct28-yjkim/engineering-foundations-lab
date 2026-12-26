# RAG 09. 한 문장으로 찾고 한 절을 통째로 읽히면 어떨까요?

[← 08편](../../ai-engineering/lessons/03-chunking.md) · [RAG 60편 목차](../README.md) · [10편 →](../../rag-evaluation/lessons/01-metadata.md)

“행사 상품은 3일 안에 반품할 수 있습니다.” 바로 다음 줄에 “단, 개봉한 음반은 제외합니다.”가 있습니다. 첫 문장만 정확히 찾은 챗봇이 개봉한 음반도 받겠다고 하면 어디를 고쳐야 할까요?

**2부 · 문서 수집과 분할　|　부모와 자식 조각** · [실습 결과 바로 보기](#rag-results)

## 1. 검색 단위와 읽기 단위 { #1-쉬운-말로-먼저 }

청크는 검색할 수 있게 나눈 문서 조각입니다. 짧은 문장은 주제가 뚜렷하지만 앞뒤 조건을 잃기 쉽습니다. 긴 절은 조건이 풍부하지만 여러 주제가 섞입니다. 자식 문장에 부모 절의 ID를 달아 두면 문장은 작게 찾고 모델에는 해당 절을 넓게 보여 줄 수 있습니다.

## 2. 구조

**그림 09-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["검색 API"] --- Y["문장 인덱스"]
    Y --- Z["절 단위 원문 저장소"]
    end
```

**그림 09-2. 논리 구조: 예외 포함 여부**

```mermaid
flowchart LR
    A["반품 기한 질문"] --> B["일치한 문장만 읽기"]
    A --> C["부모 절까지 확장"]
    B --> D["예외 포함 여부"]
    C --> D
```

## 3. 동작 흐름

고정 길이로 자를 때 길이가 4이고 겹침이 1이면 시작점은 3씩 이동합니다. 경계 근처 낱말은 두 번 들어갑니다. 반면 부모 절 확장은 검색을 마친 뒤에 일어나므로 같은 부모에 속한 두 문장이 뽑혔을 때 부모를 한 번만 가져올 수 있습니다.

**그림 09-3. 동작 흐름: 예외와 길이 비교**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 부모와 자식 조각
    participant C as 결과
    A->>B: 작은 문장 검색
    B->>B: 같은 버전의 부모 절 확인
    B->>C: 예외와 길이 비교
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　검색한 문장과 함께 가져온 범위 → 본문과 예외가 함께 남는지

1. **Skydive에 요청** “이 실습에서 ‘검색한 문장과 함께 가져온 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `4 False 행사 상품 반품 3일`인지 확인하세요. “**본문과 예외가 함께 남는지**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 겹침을 계속 늘리면 충분할까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

예외를 포함하기 위해 추가로 읽는 어절 수를 확인해 보세요.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
sections = {"반품": ["행사 상품 반품 3일", "단 개봉한 음반 제외"],
            "배송": ["택배 배송 2일"]}
hits = [(p, sentence) for p, lines in sections.items()
        for sentence in lines if "3일" in sentence]
for parent, child in hits:
    for text in (child, " ".join(sections[parent])):
        print(len(text.split()), "제외" in text, text)
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
4 False 행사 상품 반품 3일
8 True 행사 상품 반품 3일 단 개봉한 음반 제외
```

입력은 네 어절에서 여덟 어절로 늘어납니다. 더 중요한 변화는 ‘제외’가 들어왔다는 점입니다. 확대할 조각을 고를 때 평균 길이와 함께 예외 조건을 잃은 질문 수도 기록합니다.

</details>

## 5. 제약과 점검 방법

부모가 약관 전체라면 입력 예산을 금세 소진합니다. 소제목 단위로 한도를 두고 필요한 이웃만 더하세요. 다른 버전이나 공개 범위의 부모를 붙이지 않도록 부모 조회 시점에도 확인합니다.

## 확인 문제

<details>
<summary>겹침을 계속 늘리면 충분할까요?</summary>
<p>한 조항 길이보다 멀리 떨어진 예외는 여전히 놓칠 수 있고 같은 문장이 여러 검색 자리를 차지합니다. 참조 조항을 직접 연결하는 방법도 비교하세요.</p>
</details>

## 더 읽기

[문서 분할 실습](../../ai-engineering/lessons/03-chunking.md) · [버전별 규정 검색](../../rag-evaluation/lessons/01-metadata.md)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>한 문장과 절 전체에서 찾은 근거</summary>

‘3일’로 찾은 문장만 읽을 때와 그 문장이 속한 절 전체를 읽을 때를 비교합니다. 첫 숫자는 어절 수, 그다음 값은 ‘제외’가 들어 있는지 나타냅니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 일치한 문장 | `4 False 행사 상품 반품 3일` | 기한은 찾았지만 개봉한 음반에 대한 조건은 빠집니다. |
| 상위 절 전체 | `8 True 행사 상품 반품 3일 단 개봉한 음반 제외` | 네 어절을 더 읽어 예외까지 확인합니다. |

두 번째 문장을 배송 안내로 바꿔 보세요. 글이 길어져도 필요한 예외가 늘어나는 것은 아닙니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 08편](../../ai-engineering/lessons/03-chunking.md) · [RAG 60편 목차](../README.md) · [10편 →](../../rag-evaluation/lessons/01-metadata.md)
