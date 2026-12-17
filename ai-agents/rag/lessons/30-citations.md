# RAG 30. 각 문장 옆의 출처를 누르면 정확한 조항이 열릴까요?

[← 29편](29-abstain.md) · [RAG 60편 목차](../README.md) · [31편 →](31-exact.md)

‘3일’ 옆의 링크를 눌렀더니 오늘 개정된 7일 규정이 열립니다. 작성 당시에는 맞는 인용이었는데 지금은 확인할 수 없습니다. 링크에 무엇을 남겨야 할까요?

**6부 · 문맥과 인용 설계　|　출처 추적**

## 1. 인용은 문서 속 위치입니다 { #1-쉬운-말로-먼저 }

문서 ID는 원본을, 버전은 당시 내용을, 페이지와 문장 위치는 확인할 부분을 가리킵니다. 주장을 여러 개 쓴다면 각 주장을 별도 위치에 연결합니다. 모델에게 임의의 URL을 쓰게 하기보다 앱에서 검증한 ID로 원문 링크를 만듭니다.

## 2. 구조

**그림 30-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["응답 API"] --- Y["문서 버전 저장소"]
    Y --- Z["원문 뷰어"]
    end
```

**그림 30-2. 논리 구조: 근거 문장 확인**

```mermaid
flowchart LR
    A["답변과 인용 ID"] --> B["요청에 전달된 ID 확인"]
    A --> C["버전과 페이지 대조"]
    B --> D["근거 문장 확인"]
    C --> D
```

## 3. 동작 흐름

먼저 그 요청에 제공한 문서인지 확인합니다. 다음으로 저장한 버전과 페이지가 맞는지 검사하고 원문이 주장을 뒷받침하는지 봅니다. 링크를 열 때에도 현재 사용자가 여전히 읽을 수 있는 문서인지 확인합니다.

**그림 30-3. 동작 흐름: 주장과 인용 문구 대조**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 출처 추적
    participant C as 결과
    A->>B: 제공한 문서 ID 검사
    B->>B: 버전과 페이지 확인
    B->>C: 주장과 인용 문구 대조
```

## 4. LAB

세 종류의 인용 실패를 서로 다른 결과로 표시합니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
sent = {("P2", 2, 4): "행사 상품 반품 3일"}
def verify(ref, claim):
    if ref[0] not in {r[0] for r in sent}:
        return "없는 ID"
    if ref not in sent:
        return "위치 불일치"
    return "확인" if sent[ref] == claim else "주장 재검토"

for ref in [("P9", 2, 4), ("P2", 1, 4), ("P2", 2, 4)]:
    print(verify(ref, "행사 상품 반품 3일"))
print(verify(("P2", 2, 4), "배송비 무료"))
PY
```

**실행 결과**

<!-- lab: expect match=exact -->
```text
없는 ID
위치 불일치
확인
주장 재검토
```

ID를 바르게 써도 페이지가 다르면 두 번째 검사에서 멈춥니다. 마지막처럼 위치까지 맞지만 다른 사실을 붙이면 인용으로 인정할 수 없습니다.

## 5. 제약과 점검 방법

실습은 원문 그대로의 주장만 인정합니다. 바꿔 쓴 표현은 의미 검토가 필요합니다. PDF를 다시 추출하면 글자 위치가 변할 수 있으므로 추출 버전과 원문 일부의 해시를 같이 보관합니다.

## 확인 문제

<details>
<summary>고객이 지금은 열 수 없는 문서라면?</summary>
<p>내용과 제목 노출을 막고 현재 허용된 근거로 다시 답할 수 있는지 확인합니다.</p>
</details>

## 더 읽기

[검색 순위와 인용 채점](../../ai-engineering/lessons/05-evaluation.md) · [ALCE 인용 평가](https://arxiv.org/abs/2305.14627)

---

[← 29편](29-abstain.md) · [RAG 60편 목차](../README.md) · [31편 →](31-exact.md)
