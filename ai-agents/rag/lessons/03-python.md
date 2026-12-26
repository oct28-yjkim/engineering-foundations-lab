# RAG 03. 벡터 DB 없이 Python으로 첫 RAG 만들기

[← 02편](02-cards.md) · [RAG 60편 목차](../README.md) · [04편 →](../../rag-evaluation/lessons/00-retrieval-and-answer.md)

처음 만드는 챗봇이 틀렸을 때 모델에 무슨 글이 전달됐는지 볼 수 있다면 어떨까요? 질문, 검색 결과, 모델에 보낼 최종 입력을 각각 출력하는 작은 프로그램을 만듭니다.

**1부 · 첫 질문과 근거　|　Python · 프롬프트** · [실습 결과 바로 보기](#rag-results)

## 1. 검색기와 생성기가 주고받는 것 { #1-쉬운-말로-먼저 }

검색기의 반환값을 문서 번호와 원문 한 쌍으로 정합니다. 프롬프트는 모델에 보낼 요청문입니다. 아래 함수는 질문, 읽을 자료, 답변 형식을 한 문자열로 만듭니다. 모델이 없어도 이 문자열을 읽으면 왜 어떤 규정이 들어갔는지 검토할 수 있습니다.

## 2. 구조

**그림 03-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["로컬 Python"] --- Y["메모리 문서 목록"]
    X --- Z["선택한 로컬 모델"]
    end
```

**그림 03-2. 논리 구조: 요청문 또는 추가 질문**

```mermaid
flowchart LR
    A["질문과 규정"] --> B["유일한 최고점"]
    A --> C["동점 또는 0점"]
    B --> D["요청문 또는 추가 질문"]
    C --> D
```

## 3. 동작 흐름

세 문서를 훑어 가장 높은 점수를 먼저 구합니다. 그 점수를 받은 문서가 정확히 하나인지 확인한 뒤에만 모델 입력을 만듭니다. 점수가 같다고 첫 문서를 고르면 문서 저장 순서가 답을 결정하기 때문입니다. 아래에서 반환값이 None이면 생성 호출을 생략합니다.

**그림 03-3. 동작 흐름: 근거가 한 건이면 요청문 작성**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as Python
    participant C as 결과
    A->>B: 질문을 prepare에 전달
    B->>B: 상위 점수와 동점 수를 확인
    B->>C: 근거가 한 건이면 요청문 작성
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　검색으로 고른 규정 → 최종 지시문에 포함된 기한과 출처

1. **Skydive에 요청** “이 실습에서 ‘검색으로 고른 규정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 4줄입니다. 첫 줄이 `규정만 읽고 기한과 출처를 쓰세요.`인지 확인하세요. “**최종 지시문에 포함된 기한과 출처**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 문서가 한 건도 없으면 어디서 멈출까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

첫 질문에는 ‘행사’가 있고 두 번째에는 없습니다. 두 요청 중 어느 쪽만 생성 단계로 넘어갈까요?

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
docs = {"P1": "일반 상품 반품 7일", "P2": "행사 상품 반품 3일",
        "P3": "택배 배송 2일"}

def prepare(question):
    q = set(question.split())
    scores = {k: len(q.intersection(v.split())) for k, v in docs.items()}
    top = max(scores.values(), default=0)
    ids = [k for k in docs if top and scores[k] == top]
    if len(ids) != 1:
        return None
    key = ids[0]
    return f"규정만 읽고 기한과 출처를 쓰세요.\n[{key}] {docs[key]}\n질문: {question}"

for question in ("행사 상품 반품", "상품 반품"):
    print(prepare(question) or "어떤 상품인가요?")
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
규정만 읽고 기한과 출처를 쓰세요.
[P2] 행사 상품 반품 3일
질문: 행사 상품 반품
어떤 상품인가요?
```

첫 요청의 입력에는 P2와 3일이 함께 있습니다. 두 번째 요청에서는 일반 상품과 행사 상품을 가를 수 없어 사용자에게 묻습니다. 출력 중 ‘규정만 읽고’로 시작하는 부분은 모델에게 보낼 입력입니다.

</details>

### 선택 실습 · 로컬 모델로 실제 답변 받기

위 코드를 먼저 실행한 뒤, 같은 Python 파일 끝에 아래 코드를 덧붙입니다. 로컬 Ollama 서버에 내려받아 둔 모델이 있는 경우에만 실행하세요. 모델 이름은 자신의 설치와 맞춥니다. 요청에는 위 가상 규정만 넣습니다. 서버가 없어도 앞의 검색 실습은 끝까지 실행됩니다.

```python
import json
from urllib.request import Request, urlopen

prompt = prepare("행사 상품 반품")
if prompt:
    body = {"model": "llama3.2", "prompt": prompt, "stream": False}
    req = Request("http://127.0.0.1:11434/api/generate",
                  data=json.dumps(body).encode(),
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=90) as response:
        print(json.load(response)["response"])
```

결과에 ‘3일’과 ‘P2’가 모두 있는지 확인하세요. 이어서 P2의 기한만 5일로 바꾸고 다시 실행해 답이 바뀌는지 봅니다. 모델 출력은 실행마다 달라질 수 있습니다. 서버 연결 오류는 모델 호출 단계의 문제이므로 먼저 위에서 인쇄한 프롬프트를 확인합니다.

## 5. 제약과 점검 방법

최고점이 하나여도 반품과 무관한 문서일 수 있습니다. ‘택배 반품 배송’처럼 단어가 섞인 질문도 시험해 보세요. 모델 응답을 붙일 때는 기한과 출처가 실제 입력과 맞는지 따로 평가합니다.

## 확인 문제

<details>
<summary>문서가 한 건도 없으면 어디서 멈출까요?</summary>
<p>max의 기본값이 0이므로 후보 목록이 비고 prepare는 None을 반환합니다. 빈 결과와 검색 서버 오류는 운영 기록에서 구분합니다.</p>
</details>

## 더 읽기

[RAG 원 논문](https://arxiv.org/abs/2005.11401) · [Ollama의 로컬 생성 요청](https://docs.ollama.com/api/generate)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>요청문을 만들 때와 상품을 되물을 때</summary>

질문에 맞는 문서가 한 건일 때만 모델에 보낼 요청문을 만듭니다. 아래에서 첫 번째 출력은 생성 전의 입력이고 두 번째는 고객에게 되묻는 문장입니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 행사 상품 반품 | `규정만 읽고 기한과 출처를 쓰세요.`<br>`[P2] 행사 상품 반품 3일`<br>`질문: 행사 상품 반품` | P2만 최고점입니다. 요청문에 지시, 출처가 붙은 규정, 질문이 차례로 들어갑니다. |
| 상품 반품 | `어떤 상품인가요?` | 일반 상품과 행사 상품이 동점이라 모델을 호출하기 전에 종류를 묻습니다. |

두 번째 질문에 ‘일반’을 붙여 보세요. 추가 질문 대신 P1과 7일이 들어간 요청문을 볼 수 있습니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 02편](02-cards.md) · [RAG 60편 목차](../README.md) · [04편 →](../../rag-evaluation/lessons/00-retrieval-and-answer.md)
