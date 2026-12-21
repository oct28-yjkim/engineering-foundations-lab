# Bedrock 서점 실습 용어 사전

[학습 지도](README.md) · [기능별 공식 문서](reference.md) · [실습 환경](environment.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 구조화 출력 | Structured outputs | 기한을 정수로 받도록 답변의 형식을 지정합니다. | [05](lessons/05-schema.md) |
| 메타데이터 필터 | Metadata filter | 상품 종류와 규정 판본이 모두 맞는 문서만 남깁니다. | [09](lessons/09-filter.md) |
| 검색 | Retrieve | 답변을 만들기 전에 원문 후보를 봅니다. | [10](lessons/10-retrieve.md) |
| 상위 k개 적중 | Hit@k | 앞에서 k개 안에 정답 문서가 하나라도 있으면 1입니다. | [10](lessons/10-retrieve.md) |
| 인용 | Citation | 답변의 어느 구절이 어떤 원문을 참조했는지 연결합니다. | [11](lessons/11-citations.md) |
| 가드레일 | Guardrail | 정해 둔 정책에 따라 입력과 출력을 검사합니다. | [20](lessons/20-apply.md) |
| 근거 일치 | Grounding | 제공한 원문으로 답을 뒷받침할 수 있는지 봅니다. | [21](lessons/21-grounding.md) |
| 관련성 | Relevance | 질문에 맞는 답을 했는지 봅니다. | [21](lessons/21-grounding.md) |
| 프롬프트 캐싱 | Prompt caching | 입력 앞부분의 처리 결과를 재사용합니다. | [25](lessons/25-cache.md) |
| 도구 사용 요청 | Tool use | 모델이 앱에 정해진 도구를 실행해 달라고 요청합니다. | [37](lessons/37-tools.md) |
| 도구 결과 | Tool result | 앱이 요청 ID에 맞춰 허용된 조회 결과를 돌려줍니다. | [37](lessons/37-tools.md) |
| 브라우저 세션 | Browser session | 한 작업 동안 서점 화면을 여는 실행 환경입니다. | [Browser 02](../../ai-agents/agentcore-browser/lessons/02-remote-session.md) |

## 기능별 실습 용어

| 용어 | 이 강의에서의 의미 | 글 |
| --- | --- | --- |
| InvokeModel | 모델별 고유 본문을 전달하는 호출 | [03a](lessons/03a-invoke.md) |
| body | SDK가 전송하거나 응답으로 돌려주는 본문 | [03a](lessons/03a-invoke.md) |
| Responses | 입력과 응답을 연결해 대화할 수 있는 인터페이스 | [03b](lessons/03b-compat.md) |
| Messages | 역할별 대화를 전달하는 Anthropic 규격 | [03b](lessons/03b-compat.md) |
| 단기 키 | 기존 IAM 주체의 권한과 세션을 이용하는 임시 키 | [03c](lessons/03c-api-keys.md) |
| 장기 키 | 별도 수명과 권한 관리가 필요한 서비스 전용 자격 증명 | [03c](lessons/03c-api-keys.md) |
| 델타 | 한 번에 추가되는 내용 조각 | [04a](lessons/04a-stream.md) |
| 첫 텍스트 지연 | 전송부터 첫 비어 있지 않은 글자까지 걸린 시간 | [04a](lessons/04a-stream.md) |
| 추론 예산 | 복잡한 문제 해결에 할당하는 처리량 | [04b](lessons/04b-reasoning.md) |
| 지연 | 요청부터 응답까지의 시간 | [04b](lessons/04b-reasoning.md) |
| 변수 | 주문에 따라 채울 자리 | [05a](lessons/05a-prompt-version.md) |
| 버전 | 특정 시점에 고정한 프롬프트 | [05a](lessons/05a-prompt-version.md) |
| 단순 최적화 | 짧은 지시문 한 건을 대상 모델에 맞게 다시 쓰기 | [05b](lessons/05b-optimize.md) |
| 고급 최적화 | 정답과 평가 기준으로 후보를 반복 비교 | [05b](lessons/05b-optimize.md) |
| 외부 소스 | 이번 요청에 직접 붙인 문서 | [06a](lessons/06a-one-document.md) |
| 인용 | 답변 일부와 연결된 원문 | [06a](lessons/06a-one-document.md) |
| 관리형 | 수집과 인덱스 운영을 서비스에 위임하는 구성 | [06b](lessons/06b-kb-choice.md) |
| 고객 관리형 | 팀이 임베딩과 지원 저장소 등 세부 설정을 선택하는 구성 | [06b](lessons/06b-kb-choice.md) |
| 수집 작업 | 원본 변경을 검색 대상에 반영하는 작업 | [07](lessons/07-sync.md) |
| 통계 | 추가·수정·삭제·실패 수를 보여 주는 기록 | [07](lessons/07-sync.md) |
| 분할 크기 | 한 조각에 들어갈 토큰의 목표 범위 | [08](lessons/08-chunking.md) |
| 겹침 | 이웃 조각에서 반복해 보존하는 구간 | [08](lessons/08-chunking.md) |
| 의미 검색 | 임베딩으로 비슷한 내용을 찾는 방법 | [12](lessons/12-hybrid.md) |
| 하이브리드 검색 | 텍스트 일치와 의미 검색을 함께 쓰는 방법 | [12](lessons/12-hybrid.md) |
| 재순위 | 이미 찾은 후보를 질문과 다시 대조하는 작업 | [13](lessons/13-rerank.md) |
| index | 점수를 받은 원래 후보의 위치 | [13](lessons/13-rerank.md) |
| 커넥터 | 원본과 동기화하는 연결 | [14a](lessons/14a-document-acl.md) |
| ACL | 문서마다 열람할 사용자나 그룹을 기록한 목록 | [14a](lessons/14a-document-acl.md) |
| GenAI 인덱스 | Kendra에서 생성형 검색을 지원하는 인덱스 | [14b](lessons/14b-kendra.md) |
| 출처 | 검색한 조각이 속한 원본 위치 | [14b](lessons/14b-kendra.md) |
| GenerateQuery | 자연어 질문을 실행 가능한 쿼리 후보로 변환 | [15](lessons/15-structured.md) |
| 읽기 전용 뷰 | 필요한 행과 열만 노출하는 조회 범위 | [15](lessons/15-structured.md) |
| 엔터티 | 도서나 행사처럼 구별할 수 있는 대상 | [16](lessons/16-graph.md) |
| 관계 | 참여한다 또는 적용한다처럼 대상 사이를 잇는 정보 | [16](lessons/16-graph.md) |
| Retriever | 검색 대상 지식 기반과 그 설명 | [17](lessons/17-agentic.md) |
| 반복 상한 | 검색 계획을 계속 수행할 수 있는 횟수 제한 | [17](lessons/17-agentic.md) |
| ContextCoverage | 필요한 근거를 검색 문맥이 얼마나 포괄하는지 보는 지표 | [18a](lessons/18a-rag-metrics.md) |
| Faithfulness | 생성된 주장이 검색한 문맥으로 뒷받침되는지 보는 지표 | [18a](lessons/18a-rag-metrics.md) |
| 검색 전용 평가 | 가져온 문맥을 심사하는 작업 | [18b](lessons/18b-rag-jobs.md) |
| 검색·생성 평가 | 생성된 답변까지 심사하는 작업 | [18b](lessons/18b-rag-jobs.md) |
| 평가 기준표 | 정답과 감점 조건을 구체적으로 적은 문서 | [19](lessons/19-judge.md) |
| 불일치 | 같은 답을 서로 다르게 판정한 사례 | [19](lessons/19-judge.md) |
| 민감정보 정책 | 개인정보 유형마다 탐지와 처리 방법을 선택하는 설정 | [20a](lessons/20a-guardrail-policy.md) |
| 버전 | 검토를 끝내 실제 요청에 고정한 정책 | [20a](lessons/20a-guardrail-policy.md) |
| 정책 변수 | 문장을 규칙에 연결하기 위한 상품 종류나 경과일 | [22](lessons/22-automated-reasoning.md) |
| Finding | 규칙과 답변의 관계를 보여 주는 개별 판정 | [22](lessons/22-automated-reasoning.md) |
| OU | 계정을 묶는 조직 단위 | [23](lessons/23-org-guardrails.md) |
| 유효 정책 | 대상 계정에 실제 적용되는 조직 정책 | [23](lessons/23-org-guardrails.md) |
| JSONL | 한 줄에 한 요청 객체를 넣는 파일 | [26a](lessons/26a-batch.md) |
| recordId | 입력과 출력을 다시 연결하는 고유 키 | [26a](lessons/26a-batch.md) |
| 비동기 호출 | 작업 식별자를 먼저 받고 나중에 결과를 읽는 방식 | [26b](lessons/26b-async.md) |
| invocationArn | 한 번 제출한 작업의 조회 키 | [26b](lessons/26b-async.md) |
| Standard와 Priority | 기본 처리와 우선 처리 선택지 | [26c](lessons/26c-tiers.md) |
| Flex와 Reserved | 여유 있는 작업용 등급과 별도 예약 용량 | [26c](lessons/26c-tiers.md) |
| 모델 단위 | 모델별로 정해지는 처리 용량 단위 | [27a](lessons/27a-throughput.md) |
| 온디맨드 | 실제 사용량에 맞춰 쓰는 추론 방식 | [27a](lessons/27a-throughput.md) |
| 요청 모드 | 클라이언트가 지정한 지연 설정 | [27b](lessons/27b-latency.md) |
| 적용 모드 | 실제 응답에서 확인한 처리 설정 | [27b](lessons/27b-latency.md) |
| 애플리케이션 추론 프로필 | 특정 업무에 연결할 추론 리소스 | [28a](lessons/28a-profile.md) |
| 비용 배분 태그 | 청구 내역에서 비용을 묶어 볼 표식 | [28a](lessons/28a-profile.md) |
| Project | 한 AWS 계정 안에서 업무를 구분하는 관리 단위 | [28b](lessons/28b-projects.md) |
| 프로젝트 식별자 | 요청에 어떤 업무 설정을 적용할지 지정하는 값 | [28b](lessons/28b-projects.md) |
| 별칭 | 앱이 고정해 호출하는 이름 | [29a](lessons/29a-litellm.md) |
| 공급자 경로 | LiteLLM이 요청을 전송할 백엔드와 모델 | [29a](lessons/29a-litellm.md) |
| 라우터 | 요청을 평가해 같은 계열의 지원 모델 중 하나를 선택 | [29b](lessons/29b-prompt-routing.md) |
| 대체 모델 | 구성한 라우팅 기준에 따른 기본 선택 대상 | [29b](lessons/29b-prompt-routing.md) |
| Bedrock Gateway | 모델 접근과 지출을 관리하는 진입점 | [29c](lessons/29c-smart-routing.md) |
| Shadow mode | 기존 처리 경로를 유지하며 라우터의 선택을 관찰하는 방식 | [29c](lessons/29c-smart-routing.md) |
| 인터페이스 엔드포인트 | VPC 내부의 사설 네트워크 인터페이스 | [30a](lessons/30a-privatelink.md) |
| 사설 DNS | 서비스 이름을 해당 인터페이스 주소로 해석하는 설정 | [30a](lessons/30a-privatelink.md) |
| 보존 모드 | 리전과 업무 설정에 따라 모델 데이터 처리 조건을 정하는 값 | [30b](lessons/30b-retention.md) |
| 호출 로깅 | 별도 설정으로 입력과 출력을 기록하는 기능 | [30b](lessons/30b-retention.md) |
| 콘텐츠 블록 | 한 메시지 안에서 문서와 질문을 구별하는 단위 | [31a](lessons/31a-multimodal.md) |
| 교차 검산 | 추출값과 원장 계산식을 따로 대조하는 과정 | [31a](lessons/31a-multimodal.md) |
| Blueprint | 추출할 항목의 이름과 자료형을 정한 규격 | [31b](lessons/31b-automation.md) |
| 프로젝트 | 표준 처리와 사용자 지정 출력 설정을 묶는 단위 | [31b](lessons/31b-automation.md) |
| 임베딩 | 문장 의미를 수치 배열로 표현한 값 | [32](lessons/32-embeddings.md) |
| 코사인 유사도 | 두 벡터의 방향이 얼마나 비슷한지 비교한 값 | [32](lessons/32-embeddings.md) |
| 지도 미세 조정 | 입력과 바람직한 출력 쌍으로 학습 | [33](lessons/33-tuning.md) |
| 강화 미세 조정 | 생성 결과를 채점한 보상으로 학습 | [33](lessons/33-tuning.md) |
| 교사 모델 | 학습용 응답을 생성하는 모델 | [34](lessons/34-distill.md) |
| 학생 모델 | 생성한 예시로 맞춤화하는 더 작은 모델 | [34](lessons/34-distill.md) |
| 모델 아티팩트 | 가중치와 설정, 토크나이저 등 실행에 필요한 파일 | [35a](lessons/35a-import.md) |
| 가져오기 작업 | 지원 형식의 모델을 Bedrock 리소스로 등록하는 절차 | [35a](lessons/35a-import.md) |
| 구독 | 판매자의 모델 사용 조건에 동의하는 단계 | [35b](lessons/35b-marketplace.md) |
| 엔드포인트 | SageMaker AI가 모델을 호스팅하는 호출 대상 | [35b](lessons/35b-marketplace.md) |
| Harness | 모델 호출과 도구 실행을 반복하는 관리형 실행 루프 | [36a](lessons/36a-harness-runtime.md) |
| Runtime | 직접 만든 에이전트 코드를 세션별로 실행하는 환경 | [36a](lessons/36a-harness-runtime.md) |
| 노드 | 입력을 받아 한 단계를 처리하는 요소 | [36b](lessons/36b-flows.md) |
| 조건 연결 | 계산한 값에 따라 실행할 다음 단계를 선택하는 연결 | [36b](lessons/36b-flows.md) |
| 작업 그룹 | 에이전트가 실행할 API나 함수를 묶은 단위 | [36c](lessons/36c-classic.md) |
| 별칭 | 앱이 특정 배포 버전을 호출할 때 사용하는 이름 | [36c](lessons/36c-classic.md) |
| 에이전트 정의 | 모델과 지침, 도구와 실행 역할을 묶어 버전으로 관리한 설정 | [36d](lessons/36d-managed-agents.md) |
| 세션 | 환경을 지정해 작업을 이어 가는 실행 단위 | [36d](lessons/36d-managed-agents.md) |
| Registry | 조직에서 에이전트와 도구를 등록하고 찾는 카탈로그 | [37a](lessons/37a-registry.md) |
| 레코드 | 소유자와 연결 정보를 검토할 수 있는 등록 단위 | [37a](lessons/37a-registry.md) |
| Gateway | 서로 다른 도구를 공통 주소로 연결하는 창구 | [37b](lessons/37b-gateway.md) |
| Target | 요청이 도착할 Lambda 함수나 기존 API 등 실제 대상 | [37b](lessons/37b-gateway.md) |
| Identity | 사용자와 워크로드의 신원 및 외부 서비스 자격을 관리 | [37c](lessons/37c-identity-policy.md) |
| Policy | Gateway를 지나는 동작에 허용 조건을 적용 | [37c](lessons/37c-identity-policy.md) |
| 이벤트 | 특정 사용자와 세션에서 오간 한 차례의 기록 | [46](lessons/46-memory.md) |
| 장기 기억 | 전략에 따라 대화에서 추출해 다음 세션에 검색할 정보 | [46](lessons/46-memory.md) |
| Web Search | 지원 모델이 필요할 때 쓰는 관리형 웹 검색 도구 | [47a](lessons/47a-web-search.md) |
| URL 인용 | 응답 구절을 웹 원문과 연결하는 정보 | [47a](lessons/47a-web-search.md) |
| 양방향 스트림 | 입력을 보내는 동안 출력도 동시에 받는 연결 | [47b](lessons/47b-speech.md) |
| 재생 대기열 | 도착했지만 아직 들려주지 않은 음성 조각 | [47b](lessons/47b-speech.md) |
| 세션 | 파일과 코드 실행 상태를 함께 쓰는 격리 환경 | [48](lessons/48-code-interpreter.md) |
| 실행 결과 | 출력 스트림에서 읽는 계산값과 오류 정보 | [48](lessons/48-code-interpreter.md) |
| Payment Manager | 결제 연결과 자격 증명을 관리하는 단위 | [49](lessons/49-payments.md) |
| 결제 세션 | 한 결제 흐름에서 상태를 확인할 기준 | [49](lessons/49-payments.md) |
| Trace | 하나의 요청에 연결된 실행 기록 전체 | [50a](lessons/50a-observability.md) |
| Span | 시작과 종료 시각이 있는 개별 작업 | [50a](lessons/50a-observability.md) |
| Evaluator | 응답이나 실행 경로를 채점하는 기준 | [50b](lessons/50b-evaluations.md) |
| Recommendation | 실패 기록에서 도출한 지침이나 도구 설명의 수정안 | [50b](lessons/50b-evaluations.md) |
