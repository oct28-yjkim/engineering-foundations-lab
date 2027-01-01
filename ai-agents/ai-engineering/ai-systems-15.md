# 소프트웨어 엔지니어가 꿰뚫어야 할 AI 시스템 핵심 15선

**15 AI systems concepts every software engineer should understand**

[AI 전체 지도 / AI map](../../ai-models/ai-overview.md) · [서점 실습 / Bookstore labs](README.md) · [원본 큐레이션 / Original list by @zcswl7961](https://x.com/zcswl7961/status/2138397329782714693)

> **“행사 도서를 반품할 수 있는 기간은 3일입니다.”** 챗봇이 배송 안내를 인용했다면 이 답을 통과시켜도 될까요?
>
> **“You have three days to return a promotional item.”** Would you accept that answer if the chatbot cited the shipping policy?

*The System Design Newsletter*의 글 15편을 네 축으로 묶었습니다. 원래 번호를 유지했습니다. 서점 사례와 확인 문제는 이 교재에서 만들었습니다. 먼저 답을 예상하고 **확인 / Check**를 펼쳐 판단 근거를 비교하세요.

This guide groups 15 articles from *The System Design Newsletter* into four themes and keeps the original numbering. The bookstore examples and questions are original exercises. Predict an outcome, then open **확인 / Check** to compare your reasoning.

**서점의 세 문서** P1은 일반 상품 반품 7일, P2는 행사 상품 반품 3일, P3은 택배 배송 2일을 안내합니다.

**Three bookstore documents** P1 allows seven days for standard returns. P2 allows three days for promotional returns. P3 describes two-day shipping.

<a id="route"></a>

## 추천 학습 순서 / Suggested reading order

1. [06 LLM 원리 / LLMs](#ai06) → [07 평가 / Evals](#ai07)
2. [03 벡터 DB / Vector databases](#ai03) → [01 검색 증강 생성 / RAG](#ai01) → [09 문맥 / Context](#ai09)
3. [10 에이전트 / Agents](#ai10) → [02 도구 연결 / MCP](#ai02) → [04 기억 / Memory](#ai04) → [05 작업 위임 / A2A](#ai05)
4. [12 설계 / Design](#ai12) → [13 패턴 / Patterns](#ai13) → [11 다중 에이전트 / Multi-agent systems](#ai11) → [14 비용과 확장 / Cost and scale](#ai14)

**선택 경로** 같은 분류 오류가 반복되면 [07 평가](#ai07)에서 [08 미세 조정](#ai08) → [15 특화 소형 모델](#ai15)로 이어가세요. 두 편을 더하면 15편을 모두 읽게 됩니다.

**Optional path** If the same classification errors keep recurring, branch off after [07 Evals](#ai07) to [08 Fine-tuning](#ai08) → [15 Specialized small models](#ai15). These two complete the set of 15.

**무료로 시작하기** 원문이 공개된 글은 04·06·07·09·12입니다. 나머지 10편은 전문을 읽으려면 구독이 필요합니다. 이 페이지의 문제와 [로컬 실습](#practice)에는 구독이나 모델 호출이 필요 없습니다.

**Start for free** Articles 04, 06, 07, 09 and 12 are free to read. The other ten require a subscription for full access. You can complete every question here and run the [local exercises](#practice) without a subscription or a model API.

[1 지식과 검색 / Retrieval](#retrieval) · [2 모델과 품질 / Quality](#quality) · [3 에이전트와 프로토콜 / Protocols](#agents) · [4 아키텍처와 확장 / Scaling](#scale) · [링크 확인 내역 / Link checks](#sources)

<a id="retrieval"></a>

## 1축 · 지식과 검색 / Knowledge and retrieval

<a id="ai01"></a>

### 01 · RAG 작동 원리 / How RAG works

[원문 132호 / Issue 132](https://newsletter.systemdesign.one/p/how-rag-works) · 전문 구독 필요 / Subscription required

검색 증강 생성(RAG)은 질문에 맞는 문서를 먼저 찾고, 그중 일부를 모델 입력에 넣어 답을 생성합니다. 행사 상품의 반품 질문에는 P2가 필요합니다. **검색 결과가 P1뿐이라면 순위를 다시 매겨 P2를 살릴 수 있을까요?**

Retrieval-augmented generation (RAG) retrieves documents and gives the model selected passages to answer a question. A question about promotional returns needs P2. **Can reranking recover P2 if retrieval returns only P1?**

<details markdown="1">
<summary>확인 / Check</summary>

재정렬기는 받은 후보의 순서만 바꿉니다. 서점 실험에서 한 건을 남기면 P1이 그대로입니다. 두 건을 남기면 행사 조건을 적용해 P1·P2를 P2·P1로 바꿀 수 있습니다. 검색 직후와 재정렬 직후의 문서 번호를 따로 기록하세요.

A reranker can only reorder its inputs. With one candidate, P1 stays first. With two, matching the promotion moves P2 ahead of P1. Log the document IDs both before and after reranking.

</details>

[검색 후보와 재정렬 / Candidates and reranking](lessons/04-reranking.md) · [다음 / Next · 09 컨텍스트 엔지니어링 / Context engineering](#ai09)

<a id="ai03"></a>

### 03 · 벡터 데이터베이스 / Vector databases

[원문 141호 / Issue 141](https://newsletter.systemdesign.one/p/what-is-a-vector-database) · 전문 구독 필요 / Subscription required

임베딩(embedding)은 문장을 숫자 벡터로 표현합니다. 벡터 데이터베이스는 거리나 유사도로 후보를 찾습니다. **질문이 (1, 1)이고 후보가 A (2, 2), B (5, 0)이라면 내적과 코사인 유사도가 같은 문서를 고를까요?**

An embedding represents text as a vector. A vector database retrieves candidates by distance or similarity. **For query (1, 1) and candidates A (2, 2) and B (5, 0), do dot product and cosine similarity pick the same document?**

<details markdown="1">
<summary>확인 / Check</summary>

내적은 A가 4, B가 5라서 B가 앞섭니다. 벡터 길이로 나눈 코사인 유사도는 A가 1, B가 약 0.707이라서 A가 앞섭니다. 근사 최근접 이웃(ANN) 색인의 누락을 조사할 때는 동일한 척도로 전수 검색한 결과를 기준으로 삼으세요.

Dot products are 4 for A and 5 for B, so B wins. Cosine divides by the vector lengths. A scores 1 and B about 0.707, so A wins. To diagnose misses in an approximate nearest neighbor (ANN) index, compare it with an exhaustive search using the same metric.

</details>

[코사인 유사도 계산 / Compute cosine similarity](../rag/lessons/13-vectors.md) · [다음 / Next · 01 RAG 작동 원리 / How RAG works](#ai01)

<a id="ai09"></a>

### 09 · 컨텍스트 엔지니어링 / Context engineering

[원문 109호 / Issue 109](https://newsletter.systemdesign.one/p/what-is-context-engineering) · 무료 / Free

컨텍스트 엔지니어링은 모델이 이번 요청에서 볼 정보를 정하는 일입니다. 질문 2칸, 행사 규정 3칸, 최신 재고 2칸, 잡담 4칸이 필요합니다. **8칸에 최근 대화부터 넣으면 무엇이 빠질까요?** 이 실습의 칸은 설명용 단위입니다.

Context engineering determines what the model can see for this request. The question takes two slots, the promotion policy three, current stock two and small talk four. **What drops out if you fill eight slots with the most recent messages first?** Slots are teaching units in this exercise.

<details markdown="1">
<summary>확인 / Check</summary>

최근 순으로 질문·재고·잡담을 넣으면 8칸이 차고 행사 규정이 빠집니다. 질문·규정·재고를 우선하면 7칸이면 됩니다. 용량을 늘리기 전에 최종 입력에 P2가 들어갔는지 확인하세요.

The question, stock and small talk fill all eight slots, leaving out the promotion policy. Prioritizing the question, policy and stock takes seven. Check whether P2 reached the final input before increasing the budget.

</details>

[입력 예산 실험 / Context budget experiment](lessons/02-context.md) · [다음 / Next · 10 AI 에이전트의 동작 원리 / How AI agents work](#ai10)

<a id="quality"></a>

## 2축 · 모델과 품질 / Models and quality

<a id="ai06"></a>

### 06 · 대규모 언어 모델의 작동 원리 / How large language models work

[원문 97호 / Issue 97](https://newsletter.systemdesign.one/p/llm-concepts) · 무료 / Free

대규모 언어 모델(LLM)은 앞선 토큰을 바탕으로 다음 토큰의 확률을 계산합니다. 토큰은 텍스트를 나눈 단위입니다. **현재 규정을 입력하지 않아도 모델이 ‘3일’이라고 답했다면, 오늘 규정을 확인했다고 볼 수 있을까요?**

A large language model (LLM) assigns probabilities to the next token based on preceding tokens. Tokens are units of text. **If the model says “three days” without seeing the current policy, does that prove it checked today’s rule?**

<details markdown="1">
<summary>확인 / Check</summary>

숫자만으로는 조회 여부를 알 수 없습니다. 규정을 5일로 바꾼 시험 문서를 준비하고 질문을 고정하세요. 검색 문서의 버전, 모델에 전달된 문장, 최종 답을 비교하면 변경이 어느 단계까지 전달됐는지 알 수 있습니다.

The number alone cannot establish that a lookup happened. Change the policy to five days in a test document and keep the question fixed. Compare the retrieved version, the passage sent to the model and the answer to see where the update stopped.

</details>

[트랜스포머와 마스킹 / Transformers and masking](../../ai-models/llm-paper-lab/lessons/01-transformers-scaling.md) · [다음 / Next · 07 언어 모델 평가 / LLM evaluations](#ai07)

<a id="ai07"></a>

### 07 · 언어 모델 평가 / LLM evaluations

[원문 142호 / Issue 142](https://newsletter.systemdesign.one/p/llm-evals) · 무료 / Free

평가(evals)는 실패 원인을 구분할 수 있도록 기준을 나눕니다. 행사 반품 질문에서 검색된 문서는 P1과 P3, 답은 3일, 인용은 P3입니다. **검색 적중, 인용 근거, 숫자 정답 중 무엇이 통과할까요?**

Evaluations separate failure modes. For a promotional return, the retriever found P1 and P3. The answer says three days and cites P3. **Which checks pass for retrieval, citation support and numerical accuracy?**

<details markdown="1">
<summary>확인 / Check</summary>

숫자만 맞았습니다. P2가 없으므로 검색 적중은 0, 배송 문서가 반품 기한을 뒷받침하지 않으므로 인용 근거도 0입니다. [로컬 실습](#practice)에서 `hit=0`, `support=0`, `correct=1`을 찾으세요.

Only the number is correct. Retrieval missed P2, and a shipping policy cannot support a return deadline. Find `hit=0`, `support=0` and `correct=1` in the [local exercise](#practice).

</details>

[검색·인용·정답 채점 / Score retrieval, citations and answers](lessons/05-evaluation.md) · [다음 / Next · 03 벡터 데이터베이스 / Vector databases](#ai03) · [선택 / Optional · 08 미세 조정 / Fine-tuning](#ai08)

<a id="ai08"></a>

### 08 · 미세 조정과 LoRA·QLoRA / Fine-tuning with LoRA and QLoRA

[원문 171호 / Issue 171](https://newsletter.systemdesign.one/p/llm-fine-tuning-guide-with-lora-and-qlora) · 전문 구독 필요 / Subscription required

저랭크 적응(LoRA)은 원래 가중치를 고정하고 작은 행렬 두 개를 학습합니다. QLoRA는 양자화한 기본 모델 위에서 어댑터를 학습합니다. **입력과 출력이 각각 1,024인 행렬 하나에 랭크 8을 쓰면 학습할 값은 몇 개일까요?**

Low-rank adaptation (LoRA) freezes the base weights and trains two small matrices. QLoRA trains adapters on a quantized base model. **How many values do you train for a single 1,024 by 1,024 weight matrix at rank eight?**

<details markdown="1">
<summary>확인 / Check</summary>

8 × 1,024 + 1,024 × 8 = 16,384개입니다. 원래 행렬 1,048,576개의 1/64입니다. 이 비율은 해당 행렬의 학습 파라미터 수에만 적용됩니다. 실제 메모리에는 기본 가중치와 중간 계산값도 포함됩니다.

The two matrices contain 16,384 trainable values, one sixty-fourth of the original 1,048,576. That ratio applies only to the trainable parameters for this layer. Memory use also includes the base weights and activations.

</details>

[학습할 가중치 수 계산 / Count trainable weights](../../ai-models/llm-paper-lab/lessons/02-adaptation-alignment.md) · [다음 / Next · 15 도메인 특화 소형 언어 모델 / Small language models for a specific domain](#ai15)

<a id="ai15"></a>

### 15 · 도메인 특화 소형 언어 모델 / Small language models for a specific domain

[원문 166호 / Issue 166](https://newsletter.systemdesign.one/p/fine-tuning-small-language-models) · 전문 구독 필요 / Subscription required

도메인 특화 소형 언어 모델은 반품·교환·배송처럼 범위가 좁은 분류 업무에 시험해 볼 수 있습니다. **100건 중 96건을 맞혔지만 긴급 문의 네 건을 모두 놓쳤다면 자동 배정에 써도 될까요?**

A small domain-specific language model is a candidate for routing returns, exchanges and shipping requests. **It gets 96 of 100 tickets right but misses all four urgent cases. Would you let it route tickets automatically?**

<details markdown="1">
<summary>확인 / Check</summary>

긴급 문의 재현율(recall)은 0/4입니다. 업무별 누락 허용치를 먼저 정하고, 같은 평가 세트에서 기존 분류기와 비교하세요. 긴급 여부가 불분명한 건을 사람이 검토할 때의 비용과 대기 시간도 포함하세요.

Recall for urgent tickets is zero out of four. Define acceptable miss rates by category, then compare with the current classifier on the same held-out set. Include the cost and delay of human review for ambiguous cases.

</details>

[모델 배포 판단 / Model rollout decisions](../../ai-mlops/ml-systems/README.md#read) · [다음 / Next · 03 벡터 데이터베이스 / Vector databases](#ai03)

<a id="agents"></a>

## 3축 · 에이전트와 프로토콜 / Agents and protocols

<a id="ai02"></a>

### 02 · MCP 작동 원리 / How MCP works

[원문 110호 / Issue 110](https://newsletter.systemdesign.one/p/how-mcp-works) · 전문 구독 필요 / Subscription required · [MCP 공식 문서 / MCP architecture](https://modelcontextprotocol.io/docs/learn/architecture)

모델 컨텍스트 프로토콜(MCP)은 앱이 서버가 제공하는 도구를 찾아 호출할 수 있게 합니다. **재고 조회와 예약 도구가 모두 목록에 있으면 조회 권한만 가진 사용자가 5개를 예약해도 될까요?**

The Model Context Protocol (MCP) lets applications discover and call tools exposed by a server. **If both lookup and reservation tools are listed, can a user with read-only access reserve five items?**

<details markdown="1">
<summary>확인 / Check</summary>

도구 발견(`tools/list`)과 실행(`tools/call`)을 구분하세요. 서버는 호출자의 권한과 요청 내용을 검사해야 합니다. 조회 결과가 7개여도 승인 없이 예약을 시도하면 장부에는 예약 0건, 재고 7개가 남아야 합니다.

Separate discovery (`tools/list`) from execution (`tools/call`). The server must check the caller’s permissions and the requested action. Even when seven items are available, an unapproved reservation should leave zero bookings and seven items in stock.

</details>

[첫 도구 호출 / First tool call](../mcp/lessons/00-overview-first-call.md) · [다음 / Next · 04 에이전트의 기억과 상태 관리 / Agent memory and state](#ai04)

<a id="ai04"></a>

### 04 · 에이전트의 기억과 상태 관리 / Agent memory and state

[원문 147호 / Issue 147](https://newsletter.systemdesign.one/p/ai-agent-memory) · 무료 / Free

대화 기억(memory)은 고객이 무엇을 원했는지 알려 줍니다. 저장된 작업 상태(state)는 이미 무엇이 처리됐는지 알려 줍니다. **두 개를 예약한 직후 응답이 사라졌습니다. 재시도 전에 어디를 볼까요?**

Conversation memory records what the customer wanted. Persistent state records what the system already did. **The reply disappears after two items are reserved. What should you check before retrying?**

<details markdown="1">
<summary>확인 / Check</summary>

같은 요청 키로 예약 장부를 조회합니다. `reopen` 실험은 연결을 다시 열어 기존 예약을 반환합니다. 예약 1건, 재고 5개가 유지됩니다. 이렇게 반복해도 같은 효과를 내는 성질을 멱등성(idempotency)이라고 합니다.

Look up the reservation by its original request key. The `reopen` exercise reconnects and returns the existing reservation. One booking remains and five items are left. Repeating a request without applying its effect twice is called idempotency.

</details>

[연결을 다시 연 뒤 재시도 / Retry after reconnecting](lessons/08-recovery.md) · [다음 / Next · 05 에이전트 간 통신 규약 A2A / Agent-to-Agent Protocol](#ai05)

<a id="ai05"></a>

### 05 · 에이전트 간 통신 규약 A2A / Agent-to-Agent Protocol

[원문 158호 / Issue 158](https://newsletter.systemdesign.one/p/agent-to-agent-protocol) · 전문 구독 필요 / Subscription required · [A2A 공식 문서 / A2A concepts](https://a2a-protocol.org/latest/topics/key-concepts/)

에이전트 간 통신 규약(A2A)에서 에이전트 카드(Agent Card)는 상대의 기능을 설명합니다. 요청에 따라 즉시 메시지로 답하거나 상태가 있는 작업(Task)을 돌려줄 수 있습니다. **창고 에이전트가 작업 번호만 보냈다면 고객에게 예약 완료를 알려도 될까요?**

In the Agent-to-Agent Protocol (A2A), an Agent Card describes what a remote agent can do. It may return an immediate message or a stateful task. **The warehouse agent returned only a task ID. Can you tell the customer the reservation is confirmed?**

<details markdown="1">
<summary>확인 / Check</summary>

작업 번호는 진행 상황을 확인할 때 씁니다. 완료 상태와 결과물(artifact)에서 요청한 지점·수량·예약 번호를 대조하세요. 이 사례에서는 상담 에이전트가 A2A로 업무를 맡기고, 창고 에이전트는 MCP로 재고 도구를 호출할 수 있습니다.

Use the task ID to track progress. Check the completion status and verify the branch, quantity and reservation ID in the returned artifact. In this design, the support agent delegates work over A2A, and the warehouse agent can call an inventory tool over MCP.

</details>

[작업 추적 기록 / Trace a request](../../ai-inference/ai-platform/lessons/03-trace.md) · [다음 / Next · 12 에이전트 직접 설계 / Designing an agent](#ai12)

<a id="ai10"></a>

### 10 · AI 에이전트의 동작 원리 / How AI agents work

[원문 111호 / Issue 111](https://newsletter.systemdesign.one/p/ai-agents-explained) · 전문 구독 필요 / Subscription required

에이전트는 목표와 관측 결과를 바탕으로 다음 행동을 고릅니다. 실행기는 허용된 행동과 종료 조건을 검사합니다. **재고를 한 번도 읽지 않고 완료를 요청하거나, 조회만 세 번 반복하면 어떻게 멈춰야 할까요?**

An agent uses a goal and observations to choose the next action. The runtime checks allowed actions and stop conditions. **What should happen if the agent finishes before checking stock or tries three lookups in a row?**

<details markdown="1">
<summary>확인 / Check</summary>

서점 실습은 근거 없이 완료하면 `no-evidence`로 멈춥니다. 단계 한도가 2인 상태에서 조회를 세 번 제안하면 두 번만 실행하고 `limit`로 끝납니다. 중단 사유와 실제 호출 횟수를 함께 확인하세요.

The bookstore runtime stops with `no-evidence` if it has no lookup result. With a two-step budget, three proposed lookups produce two calls and a `limit` stop. Check both the stop reason and the number of calls.

</details>

[조회와 중단 조건 / Lookups and stop conditions](lessons/06-agent-loop.md) · [다음 / Next · 02 MCP 작동 원리 / How MCP works](#ai02)

<a id="scale"></a>

## 4축 · 아키텍처와 확장 / Architecture and scaling

<a id="ai11"></a>

### 11 · 멀티 에이전트 구조 / Multi-agent architectures

[원문 143호 / Issue 143](https://newsletter.systemdesign.one/p/multi-agent-system) · 전문 구독 필요 / Subscription required

여러 에이전트에 일을 나눌 때는 동시에 읽어도 되는 정보와 한 곳에서 확정할 상태를 구분합니다. **규정 담당과 재고 담당이 각각 재고 7개를 보고 5개씩 예약하면 어떤 문제가 생길까요?**

When agents share work, identify what they can read in parallel and who commits each state change. **What if the policy and stock agents both see seven items and each tries to reserve five?**

<details markdown="1">
<summary>확인 / Check</summary>

두 요청이 모두 성공하면 재고보다 3개 더 약속합니다. 규정과 재고 조회는 병렬로 진행하고, 예약 서비스는 한 트랜잭션에서 잔량 확인과 차감을 처리합니다. 서로 다른 요청이라면 첫 예약 후 2개만 남아 두 번째 요청은 거절돼야 합니다.

Accepting both requests would oversell by three. Run the policy and stock checks in parallel. Have the reservation service check and decrement stock in one transaction. For distinct requests, the first leaves two units, so the second must fail.

</details>

[도구 실행과 사람의 승인 / Tool use and human approval](lessons/07-approval.md) · [다음 / Next · 14 추론 비용과 서비스 확장 / Inference cost and scaling](#ai14)

<a id="ai12"></a>

### 12 · 에이전트 직접 설계 / Designing an agent

[원문 131호 / Issue 131](https://newsletter.systemdesign.one/p/how-do-ai-agents-work) · 무료 / Free

에이전트를 직접 설계할 때는 입력, 허용된 행동, 관찰할 결과, 성공 조건을 먼저 적어 보세요. **“서울에 다섯 개가 있으면 예약해 줘”라는 요청에서 조회 결과가 7이면 어느 단계까지 끝난 걸까요?**

When designing an agent, specify its inputs, allowed actions, observations and success criteria. **A customer asks to reserve five items in Seoul if available. The lookup returns seven. How far has the agent actually got?**

<details markdown="1">
<summary>확인 / Check</summary>

재고 조건만 확인했습니다. 서점 실습에서는 지점·상품·수량이 승인 내용과 일치해야 쓰기를 진행합니다. 승인한 5개가 6개로 바뀌면 보류합니다. 승인한 5개를 그대로 처리했다면 장부에 예약 1건과 잔량 2개가 있어야 성공입니다.

Only the stock check has passed. In this exercise the branch, item and quantity must match the approved request. A change from five to six puts the action on hold. After reserving the approved five, verify one booking and two items left in the ledger.

</details>

[실행과 검증을 잇는 반복문 / An execution and verification loop](../llm-agent-engineering/lessons/04-loop.md) · [다음 / Next · 13 에이전트 설계 패턴 / Agentic design patterns](#ai13)

<a id="ai13"></a>

### 13 · 에이전트 설계 패턴 / Agentic design patterns

[원문 140호 / Issue 140](https://newsletter.systemdesign.one/p/agentic-design-patterns) · 전문 구독 필요 / Subscription required

라우팅(routing)은 요청을 알맞은 처리 경로로 보냅니다. 검증 후 수정하는 반복문은 실패한 결과를 다시 검사합니다. **반품 질문을 배송 규정으로 보냈는데 답변 문구만 세 번 고쳐도 될까요?**

Routing selects a processing path. A review loop checks and revises a result. **If a returns question went to the shipping policy, would you spend three attempts rewriting the answer?**

<details markdown="1">
<summary>확인 / Check</summary>

먼저 상품 유형과 검색 경로를 고쳐 P2가 들어오는지 확인하세요. P2가 있는데도 기한이 틀리면 생성 결과를 검증하고 수정합니다. 같은 문제와 호출 한도에서 첫 시도 정답률, 최종 정답률, 총호출 수를 비교하세요.

First fix the product classification and retrieval path so P2 is present. If the deadline is still wrong, validate and revise the generated answer. Use the same questions and call budget to compare first-pass accuracy, final accuracy and total calls.

</details>

[같은 예산으로 전략 비교 / Compare strategies on a fixed budget](../llm-agent-engineering/lessons/09-evaluation.md) · [다음 / Next · 11 멀티 에이전트 구조 / Multi-agent architectures](#ai11)

<a id="ai14"></a>

### 14 · 추론 비용과 서비스 확장 / Inference cost and scaling

[원문 189호 / Issue 189](https://newsletter.systemdesign.one/p/llm-inference-cost-optimization) · 전문 구독 필요 / Subscription required

추론 비용을 비교할 때는 재시도를 포함한 전체 비용을 성공한 요청 수로 나눠 보세요. **같은 100건을 처리한 A는 100비용 단위로 80건, B는 110단위로 100건을 해결했습니다. 어느 쪽이 해결 한 건당 저렴할까요?**

To compare inference costs, divide total spend, including retries, by resolved requests. **On the same 100 requests, A spends 100 units and resolves 80. B spends 110 and resolves 100. Which costs less per resolution?**

<details markdown="1">
<summary>확인 / Check</summary>

A는 1.25단위, B는 1.10단위입니다. 이 조건에서는 B가 더 저렴합니다. 부하를 늘릴 때는 같은 성공 기준을 유지하고, 일괄 처리(batch) 크기별로 처리량과 첫 토큰까지의 시간(TTFT)의 95백분위수를 함께 기록하세요. 수치는 가상 비용입니다.

A costs 1.25 units per resolution and B costs 1.10. B wins in this example. As load increases, keep the success criteria fixed and record throughput and the 95th percentile of time to first token (TTFT) for each batch size. The costs are hypothetical.

</details>

[추론과 KV 캐시 / Inference and the KV cache](../../ai-models/llm-paper-lab/lessons/03-efficient-inference.md) · [실습으로 / Run the checks](#practice)

<a id="practice"></a>

## 서점에서 직접 확인하기 / Run the bookstore checks

저장소 최상위 폴더에서 Python 3.9 이상으로 실행하세요. 아래 실습은 고정된 입력과 SQLite를 씁니다. 검색은 단어 겹침을 계산하고 도구 호출은 미리 정한 행동을 따릅니다. 실제 모델 학습이나 MCP·A2A 통신 성능은 측정하지 않습니다.

Run these commands from the repository root with Python 3.9 or later. The exercises use fixed inputs and SQLite. Retrieval scores word overlap, and tool calls follow scripted actions. These runs do not measure model training or MCP and A2A network performance.

**ChatGPT Skydive에 요청하기** “명령을 하나씩 보여 줘. 내가 결과를 예측할 때까지 기다린 다음, 실제 출력에서 근거를 찾아 줘. 결과가 다르면 처음 달라진 입력을 짚어 줘.”

**Ask ChatGPT Skydive** “Show one command at a time. Wait for my prediction, then point to the evidence in the output. If it differs, identify the first input that changed.”

### 1. 검색과 인용 / Retrieval and citations

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py narrow
python3 -B ai-agents/ai-engineering/labs/shop.py rank
python3 -B ai-agents/ai-engineering/labs/shop.py citations
```

[01](#ai01)에서 후보를 하나에서 둘로 늘리면 `after P1`이 `after P2 P1`로 바뀝니다. [07](#ai07)에서 인용 대상을 바꾼 두 예는 모두 3일이라고 답합니다. P3을 인용한 경우에만 `support=0`입니다.

In [01](#ai01), increasing the candidate count from one to two changes `after P1` to `after P2 P1`. In [07](#ai07), both examples answer three days. Only the one citing P3 gets `support=0`.

### 2. 문맥과 도구 / Context and tools

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py recent
python3 -B ai-agents/ai-engineering/labs/shop.py priority
python3 -B ai-agents/ai-engineering/labs/shop.py stop
```

[09](#ai09)에서 `policy=ask`가 `policy=known`으로 바뀝니다. [10](#ai10)에서는 근거 누락·단계 초과·허용되지 않은 행동의 실제 호출 수가 각각 0·2·0인지 확인합니다.

In [09](#ai09), `policy=ask` becomes `policy=known`. In [10](#ai10), verify that missing evidence, an exhausted step budget and a disallowed action produce zero, two and zero calls respectively.

### 3. 승인과 재시도 / Approval and retries

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py approval
python3 -B ai-agents/ai-engineering/labs/shop.py change
python3 -B ai-agents/ai-engineering/labs/shop.py reopen
```

각 명령은 재고 7개로 새로 시작합니다. [12](#ai12)에서 승인된 5개를 예약하면 재고 2개가 남습니다. 승인 후 수량을 바꾸면 예약 0건입니다. [04](#ai04)의 재접속 예제는 **2개**를 요청하므로 재시도 후에도 `reused-1 bookings=1 stock=5`입니다.

Each command starts with seven items. In [12](#ai12), reserving the approved five leaves two. Changing the quantity after approval leaves zero bookings. The reconnect example in [04](#ai04) requests **two** items, so retrying still returns `reused-1 bookings=1 stock=5`.

[실행 코드 / Code](labs/shop.py) · [검색 규칙 / Retrieval rules](labs/policy.py) · [예약 처리 / Reservation logic](labs/booking.py) · [기존 실습 기록 / Lab records](labs/validation.md)

<a id="sources"></a>

## 출처와 링크 확인 / Sources and access checks

2027년 1월 1일(한국 시간)에 위 15개 기사 주소를 각각 요청해 HTTP 200 응답과 페이지 제목을 확인했습니다. 무료·구독 표시는 발행처의 `isAccessibleForFree` 값을 따랐습니다. 접속 상태와 전문 공개 여부는 바뀔 수 있습니다.

On January 1, 2027 (Korea time), all 15 article URLs returned HTTP 200 and their page titles were checked. Access labels follow the publisher’s `isAccessibleForFree` field. Availability and access terms may change.

[원본 목록](https://x.com/zcswl7961/status/2138397329782714693)의 번호와 제공된 네 가지 분류를 유지했습니다. 주소가 생략된 08·09·14·15는 발행처에서 주제와 제목이 일치하는 글을 찾아 연결했습니다. 원본 게시물의 공개 미리보기에는 이 네 링크가 보이지 않아 단축 주소의 최종 목적지와 같은지는 확인하지 못했습니다. 09는 컨텍스트 구성 전반을 다루는 109호를 선택했습니다.

The numbering follows the [original list](https://x.com/zcswl7961/status/2138397329782714693), with the four themes supplied for this guide. For 08, 09, 14 and 15, the shortened references were matched to the publisher’s topics and titles. The public post preview omitted those links, so their exact redirect targets remain unconfirmed. Item 09 uses issue 109, an overview of context engineering.

[추천 순서로 돌아가기 / Back to the reading order](#route) · [AI 엔지니어링 실습 / AI engineering labs](README.md)
