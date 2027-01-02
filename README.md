# Engineering Foundations Lab

운영체제, 데이터베이스, 네트워크, AI의 동작 원리를 예제로 살펴봅니다.

Explore systems, databases, networks and AI through worked examples.

[해설 읽기 / Read](foundations/catalog.md#routes) · [실습 고르기 / Practice](foundations/catalog.md#practice) · [프로젝트 / Projects](foundations/catalog.md#projects)

[ChatGPT Skydive와 실습하기](foundations/preparation.md#skydive) · [가상 서점에서 첫 전화 받아 보기](managed-cloud/connect/lessons/01-call.md)

<a id="이제-무엇이-궁금한가요"></a>

## 주제별 첫 강의

<div class="start-links" markdown="1">

- **운영체제** [Ubuntu와 Linux는 어떻게 다를까요?](foundations/posix-linux/lessons/00-interfaces.md)
- **데이터 분석** [주문 내역에서 도시별 매출을 어떻게 구할까요?](databases/duckdb/lessons/00-overview-first-query.md)
- **접근 권한** [같은 앱에서 왜 내가 쓴 메모만 보일까요?](platforms/supabase/lessons/00-overview-first-request.md)
- **오류 추적** [결제 오류는 어디에 기록될까요?](observability/sentry/lessons/00-overview-first-event.md)
- **네트워크** [주소를 입력하면 서버에 어떻게 연결될까요?](service-network/basics/00-request-path.md)
- **AI 연동** [챗봇은 최신 재고를 어떻게 확인할까요?](ai-agents/mcp/lessons/00-overview-first-call.md)
- **면접 준비** [같은 숫자가 두 번 나와도 Two Sum을 풀 수 있을까요?](job-interview/coding-test/posts/01-two-sum.md)

</div>

[전체 학습 지도](STUDY_GUIDE.md)

## 새로 올라온 글

- [Linux 시니어 면접 40문제 / Senior Linux interviews](job-interview/systems/linux/README.md) · [CPU 부하 / CPU load](job-interview/systems/posts/09-cpu.md) · [컨테이너 한도 / Container limits](job-interview/systems/posts/15-container.md)

- [심화 시스템 디자인 70강 / Advanced System Design](job-interview/system-design/advanced/README.md) · [장애 실험 15개 / Labs](job-interview/system-design/advanced/studio.html) · [시니어 면접 10세트 / Cases](job-interview/system-design/advanced/studio.html#case-1)

- [가상 서점 장애 진단 8편 / Eight bookstore incidents](job-interview/systems/README.md) · [간헐적인 502 / Intermittent 502s](job-interview/systems/posts/01-gateway.md) · [실습과 검증 / Labs and results](job-interview/systems/labs/validation.md)

- [서점으로 배우는 시스템 디자인 30강 / System Design](job-interview/system-design/course/README.md) · [회선 용량 계산 / Bandwidth](job-interview/system-design/course/studio.html#lab-3) · [파드 장애 실습 / Zone failure](job-interview/system-design/course/studio.html#lab-6)

- [AI 시스템 핵심 15선 / 15 AI systems concepts](ai-agents/ai-engineering/ai-systems-15.md) · [추천 학습 순서 / Reading order](ai-agents/ai-engineering/ai-systems-15.md#route) · [무료 서점 실습 / Free bookstore exercises](ai-agents/ai-engineering/ai-systems-15.md#practice)

- [주문 네 건의 평균 / Averaging four orders](databases/mysql/learning-path.md#read) · [오류 0건의 함정 / When zero errors mislead](platform-engineering/gitops/README.md#read) · [서점 통합 과제 / Bookstore rollout](capstones/developer-platform.md)

- [플랫폼 엔지니어링 실습 21편](platform-engineering/README.md) · [CPU가 남아도 대기하는 파드](platform-engineering/kubernetes/lessons/01-placement.md) · [GitOps 배포 중단 기준](platform-engineering/gitops/lessons/03-gate.md) · [Go로 만드는 조정 루프](platform-engineering/go/lessons/03-reconcile.md) · [시스템 설계 면접 20문제](job-interview/system-design/README.md)

- [Amazon Connect 입문 4강](managed-cloud/connect/README.md) · [가상 서점에서 전화 걸기](managed-cloud/connect/labs/bookshop.html) · [상담원이 있는데 왜 채팅이 안 올까요?](managed-cloud/connect/lessons/02-routing.md)

- [LLM Agent Engineering 12강](ai-agents/llm-agent-engineering/README.md) · [무료 배송 버그 고치기](ai-agents/llm-agent-engineering/lessons/01-first-fix.md) → [로컬 LLM 연결하기](ai-agents/llm-agent-engineering/lessons/07-local-llm.md) → [코딩 에이전트 직접 만들기](ai-agents/llm-agent-engineering/lessons/10-capstone.md) → [STT로 질문 받아쓰기](ai-agents/llm-agent-engineering/lessons/11-stt.md#실습-설명과-실행-결과) → [TTS로 답변 듣기](ai-agents/llm-agent-engineering/lessons/12-tts.md#실습-설명과-실행-결과)

- [서점 챗봇으로 배우는 RAG 60편](ai-agents/rag/README.md) · [첫 질문과 근거](ai-agents/rag/lessons/01-first.md) · [Python으로 첫 RAG](ai-agents/rag/lessons/03-python.md) · [검색은 맞는데 답이 틀릴 때](ai-agents/rag/README.md#debug)

- [LeetCode Top 100 Liked](job-interview/coding-test/leetcode-top-100/README.md) · 17개 유형별 Python 풀이와 반례 · [첫 문제 풀기](job-interview/coding-test/leetcode-top-100/01-hash/001-two-sum.md)

- AWS Samples로 배우는 주문 처리 · [마지막 한 권](managed-cloud/aws-reliability/lessons/29-stock.md) → [결제 거절과 재고 복구](managed-cloud/aws-reliability/lessons/30-saga.md) → [배송 수량 검증](managed-cloud/aws-reliability/lessons/31-contract.md) → [배포 전 큐 설정 검사](managed-cloud/aws-reliability/lessons/32-cdk.md)
- AI로 반품 안내하기 · [주문에 맞는 규정 검색](ai-agents/rag-evaluation/lessons/01-metadata.md) · [영수증 금액 검산](ai-agents/ai-engineering/lessons/09-receipt.md)
- [Amazon Bedrock 학습 지도](managed-cloud/bedrock/README.md) · [75개 기능 목록](managed-cloud/bedrock/reference.md) · [서점 상담 실습 8강](managed-cloud/bedrock/README.md#practice) · [AgentCore Browser 8강](ai-agents/agentcore-browser/README.md) · [가상 서점에서 주문 조회하기](ai-agents/agentcore-browser/labs/bookshop.html) · [AgentCore 실전 9강](managed-cloud/bedrock/README.md#agentcore)
- [AWS Nitro Enclaves 12강](managed-cloud/nitro-enclaves/README.md) · [처음 보는 용어](managed-cloud/nitro-enclaves/glossary.md) · [EKS와 파드 격리](managed-cloud/nitro-enclaves/lessons/07-eks-node.md) · [Bedrock에 전달할 값](managed-cloud/nitro-enclaves/lessons/11-bedrock.md)
- [같은 주문 두 건이 왜 다른 분에 집계될까요?](data-processing/flink/lessons/00-windows.md) · [Apache Flink와 시간 창](data-processing/flink/README.md)

- [Job Interview](job-interview/README.md) · [코딩 테스트 12주 과정](job-interview/coding-test/cording-test/CURRICULUM.md) · [기존 풀이 17개](job-interview/coding-test/archive.md) · [부서별 급여 상위 3명](job-interview/sql-test/posts/01-top-three.md)
- [JSON 형식은 맞는데 왜 반품 접수가 거절될까요?](ai-agents/ai-engineering/lessons/01-structured-output.md) · [AI 엔지니어링 실습 9강](ai-agents/ai-engineering/README.md) · [AI Engineering from Scratch 20단계](ai-agents/ai-engineering/roadmap.md)
- [이름이 같은 재고 조회 도구 두 개를 어떻게 구별할까요?](ai-agents/mcp-gateway-registry/lessons/00-virtual-tools.md) · [MCP Gateway & Registry 실습](ai-agents/mcp-gateway-registry/README.md) · [GitHub 원본](https://github.com/agentic-community/mcp-gateway-registry)
- [재고 조회를 4배 빠르게 해도 주문은 왜 그대로일까요?](observability/distributed-performance/lessons/00-orders.md) · [분산 시스템 성능 분석 16강](observability/distributed-performance/README.md) · [Docker 주문 실습](observability/distributed-performance/labs/stack.md)
- [캐시 적중률은 99%인데 DB 조회는 왜 100번과 1번일까요?](managed-cloud/aws-reliability/lessons/23-cache.md) · [AWS 운영 심화 10강](managed-cloud/aws-reliability/README.md)
- [반품 규정을 찾았는데 챗봇은 왜 기한을 틀릴까요?](ai-agents/rag-evaluation/lessons/00-retrieval-and-answer.md) · [RAG 평가 실습](ai-agents/rag-evaluation/README.md)
- [주문은 세 건인데 왜 답이 늦을까요?](observability/linux-monitoring/lessons/00-first-request.md) · [Linux 모니터링 실습](observability/linux-monitoring/README.md#실습-준비)
- [파일 검사가 20배 빨라지면 백업도 그만큼 빨라질까요?](foundations/acceleration/lessons/09-accelerators.md) · [하드웨어 가속](foundations/acceleration/README.md)
- [영수증을 세 번 저장했는데 왜 한 장도 못 열까요?](distributed-storage/ceph/lessons/00-why-ceph.md) · [Ceph 전체 13강](distributed-storage/ceph/learning-path.md) · [프로세스 교체 실습](distributed-storage/ceph/lessons/12-daemons.md)
- [회사 계정으로 로그인하면 앱은 무엇을 받을까요?](identity/okta/lessons/00-overview-first-token.md) · Okta
- [여러 컴퓨터가 나눠 센 단어 수를 어디서 합칠까요?](data-processing/hadoop/lessons/00-overview-first-job.md) · Hadoop
- [날짜는 세 개인데 왜 파일은 열두 개일까요?](data-processing/spark/lessons/08-tables-writes.md) · [Spark 입문](data-processing/spark/lessons/00-overview-first-job.md)

<a id="실습-환경과-compose-위치"></a>

## 실습 준비

예제를 따라 하려면 [실습 환경과 비용](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/)을 확인한 뒤 [실습 파일을 내려받으세요](foundations/preparation.md#강의에-나온-파일은-어디에-있나요).
