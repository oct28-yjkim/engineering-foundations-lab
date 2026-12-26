# RAG 11. ‘반품기한’과 ‘반품 기한’은 같은 단어일까요?

[← 10편](../../rag-evaluation/lessons/01-metadata.md) · [RAG 60편 목차](../README.md) · [12편 →](12-bm25.md)

‘반품기한’을 복사해서 찾으면 0건인데 ‘반품 기한’에는 결과가 있습니다. 고객이 글자를 틀린 것도 아닌데 검색기가 못 찾은 단어는 무엇일까요?

**3부 · 한국어 검색과 임베딩　|　한국어 분석과 역인덱스** · [실습 결과 바로 보기](#rag-results)

## 1. 문서에서 단어로, 단어에서 문서로 { #1-쉬운-말로-먼저 }

문서별 단어 목록을 뒤집어 단어마다 등장한 문서 번호를 적으면 역인덱스가 됩니다. 검색할 때도 질문을 단어로 바꿉니다. 양쪽 분석 규칙이 다르면 질문의 ‘반품기한’이 저장된 ‘반품’, ‘기한’과 만나지 못합니다.

## 2. 구조

**그림 11-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["문서 수집기"] --- Y["한국어 분석기"]
    Y --- Z["검색 인덱스"]
    end
```

**그림 11-2. 논리 구조: 일치한 문서 번호**

```mermaid
flowchart LR
    A["반품기한은"] --> B["공백만 구분"]
    A --> C["조사와 복합어 분석"]
    B --> D["일치한 문서 번호"]
    C --> D
```

## 3. 동작 흐름

한국어 분석기에서는 조사 분리와 복합 명사 분해가 순위에 영향을 줍니다. 아래 작은 사전은 이 한 단어의 분석 결과를 흉내 냅니다. 글자를 무조건 쪼개기 전에 상품 코드 BK-031처럼 통째로 찾을 문자열은 별도 필드로 보존합니다.

**그림 11-3. 동작 흐름: 질문 단어들의 공통 ID 확인**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 한국어 분석과 역인덱스
    participant C as 결과
    A->>B: 문서에서 단어 추출
    B->>B: 단어별 문서 목록 생성
    B->>C: 질문 단어들의 공통 ID 확인
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　띄어쓰기와 단어 분리 → 같은 질문으로 찾은 문서 ID

1. **Skydive에 요청** “이 실습에서 ‘띄어쓰기와 단어 분리’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `['P1']`인지 확인하세요. “**같은 질문으로 찾은 문서 ID**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 검색어만 바꾸면 이미 저장한 P2도 찾을 수 있을까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

질문에만 사전을 적용할 때 원문 두 개 중 어느 쪽이 빠지는지 보세요.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
docs = {"P1": "반품 기한", "P2": "반품기한"}
def terms(s):
    return s.removesuffix("은").replace("반품기한", "반품 기한").split()

for parse in (str.split, terms):
    index = {}
    for key, doc in docs.items():
        for t in parse(doc):
            index.setdefault(t, set()).add(key)
    print(sorted(set.intersection(*(index[t] for t in terms("반품기한은")))))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
['P1']
['P1', 'P2']
```

처음에는 P2의 긴 단어를 가리키는 목록에 접근하지 않습니다. 두 번째에는 문서도 같은 규칙을 거쳐 두 목록의 교집합이 커집니다.

</details>

## 5. 제약과 점검 방법

이 한 줄짜리 사전은 일반 형태소 분석기가 아닙니다. 실제 분석기의 토큰과 위치를 출력해 복합어 원형과 분해형 중 무엇이 남는지 확인하세요. 규칙을 바꿔도 과거 문서의 인덱스는 그대로일 수 있습니다.

## 확인 문제

<details>
<summary>검색어만 바꾸면 이미 저장한 P2도 찾을 수 있을까요?</summary>
<p>분해한 말과 원형을 함께 검색하면 가능합니다. 같은 근거를 두 번 세지 않도록 중복과 점수 변화를 확인합니다.</p>
</details>

## 더 읽기

[한국어 분석기 Nori](https://www.elastic.co/guide/en/elasticsearch/plugins/current/analysis-nori.html) · [OpenSearch 분석과 매핑](../../../search/opensearch/lessons/01-analysis-mapping.md)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>조사와 띄어쓰기를 정리한 효과</summary>

P1에는 ‘반품 기한’, P2에는 ‘반품기한’이 있습니다. ‘반품기한은’에서 조사를 떼고 두 단어를 모두 포함한 문서를 찾습니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 질문만 분해 | `['P1']` | P2는 한 단어로 저장돼 ‘반품’과 ‘기한’의 공통 목록에 들지 못합니다. |
| 문서도 분해 | `['P1', 'P2']` | P2에도 같은 규칙을 적용하자 띄어쓰기가 다른 두 문서가 함께 검색됩니다. |

질문 처리 규칙을 바꾸기 전에 P2가 인덱스에 어떤 단어로 저장됐는지 출력해 보세요.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 10편](../../rag-evaluation/lessons/01-metadata.md) · [RAG 60편 목차](../README.md) · [12편 →](12-bm25.md)
