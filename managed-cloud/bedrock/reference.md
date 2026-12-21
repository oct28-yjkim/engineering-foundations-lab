# Bedrock 기능별 목록

[50개 주제 지도](README.md) · [AgentCore Browser 8강](../../ai-agents/agentcore-browser/README.md) · [서점 상담 실습 8강](README.md#practice) · [AgentCore 실전 9강](README.md#agentcore)

[학습 지도](README.md)는 독자의 질문을 50개로 묶습니다. 이 표는 그 질문에 쓰이는 기능을 75개 항목으로 나눴습니다. 예를 들어 25번 질문에서 토큰 계산과 캐싱을 함께 배웁니다. AgentCore Browser와 Code Interpreter는 각각 한 항목으로 셉니다.

| 구분 | 항목 수 | 읽는 방법 |
| --- | ---: | --- |
| 다룸 | 75 | 해당 기능의 요청, 설정, 결과 해석 또는 문제 해결을 설명한 본문으로 이동합니다. |

여기서 다룸은 사용 절차와 사례를 설명한 범위입니다. 원격 실행 여부는 [검증 기록](labs/validation.md)에 따로 표시합니다. 기능명을 누르면 AWS 공식 문서가 열립니다. 마지막 열은 블로그 글로 연결됩니다. 제품별 지원 여부는 [모델·리전 표](https://docs.aws.amazon.com/bedrock/latest/userguide/models-region-compatibility.html)에서 확인하세요.

브라우저 조작은 [AgentCore Browser 집중 연재](../../ai-agents/agentcore-browser/README.md)에서 실습합니다. 격리된 환경에서 계산하는 [Code Interpreter](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/code-interpreter-tool.html)는 [48강](lessons/48-code-interpreter.md)에서 검산합니다. 새 에이전트를 만들 때는 [Agents Classic의 신규 가입 종료 안내](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-classic-maintenance-mode.html)를 확인하세요.

## 1부 · 모델 호출과 프롬프트

| 기능과 공식 문서 | 확인할 내용 | 주제 번호 | 블로그에서 다룬 범위 |
| --- | --- | --- | --- |
| [기반 모델 조회와 선택](https://docs.aws.amazon.com/bedrock/latest/userguide/model-cards.html) | 제공사별 모델 ID, 수명 주기 상태, 지원하는 추론 방식을 CLI로 조회한다. | 01 | 다룸 · [AWS 20강](../aws/lessons/20-bedrock-sagemaker.md) |
| [시스템 정의 추론 프로필과 교차 리전 추론](https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html) | 프로필을 조회하고 처리 리전의 모델 ARN을 확인한다. 지역 그룹과 전역 프로필의 차이를 설명한다. | 01 | 다룸 · [AWS 20강](../aws/lessons/20-bedrock-sagemaker.md) |
| [Converse 기본 호출](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) | `messages`와 `system`을 지정하고 `maxTokens`로 출력 길이를 제한해 Claude에 질문한다. | 02 | 다룸 · [AWS 20강](../aws/lessons/20-bedrock-sagemaker.md) |
| [응답 해석과 토큰 비용](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) | `usage`, `stopReason`, `metrics.latencyMs`로 사용량·출력 중단·지연을 확인하고 비용을 계산한다. | 02 | 다룸 · [AWS 20강](../aws/lessons/20-bedrock-sagemaker.md) |
| [IAM 권한과 접근 오류](https://docs.aws.amazon.com/bedrock/latest/userguide/inference.html) | 프로필과 대상 리전 모델의 권한을 함께 살피고 `AccessDeniedException`의 원인을 좁힌다. | 01 | 다룸 · [AWS 20강](../aws/lessons/20-bedrock-sagemaker.md) |
| [InvokeModel 직접 호출](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-api.html) | InvokeModel의 모델별 본문과 응답을 읽고 출력이 잘린 경우를 구분한다. | 03 | 다룸 · [Bedrock 03a강](lessons/03a-invoke.md) |
| [응답 스트리밍](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) | `ConverseStream`과 `InvokeModelWithResponseStream`의 이벤트를 읽어 첫 글자 도착 시간과 전체 완료 시간을 따로 잰다. | 04 | 다룸 · [Bedrock 04a강](lessons/04a-stream.md) |
| [OpenAI 및 Anthropic 호환 API](https://docs.aws.amazon.com/bedrock/latest/userguide/apis.html) | Responses, Chat Completions, Messages를 호출한다. API별 대화 이력 처리와 지원 엔드포인트를 비교한다. | 03 | 다룸 · [Bedrock 03b강](lessons/03b-compat.md) |
| [구조화 출력](https://docs.aws.amazon.com/bedrock/latest/userguide/structured-output.html) | JSON Schema로 `days`, `policy_id`, `decision` 형식을 제한한다. 형식 검증과 규정 내용 검증을 분리한다. | 05 | 다룸 · [Bedrock 05강](lessons/05-schema.md) |
| [모델 추론 설정](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-reasoning.html) | 지원 모델의 추론 강도 등을 바꾸고 복잡한 반품 예외 처리의 정답률과 지연을 비교한다. | 04 | 다룸 · [Bedrock 04b강](lessons/04b-reasoning.md) |
| [Prompt Management](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-management.html) | 공통 지시문과 변수를 저장하고 버전별로 같은 질문을 다시 던져 답변 변화를 기록한다. | 05 | 다룸 · [Bedrock 05a강](lessons/05a-prompt-version.md) |
| [프롬프트 최적화](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-optimization-migration.html) | 단일 프롬프트 개선과 평가 데이터 기반 최적화를 비교한다. 새 모델로 옮겼을 때 정답률과 지연 변화도 확인한다. | 05 | 다룸 · [Bedrock 05b강](lessons/05b-optimize.md) |
| [Bedrock API 키](https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys-reference.html) | 임시 키와 장기 키의 발급 방식, 만료 및 권한 범위를 비교한다. | 03 | 다룸 · [Bedrock 03c강](lessons/03c-api-keys.md) |

## 2부 · Knowledge Bases와 검색

| 기능과 공식 문서 | 확인할 내용 | 주제 번호 | 블로그에서 다룬 범위 |
| --- | --- | --- | --- |
| [Knowledge Bases 메타데이터 필터](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agent-runtime_RetrievalFilter.html) | `andAll`과 `equals`로 상품 종류와 규정 버전을 거른다. 후보 세 건으로만 시험해 실제 인덱스 검색은 남아 있다. | 09 | 다룸 · [Bedrock 09강](lessons/09-filter.md) |
| [Managed Knowledge Base와 고객 관리형 지식 기반](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-build-managed.html) | 문서 수집·저장·검색 중 Bedrock에 맡길 범위를 정한다. 같은 규정집을 두 방식으로 구성할 때 필요한 설정을 비교한다. | 06 | 다룸 · [Bedrock 06b강](lessons/06b-kb-choice.md) |
| [문서 수집과 동기화](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-data-source-sync-ingest.html) | S3의 규정집을 수정하거나 삭제한 뒤 동기화 작업 결과와 검색 반영 시점을 대조한다. | 07 | 다룸 · [Bedrock 07강](lessons/07-sync.md) |
| [벡터 저장소와 문서 분할](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-chunking.html) | 고객 관리형 지식 기반에서 저장소와 분할 전략을 고른다. 예외 조항이 본문에서 떨어져 나가는지 확인한다. | 08 | 다룸 · [Bedrock 08강](lessons/08-chunking.md) |
| [Retrieve](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-retrieve.html) | 답변을 만들기 전에 검색된 문장, 메타데이터와 출처를 확인한다. 행사 도서 2판 조항이 후보에 있는지 본다. | 10 | 다룸 · [Bedrock 10강](lessons/10-retrieve.md) |
| [RetrieveAndGenerate](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-retrieve-generate.html) | 검색과 생성을 한 번에 요청하고 응답의 인용 목록을 확인한다. 기한이 맞아도 다른 조항을 인용한 사례를 가려낸다. | 11 | 다룸 · [Bedrock 11강](lessons/11-citations.md) |
| [하이브리드 검색](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-config.html) | 상품 코드 일치와 의미 유사도를 함께 쓴다. 검색 방식을 바꿀 수 있는 저장소에서 의미 검색 단독과 비교한다. | 12 | 다룸 · [Bedrock 12강](lessons/12-hybrid.md) |
| [재순위 모델과 Rerank API](https://docs.aws.amazon.com/bedrock/latest/userguide/rerank.html) | 검색 후보를 다시 정렬한다. 정답 규정이 후보에 있을 때와 처음부터 빠졌을 때를 따로 측정한다. | 13 | 다룸 · [Bedrock 13강](lessons/13-rerank.md) |
| [커넥터와 문서별 접근 제어](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html) | 지원하는 관리형 커넥터에서 문서 권한을 반영한다. 고객과 직원이 같은 질문을 했을 때 반환되는 문서 ID를 대조한다. | 14 | 다룸 · [Bedrock 14a강](lessons/14a-document-acl.md) |
| [Agentic Retrieval](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-agentic-retrieve.html) | 관리형 지식 기반에서 복합 질문을 나누고 여러 차례 검색한다. 반품 기한과 배송비 예외를 찾아가는 단계를 기록한다. | 17 | 다룸 · [Bedrock 17강](lessons/17-agentic.md) |
| [정형 데이터 쿼리](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-build-structured.html) | 자연어 질문을 SQL 등으로 변환한다. 주문일을 조회하는 쿼리와 실제 주문 내역이 맞는지 검산한다. | 15 | 다룸 · [Bedrock 15강](lessons/15-structured.md) |
| [Neptune Analytics 기반 GraphRAG](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-build-graphs.html) | 상품·행사·예외 규정 사이의 관계를 따라 여러 문서에 흩어진 근거를 찾는다. | 16 | 다룸 · [Bedrock 16강](lessons/16-graph.md) |
| [Kendra GenAI 인덱스 연결](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-build-kendra-genai-index.html) | 기존 사내 검색 인덱스를 지식 기반으로 연결하고 상담 문서가 어떤 출처로 반환되는지 본다. | 14 | 다룸 · [Bedrock 14b강](lessons/14b-kendra.md) |
| [문서 한 건으로 질문하기](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-chatdoc.html) | 지식 기반을 미리 구축하지 않고 첨부한 규정집에만 질문한다. 반복 검색이 필요한 경우와 비교한다. | 06 | 다룸 · [Bedrock 06a강](lessons/06a-one-document.md) |

## 3부 · 평가와 안전성

| 기능과 공식 문서 | 확인할 내용 | 주제 번호 | 블로그에서 다룬 범위 |
| --- | --- | --- | --- |
| [RAG 평가 지표](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-evaluation-metrics.html) | 검색 근거의 포괄성, 인용과 정답 여부를 Bedrock 평가 지표에 연결한다. 18b강에서 관리형 작업 설정을 이어서 본다. | 18 | 다룸 · [Bedrock 18a강](lessons/18a-rag-metrics.md) |
| [Bedrock Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html) | 콘텐츠, 민감정보, 금지 주제와 근거 검사 중 무엇을 적용할지 정한다. | 20 | 다룸 · [Bedrock 20a강](lessons/20a-guardrail-policy.md) |
| [Bedrock RAG 평가 작업](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-evaluation-metrics.html) | 같은 질문 세트로 검색 전용 평가와 검색·생성 평가를 각각 실행한다. 검색 문맥의 포괄성과 답변의 충실성을 나눠 본다. | 18 | 다룸 · [Bedrock 18b강](lessons/18b-rag-jobs.md) |
| [모델 평가와 LLM 심사](https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation.html) | 자동 지표, 사람 평가, 심사 모델로 두 모델의 답변을 비교한다. 사람과 심사 모델이 다르게 채점한 질문을 모은다. | 19 | 다룸 · [Bedrock 19강](lessons/19-judge.md) |
| [Guardrails 필터와 ApplyGuardrail](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-use-independent-api.html) | 기존 정책 버전을 지정하고 입력 검사 요청을 만든다. 응답의 개입 여부와 누락을 구분한다. | 20 | 다룸 · [Bedrock 20강](lessons/20-apply.md) |
| [Contextual Grounding](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-contextual-grounding-check.html) | 참고 문장이 답변을 뒷받침하는지, 답변이 질문에 맞는지 따로 검사한다. 한국어 실습은 Standard 등급의 지원 리전을 확인한다. | 21 | 다룸 · [Bedrock 21강](lessons/21-grounding.md) |
| [Automated Reasoning checks](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-automated-reasoning-checks.html) | 문서에서 도출한 논리 규칙으로 답변의 모순과 숨은 가정을 검사한다. 현재 미국 영어만 지원하므로 영문 예제가 필요하다. | 22 | 다룸 · [Bedrock 22강](lessons/22-automated-reasoning.md) |
| [조직 단위 Guardrails 적용](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-enforcements.html) | AWS Organizations 정책으로 여러 계정에 공통 보호 규칙을 적용하고 개별 호출에 어떤 정책이 적용됐는지 확인한다. | 23 | 다룸 · [Bedrock 23강](lessons/23-org-guardrails.md) |

## 4부 · 비용과 운영

| 기능과 공식 문서 | 확인할 내용 | 주제 번호 | 블로그에서 다룬 범위 |
| --- | --- | --- | --- |
| [모델 호출 로깅](https://docs.aws.amazon.com/bedrock/latest/userguide/model-invocation-logging.html) | CloudWatch Logs 전송 역할을 설정하고 호출 원문과 보존 기간을 확인한다. S3는 저장 대상으로 소개한다. | 24 | 다룸 · [AWS 20강](../aws/lessons/20-bedrock-sagemaker.md) |
| [CloudWatch 지표](https://docs.aws.amazon.com/bedrock/latest/userguide/monitoring.html) | `AWS/Bedrock`의 `Invocations`를 조회한다. 입력 토큰 수와 호출 지연 지표도 설명한다. | 24 | 다룸 · [AWS 20강](../aws/lessons/20-bedrock-sagemaker.md) |
| [요청 한도와 스로틀링](https://docs.aws.amazon.com/bedrock/latest/userguide/quotas.html) | 모델·리전별 요청 및 토큰 한도, `ThrottlingException` 발생 시 재시도와 증설 등 대응을 설명한다. 부하 실험은 없다. | 27 | 다룸 · [AWS 20강](../aws/lessons/20-bedrock-sagemaker.md) |
| [LiteLLM과 Bedrock 연결](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles.html) | 같은 계정에서 호출하는 모델을 프록시에 연결하고 권한과 예산을 확인한다. | 29 | 다룸 · [Bedrock 29a강](lessons/29a-litellm.md) |
| [AWS PrivateLink](https://docs.aws.amazon.com/bedrock/latest/userguide/vpc-interface-endpoints.html) | VPC 엔드포인트의 사설 DNS와 실제 호출 경로를 확인한다. | 30 | 다룸 · [Bedrock 30a강](lessons/30a-privatelink.md) |
| [배치 추론](https://docs.aws.amazon.com/bedrock/latest/userguide/batch-inference.html) | S3에 저장한 입력을 묶어 비동기 작업으로 실행하고 레코드별 결과를 비교한다. | 26 | 다룸 · [Bedrock 26a강](lessons/26a-batch.md) |
| [Provisioned Throughput](https://docs.aws.amazon.com/bedrock/latest/userguide/prov-throughput.html) | 필요한 추론 처리량을 산정하고 온디맨드 사용 비용과 대조한다. | 27 | 다룸 · [Bedrock 27a강](lessons/27a-throughput.md) |
| [비동기 단건 추론](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_StartAsyncInvoke.html) | `StartAsyncInvoke`로 지원 모델의 장시간 작업을 시작하고 작업 식별자로 완료 여부와 결과 위치를 추적한다. | 26 | 다룸 · [Bedrock 26b강](lessons/26b-async.md) |
| [CountTokens](https://docs.aws.amazon.com/bedrock/latest/userguide/count-tokens.html) | 지원 모델의 입력 토큰을 전송 전에 계산한다. 긴 문서가 한도를 넘을 때 얼마나 줄일지 판단한다. | 25 | 다룸 · [Bedrock 25강](lessons/25-cache.md) |
| [프롬프트 캐싱](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html) | 반복하는 긴 규정을 입력 앞부분에 두고 캐시 읽기·쓰기 횟수에 따른 비용을 가상 단가로 계산한다. RAG 50편은 완성된 답변의 재사용을 다룬다. | 25 | 다룸 · [Bedrock 25강](lessons/25-cache.md) |
| [Intelligent Prompt Routing](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-routing.html) | 같은 모델 계열 안에서 요청별로 모델을 선택한다. 영어에 최적화되어 있어 한국어 오류율은 별도로 확인한다. | 29 | 다룸 · [Bedrock 29b강](lessons/29b-prompt-routing.md) |
| [서비스 등급](https://docs.aws.amazon.com/bedrock/latest/userguide/service-tiers-inference.html) | Standard, Priority, Flex, Reserved의 용도와 비용을 비교해 실시간 상담과 야간 작업을 구분한다. | 26 | 다룸 · [Bedrock 26c강](lessons/26c-tiers.md) |
| [지연 최적화 추론 · 미리보기](https://docs.aws.amazon.com/bedrock/latest/userguide/latency-optimized-inference.html) | 지원 모델에서 지연 최적화를 요청한 뒤 실제로 적용된 모드와 응답 시간을 대조한다. | 27 | 다룸 · [Bedrock 27b강](lessons/27b-latency.md) |
| [애플리케이션 추론 프로필](https://docs.aws.amazon.com/bedrock/latest/userguide/cost-mgmt-application-inference-profiles.html) | 같은 모델을 사용하는 상담팀과 검색팀의 Converse 호출에 서로 다른 비용 배분 태그를 붙인다. | 28 | 다룸 · [Bedrock 28a강](lessons/28a-profile.md) |
| [Projects](https://docs.aws.amazon.com/bedrock/latest/userguide/projects.html) | 계정 안에서 서비스별 접근 권한, 비용과 지표를 관리한다. `bedrock-runtime`의 프로젝트 지원은 미리보기다. | 28 | 다룸 · [Bedrock 28b강](lessons/28b-projects.md) |
| [데이터 보존 정책](https://docs.aws.amazon.com/bedrock/latest/userguide/data-retention.html) | 모델별 입력·출력 보존 조건을 확인하고, 팀이 설정한 CloudWatch 로그 보존 기간과 구분해 기록한다. | 30 | 다룸 · [Bedrock 30b강](lessons/30b-retention.md) |
| [Bedrock Gateway 및 Smart Routing · 제한 미리보기](https://aws.amazon.com/about-aws/whats-new/2026/12/amazon-bedrock-gateway-smart-routing-gated-preview/) | 모델 접근과 예산을 관리하고 실제 응답 경로를 바꾸기 전에 모델 선택 결과를 비교한다. 참여 승인이 필요한 기능이다. | 29 | 다룸 · [Bedrock 29c강](lessons/29c-smart-routing.md) |

## 5부 · 데이터 처리와 모델 맞춤화

| 기능과 공식 문서 | 확인할 내용 | 주제 번호 | 블로그에서 다룬 범위 |
| --- | --- | --- | --- |
| [멀티모달 입력](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) | 지원 모델에 이미지나 PDF와 질문을 함께 보내고 영수증의 항목과 금액을 원본과 대조한다. | 31 | 다룸 · [Bedrock 31a강](lessons/31a-multimodal.md) |
| [Bedrock Data Automation](https://docs.aws.amazon.com/bedrock/latest/userguide/bda.html) | 문서·이미지·음성·영상에서 구조화된 정보를 추출한다. 영수증의 결제액, 할인액, 상품명을 따로 뽑아 검산한다. | 31 | 다룸 · [Bedrock 31b강](lessons/31b-automation.md) |
| [임베딩 모델 직접 호출](https://docs.aws.amazon.com/bedrock/latest/userguide/titan-embedding-models.html) | Titan Text Embeddings 등으로 질문과 규정을 벡터로 변환하고 한국어 표현별 검색 순위를 비교한다. | 32 | 다룸 · [Bedrock 32강](lessons/32-embeddings.md) |
| [지도 미세 조정과 강화 미세 조정](https://docs.aws.amazon.com/bedrock/latest/userguide/custom-models.html) | 모범 답변 쌍으로 가르치는 방식과 보상 함수로 채점하며 학습하는 방식을 비교한다. SageMaker 분류기 실습과 별개다. | 33 | 다룸 · [Bedrock 33강](lessons/33-tuning.md) |
| [모델 증류](https://docs.aws.amazon.com/bedrock/latest/userguide/custom-models.html) | 큰 모델의 답변으로 작은 모델을 학습하고 별도 시험 문제에서 정확도와 호출 비용을 비교한다. | 34 | 다룸 · [Bedrock 34강](lessons/34-distill.md) |
| [Custom Model Import](https://docs.aws.amazon.com/bedrock/latest/userguide/model-customization-import-model.html) | 지원하는 아키텍처의 자체 모델 가중치를 가져와 원래 환경의 응답과 비교한다. | 35 | 다룸 · [Bedrock 35a강](lessons/35a-import.md) |
| [Bedrock Marketplace](https://docs.aws.amazon.com/bedrock/latest/userguide/bedrock-marketplace-deploy-a-model.html) | 구독한 모델을 SageMaker AI 엔드포인트에 배포할 때 인스턴스 수, 실행 시간, 종료 방법을 확인한다. | 35 | 다룸 · [Bedrock 35b강](lessons/35b-marketplace.md) |

## 6부 · 에이전트와 AgentCore Browser

| 기능과 공식 문서 | 확인할 내용 | 주제 번호 | 블로그에서 다룬 범위 |
| --- | --- | --- | --- |
| [Converse 도구 사용](https://docs.aws.amazon.com/bedrock/latest/userguide/tool-use.html) | 주문 조회 도구를 정의하고 권한을 검사한 뒤 요청 ID에 맞춰 도구 결과를 조립한다. | 37 | 다룸 · [Bedrock 37강](lessons/37-tools.md) |
| [Bedrock Flows](https://docs.aws.amazon.com/bedrock/latest/userguide/flows.html) | 규정 검색, 조건 분기, Lambda 호출을 연결한다. 규정이 한 건이면 답하고 없거나 여러 건이면 검토 단계로 보낸다. | 36 | 다룸 · [Bedrock 36b강](lessons/36b-flows.md) |
| [Agents Classic · 기존 고객용](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-classic-maintenance-mode.html) | 작업 그룹과 지식 기반을 연결하는 방식이다. 2026년 7월 30일 신규 고객 가입이 종료돼 기존 구성의 유지·이전 사례에 적합하다. | 36 | 다룸 · [Bedrock 36c강](lessons/36c-classic.md) |
| [Claude Managed Agents for Amazon Bedrock · 미리보기](https://aws.amazon.com/about-aws/whats-new/2026/12/claude-managed-agents-amazon-bedrock-preview/) | 도구를 쓰는 장시간 작업을 세션으로 실행하고 권한과 실행 기록을 확인한다. | 36 | 다룸 · [Bedrock 36d강](lessons/36d-managed-agents.md) |
| [Harness와 Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html) | 모델·도구를 지정해 관리형 에이전트 실행을 맡기는 방법과 직접 만든 에이전트 코드를 격리된 세션에 배포하는 방법을 비교한다. | 36 | 다룸 · [Bedrock 36a강](lessons/36a-harness-runtime.md) |
| [Gateway](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway.html) | 기존 주문 조회 API나 Lambda를 MCP 도구로 연결한다. 모델 호출을 관리하는 Bedrock Gateway와 명칭이 비슷하다. | 37 | 다룸 · [Bedrock 37b강](lessons/37b-gateway.md) |
| [Identity와 Policy](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html) | 누구의 권한으로 실행하는지 확인한 뒤 주문 조회는 허용하고 환불 실행은 차단하는 정책을 시험한다. | 37 | 다룸 · [Bedrock 37c강](lessons/37c-identity-policy.md) |
| [AgentCore Browser](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-tool.html) | [브라우저 집중 연재](../../ai-agents/agentcore-browser/README.md)에서 세션 연결, 사람의 검토, 실행 기록과 정리를 확인한다. | 38~45 | 다룸 · [Browser 8강](../../ai-agents/agentcore-browser/README.md) |
| [Registry](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/registry.html) | 조직에서 사용을 승인한 에이전트·도구·MCP 서버를 등록하고 검색한다. | 37 | 다룸 · [Bedrock 37a강](lessons/37a-registry.md) |

## 7부 · 종합 프로젝트

| 기능과 공식 문서 | 확인할 내용 | 주제 번호 | 블로그에서 다룬 범위 |
| --- | --- | --- | --- |
| [웹 검색 도구](https://docs.aws.amazon.com/bedrock/latest/userguide/web-search.html) | 지원 모델이 외부 자료를 검색하고 인용하도록 한다. 공개 정보와 내부 규정의 출처를 따로 표시한다. | 47 | 다룸 · [Bedrock 47a강](lessons/47a-web-search.md) |
| [양방향 음성 스트리밍](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_InvokeModelWithBidirectionalStream.html) | 지원 모델에 음성을 실시간 전송하고 사용자가 중간에 질문을 바꿀 때 응답 이벤트를 추적한다. | 47 | 다룸 · [Bedrock 47b강](lessons/47b-speech.md) |
| [Memory](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory.html) | 같은 대화에서 기억할 주문 정보와 다음 세션에도 유지할 선호를 구분하고 사용자별 격리를 검증한다. | 46 | 다룸 · [Bedrock 46강](lessons/46-memory.md) |
| [Observability](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability.html) | 질문 하나를 모델 호출, 도구 실행, 오류와 지연 구간까지 추적한다. | 50 | 다룸 · [Bedrock 50a강](lessons/50a-observability.md) |
| [Evaluations와 Optimization](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/optimization.html) | 실행 기록을 채점하고 시스템 지시문이나 도구 설명을 수정한 뒤 두 버전의 작업 성공률을 비교한다. | 50 | 다룸 · [Bedrock 50b강](lessons/50b-evaluations.md) |
| [Payments](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/payments.html) | 에이전트가 유료 도구를 사용할 때의 결제 주체와 승인·기록 절차를 살펴본다. | 49 | 다룸 · [Bedrock 49강](lessons/49-payments.md) |
| [Code Interpreter](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/code-interpreter-tool.html) | 가상 주문표를 격리된 실행 환경에서 읽고 금액을 검산한다. | 48 | 다룸 · [Bedrock 48강](lessons/48-code-interpreter.md) |
