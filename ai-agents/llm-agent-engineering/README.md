# LLM Agent Engineering · 버그를 찾아 고치는 코딩 에이전트

<!-- reading:start -->

<a id="read"></a>

## 배송비 하나를 고치려면 에이전트가 무엇을 확인해야 할까?

**What should a coding agent check before fixing shipping fees?**

**해설 / Reading**　입문 / Intro

3만 원 이상 무료인데 정확히 3만 원에서 배송비가 붙었습니다. 29,999원과 30,001원이 맞아도 경계값 한 곳은 틀릴 수 있습니다.

Shipping is free from ₩30,000, yet that exact amount incurs a fee. Tests at ₩29,999 and ₩30,001 can both pass.

먼저 3만 원에서 실패하는 테스트를 남깁니다. 고친 뒤 세 값과 기존 할인 규칙을 다시 보면 수정 범위를 확인할 수 있습니다.

Capture the failing boundary first. After the fix, check all three values and existing discount rules for regressions.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

실패 테스트부터 수정·검토까지 추적하고 작업을 멈출 조건을 제시한다.

Trace a failing test through a fix and review. Set a stopping condition.

[과제 자료 / Exercise material](lessons/10-capstone.md) · [원리 더 읽기 / Further reading](lessons/01-first-fix.md)

<!-- reading:end -->

---

[AI 에이전트](../README.md) · [AI 전체 지도](../../ai-models/ai-overview.md) · [첫 강의](lessons/01-first-fix.md) · [용어 사전](glossary.md)

**“3만 원 이상이면 무료 배송인데, 3만 원짜리 책을 산 고객에게 배송비가 붙었습니다.”** 에이전트가 `>`를 `==`로 바꿨습니다. 고객의 주문은 해결됐지만 이제 30,001원 주문이 실패합니다. 이 패치를 어떻게 걸러 낼까요?

한 줄짜리 버그로 시작해 **실패 재현 → 코드 검색 → 읽기 → 수정 → 테스트 → 검토**를 구현합니다. 매번 작은 파이썬 프로젝트를 만들어 실제 파일을 고칩니다. 10강에서는 관찰한 오류에서 다음 수정안을 계산하는 선택기를 직접 작성합니다. 11~12강에서는 한국어로 테스트 결과를 묻고 답변을 음성으로 듣습니다.

## 어느 부분부터 시작할까요?

