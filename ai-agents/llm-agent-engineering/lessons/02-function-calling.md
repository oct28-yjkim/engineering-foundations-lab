# 02. 모델이 파일을 읽겠다고 하면 누가 실행할까요?

[← 01강](01-first-fix.md) · [과정 안내](../README.md) · [03강 →](03-context.md)

모델이 `free_shipping.py`를 읽겠다고 답했습니다. 이때 디스크에서 파일을 연 프로그램은 무엇일까요? 모델이 보낸 요청에 `extra`라는 항목이 붙었다면 그대로 넘겨도 될까요?

함수 호출에서는 모델이 **이름과 인자**를 제안합니다. 우리 프로그램이 등록된 이름인지, 인자 이름과 자료형이 맞는지 확인한 뒤에 함수를 실행합니다. 이 두 단계를 나눠 두면 모델이 바뀌어도 같은 규칙을 적용할 수 있습니다.

[용어 사전](../glossary.md) · [MCP 첫 호출](../../mcp/lessons/00-overview-first-call.md) · [vLLM 도구 호출](https://docs.vllm.ai/en/stable/features/tool_calling/)

## 1. 쉬운 말로 먼저

| 용어 | 예시 | 실제 뜻 |
| --- | --- | --- |
| 도구 | 파일 검색 | 실행기가 제공한 함수 |
| 스키마 | `read_file`에는 `path` 하나 | 받을 수 있는 필드와 값의 형식을 기술한 규칙 |
| 호출 ID | 접수 번호 `c1` | 제안한 호출과 실행 결과를 연결하는 식별자 |

## 2. 구조

**그림 02-1. 물리 구조: 요청을 파이썬 함수로 바꾸는 경계**

```mermaid
flowchart TB
    A["고정 응답 또는 모델 서버"] --> B["local_model.py 응답 해석"]
    B --> C["agent.py 인자 검사"]
    C --> D["workshop.py 파일 접근"]
```

기본 실습의 `wire`는 응답 JSON을 메모리에서 만듭니다. 실제 서버와 통신하는 07강도 같은 `decode`를 사용합니다.

**그림 02-2. 논리 구조: 호출이 파일에 도달하기까지**

```mermaid
flowchart LR
    A["호출 1건"] --> B["이름 확인"]
    B --> C["필수 인자와 값"]
    C --> D["실행 권한"]
    D --> E["허용된 함수"]
```

## 3. 동작 흐름

**그림 02-3. 동작 흐름: 검색 결과를 원래 요청과 연결**

```mermaid
sequenceDiagram
    autonumber
    participant A as 모델
    participant B as 실행기
    participant C as 검색 도구
    A->>B: c1, search, query 값 전달
    B->>B: 이름과 인자 검사
    B->>C: free_shipping 검색
    C-->>B: 파일 이름 한 개
    B-->>A: tool_call_id가 c1인 결과
```

요청을 보내기 전에 모델에게 함수 설명을 알려 줍니다. 모델이 응답하면 `function.arguments` 안의 JSON 문자열을 한 번 더 해석합니다. 실행 뒤에는 처음에 받은 ID를 `tool_call_id`에 써서 같은 호출의 결과임을 표시합니다.

## 4. 기능 한눈에

| 함수 또는 옵션 | 하는 일 |
| --- | --- |
| `function()` | 도구의 이름, 설명, 필수 인자를 JSON 스키마로 만듭니다. |
| `Action.check()` | 누락과 추가 필드, 자료형, 허용된 연산자를 검사합니다. |
| `execute()` | 등록한 네 함수 중 하나를 선택해 호출합니다. |
| `Event.messages()` | 도구 요청과 결과를 대화 메시지 두 개로 묶습니다. |

다음은 응답의 `tool_calls` 목록에 들어가는 원소 한 개입니다. `arguments`의 따옴표가 한 번 더 감싸져 있는 부분을 확인하세요.

```json
{"id":"c1","type":"function","function":{"name":"search","arguments":"{\"query\":\"free_shipping\"}"}}
```

`search`는 실제 검색 함수입니다. `shell`처럼 등록하지 않은 이름은 호출할 수 없습니다. 응답에 있는 문자열을 그대로 파이썬 코드로 실행할 이유도 없습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　모델이 요청한 작업 → 실행기가 실제로 허용한 파일 조작

1. **Skydive에 요청** “이 실습에서 ‘모델이 요청한 작업’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 2-1. 요청 세 개 비교하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 4줄입니다. 첫 줄이 `tools: run_tests search read_file patch`인지 확인하세요. “**실행기가 실제로 허용한 파일 조작**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 스키마에 맞는 경로면 읽어도 될까요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[맨 아래에서 실습 설명과 실행 결과 보기](#실습-설명과-실행-결과)

[실습 준비](../README.md#실습-준비) · [짧은 예제](../labs/basics.md#local-02) · [agent.py](../labs/agent.py) · [local_model.py](../labs/local_model.py)

### LAB 2-1. 요청 세 개 비교하기

정상 검색, 필드 하나를 더 보낸 읽기, 등록하지 않은 셸 요청을 차례로 넣습니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py contract
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
tools: run_tests search read_file patch
search allowed edits=0
read_file refused=fields edits=0
shell refused=tool edits=0
```

두 번째 요청은 함수 이름이 맞아도 인자가 달라 `fields`에서 멈춥니다. 마지막 요청은 함수 이름부터 확인할 수 없어 `tool`에서 멈춥니다.

### LAB 2-2. 호출 수 바꾸기

같은 응답에서 호출 목록의 원소 수만 1개, 0개, 2개로 바꿉니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py wire
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
calls=1 id=c1 hits=['free_shipping.py']
calls=0 refused=invalid-call
calls=2 refused=invalid-call
```

이번 실행기는 한 차례에 도구 한 개만 받습니다. 여러 호출을 처리하려면 각 ID에 결과를 짝지어야 하고, 두 편집이 충돌할 때 적용 순서도 정해야 합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 문자열 인자 1`80자 | 학습용 입력의 크기를 제한합니다. | 검색어는 공백만 넣지 말고 60자 이내로 씁니다. |
| 호출 1개만 허용 | 단계별로 효과를 확인합니다. | 빈 목록도 성공으로 처리하지 않습니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `invalid-call` | 응답 형식이나 호출 수가 다릅니다. | `tool_calls` 길이와 `arguments`가 JSON 문자열인지 확인합니다. |
| `fields` | 요청에 필드가 더 있거나 빠졌습니다. | `read_file`에는 `path`만 남깁니다. |

## 확인 문제

<details>
<summary>스키마에 맞는 경로면 읽어도 될까요?</summary>
<p>경로가 문자열이라는 사실만 확인했습니다. 실제로 허용된 이름인지는 파일 도구가 따로 검사합니다.</p>
</details>

<details>
<summary>도구가 출력한 파일 이름은 어떤 역할로 돌아가나요?</summary>
<p>tool 역할의 메시지로 보냅니다. 요청 ID를 함께 넣습니다.</p>
</details>

<details>
<summary>호출이 비어 있으면 버그가 해결됐나요?</summary>
<p>이 실습에서는 검증 결과가 있어야 해결됩니다. 빈 호출은 중단 사유입니다.</p>
</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>도구 호출 허용과 거절</summary>

실행기가 잘못된 도구를 걸러 내는지 확인했습니다. 정상 검색 뒤에 불필요한 인자를 붙인 읽기 요청과 미등록 셸 요청을 보냈습니다. 이어서 응답 한 번에 든 호출 수를 바꿨습니다.

**다시 실행하기** · 저장소 최상위 폴더에서 실행하세요.

```text
python3 -B ai-agents/llm-agent-engineering/labs/lab.py contract
python3 -B ai-agents/llm-agent-engineering/labs/lab.py wire
```

**실제 출력에서 확인할 줄**

```text
search allowed edits=0
read_file refused=fields edits=0
shell refused=tool edits=0

calls=1 id=c1 hits=['free_shipping.py']
calls=0 refused=invalid-call
calls=2 refused=invalid-call
```

**파일 변경은 0건이었습니다.** `fields`는 인자 이름, `tool`은 함수 이름 검사에서 멈춘 경우입니다. 호출이 하나일 때만 접수 번호 `c1`과 검색 결과가 연결됐습니다. 이 실행기는 한 차례에 하나씩만 처리하므로 0개와 2개는 모두 거절했습니다.

[단계별 실습으로 돌아가기](#5-lab) · [검증 환경](../labs/validation.md)

</details>

다음에는 도구가 정상적으로 반환한 파일 네 개 중 무엇을 모델에 남길지 결정합니다.

---

[← 01강](01-first-fix.md) · [과정 안내](../README.md) · [03강 →](03-context.md)
