# Amazon Bedrock · 서점 상담으로 배우는 50개 주제

[매니지드 클라우드 운영](../README.md) · [AWS 20강](../aws/lessons/20-bedrock-sagemaker.md) · [기능별 목록](reference.md) · [AgentCore Browser 집중 연재](../../ai-agents/agentcore-browser/README.md)

“행사 도서는 며칠 안에 반품해야 하나요?” 질문 하나에 세 가지 정보가 필요합니다. **어떤 주문인지** 서점 화면에서 확인하고, **어떤 규정을 적용할지** 문서에서 찾고, **어디까지 처리할지** 승인 기록으로 판단합니다.

| 지금 하고 싶은 일 | 시작할 글 | 확인할 결과 |
| --- | --- | --- |
| API가 없는 화면에서 주문 확인 | [AgentCore Browser 8강](../../ai-agents/agentcore-browser/README.md) · [바로 조작하기](../../ai-agents/agentcore-browser/labs/bookshop.html) | 16,000원을 승인한 뒤 금액을 바꾸면 저장이 잠긴다. |
| 주문 당시의 규정 선택 | [RAG 10편](../../ai-agents/rag-evaluation/lessons/01-metadata.md) | 행사 도서 2판을 선택하면 3일이 남는다. |
| 모델에 질문하고 비용 계산 | [AWS 20강](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md) | 입력·출력 토큰과 중단 사유가 보인다. |
| 안내 문장의 근거 검토 | [RAG 04편](../../ai-agents/rag-evaluation/lessons/00-retrieval-and-answer.md) | 기한이 맞아도 인용 문서가 틀릴 수 있다. |

## 학습 순서

아래 50개는 학습 주제입니다. **본문**은 바로 읽을 수 있는 강의, **연결**은 개념이나 일부 절차를 먼저 익힐 기존 글, **계획**은 앞으로 다룰 주제입니다. 번호는 전체 지도에서의 위치입니다. 38~45번은 독립 연재 01~08강으로 바로 시작할 수 있습니다. [기능별 목록](reference.md)에서 각 주제의 AWS 문서를 찾을 수 있습니다.

### 1부 · 모델 호출과 프롬프트

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 01 | 어떤 모델과 리전으로 주문을 요약할까? | 모델 ID·추론 프로필·권한 | 본문 · [AWS 20-1](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md) |
| 02 | 한 번의 답변은 몇 토큰일까? | Converse 응답·비용·중단 사유 | 본문 · [AWS 20-2](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md) |
| 03 | 같은 질문을 다른 SDK로 보내면 무엇이 달라질까? | InvokeModel과 호환 API의 요청 비교 | 계획 |
| 04 | 첫 문장이 도착할 때까지 얼마나 걸릴까? | 스트리밍과 추론 강도별 응답 시간 | 연결 · [RAG 52편](../../ai-agents/rag/lessons/52-trace.md) |
| 05 | 반품 기한을 항상 같은 필드로 받을 수 있을까? | JSON Schema와 지시문 버전별 검증 | 연결 · [RAG 16편](../../ai-agents/rag/lessons/16-dataset.md) |

### 2부 · Knowledge Bases와 검색

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 06 | 첨부한 약관 한 장에서 답을 찾을까, 지식 기반을 만들까? | 단건 문서와 관리형·고객 관리형 구성 비교 | 계획 |
| 07 | 규정 개정은 언제부터 검색에 보일까? | S3 동기화 전후의 문서 ID | 연결 · [RAG 48편](../../ai-agents/rag/lessons/48-updates.md) |
| 08 | 예외 조항이 잘린 이유는 무엇일까? | 문서 분할과 저장소 선택 | 연결 · [RAG 08편](../../ai-agents/ai-engineering/lessons/03-chunking.md) |
| 09 | 행사 도서 규정 2판만 남길 수 있을까? | 주문 버전과 검색 필터 | 연결 · [RAG 10편](../../ai-agents/rag-evaluation/lessons/01-metadata.md) |
| 10 | 정답 문서가 후보에 들어왔을까? | Retrieve로 검색 결과 추적 | 연결 · [RAG 04편](../../ai-agents/rag-evaluation/lessons/00-retrieval-and-answer.md) |
| 11 | 3일이라는 답이 인용한 문장은 무엇일까? | RetrieveAndGenerate의 출처 대조 | 연결 · [RAG 30편](../../ai-agents/rag/lessons/30-citations.md) |
| 12 | 코드와 한국어 표현을 동시에 찾으려면? | 벡터와 키워드 결합 | 연결 · [RAG 15편](../../ai-agents/rag/lessons/15-rrf.md) |
| 13 | 정답 후보가 왜 뒤에 있을까? | 재순위 전후 비교 | 연결 · [RAG 23편](../../ai-agents/ai-engineering/lessons/04-reranking.md) |
| 14 | 직원 전용 안내가 고객에게도 검색될까? | 커넥터·문서 접근 권한·Kendra | 연결 · [RAG 46편](../../ai-agents/rag/lessons/46-access.md) |
| 15 | 구매일을 알아야 적용할 수 있는 규정이라면? | 정형 데이터 검색과 SQL 검산 | 연결 · [RAG 36편](../../ai-agents/rag/lessons/36-sql.md) |
| 16 | 상품과 행사 규정의 관계는 어떻게 찾을까? | Neptune Analytics 그래프 검색 | 연결 · [RAG 38편](../../ai-agents/rag/lessons/38-graph.md) |
| 17 | 질문을 여러 번 나눠 검색해야 할까? | Agentic Retrieval의 반복과 종료 판단 | 연결 · [RAG 45편](../../ai-agents/rag/lessons/45-agent.md) |

