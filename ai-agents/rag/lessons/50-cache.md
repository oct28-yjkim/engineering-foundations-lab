# RAG 50. 질문이 같으면 이전 고객의 답을 재사용해도 될까요?

[← 49편](49-deletion.md) · [RAG 60편 목차](../README.md) · [51편 →](51-deploy.md)

두 고객이 모두 “며칠 안에 반품할 수 있나요?”라고 물었습니다. 첫 고객은 일반 도서, 두 번째는 행사 도서입니다. 질문 문장을 키로 저장했다면 어떤 답이 돌아올까요?

**10부 · 접근 권한과 데이터 관리　|　캐시 격리** · [실습 결과 바로 보기](#rag-results)

## 1. 무엇을 재사용하는지부터 구분합니다 { #1-쉬운-말로-먼저 }

질문 임베딩은 모델 버전과 입력에, 검색 후보는 권한과 필터 및 인덱스 버전에, 완성 답변은 주문 조건과 실제 근거까지 의존합니다. 질문이 같다는 이유만으로 세 단계를 한 캐시에 합칠 수 없습니다.

## 2. 구조

**그림 50-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["질문 API"] --- Y["권한 확인 서버"]
    X --- Z["범위별 캐시"]
    end
```

**그림 50-2. 논리 구조: 두 번째 요청의 값**

```mermaid
flowchart LR
    A["같은 질문 문자열"] --> B["질문만 캐시 키로 사용"]
    A --> C["주문과 버전별로 분리"]
    B --> D["두 번째 요청의 값"]
    C --> D
```

## 3. 동작 흐름

공유 가능한 공개 규정이라도 주문별 답변은 따로 저장합니다. 아래는 사용자, 주문, 규정 버전, 권한 변경 번호를 포함한 키와 질문만 있는 키를 비교합니다. 마지막에는 같은 고객의 권한 번호를 하나 올립니다.

**그림 50-3. 동작 흐름: 기존 값의 재사용 여부 확인**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 캐시 격리
    participant C as 결과
    A->>B: 현재 권한 판정
    B->>B: 요청 조건으로 키 구성
    B->>C: 기존 값의 재사용 여부 확인
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　사용자와 문서 버전 → 저장된 답을 다시 써도 되는 조건

1. **Skydive에 요청** “이 실습에서 ‘사용자와 문서 버전’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `None None`인지 확인하세요. “**저장된 답을 다시 써도 되는 조건**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 만료 시간을 1분으로 줄이면 권한 관리가 끝날까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

두 번째 고객에게 첫 답이 잘못 재사용되는 지점을 찾습니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
q = "며칠 안에 반품할 수 있나요?"
simple, scoped = {}, {}
for user, order, rev, auth, days in [("A", 1, 2, 1, 7), ("B", 2, 2, 1, 3),
                                    ("B", 2, 2, 2, 3)]:
    key = (q, user, order, rev, auth)
    print(simple.get(q), scoped.get(key))
    simple[q] = scoped[key] = days
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
None None
7 None
3 None
```

질문 키에서는 두 번째 요청에 7이 나옵니다. 범위를 나눈 키에서는 권한 변경 뒤에도 이전 값이 적중하지 않습니다. 캐시를 놓친 상태가 이 상황에서는 올바른 동작입니다.

</details>

## 5. 제약과 점검 방법

예제 키가 모든 서비스에 충분하다는 뜻은 아닙니다. 조직과 모델 버전, 접근 취소 시점도 고려합니다. 사용자 원문이 키나 로그에 드러나지 않게 하고, 민감한 요청은 저장하지 않는 선택도 있습니다.

## 확인 문제

<details>
<summary>만료 시간을 1분으로 줄이면 권한 관리가 끝날까요?</summary>
<p>취소 뒤 그 1분 동안 노출될 수 있습니다. 현재 권한 재검사와 즉시 무효화 경로가 필요합니다.</p>
</details>

## 더 읽기

[버전별 규정 검색](../../rag-evaluation/lessons/01-metadata.md) · [OWASP 벡터와 임베딩 위험](https://genai.owasp.org/llmrisk/llm082025-vector-and-embedding-weaknesses/) · [OWASP 접근 권한 확인](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>캐시 키에 고객과 권한을 반영한 효과</summary>

두 고객의 질문 문구는 같습니다. 왼쪽은 질문만으로 찾은 이전 답이고 오른쪽은 사용자·주문·규정·권한 버전까지 확인한 결과입니다. None은 저장된 답이 없다는 뜻입니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 고객 A의 첫 질문 | `None None` | 아직 저장한 답이 없어 두 방식 모두 새로 조회합니다. |
| 고객 B의 같은 질문 | `7 None` | 왼쪽에는 A의 7일이 나타납니다. 오른쪽은 재사용하지 않아 B의 3일 규정을 조회할 수 있습니다. |
| B의 권한 버전 변경 | `3 None` | 왼쪽은 이전 3일을 돌려줍니다. 오른쪽은 권한 변경 전 답을 다시 쓰지 않습니다. |

마지막 요청에서 권한 버전을 바꾸지 않으면 오른쪽에도 3이 나옵니다. 어떤 조건이 캐시 키를 바꿨는지 확인하세요.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 49편](49-deletion.md) · [RAG 60편 목차](../README.md) · [51편 →](51-deploy.md)