- **첫 실행까지 5분** · 아래 두 명령으로 기준선과 변경분을 비교합니다. [01강](lessons/01-first-fix.md)에서 각 줄을 해석합니다.
- **이미 API를 써 봤다면** · [도구 호출 검사](lessons/02-function-calling.md) → [실행 루프](lessons/04-loop.md) → [로컬 LLM 연결](lessons/07-local-llm.md) 순서로 선택기를 교체합니다.
- **코드 리뷰가 목적이라면** · [편집 권한](lessons/05-permissions.md) → [회귀 테스트](lessons/06-repair.md) → [검토 인계](lessons/08-review.md) → [평가](lessons/09-evaluation.md) 순서로 읽습니다.
- **음성부터 들어 보려면** · [STT로 질문 받아쓰기](lessons/11-stt.md#실습-설명과-실행-결과) → [TTS로 답변 듣기](lessons/12-tts.md#실습-설명과-실행-결과) 순서로 재생해 보세요. 브라우저에서 바로 들을 수 있습니다.

## 실습 준비

[저장소를 내려받은 뒤](../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) `ai-agents` 폴더가 보이는 저장소 최상위에서 실행하세요. Python 3.10 이상과 표준 라이브러리를 사용합니다. Windows에서는 `python3` 대신 `py -3`을 사용할 수 있습니다.

```bash
python3 -B ai-agents/llm-agent-engineering/labs/lab.py reproduce
python3 -B ai-agents/llm-agent-engineering/labs/lab.py demo --diff
```

첫 명령은 `before=2/3`과 실패한 금액을 보여 줍니다. 두 번째는 `status=verified steps=5`와 `>`가 `>=`로 바뀐 차이를 보여 줍니다. 두 명령은 각각 별도의 임시 폴더에서 시작하며 예제 파일은 실행이 끝나면 정리됩니다.

| 방식 | 행동을 고르는 주체 | 확인할 수 있는 것 |
| --- | --- | --- |
| 기본 `demo` | 미리 정한 규칙과 연산자 후보 | 파일 변경, 실제 테스트, 거절과 복구 |
| 선택 `local` | 직접 실행한 로컬 LLM | 모델의 도구 선택과 실패 유형, 선택적 2차 검토 |
| 종합 `challenge.py` | 실패 기록을 해석하는 파이썬 함수 | 네 과제에 공통으로 쓸 수정 규칙 |
| 음성 `speech.py` | 허용한 질문과 테스트 결과 | 질문 받아쓰기, 답변 합성, 두 속도 비교 |

기본 실습에는 API 키, GPU, 외부 통신이 필요 없습니다. [07강](lessons/07-local-llm.md)과 [08강](lessons/08-review.md)의 선택 실습에는 도구 호출을 지원하는 로컬 모델 서버가 필요합니다. 11~12강은 제공된 음성과 기록으로 실습하고, 새로 받아쓰거나 합성할 때만 [음성 패키지](labs/requirements-speech.txt)와 모델을 설치합니다. 테스트 모음은 통신 형식을 확인하기 위해 같은 컴퓨터에서 임시 HTTP 서버를 엽니다.

<a id="10강-학습-순서"></a>

## 12강 학습 순서

각 강의 맨 아래 **실습 설명과 실행 결과**는 처음에 접혀 있습니다. 직접 실습한 뒤 ‘펼치기’를 눌러 출력과 해설을 비교하세요. 아래 표에서 ‘결과 보기’나 ‘질문 듣기’, ‘답변 듣기’를 누르면 해당 결과가 바로 펼쳐집니다.

| 순서 | 실습 질문 | 배울 내용 | 실행 결과 |
| --- | --- | --- | --- |
| 01 | [3만 원인데 왜 배송비가 붙을까요?](lessons/01-first-fix.md) | 실패한 주문 한 건에서 검증된 패치까지 | [결과 보기](lessons/01-first-fix.md#실습-설명과-실행-결과) |
| 02 | [모델이 파일을 읽겠다고 하면 누가 실행할까요?](lessons/02-function-calling.md) | 함수 호출의 이름·인자·호출 ID 검사 | [결과 보기](lessons/02-function-calling.md#실습-설명과-실행-결과) |
| 03 | [파일이 네 개라면 무엇을 모델에 보여 줄까요?](lessons/03-context.md) | 코드 검색과 대화 기록 압축 | [결과 보기](lessons/03-context.md#실습-설명과-실행-결과) |
| 04 | [코드를 고친 직후 멈추면 성공일까요?](lessons/04-loop.md) | ReAct와 단계 한도 설계 | [결과 보기](lessons/04-loop.md#실습-설명과-실행-결과) |
| 05 | [수정 권한은 어느 파일까지 열어야 할까요?](lessons/05-permissions.md) | 허용 경로와 승인, 실행 격리의 범위 | [결과 보기](lessons/05-permissions.md#실습-설명과-실행-결과) |
| 06 | [3만 원은 고쳤는데 3만 1원은 왜 실패할까요?](lessons/06-repair.md) | 회귀 테스트와 재수정 | [결과 보기](lessons/06-repair.md#실습-설명과-실행-결과) |
| 07 | [대본을 빼고 로컬 LLM을 연결하면 무엇이 달라질까요?](lessons/07-local-llm.md) | vLLM API와 도구 응답 처리 | [결과 보기](lessons/07-local-llm.md#실습-설명과-실행-결과) |
| 08 | [수정 담당과 검토 담당이 다르면 무엇을 넘길까요?](lessons/08-review.md) | 두 에이전트의 권한과 검토 자료 분리 | [결과 보기](lessons/08-review.md#실습-설명과-실행-결과) |
| 09 | [세 가지 수정 전략 중 무엇을 채택할까요?](lessons/09-evaluation.md) | 해결률 계산과 SWE-bench 평가 방식 | [결과 보기](lessons/09-evaluation.md#실습-설명과-실행-결과) |
| 10 | [마지막 다섯 권도 주문할 수 있게 고쳐 보세요](lessons/10-capstone.md) | 관찰을 읽고 직접 수정안을 만드는 종합 실습 | [결과 보기](lessons/10-capstone.md#실습-설명과-실행-결과) |
| 11 | [STT로 한국어 질문을 받아쓸 수 있을까요?](lessons/11-stt.md) | 음성 인식, 문자 오류율, 허용 요청 판별 | [질문 듣기](lessons/11-stt.md#실습-설명과-실행-결과) |
| 12 | [TTS로 읽은 ‘세 건’을 왜 ‘색깔’로 받아썼을까요?](lessons/12-tts.md) | 음성 합성, 속도 비교, 재인식 | [답변 듣기](lessons/12-tts.md#실습-설명과-실행-결과) |

## 코드를 따라 읽는 순서

1. [workshop.py](labs/workshop.py)에서 `ISSUES`의 금액, 기한, 재고와 세 기대값을 대조합니다.
2. [agent.py](labs/agent.py)의 `run`에서 `choose`를 호출한 뒤 `execute`가 실행되는 지점을 찾습니다.
3. [local_model.py](labs/local_model.py)의 `local_policy`와 [challenge.py](labs/challenge.py)의 `make_policy`가 같은 `Action` 형식을 반환하는지 확인합니다.
4. [review.py](labs/review.py)에서 검토 담당에게 전달하는 항목을 확인한 뒤 [테스트](labs/test_agent.py)와 [검증 기록](labs/validation.md)을 대조합니다.
5. [speech.py](labs/speech.py)의 `answer`에서 인식한 요청을 검사하고, 검사 결과로 답변을 만드는 지점을 찾습니다.

이 예제는 정해진 네 파일에서 비교 연산자만 교체합니다. 외부 저장소를 열거나 임의의 명령을 실행할 수 있는 범용 도구는 제공하지 않습니다. 실제 프로젝트로 확장할 때는 [격리 범위](lessons/05-permissions.md)와 [평가 환경](lessons/09-evaluation.md)을 먼저 설계하세요.

## 이어서 공부하기

- [AI 엔지니어링 실습](../ai-engineering/README.md)에서 재고 조회와 예약 승인을 비교합니다.
- [MCP](../mcp/README.md)에서 도구를 다른 프로세스에 제공하는 방법을 배웁니다.
- [vLLM](../../ai-inference/vllm/README.md)에서 모델 서버를, [RAG 평가](../rag-evaluation/README.md)에서 검색 근거를 따로 실험합니다.
- [외부 교재 19단계](../ai-engineering/catalog.md#19--종합-프로젝트)의 터미널 코딩 에이전트 프로젝트와 범위를 비교합니다.
