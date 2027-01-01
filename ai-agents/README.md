# AI 에이전트 · 앱과 도구 연결하기

[전체 학습 지도](../STUDY_GUIDE.md) · [AI 전체 지도](../ai-models/ai-overview.md)

“서울에서 오늘 상품 다섯 개를 받을 수 있나요?” 챗봇이 이 질문에 답하려면 어느 창고에 물을지 정하고, 재고를 조회하고, 조회와 예약의 권한을 구분해야 합니다.

## 지금 하려는 일부터 시작하기

[AI 시스템 핵심 15선](ai-engineering/ai-systems-15.md)에서 [MCP로 재고 도구 호출하기](ai-engineering/ai-systems-15.md#ai02)와 [A2A로 창고 에이전트에 작업 맡기기](ai-engineering/ai-systems-15.md#ai05)를 비교하세요.

Use [15 AI systems concepts](ai-engineering/ai-systems-15.md) to compare [calling an inventory tool with MCP](ai-engineering/ai-systems-15.md#ai02) and [delegating work to a warehouse agent with A2A](ai-engineering/ai-systems-15.md#ai05).

주문 API가 없고 화면에서만 정보를 볼 수 있다면 [AgentCore Browser 8강](agentcore-browser/README.md)으로 시작하세요. [가상 서점](agentcore-browser/labs/bookshop.html)에서 주문 번호를 바꿔 보고, [Live View와 승인](agentcore-browser/lessons/05-live-view.md)에서 금액이 달라졌을 때의 처리를 확인합니다.

코드를 고치는 에이전트를 만들려면 [LLM Agent Engineering 12강](llm-agent-engineering/README.md)에서 시작하세요. [배송비 버그](llm-agent-engineering/lessons/01-first-fix.md)를 재현하고, 비교식 한 줄을 바꾼 뒤 이전에 되던 주문까지 검사합니다.

[서점 챗봇으로 배우는 RAG](rag/README.md)에서 문서 세 줄로 [첫 검색기](rag/lessons/03-python.md)를 만들고, [답변이 틀린 이유](rag/README.md#debug)를 단계별로 찾아보세요.

한 사례로 검색과 도구 실행을 함께 배우려면 [AI 엔지니어링 실습 9강](ai-engineering/README.md)을 읽어 보세요. [AI Engineering from Scratch 학습 지도](ai-engineering/roadmap.md)와 [원문 542편의 한국어 목차](ai-engineering/catalog.md)도 함께 볼 수 있습니다.

| 하려는 일 | 먼저 열 문서 | 확인할 결과 |
| --- | --- | --- |
| 앱에서 도구를 한 번 불러 보기 | [MCP 첫 호출](mcp/lessons/00-overview-first-call.md) | 도구 목록을 받은 뒤 `widget-a`의 수량 7을 확인합니다. |
| 팀의 MCP 서버를 게이트웨이에 연결하기 | [백엔드 온보딩 초안](mcp-gateway-registry/backend-onboarding.md) · [신청·검증 양식](mcp-gateway-registry/onboarding-checklist.md) | 지정한 그룹만 재고를 조회하고 예약 요청은 거부됩니다. |
| 한 주소에서 여러 창고를 구별하기 | [가상 서버 실습](mcp-gateway-registry/lessons/00-virtual-tools.md) | 서울과 부산의 도구 이름이 같아도 별칭으로 창고를 선택합니다. |
| 조회 뒤 예약이 중복되는 문제 다루기 | [도구 권한과 장애 복구 프로젝트](../capstones/mcp-tool-boundary-recovery.md) | 요청을 재시도했을 때 실제 예약 건수를 대조합니다. |

## 과정과 준비물

| 과정 | 학습 범위 | 준비물 |
| --- | --- | --- |
| [MCP](mcp/README.md) | [입문 1강과 기본 7강](mcp/learning-path.md) · 심화 14모듈, 28주 | [Python 3.10 이상, Bash, curl, jq](mcp/environment.md) |
| [AgentCore Browser](agentcore-browser/README.md) | [주문 조회](agentcore-browser/lessons/01-first-lookup.md)부터 [반품 초안 검증](agentcore-browser/lessons/08-return-draft.md)까지 8강 · [Bedrock 전체 지도](../managed-cloud/bedrock/README.md) | [로컬 Playwright, AWS 연결은 유료 선택](agentcore-browser/environment.md) |
| [MCP Gateway & Registry](mcp-gateway-registry/README.md) | 로컬 실습 1강, 약 15분 · 별도 온보딩 안내 | 실습은 Python 3.9 이상, 실제 등록은 테스트 환경과 권한 필요 |
| [온톨로지](ontology/README.md) | [고객·주문·상품의 관계](ontology/learning-path.md) · 8강, 약 20시간 | [Python, Fuseki 실습은 Docker](ontology/labs/README.md) |
| [서점 챗봇으로 배우는 RAG](rag/README.md) | [첫 질문](rag/lessons/01-first.md)부터 [검색과 인용 검증](rag/lessons/60-finale.md)까지 60편 | Python 3.9 이상, 기본 예제는 API 호출 없음 |
| [RAG 평가](rag-evaluation/README.md) | [반품 규정과 답변 비교](rag-evaluation/lessons/00-retrieval-and-answer.md) → [규정 버전 선택](rag-evaluation/lessons/01-metadata.md) · 2강 | Python 3.9 이상, 모델 호출 없음 |
| [AI 엔지니어링 실습](ai-engineering/README.md) | [반품 요청 검증](ai-engineering/lessons/01-structured-output.md)부터 [영수증 금액 검산](ai-engineering/lessons/09-receipt.md)까지 9강 | Python 3.9 이상과 SQLite |
| [LLM Agent Engineering](llm-agent-engineering/README.md) | 코드 검색과 수정, [로컬 LLM 연결](llm-agent-engineering/lessons/07-local-llm.md), [검토](llm-agent-engineering/lessons/08-review.md), [평가](llm-agent-engineering/lessons/09-evaluation.md), [STT로 질문 받아쓰기](llm-agent-engineering/lessons/11-stt.md#실습-설명과-실행-결과) → [TTS로 답변 듣기](llm-agent-engineering/lessons/12-tts.md#실습-설명과-실행-결과) 등 12강 | Python 3.10 이상, 선택 실습에 vLLM 또는 음성 모델 |

## 다른 카테고리와의 연결

- 고객과 주문의 관계를 저장하려면 [Neo4j](../databases/neo4j/README.md)에서 속성 그래프를 살펴보세요.
- 백엔드 접속 키를 보관하고 교체하는 방법은 [비밀 관리](../secrets-management/README.md)에서 다룹니다.
- 도구 호출이 느리거나 실패하면 [관측](../observability/README.md)에서 요청 기록을 읽는 법을 확인하세요.
- 모델이 답변을 생성하는 과정은 [AI 모델 원리](../ai-models/README.md)에서 다룹니다.
