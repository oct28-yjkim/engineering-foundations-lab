# Amazon Bedrock · 서점 상담으로 배우는 50개 주제

<!-- reading:start -->

<a id="read"></a>

## 형식이 맞는 답변이 왜 틀릴 수 있을까?

**Why can a valid response still be wrong?**

**해설 / Reading**　기초 / Basic

반품 기한을 정수로 받도록 정했습니다. 7과 3은 모두 올바른 정수지만 행사 상품의 기한이 3일이면 7은 잘못된 답입니다.

A return window must be an integer. Both 7 and 3 pass that check. Only 3 is correct for this promotion.

응답 형식을 검사한 다음 상품과 적용 날짜에 맞는 근거를 찾습니다. 일반 상품 점수가 올라가도 행사 상품 오류가 늘면 따로 검토해야 합니다.

After validating the schema, match the rule to the product and date. A higher overall score can hide more errors on sale items.

<a id="exercise"></a>

**선택 과제 / Optional exercise**　응용 / Applied

점수가 좋아져도 출시할 수 없는 상담 사례를 골라 근거를 기록한다.

Find a failing case that should block release despite a better score.

[과제 자료 / Exercise material](lessons/50b-evaluations.md) · [원리 더 읽기 / Further reading](lessons/05-schema.md) · [관련 글 / Related · 서점 챗봇으로 배우는 RAG / Bookstore RAG](../../ai-agents/rag/README.md#read)

<!-- reading:end -->

---

[매니지드 클라우드 운영](../README.md) · [AWS 20강](../aws/lessons/20-bedrock-sagemaker.md) · [기능별 목록](reference.md) · [AgentCore Browser 집중 연재](../../ai-agents/agentcore-browser/README.md) · [서점 상담 실습 8강](#practice) · [AgentCore 실전 9강](#agentcore)

이 과정은 **입문 8강, 기능별 실습 57편, Browser 집중 연재 8강**으로 구성됩니다. 기능별 실습 중 9편은 [AgentCore 실전](#agentcore)에서 순서대로 읽을 수 있습니다. [실행 결과 모음](labs/validation.md)에서 각 실습의 판단 조건을 확인하세요.

“행사 도서는 며칠 안에 반품해야 하나요?” 질문 하나에 세 가지 정보가 필요합니다. **어떤 주문인지** 서점 화면에서 확인하고, **어떤 규정을 적용할지** 문서에서 찾고, **어디까지 처리할지** 승인 기록으로 판단합니다.

| 지금 하고 싶은 일 | 시작할 글 | 확인할 결과 |
| --- | --- | --- |
| 서점에 들어온 문의를 사람에게 연결 | [Amazon Connect 입문](../connect/README.md) · [주문 조회와 상담원 연결](../connect/lessons/03-lookup.md) | 주문 조회가 늦어졌을 때 고객에게 어떤 안내가 나가는지 확인한다. |
| API가 없는 화면에서 주문 확인 | [AgentCore Browser 8강](../../ai-agents/agentcore-browser/README.md) · [바로 조작하기](../../ai-agents/agentcore-browser/labs/bookshop.html) | 16,000원을 승인한 뒤 금액을 바꾸면 저장이 잠긴다. |
| 주문 당시의 규정 선택 | [Bedrock 09강](lessons/09-filter.md) · [RAG 10편](../../ai-agents/rag-evaluation/lessons/01-metadata.md) | 행사 도서 2판을 적용한 주문의 반품 기한은 수령 후 3일 이내다. |
| 모델에 질문하고 비용 계산 | [AWS 20강](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md) | 입력·출력 토큰과 중단 사유가 보인다. |
| 안내 문장의 근거 검토 | [Bedrock 11강](lessons/11-citations.md) · [RAG 04편](../../ai-agents/rag-evaluation/lessons/00-retrieval-and-answer.md) | 기한이 맞아도 인용 문서가 틀릴 수 있다. |
| 주문을 처리하는 서버에서도 원문 보호 | [Nitro Enclaves 12강 과정](../nitro-enclaves/README.md) · [도구 결과 대조](../nitro-enclaves/lessons/11-bedrock.md) | 모델용 응답에 금액과 메모가 남지 않는지 검사한다. |

<a id="practice"></a>

## 서점 상담 실습 8강

주문 B-102에는 행사 도서 규정 2판이 적용됩니다. 구판은 7일, 이 주문의 정답은 **수령 후 3일 이내**입니다. 아래 번호는 50개 주제 지도와 같습니다. 처음부터 따라가도 되고 [Browser 02강](../../ai-agents/agentcore-browser/lessons/02-remote-session.md)을 마쳤다면 [37강](lessons/37-tools.md)으로 바로 넘어가도 됩니다.

[실습 환경](environment.md) · [입문 문제 8개](labs/basics.md) · [실행 결과와 검증 범위](labs/validation.md) · [용어 사전](glossary.md)

| 강의 | AWS API | 직접 확인할 결과 |
| --- | --- | --- |
| [05. JSON 형식은 맞는데 왜 7일로 안내했을까요?](lessons/05-schema.md) | `Converse` | 숫자 7은 규정과 다르고 문자열 ‘3’은 형식이 틀립니다. |
| [09. 주문 당시의 규정만 고르려면 무엇을 걸러야 할까요?](lessons/09-filter.md) | `Retrieve` | 행사 도서 2판만 남기고 3판은 보류합니다. |
| [10. 검색 결과를 두 건으로 늘리면 답을 찾을 수 있을까요?](lessons/10-retrieve.md) | `Retrieve` | 후보 수를 늘려도 정답이 없는 사례를 찾습니다. |
| [11. 답은 3일인데 출처는 배송 안내라면요?](lessons/11-citations.md) | `RetrieveAndGenerate` | 3일이라고 답해도 배송 안내를 인용하면 보류합니다. |
| [20. 상담 메모를 모델에 보내도 될까요?](lessons/20-apply.md) | `ApplyGuardrail` | 가드레일이 개입하거나 검사 결과가 없으면 멈춥니다. |
| [21. 근거와 일치하는데 고객에게는 틀린 답일까요?](lessons/21-grounding.md) | `ApplyGuardrail` | 구판과 일치하는 7일 답변의 오류를 찾습니다. |
| [25. 반복 질문이 몇 번 있어야 캐시 비용이 줄까요?](lessons/25-cache.md) | `CountTokens` | 읽기 횟수에 따른 가상 비용을 계산합니다. |
| [37. 브라우저로 조회한 주문을 모델에 어디까지 돌려줄까요?](lessons/37-tools.md) | `Converse` | B-102의 기한만 확인하고 다른 주문과 환불은 거절합니다. |

기본 실습은 Python으로 고정 예제를 검사하고 요청 JSON을 만듭니다. AWS 계정 없이 실행할 수 있습니다. [실습 환경](environment.md)에서 실제 모델을 호출하는 선택 단계에는 요금이 발생할 수 있습니다.

<a id="agentcore"></a>

## AgentCore 실전 9강

[Browser 8강](../../ai-agents/agentcore-browser/README.md)에서 가상 주문을 조회한 뒤 실행 주체를 고르고 도구 접근과 상담 기록을 관리합니다. [37강](lessons/37-tools.md)의 도구 요청 예제와 이어집니다.

| 강의 | 서점에서 확인할 질문 |
| --- | --- |
| [36a Harness와 Runtime](lessons/36a-harness-runtime.md) | 주문 상담을 누가 다음 단계로 넘길까요? |
| [37a Registry](lessons/37a-registry.md) | 검색 결과에 같은 이름의 주문 도구가 두 개라면요? |
| [37b Gateway](lessons/37b-gateway.md) | 기존 주문 API를 모델에 어떻게 보여 줄까요? |
| [37c Identity와 Policy](lessons/37c-identity-policy.md) | 로그인한 직원이 환불까지 할 수 있나요? |
| [46 Memory](lessons/46-memory.md) | 어제 주문 번호는 잊고 답변 언어만 기억하려면요? |
| [48 Code Interpreter](lessons/48-code-interpreter.md) | 취소된 상품까지 합치면 왜 2만 원이 될까요? |
| [49 Payments](lessons/49-payments.md) | 유료 배송 조회가 두 번 청구되지 않게 하려면요? |
| [50a Observability](lessons/50a-observability.md) | 1초 걸린 상담의 구간 합계가 왜 1.4초일까요? |
| [50b Evaluations와 Optimization](lessons/50b-evaluations.md) | 정답률이 올랐는데 배포를 멈춘 이유는 뭘까요? |

## 학습 순서

전체 50개 주제에서 본문으로 바로 이동할 수 있습니다. 같은 번호 뒤의 소문자는 기능별 실습을 뜻합니다. 38~45번은 독립 연재인 AgentCore Browser 01~08강입니다. [75개 기능별 목록](reference.md)에는 공식 문서와 해당 강의를 나란히 두었습니다.

### 1부 · 모델 호출과 프롬프트

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 01 | 어떤 모델과 리전으로 주문을 요약할까? | 모델 ID·추론 프로필·권한 | 본문 · [AWS 20-1](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md) |
| 02 | 한 번의 답변은 몇 토큰일까? | Converse 응답·비용·중단 사유 | 본문 · [AWS 20-2](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md) |
| 03 | 같은 질문을 다른 SDK로 보내면 무엇이 달라질까? | InvokeModel과 호환 API의 요청 비교 | 본문 · [03a강](lessons/03a-invoke.md) · [03b강](lessons/03b-compat.md) · [03c강](lessons/03c-api-keys.md) |
| 04 | 첫 문장이 도착할 때까지 얼마나 걸릴까? | 스트리밍과 추론 강도별 응답 시간 | 본문 · [04a강](lessons/04a-stream.md) · [04b강](lessons/04b-reasoning.md) · [RAG 52편](../../ai-agents/rag/lessons/52-trace.md) |
| 05 | 반품 기한을 항상 같은 필드로 받을 수 있을까? | JSON Schema와 주문별 기한 대조 | 본문 · [Bedrock 05강](lessons/05-schema.md) · [05a강](lessons/05a-prompt-version.md) · [05b강](lessons/05b-optimize.md) |

### 2부 · Knowledge Bases와 검색

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 06 | 첨부한 약관 한 장에서 답을 찾을까, 지식 기반을 만들까? | 단건 문서와 관리형·고객 관리형 구성 비교 | 본문 · [06a강](lessons/06a-one-document.md) · [06b강](lessons/06b-kb-choice.md) |
| 07 | 규정 개정은 언제부터 검색에 보일까? | S3 동기화 전후의 문서 ID | 본문 · [07강](lessons/07-sync.md) · [RAG 48편](../../ai-agents/rag/lessons/48-updates.md) |
| 08 | 예외 조항이 잘린 이유는 무엇일까? | 문서 분할과 저장소 선택 | 본문 · [08강](lessons/08-chunking.md) · [RAG 08편](../../ai-agents/ai-engineering/lessons/03-chunking.md) |
| 09 | 행사 도서 규정 2판만 남길 수 있을까? | 주문 버전과 검색 필터 | 본문 · [Bedrock 09강](lessons/09-filter.md) |
| 10 | 정답 문서가 후보에 들어왔을까? | Retrieve로 검색 결과 추적 | 본문 · [Bedrock 10강](lessons/10-retrieve.md) |
| 11 | 3일이라는 답이 인용한 문장은 무엇일까? | RetrieveAndGenerate의 출처 대조 | 본문 · [Bedrock 11강](lessons/11-citations.md) |
| 12 | 코드와 한국어 표현을 동시에 찾으려면? | 벡터와 키워드 결합 | 본문 · [12강](lessons/12-hybrid.md) · [RAG 15편](../../ai-agents/rag/lessons/15-rrf.md) |
| 13 | 정답 후보가 왜 뒤에 있을까? | 재순위 전후 비교 | 본문 · [13강](lessons/13-rerank.md) · [RAG 23편](../../ai-agents/ai-engineering/lessons/04-reranking.md) |
| 14 | 직원 전용 안내가 고객에게도 검색될까? | 커넥터·문서 접근 권한·Kendra | 본문 · [14a강](lessons/14a-document-acl.md) · [14b강](lessons/14b-kendra.md) · [RAG 46편](../../ai-agents/rag/lessons/46-access.md) |
| 15 | 구매일을 알아야 적용할 수 있는 규정이라면? | 정형 데이터 검색과 SQL 검산 | 본문 · [15강](lessons/15-structured.md) · [RAG 36편](../../ai-agents/rag/lessons/36-sql.md) |
| 16 | 상품과 행사 규정의 관계는 어떻게 찾을까? | Neptune Analytics 그래프 검색 | 본문 · [16강](lessons/16-graph.md) · [RAG 38편](../../ai-agents/rag/lessons/38-graph.md) |
| 17 | 질문을 여러 번 나눠 검색해야 할까? | Agentic Retrieval의 반복과 종료 판단 | 본문 · [17강](lessons/17-agentic.md) · [RAG 45편](../../ai-agents/rag/lessons/45-agent.md) |

### 3부 · 평가와 안전성

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 18 | 검색과 생성 중 어디서 틀렸을까? | 검색 전용과 검색·생성 평가 | 본문 · [18a강](lessons/18a-rag-metrics.md) · [18b강](lessons/18b-rag-jobs.md) · [RAG 04편](../../ai-agents/rag-evaluation/lessons/00-retrieval-and-answer.md) |
| 19 | 사람과 심사 모델의 평가가 다르면? | 모델 비교와 채점 불일치 | 본문 · [19강](lessons/19-judge.md) · [RAG 20편](../../ai-agents/rag/lessons/20-judge.md) |
| 20 | 고객 메모를 모델에 그대로 보내도 될까? | Guardrails 입력·출력 필터 | 본문 · [Bedrock 20강](lessons/20-apply.md) · [20a강](lessons/20a-guardrail-policy.md) |
| 21 | 근거가 있는 답변도 잘못될 수 있을까? | 근거 일치와 최신 규정 구분 | 본문 · [Bedrock 21강](lessons/21-grounding.md) |
| 22 | 영문 반품 조건 사이에 모순이 있을까? | Automated Reasoning 논리 규칙 검사 | 본문 · [22강](lessons/22-automated-reasoning.md) |
| 23 | 여러 계정에 동일한 보호 규칙을 적용하려면? | 조직 단위 보호 정책 | 본문 · [23강](lessons/23-org-guardrails.md) |

### 4부 · 비용과 운영

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 24 | 어떤 값을 로그로 남겨야 할까? | 호출 원문과 집계 지표 | 본문 · [AWS 20-3](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md) |
| 25 | 같은 규정집을 매번 보내면 얼마일까? | 사전 토큰 계산과 입력 캐싱 | 본문 · [Bedrock 25강](lessons/25-cache.md) |
| 26 | 야간 요약과 실시간 상담을 어떻게 나눌까? | 배치 추론·비동기 호출·서비스 등급 | 본문 · [26a강](lessons/26a-batch.md) · [26b강](lessons/26b-async.md) · [26c강](lessons/26c-tiers.md) |
| 27 | 요청이 몰릴 때 몇 건까지 처리할까? | 할당량과 처리량 확보, 지연 최적화 | 본문 · [27a강](lessons/27a-throughput.md) · [27b강](lessons/27b-latency.md) · [AWS 20강](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md) |
| 28 | 같은 모델 비용을 팀별로 나눌 수 있을까? | 애플리케이션 추론 프로필과 Projects | 본문 · [28a강](lessons/28a-profile.md) · [28b강](lessons/28b-projects.md) |
| 29 | 모델을 바꾸는 기준은 무엇일까? | 프록시·요청별 라우팅과 지출 관리 | 본문 · [29a강](lessons/29a-litellm.md) · [29b강](lessons/29b-prompt-routing.md) · [29c강](lessons/29c-smart-routing.md) · [AWS 20-4](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md) |
| 30 | 내부망에서 호출하면 어떤 정보가 남을까? | PrivateLink와 보존 정책 | 본문 · [30a강](lessons/30a-privatelink.md) · [30b강](lessons/30b-retention.md) |

### 5부 · 데이터 처리와 모델 맞춤화

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 31 | 영수증 결제액을 읽고 검산하려면? | 멀티모달 입력과 Data Automation | 본문 · [31a강](lessons/31a-multimodal.md) · [31b강](lessons/31b-automation.md) · [RAG 59편](../../ai-agents/rag/lessons/59-receipt.md) |
| 32 | 한국어 검색에 어떤 임베딩이 적합할까? | 임베딩 호출과 검색 평가 | 본문 · [32강](lessons/32-embeddings.md) · [RAG 14편](../../ai-agents/rag/lessons/14-model.md) |
| 33 | 모범 답변과 보상 중 무엇으로 학습할까? | 지도·강화 미세 조정 | 본문 · [33강](lessons/33-tuning.md) |
| 34 | 작은 모델로 바꿔도 답이 유지될까? | 증류 전후 품질과 비용 | 본문 · [34강](lessons/34-distill.md) |
| 35 | 학습한 모델을 어디서 실행할까? | 직접 가져오기와 Marketplace 배포 | 본문 · [35a강](lessons/35a-import.md) · [35b강](lessons/35b-marketplace.md) |

### 6부 · 에이전트와 AgentCore Browser

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 36 | 미리 정한 순서와 에이전트 실행은 어떻게 다를까? | Flows·Harness·Runtime, 기존 Agents Classic의 이전 선택지 | 본문 · [36a강](lessons/36a-harness-runtime.md) · [36b강](lessons/36b-flows.md) · [36c강](lessons/36c-classic.md) · [36d강](lessons/36d-managed-agents.md) |
| 37 | 도구는 누구의 권한으로 실행할까? | 도구 호출 권한과 Browser 결과 전달 | 본문 · [Bedrock 37강](lessons/37-tools.md) · [37a강](lessons/37a-registry.md) · [37b강](lessons/37b-gateway.md) · [37c강](lessons/37c-identity-policy.md) |
| 38 | 주문 조회 버튼을 누르면 어디에서 브라우저가 열릴까요? | 가상 서점에서 7일과 3일 구분하기 | 본문 · [Browser 01강](../../ai-agents/agentcore-browser/lessons/01-first-lookup.md) |
| 39 | 내 PC의 Python이 AWS의 탭을 어떻게 움직일까요? | 세션 생성과 Playwright 연결, 종료 | 본문 · [Browser 02강](../../ai-agents/agentcore-browser/lessons/02-remote-session.md) |
| 40 | 없는 주문을 찾았는데 왜 앞 고객의 금액이 보일까요? | 동적 화면에서 조회 완료와 실패 구분 | 본문 · [Browser 03강](../../ai-agents/agentcore-browser/lessons/03-stale-order.md) |
| 41 | 다음 상담에서 이전 고객의 쿠키가 보일까요? | 두 세션과 브라우저 프로필 비교 | 본문 · [Browser 04강](../../ai-agents/agentcore-browser/lessons/04-isolation.md) |
| 42 | 사람이 승인한 뒤 결제액이 달라졌다면요? | Live View로 확인하고 변경 시 승인 취소 | 본문 · [Browser 05강](../../ai-agents/agentcore-browser/lessons/05-live-view.md) |
| 43 | 저장 버튼을 누르기 전에 승인이 있었을까요? | 작업 기록과 S3 세션 재생 비교 | 본문 · [Browser 06강](../../ai-agents/agentcore-browser/lessons/06-replay.md) |
| 44 | 자동화가 멈추면 AWS 세션도 끝날까요? | 대기 시간 초과와 자원 정리 검증 | 본문 · [Browser 07강](../../ai-agents/agentcore-browser/lessons/07-cleanup.md) |
| 45 | 두 번 눌러도 반품 초안은 한 건만 남을까요? | 주문 대조, 사람의 검토와 중복 방지 | 본문 · [Browser 08강](../../ai-agents/agentcore-browser/lessons/08-return-draft.md) |

### 7부 · 종합 프로젝트

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 46 | 지난 상담에서 무엇을 기억해야 할까? | Memory와 브라우저 상태의 수명 비교 | 본문 · [46강](lessons/46-memory.md) · [Browser 04강](../../ai-agents/agentcore-browser/lessons/04-isolation.md) |
| 47 | 음성으로 묻고 공개 정보와 사내 규정을 함께 확인하려면? | 음성 스트림·웹 검색·사내 출처 분리 | 본문 · [47a강](lessons/47a-web-search.md) · [47b강](lessons/47b-speech.md) |
| 48 | 반품 금액을 어떻게 재계산할까? | Code Interpreter로 모의 주문 검산 | 본문 · [48강](lessons/48-code-interpreter.md) · [RAG 59편](../../ai-agents/rag/lessons/59-receipt.md) |
| 49 | 도구 이용료를 누가 승인해야 할까? | Payments의 권한과 결제 승인 설계 | 본문 · [49강](lessons/49-payments.md) |
| 50 | 오류를 재현한 뒤 배포 여부를 어떻게 정할까? | 관측·평가·개선과 재발 검사 | 본문 · [50a강](lessons/50a-observability.md) · [50b강](lessons/50b-evaluations.md) · [Browser 08강](../../ai-agents/agentcore-browser/lessons/08-return-draft.md) |

[AWS 공식 개요](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html) · [AgentCore 제품 구성](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html) · [Browser 첫 실습](../../ai-agents/agentcore-browser/lessons/01-first-lookup.md)
