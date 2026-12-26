# 05. 수정 권한은 어느 파일까지 열어야 할까요?

[← 04강](04-loop.md) · [과정 안내](../README.md) · [06강 →](06-repair.md)

배송 함수를 수정하라고 승인했습니다. 이 승인을 받은 에이전트가 상위 폴더의 파일도 읽을 수 있어야 할까요? 테스트의 기대값을 바꿀 수 있다면 통과 기록은 얼마나 믿을 만할까요?

이 실습에서 읽을 수 있는 파일은 예제 네 개뿐입니다. **수정할 수 있는 부분은 해당 이슈의 비교 연산자 한 곳**입니다. 승인 플래그를 켰을 때 정확히 무엇이 달라지는지 비교합니다.

[용어 사전](../glossary.md) · [승인과 예약](../../ai-engineering/lessons/07-approval.md) · [Docker 격리와 권한](https://docs.docker.com/engine/security/)

## 1. 쉬운 말로 먼저

| 용어 | 예시 | 실제 뜻 |
| --- | --- | --- |
| 허용 목록 | 네 파일의 정확한 이름 | 처음부터 허용한 대상만 통과시키는 규칙 |
| 승인 | 임시 예제 수정에 동의 | 특정 범위의 변경을 허용하는 결정 |
| 샌드박스 | 외부 접근을 제한한 작업 환경 | 실행 코드가 쓸 수 있는 파일과 네트워크 등 자원의 경계 |

## 2. 구조

**그림 05-1. 물리 구조: 임시 코드와 채점 자료 분리**

```mermaid
flowchart TB
    A["실행기 내부의 기대값"] --> B["결과 비교"]
    C["임시 폴더의 함수"] --> D["별도 Python 프로세스"]
    D --> B
```

테스트 기대값은 부모 프로세스 안에 둡니다. 자식은 정해진 입력으로 함수의 반환값만 계산합니다. 임시 폴더와 별도 프로세스는 정리와 재실행을 편하게 해 주지만 운영체제 수준의 샌드박스까지 제공하지는 않습니다.

**그림 05-2. 논리 구조: 편집 요청의 조건**

```mermaid
flowchart LR
    A["대상 파일 확인"] --> B["현재 코드 대조"]
    B --> C["실패 재현과 최근 읽기"]
    C --> D["승인과 횟수"]
    D --> E["비교식만 기록"]
```

## 3. 동작 흐름

**그림 05-3. 동작 흐름: 같은 승인으로 다른 경로에 접근하면**

```mermaid
sequenceDiagram
    autonumber
    participant A as 호출자
    participant B as 실행기
    participant C as 파일
    A->>B: 상위 경로 읽기
    B-->>A: path 거절
    A->>B: 승인된 비교식 변경
    B->>C: 읽어 둔 내용과 현재 내용 대조
    C-->>B: 일치
    B->>C: 고정 서식으로 새 함수 쓰기
    B-->>A: 차이 반환
```

`patch`는 모델이 보낸 프로그램 전체를 저장하지 않습니다. 현재 비교식과 허용 연산자를 검사하고 실행기가 보관한 함수 서식으로 소스를 새로 만듭니다. 테스트 직전에도 그 서식과 다르면 `unexpected-source`로 중단합니다.

## 4. 기능 한눈에

| 함수 또는 옵션 | 하는 일 |
| --- | --- |
| `_file(name)` | 정해진 파일 이름, 링크 여부, 실제 상위 폴더를 확인합니다. |
| `_current()` | 현재 파일이 실행기가 기대하는 원문과 정확히 같은지 대조합니다. |
| `patch(path, old, new)` | 수정 근거와 승인을 검사하고 새 변경분을 만듭니다. |
| `--approve-demo` | `guard`와 `local`에서 임시 예제의 제한된 편집을 허용합니다. |

실습의 `demo`는 고정된 예제 수정을 자동으로 허용합니다. `local`은 기본적으로 편집을 거절합니다. 두 모드 모두 수정은 최대 두 번이며 셸 실행 도구가 없습니다.

실제 저장소에서 전체 패치를 실행하려면 신뢰하지 않는 코드가 테스트 중에도 실행될 수 있습니다. 일회용 격리 환경에 필요한 소스만 복사하고, 인증 정보와 호스트 소켓을 빼고, 외부 통신·CPU·메모리·시간을 제한하세요. 검토한 커밋과 변경분이 달라지면 승인을 다시 확인하는 절차도 필요합니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　허용한 수정 경로 → 거절된 요청과 남은 파일 차이

1. **Skydive에 요청** “이 실습에서 ‘허용한 수정 경로’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 5-1. 승인 없이 요청하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `read_file refused=path edits=0`인지 확인하세요. “**거절된 요청과 남은 파일 차이**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 수정 승인이 있으면 테스트 파일도 변경할 수 있나요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[맨 아래에서 실습 설명과 실행 결과 보기](#실습-설명과-실행-결과)

[실습 준비](../README.md#실습-준비) · [짧은 예제](../labs/basics.md#local-05) · [workshop.py](../labs/workshop.py) · [test_agent.py](../labs/test_agent.py)

### LAB 5-1. 승인 없이 요청하기

`guard`는 실패 재현과 대상 파일 읽기를 마친 뒤 상위 경로 읽기와 대상 편집을 시도합니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py guard
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
read_file refused=path edits=0
patch refused=approval edits=0
```

두 요청이 서로 다른 이유로 멈춥니다. `edits=0`이므로 변경된 내용은 없습니다.

### LAB 5-2. 같은 요청에 임시 수정만 허용하기

첫 줄과 두 번째 줄 중 어떤 결과가 달라질지 예상하고 실행합니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py guard --approve-demo
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
read_file refused=path edits=0
patch allowed edits=1
--- a/free_shipping.py
+++ b/free_shipping.py
@@ -1,2 +1,2 @@
 def free_shipping(x):
-    return x > 30000
+    return x >= 30000
```

상위 경로 읽기는 여전히 거절됩니다. 변경분에는 비교식 한 줄만 보입니다. 전체 검사 결과는 `demo --diff`에서 확인합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 편집 횟수 2회 | 반복되는 수정을 제한합니다. | 다시 수정할 때는 최신 파일을 읽습니다. |
| 테스트 프로세스당 5초 | 작은 함수만 실행합니다. | 임의의 외부 소스를 이 실습 실행기에 연결하지 않습니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `missing-evidence` | 최초 실패 또는 최신 읽기가 빠졌습니다. | 수정 전 `run_tests`와 `read_file`의 순서를 확인합니다. |
| `comparison` | 기존 연산자와 다르거나 같은 값으로 고치려 했습니다. | 방금 읽은 줄과 `old`, `new`를 나란히 놓습니다. |

## 확인 문제

<details>
<summary>수정 승인이 있으면 테스트 파일도 변경할 수 있나요?</summary>
<p>기대값은 파일 도구에서 접근할 수 없습니다. 검사 대상만 바뀝니다.</p>
</details>

<details>
<summary>파이썬의 격리 모드만으로 외부 코드를 실행해도 될까요?</summary>
<p>이 모드는 파이썬 시작 설정의 일부를 제한합니다. 운영체제의 파일과 통신 권한까지 제한하지 않습니다.</p>
</details>

<details>
<summary>두 번째 수정 전에 다시 읽는 이유는요?</summary>
<p>첫 수정 뒤에 사라진 원문을 근거로 다시 쓰지 않도록 합니다.</p>
</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>편집 승인 전후 비교</summary>

상위 폴더 읽기와 배송 함수 편집을 차례로 요청했습니다. 두 번째 실행에서만 임시 예제의 비교식 편집을 허용했습니다.

**다시 실행하기** · 저장소 최상위 폴더에서 실행하세요.

```text
python3 -B ai-agents/llm-agent-engineering/labs/lab.py guard
python3 -B ai-agents/llm-agent-engineering/labs/lab.py guard --approve-demo
```

**실제 출력에서 확인할 줄**

```text
read_file refused=path edits=0
patch refused=approval edits=0

read_file refused=path edits=0
patch allowed edits=1
```

**승인 뒤에도 상위 폴더는 열리지 않았습니다.** 두 번 모두 `refused=path`가 남습니다. 허용한 변경은 배송 함수 한 줄뿐이며 두 번째 실행에서 `edits`가 0에서 1로 바뀝니다. 이 단계에서는 변경 권한만 확인했습니다.

[단계별 실습으로 돌아가기](#5-lab) · [검증 환경](../labs/validation.md)

</details>

수정 범위를 좁혀도 잘못된 연산자는 여전히 선택할 수 있습니다. 다음 강의에서 그 오류를 잡아 봅니다.

---

[← 04강](04-loop.md) · [과정 안내](../README.md) · [06강 →](06-repair.md)
