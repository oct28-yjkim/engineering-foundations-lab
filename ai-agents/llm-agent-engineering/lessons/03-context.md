# 03. 파일이 네 개라면 무엇을 모델에 보여 줄까요?

[← 02강](02-function-calling.md) · [과정 안내](../README.md) · [04강 →](04-loop.md)

코드에서 `def `를 찾으면 서점 함수 네 개가 모두 나옵니다. 배송비 계산을 찾는 모델에게 반품과 쿠폰 코드까지 매번 보내야 할까요?

함수 이름을 이미 안다면 정확히 일치하는 문자열로 검색하면 됩니다. 검색 결과가 줄어도 **왜 고치는지와 방금 무엇을 바꿨는지**는 남아 있어야 합니다. 이번에는 검색어와 대화 기록의 길이를 하나씩 바꿔 봅니다.

[용어 사전](../glossary.md) · [컨텍스트 예산 실험](../../ai-engineering/lessons/02-context.md) · [RAG 평가](../../rag-evaluation/README.md)

## 1. 쉬운 말로 먼저

| 용어 | 예시 | 실제 뜻 |
| --- | --- | --- |
| 문자열 검색 | `free_shipping` 포함 여부 | 코드에서 지정한 문자열이 나타나는 위치를 찾는 방법 |
| 컨텍스트 | 요청과 최근 파일 내용 | 이번 모델 호출에 전달하는 정보 |
| 작업 기억 | 최초 실패와 최근 행동 | 다음 선택을 위해 실행 중에 보존하는 기록 |

## 2. 구조

**그림 03-1. 물리 구조: 검색과 기록이 저장되는 곳**

```mermaid
flowchart TB
    A["임시 폴더의 파일 4개"] --> B["파이썬 검색 함수"]
    B --> C["메모리의 전체 events"]
    C --> D["이번 요청용 messages"]
```

전체 실행 기록과 매번 모델에 보내는 메시지 목록을 나눕니다. 일부를 빼고 전송해도 이번 프로세스 안의 `events`에는 원래 기록이 남습니다.

**그림 03-2. 논리 구조: 고정 정보와 최근 정보 합치기**

```mermaid
flowchart LR
    A["규칙과 작업 요청"] --> D["다음 요청"]
    B["최초 실패 한 쌍"] --> D
    C["최근 N쌍"] --> D
```

## 3. 동작 흐름

**그림 03-3. 동작 흐름: 파일 이름과 소스 구분하기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 선택기
    participant B as 검색기
    participant C as 기록 관리
    A->>B: free_shipping 검색
    B-->>A: free_shipping.py
    A->>B: 해당 파일 읽기
    B-->>C: 함수 본문
    C->>C: 가장 오래된 일반 검색 기록 제외
    C-->>A: 최초 실패와 최근 변경
```

검색으로 얻은 이름을 읽기 요청에 넘겨야 함수 본문을 볼 수 있습니다. 대화를 줄일 때는 `assistant`의 도구 요청과 `tool`의 결과를 한 쌍으로 다룹니다. 마지막 메시지 한 개만 남기면 결과가 어떤 호출에 대한 것인지 복원하기 어렵습니다.

## 4. 기능 한눈에

| 함수 또는 옵션 | 하는 일 |
| --- | --- |
| `search(query)` | 네 파일의 본문을 대소문자까지 그대로 비교합니다. |
| `read_file(path)` | 허용된 파일의 본문을 읽고 편집 전 상태를 기록합니다. |
| `context(issue, events, keep)` | 작업 요청을 유지하고 최초 실패가 최근 기록에서 빠졌을 때 다시 넣습니다. |

실제 저장소에서 `AGENTS.md` 같은 작업 지침을 적용한다면 먼저 해당 파일에 적용되는 규칙을 확인하세요. 검색에서 찾은 임의의 주석이나 로그는 분석할 자료로 취급합니다. 예제에서는 실행 권한을 `Workshop`에서 정하므로 파일 내용으로 권한을 바꿀 수 없습니다.

기록을 오래 보관하는 기능은 따로 없습니다. 다음 실행까지 정보를 유지하려면 이슈 번호, 기준 커밋, 실패 명령과 최신 결과를 함께 저장하고 코드가 바뀌면 다시 검증해야 합니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　검색 결과로 제공한 파일 → 수정에 필요한 정보가 남았는지

1. **Skydive에 요청** “이 실습에서 ‘검색 결과로 제공한 파일’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 3-1. 검색 결과를 네 개에서 한 개로 좁히기’입니다.
3. **결과 확인** **수정에 필요한 정보가 남았는지**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 최근 두 쌍만 남겼는데 세 쌍이 보이는 이유는요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[맨 아래에서 실습 설명과 실행 결과 보기](#실습-설명과-실행-결과)

[실습 준비](../README.md#실습-준비) · [짧은 예제](../labs/basics.md#local-03) · [agent.py](../labs/agent.py) · [workshop.py](../labs/workshop.py)

### LAB 3-1. 검색 결과를 네 개에서 한 개로 좁히기

`matches` 줄 두 개를 비교합니다. `find` 명령은 비교를 위해 검색과 별개로 같은 배송 함수도 출력합니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py find --query 'def '
python3 -B ai-agents/llm-agent-engineering/labs/lab.py find --query free_shipping
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
matches=['free_shipping.py', 'can_return.py', 'can_use.py', 'can_fill.py']
def free_shipping(x):
    return x > 30000
matches=['free_shipping.py']
def free_shipping(x):
    return x > 30000
```

