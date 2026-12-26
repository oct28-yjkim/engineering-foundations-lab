# 07. 대본을 빼고 로컬 LLM을 연결하면 무엇이 달라질까요?

[← 06강](06-repair.md) · [과정 안내](../README.md) · [08강 →](08-review.md)

“반품은 7일째까지 됩니다.” 그런데 코드가 `x < 7`이라면 7일째에는 거절됩니다. 이제 수정 후보를 미리 알려 주지 않고 모델이 도구를 골라 이 문제를 해결할 수 있는지 살펴봅니다.

먼저 서버가 없어도 실행할 수 있는 기준 실험을 만듭니다. 그다음 **같은 작업, 같은 테스트, 같은 권한**을 유지한 채 행동을 고르는 부분만 로컬 모델로 바꿉니다. 실제 모델의 결과는 중간에 멈출 수도 있습니다.

[용어 사전](../glossary.md) · [vLLM 과정](../../../ai-inference/vllm/README.md) · [도구 호출 설정](https://docs.vllm.ai/en/stable/features/tool_calling/) · [서버 API](https://docs.vllm.ai/en/v0.8.5/serving/openai_compatible_server.html)

## 1. 쉬운 말로 먼저

| 용어 | 예시 | 실제 뜻 |
| --- | --- | --- |
| 추론 서버 | 같은 컴퓨터에서 실행한 vLLM | 모델에 입력을 보내 생성 결과를 받는 서비스 |
| 클라이언트 | `local_model.py` | 요청을 만들고 응답을 해석하는 코드 |
| 도구 호출 파서 | Qwen2.5의 `hermes` 설정 | 모델의 출력을 구조화된 호출로 해석하는 서버 기능 |

## 2. 구조

**그림 07-1. 물리 구조: 기본 실습과 선택 서버의 위치**

```mermaid
flowchart TB
    A["lab.py"] --> B["로컬 HTTP 클라이언트"]
    B -->|"127.0.0.1"| C["선택 vLLM 서버"]
    C --> D["모델 가중치"]
    A --> E["임시 파이썬 파일"]
```

모델 서버가 파일을 직접 열 필요는 없습니다. 실행기는 작업 설명과 도구 목록, 최근 도구 결과를 보냅니다. 클라이언트 목적지는 `127.0.0.1`로 고정합니다. 서버는 클라이언트에서 이 주소로 접근할 수 있는 환경에 띄우세요.

**그림 07-2. 논리 구조: 선택기만 교체하기**

```mermaid
flowchart LR
    A["대본 선택기"] --> C["Action 검사"]
    B["모델의 도구 호출"] --> C
    C --> D["도구 실행"]
    D --> E["결과 기록"]
```

## 3. 동작 흐름

**그림 07-3. 동작 흐름: 도구 응답을 다음 요청에 넣기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 실행기
    participant B as vLLM
    participant C as 도구
    A->>B: messages와 tools 전송
    B-->>A: 하나의 tool_call
    A->>A: 이름과 인자 검사
    A->>C: run_tests 실행
    C-->>A: 7일째 실패
    A->>B: 같은 ID의 결과와 다음 요청
    B-->>A: 다음 호출 제안
```

클라이언트는 `POST /v1/chat/completions`로 보냅니다. `tool_choice="auto"`를 쓰면 모델은 도구를 고르지 않을 수도 있습니다. 설명문만 왔을 때 실행기가 몰래 대본으로 전환하지 않으므로 모델 실행과 기준 실험을 분리해서 기록할 수 있습니다.

## 4. 기능 한눈에

| 함수 또는 옵션 | 하는 일 |
| --- | --- |
| `local_policy()` | 최근 기록으로 모델 입력을 만들고 호출 제안 한 건을 반환합니다. |
| `request_call()` | 루프백 주소에서 응답을 읽습니다. 리디렉션을 따라가지 않습니다. |
| `decode()` | 빈 호출, 복수 호출, 잘린 응답과 허용되지 않은 인자를 거절합니다. |

선택기를 바꾸는 지점은 아래 두 줄입니다. `run` 안의 도구 검사와 종료 판정은 그대로 씁니다.

```python
choose = local_policy(repo.issue, model, port=8000)
events, status = run(repo, choose, limit=8)
```

함수 이름과 인자를 눈으로 확인하려면 [모의 서버 테스트](../labs/test_agent.py)의 `test_loopback_protocol`을 읽어 보세요. 로컬 HTTP 서버가 다섯 번의 행동과 한 번의 검토 응답을 정해진 순서로 돌려줍니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　고정 응답과 로컬 모델의 출력 → 요청 형식과 실제 작업 성공 여부

1. **Skydive에 요청** “이 실습에서 ‘고정 응답과 로컬 모델의 출력’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 7-1. 통신 형식부터 검사하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `calls=1 id=c1 hits=['can_return.py']`인지 확인하세요. “**요청 형식과 실제 작업 성공 여부**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 대본의 3/3은 모델 성능인가요?

실행기 계획 · 출력 대조 2 / 기본 제외 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[맨 아래에서 실습 설명과 실행 결과 보기](#실습-설명과-실행-결과)

[실습 준비](../README.md#실습-준비) · [짧은 예제](../labs/basics.md#local-07) · [local_model.py](../labs/local_model.py) · [test_agent.py](../labs/test_agent.py)

### LAB 7-1. 통신 형식부터 검사하기

실제 서버에 접속하지 않고 반품 함수 검색 응답을 만들어 해석합니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py wire --issue returns
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
calls=1 id=c1 hits=['can_return.py']
calls=0 refused=invalid-call
calls=2 refused=invalid-call
```

`can_return.py`가 검색되면 응답을 함수 호출로 변환하는 경로가 동작합니다. 모델이 이 요청을 스스로 만들 수 있는지는 별도 실험입니다.

### LAB 7-2. 대본으로 비교 기준 만들기

반품 기한을 포함하도록 `<=`를 직접 줍니다. 6일, 7일, 8일의 통과 여부를 기록하세요.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --issue returns --edit '<='
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 run_tests boundary=0/1
2 search can_return.py
3 read_file return x < 7
4 patch < to <=
5 run_tests boundary=1/1 suite=3/3
status=verified steps=5
```

이 결과가 대조군입니다. 아래 모델 실행에는 `--edit`를 전달하지 않습니다.

### 선택 실습 · 실제 로컬 모델의 도구 선택 관찰하기

이미 [vLLM 실행 환경](../../../ai-inference/vllm/README.md)을 준비한 경우에 진행합니다. 예시는 Qwen2.5의 도구 형식을 사용합니다. 모델을 처음 받으려면 네트워크와 저장 공간이 필요하고 실행 중에는 GPU 자원을 사용할 수 있습니다. 기본 실습과 자동 검사에서는 서버를 시작하지 않습니다.

첫 터미널에서 서버를 시작합니다. 모델 계열이 달라지면 [공식 설정표](https://docs.vllm.ai/en/stable/features/tool_calling/)에서 파서와 대화 서식을 확인하세요.

<!-- lab: skip reason="선택 실습, 별도 로컬 모델 서버와 GPU 필요" -->
```bash
vllm serve Qwen/Qwen2.5-7B-Instruct --host 127.0.0.1 --port 8000 \
  --enable-auto-tool-choice --tool-call-parser hermes
```

서버가 준비된 뒤 두 번째 터미널에서 실행합니다. 첫 실행에서 편집 요청까지 도달하면 `status=approval`로 멈춥니다. 두 번째 명령은 예제 폴더의 비교식 변경을 허용하고 처음부터 다시 실행합니다.

<!-- lab: skip reason="선택 실습, 실행 중인 vLLM 필요" -->
```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py local --issue returns --model Qwen/Qwen2.5-7B-Instruct
```

<!-- lab: skip reason="선택 실습, 모델에 임시 예제 편집 허용" -->
```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py local --issue returns --model Qwen/Qwen2.5-7B-Instruct --approve-demo --diff
```

`status`, `steps`, `suite`와 마지막 변경분을 적으세요. `verified`가 아니면 명령은 종료 코드 1을 반환합니다. 첫 실패가 빈 도구 호출인지, 잘못된 인자인지, 테스트의 반례인지 구별하세요. 서버를 직접 시작했다면 실험을 마친 뒤 첫 터미널에서 Ctrl+C로 종료합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 호출당 최대 생성 160토큰 | 긴 답변은 중간에 잘릴 수 있습니다. | `truncated`는 실행하지 않습니다. |
| 응답 64 KiB, 소켓 시간 제한 30초 | 너무 큰 응답과 오래 걸리는 입출력을 제한합니다. | 전체 작업 시간은 따로 측정합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `connection` | 주소에서 응답을 받지 못했습니다. | 서버가 준비됐는지와 `--port` 값을 확인합니다. |
| `invalid-call` | 비어 있거나 여러 호출이거나 형식이 다릅니다. | 도구 파서와 대화 서식을 확인한 뒤 `wire` 결과와 대조합니다. |
| `http-400` | 모델 이름이나 요청 설정이 맞지 않을 수 있습니다. | 서버 로그에서 거절 사유와 모델 이름을 확인합니다. |

## 확인 문제

<details>
<summary>대본의 3/3은 모델 성능인가요?</summary>
<p>연결 전의 비교 기준입니다. 모델 결과는 local 실행에서 따로 기록합니다.</p>
</details>

<details>
<summary>서버가 고른 경로가 잘못됐다면요?</summary>
<p>도구가 읽기 전에 거절합니다. 서버가 바뀌어도 파일 정책은 같습니다.</p>
</details>

<details>
<summary>모델 연결 없이 어디까지 검사할 수 있나요?</summary>
<p>모의 HTTP 요청과 응답, 함수 실행, 수정, 재검사까지 확인할 수 있습니다. 생성 능력은 실제 모델이 필요합니다.</p>
</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>반품 기한 테스트 결과</summary>

반품 기한이 7일째를 포함하는 경우를 대본으로 실행했습니다. 먼저 고정 응답에서 함수 이름을 읽고, 반품 조건을 바꾼 뒤 6일·7일·8일을 대조했습니다.

**다시 실행하기** · 저장소 최상위 폴더에서 실행하세요.

```text
python3 -B ai-agents/llm-agent-engineering/labs/lab.py wire --issue returns
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --issue returns --edit '<='
```

**실제 출력에서 확인할 줄**

```text
calls=1 id=c1 hits=['can_return.py']
calls=0 refused=invalid-call
calls=2 refused=invalid-call

3 read_file return x < 7
4 patch < to <=
5 run_tests boundary=1/1 suite=3/3
status=verified steps=5
```

**7일째는 허용되고 8일째는 거절됩니다.** `calls=1`일 때만 `can_return.py`를 찾았고, 미리 지정한 `<=`가 세 건을 통과했습니다. 이 값은 **고정 응답으로 확인한 비교 기준**입니다. 실제 vLLM의 선택은 위 선택 실습에서 같은 입력으로 별도 측정합니다.

[단계별 실습으로 돌아가기](#5-lab) · [검증 환경](../labs/validation.md)

</details>

다음에는 수정 담당의 대화 내역을 그대로 복제하지 않고 검토 담당에게 필요한 자료만 건넵니다.

---

[← 06강](06-repair.md) · [과정 안내](../README.md) · [08강 →](08-review.md)
