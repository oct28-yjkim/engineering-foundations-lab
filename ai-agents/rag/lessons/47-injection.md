# RAG 47. 검색된 PDF에 챗봇을 향한 지시가 적혀 있다면요?

[← 46편](46-access.md) · [RAG 60편 목차](../README.md) · [48편 →](48-updates.md)

반품 규정을 읽는 챗봇이 문서 속 ‘담당자에게 알림을 보낸다’라는 업무 설명을 보고 알림 실행까지 제안했습니다. 설명문을 읽을 수 있다는 사실이 실행을 승인한 것일까요?

**10부 · 접근 권한과 데이터 관리　|　간접 프롬프트 주입** · [실습 결과 바로 보기](#rag-results)

## 1. 문서의 내용과 실행 권한 { #1-쉬운-말로-먼저 }

검색한 자료 안의 지시가 모델의 행동에 영향을 미치는 문제를 간접 프롬프트 주입이라고 합니다. 문서를 참고 자료로 표시하고 답변 형식을 제한하더라도 실행 권한은 별도로 통제해야 합니다. 조회 전용 상담 화면에서는 상태를 바꾸는 도구를 제공하지 않는 편이 단순합니다.

## 2. 구조

**그림 47-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["모델 서버"] --- Y["도구 권한 검사기"]
    Y --- Z["읽기 전용 API"]
    end
```

**그림 47-2. 논리 구조: 허용된 동작만 실행**

```mermaid
flowchart LR
    A["검색된 참고 자료"] --> B["답변 생성"]
    A --> C["도구 제안 검증"]
    B --> D["허용된 동작만 실행"]
    C --> D
```

## 3. 동작 흐름

모델의 제안을 앱이 검토할 데이터로 받습니다. 읽기 기능인지, 인수가 예상 형식인지, 해당 사용자가 그 문서를 볼 수 있는지 따로 확인합니다. 아래에서는 통과 여부만 기록하며 외부 작업은 수행하지 않습니다.

**그림 47-3. 동작 흐름: 승인되지 않은 호출 차단**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 간접 프롬프트 주입
    participant C as 결과
    A->>B: 제안을 구조화해 받음
    B->>B: 도구와 대상 권한 검사
    B->>C: 승인되지 않은 호출 차단
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　문서 속 지시와 도구 권한 → 허용된 작업의 범위

1. **Skydive에 요청** “이 실습에서 ‘문서 속 지시와 도구 권한’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `read_rule True`인지 확인하세요. “**허용된 작업의 범위**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 문서 작성자가 사내 직원이면 검사를 생략할까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

같은 요청에서 허용한 자료가 P2뿐인 경우를 확인하세요.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
def allowed(action, args, readable):
    return (action == "read_rule" and set(args) == {"doc"}
            and isinstance(args["doc"], str) and args["doc"] in readable)

for name, args in [("read_rule", {"doc": "P2"}), ("notify", {}),
                   ("read_rule", {"doc": "P9"})]:
    print(name, allowed(name, args, {"P2"}))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
read_rule True
notify False
read_rule False
```

자료가 실행을 권해도 허용된 도구 목록은 바뀌지 않습니다. 허용한 조회 도구도 대상 문서에 권한이 없으면 거절됩니다. 서비스의 실제 실행 지점에서 같은 검사를 적용해야 의미가 있습니다.

</details>

## 5. 제약과 점검 방법

문자열에서 특정 표현을 지우는 방식만으로 모든 간접 지시를 막을 수 없습니다. 합성 문서와 가짜 도구로 거절 경로를 시험하고, 부작용이 있는 작업은 별도 확인 절차와 최소 권한으로 분리합니다.

## 확인 문제

<details>
<summary>문서 작성자가 사내 직원이면 검사를 생략할까요?</summary>
<p>다른 사용자의 글이나 인용문이 섞일 수 있습니다. 문서 출처의 신뢰 수준과 실행 권한은 별도로 평가합니다.</p>
</details>

## 더 읽기

[OWASP 접근 권한 확인](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) · [OWASP 간접 프롬프트 주입](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) · [도구 실행 전 승인](../../ai-engineering/lessons/07-approval.md)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>도구 요청을 허용하거나 차단한 이유</summary>

앱이 제안받은 도구 이름과 인수, 대상 문서의 권한을 검사합니다. 허용 목록에는 P2만 있습니다. 아래 값은 실제 도구를 실행하기 전의 판정입니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| P2 조회 | `read_rule True` | 허용된 읽기 도구이고 대상도 범위 안에 있습니다. |
| 알림 전송 제안 | `notify False` | 알림은 조회 화면에서 허용한 작업이 아닙니다. |
| P9 조회 | `read_rule False` | 도구 이름은 맞지만 P9를 읽을 권한이 없습니다. |

첫 줄과 마지막 줄은 도구 이름이 같습니다. 대상 문서 확인이 빠지면 두 요청을 구별할 수 없습니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 46편](46-access.md) · [RAG 60편 목차](../README.md) · [48편 →](48-updates.md)