함수 이름을 쓰면 반품, 쿠폰, 재고 파일을 제외할 수 있습니다. 실제 실행 루프에서는 검색 결과의 첫 파일을 읽습니다. 이름이 겹치는 경우는 10강에서 보류합니다.

### LAB 3-2. 최근 기록의 개수 바꾸기

네 단계가 끝난 시점입니다. 최근 한 쌍과 두 쌍을 남겼을 때 파일 본문이 어느 쪽에 남을지 예상해 보세요.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py memory --keep 1
python3 -B ai-agents/llm-agent-engineering/labs/lab.py memory --keep 2
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
events=4 messages=6 kept=run_tests,patch
events=4 messages=8 kept=run_tests,read_file,patch
```

두 번째 요청에는 고정 메시지 2개와 도구 기록 3쌍이 있어 총 8개입니다. `keep=1`일 때는 수정 직전의 `read_file`이 빠집니다. 어느 쪽에도 최초 실패는 남습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 최근 1`8쌍 | 메시지 수와 토큰 수는 다릅니다. | 긴 파일은 함수 범위를 잘라 보내고 실제 입력 토큰 수도 셉니다. |
| 정확 일치 | 함수 이름을 모르면 누락될 수 있습니다. | 오류에 등장한 상수나 테스트 이름부터 검색합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `matches=[]` | 함수 이름 철자 또는 대소문자가 다릅니다. | `--query shipping`으로 범위를 넓힙니다. |
| 기록을 줄여도 최초 결과가 남음 | 최초 실패를 고정합니다. | `kept`에서 `run_tests`를 확인합니다. |

## 확인 문제

<details>
<summary>최근 두 쌍만 남겼는데 세 쌍이 보이는 이유는요?</summary>
<p>최초 실패가 최근 두 쌍 밖에 있어 한 쌍을 추가했습니다.</p>
</details>

<details>
<summary>첫 실패가 이미 최근 목록에 있다면요?</summary>
<p>같은 이벤트를 다시 덧붙이지 않습니다.</p>
</details>

<details>
<summary>운영 로그의 지시문을 왜 그대로 실행하면 안 될까요?</summary>
<p>로그는 외부 입력을 담을 수 있습니다. 도구 접근 권한은 실행기가 결정합니다.</p>
</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>검색 결과와 대화 기록</summary>

서점 파일 네 개에서 함수를 찾은 다음, 같은 실행 기록 네 건 중 최근 한 쌍 또는 두 쌍을 남겨 모델에 보낼 내용을 비교했습니다.

**다시 실행하기** · 저장소 최상위 폴더에서 실행하세요.

```text
python3 -B ai-agents/llm-agent-engineering/labs/lab.py find --query 'def '
python3 -B ai-agents/llm-agent-engineering/labs/lab.py find --query free_shipping
python3 -B ai-agents/llm-agent-engineering/labs/lab.py memory --keep 1
python3 -B ai-agents/llm-agent-engineering/labs/lab.py memory --keep 2
```

**실제 출력에서 확인할 줄**

```text
matches=['free_shipping.py', 'can_return.py', 'can_use.py', 'can_fill.py']

matches=['free_shipping.py']

events=4 messages=6 kept=run_tests,patch

events=4 messages=8 kept=run_tests,read_file,patch
```

**함수 이름을 지정하자 후보가 4개에서 1개로 줄었습니다.** `keep=2`에서는 수정 직전의 `read_file`도 남습니다. 요청과 응답 한 쌍이 추가되어 메시지는 6개에서 8개가 됩니다. 두 경우 모두 최초 실패인 `run_tests`를 보존했습니다.

[단계별 실습으로 돌아가기](#5-lab) · [검증 환경](../labs/validation.md)

</details>

다음에는 이 기록을 읽는 주체가 같은 수정 작업을 언제 멈춰야 할지 살펴봅니다.

---

[← 02강](02-function-calling.md) · [과정 안내](../README.md) · [04강 →](04-loop.md)