### 3부 · 평가와 안전성

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 18 | 검색과 생성 중 어디서 틀렸을까? | 검색 전용과 검색·생성 평가 | 연결 · [RAG 04편](../../ai-agents/rag-evaluation/lessons/00-retrieval-and-answer.md) |
| 19 | 사람과 심사 모델의 평가가 다르면? | 모델 비교와 채점 불일치 | 연결 · [RAG 20편](../../ai-agents/rag/lessons/20-judge.md) |
| 20 | 고객 메모를 모델에 그대로 보내도 될까? | Guardrails 입력·출력 필터 | 연결 · [RAG 47편](../../ai-agents/rag/lessons/47-injection.md) |
| 21 | 근거가 있는 답변도 잘못될 수 있을까? | 근거 일치와 최신 규정 구분 | 연결 · [RAG 10편](../../ai-agents/rag-evaluation/lessons/01-metadata.md) |
| 22 | 영문 반품 조건 사이에 모순이 있을까? | Automated Reasoning 논리 규칙 검사 | 계획 |
| 23 | 여러 계정에 동일한 보호 규칙을 적용하려면? | 조직 단위 보호 정책 | 계획 |

### 4부 · 비용과 운영

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 24 | 어떤 값을 로그로 남겨야 할까? | 호출 원문과 집계 지표 | 본문 · [AWS 20-3](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md) |
| 25 | 같은 규정집을 매번 보내면 얼마일까? | 사전 토큰 계산과 입력 캐싱 | 연결 · [RAG 53편](../../ai-agents/rag/lessons/53-cost.md) |
| 26 | 야간 요약과 실시간 상담을 어떻게 나눌까? | 배치 추론·비동기 호출·서비스 등급 | 계획 |
| 27 | 요청이 몰릴 때 몇 건까지 처리할까? | 할당량과 처리량 확보, 지연 최적화 | 연결 · [AWS 20강](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md) |
| 28 | 같은 모델 비용을 팀별로 나눌 수 있을까? | 애플리케이션 추론 프로필과 Projects | 계획 |
| 29 | 모델을 바꾸는 기준은 무엇일까? | 프록시·요청별 라우팅과 지출 관리 | 연결 · [AWS 20-4](../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md) |
| 30 | 내부망에서 호출하면 어떤 정보가 남을까? | PrivateLink와 보존 정책 | 계획 |

### 5부 · 데이터 처리와 모델 맞춤화

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 31 | 영수증 결제액을 읽고 검산하려면? | 멀티모달 입력과 Data Automation | 연결 · [RAG 59편](../../ai-agents/rag/lessons/59-receipt.md) |
| 32 | 한국어 검색에 어떤 임베딩이 적합할까? | 임베딩 호출과 검색 평가 | 연결 · [RAG 14편](../../ai-agents/rag/lessons/14-model.md) |
| 33 | 모범 답변과 보상 중 무엇으로 학습할까? | 지도·강화 미세 조정 | 계획 |
| 34 | 작은 모델로 바꿔도 답이 유지될까? | 증류 전후 품질과 비용 | 계획 |
| 35 | 학습한 모델을 어디서 실행할까? | 직접 가져오기와 Marketplace 배포 | 계획 |

### 6부 · 에이전트와 AgentCore Browser

| 순서 | 질문 | 확인할 내용 | 읽을 자료 |
| --- | --- | --- | --- |
| 36 | 미리 정한 순서와 에이전트 실행은 어떻게 다를까? | Flows·Harness·Runtime, 기존 Agents Classic의 이전 선택지 | 계획 |
| 37 | 도구는 누구의 권한으로 실행할까? | 도구 호출·Gateway·Identity·Policy·Registry | 계획 |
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
| 46 | 지난 상담에서 무엇을 기억해야 할까? | Memory와 브라우저 상태의 수명 비교 | 연결 · [Browser 04강](../../ai-agents/agentcore-browser/lessons/04-isolation.md) |
| 47 | 음성으로 묻고 공개 정보와 사내 규정을 함께 확인하려면? | 음성 스트림·웹 검색·사내 출처 분리 | 계획 |
| 48 | 반품 금액을 어떻게 재계산할까? | Code Interpreter로 모의 주문 검산 | 연결 · [RAG 59편](../../ai-agents/rag/lessons/59-receipt.md) |
| 49 | 도구 이용료를 누가 승인해야 할까? | Payments의 권한과 결제 승인 설계 | 계획 |
| 50 | 오류를 재현한 뒤 배포 여부를 어떻게 정할까? | 관측·평가·개선과 재발 검사 | 연결 · [Browser 08강](../../ai-agents/agentcore-browser/lessons/08-return-draft.md) |

[AWS 공식 개요](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html) · [AgentCore 제품 구성](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html) · [Browser 첫 실습](../../ai-agents/agentcore-browser/lessons/01-first-lookup.md)
