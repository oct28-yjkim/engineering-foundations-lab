# 전체 학습 지도

<a id="학습-가이드"></a>

[해설 읽기 / Read](foundations/catalog.md#routes) · [실습 고르기 / Practice](foundations/catalog.md#practice) · [프로젝트 / Projects](foundations/catalog.md#projects)

<div id="study-map" markdown="1">

![전체 학습 지도. 가운데 시계탑은 운영체제, 북서쪽 항구는 데이터, 북동쪽 천문대는 AI입니다. 서쪽 성곽은 접근 관리, 동쪽 다리는 서버와 네트워크, 남서쪽 등대는 관측과 제품 분석, 남동쪽 학교는 면접 준비입니다.](scripts/site/study-map.webp)

</div>

<small>이 학습 지도는 마틴 클레프만의 《데이터 중심 애플리케이션 설계》에 실린 <a href="https://martin.kleppmann.com/2017/03/15/map-distributed-data-systems.html">장별 지도</a>에서 영감을 받았습니다. 이 프로젝트의 학습 과정에 맞춰 생성형 AI로 지형과 삽화를 새로 만들었습니다.</small>

표에서 **질문**을 누르면 첫 글이, **과정 이름**을 누르면 읽는 순서가 열립니다. 제목이나 기술 이름으로 찾으려면 [학습자료 목록](foundations/catalog.md)을 이용하세요.

강의의 LAB에서 **ChatGPT Skydive와 한 단계씩 실습하기**를 펼치면 바꿔 볼 조건과 결과를 확인할 곳이 나옵니다. [처음 사용하는 방법](foundations/preparation.md#skydive)을 먼저 읽어 보세요.

## 카테고리 지도

### 관심 있는 주제 고르기

- **[운영체제](#운영체제)** · POSIX·Linux / NUMA / 하드웨어 가속
- **[데이터를 저장하고 분석하기](#데이터를-저장하고-분석하기)** · 데이터베이스 / 분산 스토리지 / 이벤트 스트리밍 / 검색 / 데이터 처리·Lakehouse
- **[로그인과 접근 권한 이해하기](#로그인과-접근-권한-이해하기)** · 앱 백엔드 플랫폼 / ID·접근 관리 / 비밀 관리
- **[오류와 사용자 행동 살펴보기](#오류와-사용자-행동-살펴보기)** · 관측 / 제품 분석
- **[서버와 네트워크 이해하기](#서버와-네트워크-이해하기)** · 서비스 네트워킹 / 프로비저닝 / 매니지드 클라우드 운영
- **[AI를 배우고 앱에 연결하기](#ai를-배우고-앱에-연결하기)** · AI 모델 원리 / MLOps / AI 추론 / AI 에이전트
- **[면접 준비](#job-interview)** · 코딩 / SQL / 시스템 설계 / 기술 면접 / 복기
- **[플랫폼 엔지니어링](#플랫폼-엔지니어링)** · Kubernetes / GitOps / 셀프서비스 / SRE / Go

### [운영체제](foundations/operating-systems/README.md)

셸에서 명령을 실행한 뒤 파일이 어디서 읽히는지 확인합니다. 이어서 CPU와 메모리의 위치를 바꾸고, 직접 만든 운영체제에서 가속 기능을 적용하기 전과 후의 성능을 비교합니다.

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [POSIX·Linux](foundations/posix-linux/README.md) | [Ubuntu 버전이 같으면 실행 중인 커널도 같을까요?](foundations/posix-linux/lessons/00-interfaces.md) | Ubuntu 24.04, 8주 |
| [NUMA](foundations/numa/README.md) | [일할 CPU를 정하면 메모리도 그 옆에 놓일까요?](foundations/numa/lessons/00-topology.md) | CPU 고정부터 시작, 4주 |
| [하드웨어 가속](foundations/acceleration/README.md) | [배치를 맞춰도 늦는 백업을 어느 서버에서 다시 시험할까요?](foundations/acceleration/lessons/00-hardware.md) | Ubuntu VM 또는 [기록 분석](foundations/acceleration/labs/validation.md), 12주 |

## 데이터를 저장하고 분석하기

쉼표로 값을 구분한 CSV 파일 하나에서 시작한다면 DuckDB가 편합니다. 여러 사람이 같은 주문을 동시에 고친다면 PostgreSQL이나 MySQL이 어떻게 처리하는지 보세요. 파일이 커져 한 대에서 처리하기 어려워졌을 때 Spark와 Hadoop을 살펴봐도 충분합니다.

### [데이터베이스](databases/README.md)

[객체와 분산 운영 비교 실습](databases/shared/db-practice/README.md) · 주문 한 건으로 저장 위치, 복제 지연, 장애 전환과 복구를 대조합니다.

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [DuckDB](databases/duckdb/learning-path.md) | [주문 파일에서 도시별 매출을 구하려면 어떻게 할까요?](databases/duckdb/lessons/00-overview-first-query.md) | 터미널과 DuckDB, 서버 불필요 |
| [PostgreSQL](databases/postgresql/learning-path.md) | [한국으로 배송할 주문을 찾느라 몇 줄을 읽었을까요?](databases/postgresql/lessons/00-overview-first-query.md) | Docker Compose |
| [MySQL](databases/mysql/learning-path.md) | [금액이 비어 있는 주문과 0원인 주문은 평균에 어떻게 들어갈까요?](databases/mysql/lessons/00-overview-first-query.md) | Docker Compose |
| [ClickHouse](databases/clickhouse/learning-path.md) | [집계하는 항목을 바꾸면 읽어야 하는 데이터도 달라질까요?](databases/clickhouse/lessons/00-overview-first-query.md) | SQL과 Docker Compose |
| [Neo4j](databases/neo4j/learning-path.md) | [친구의 친구를 찾을 때 사람 사이의 관계를 어떻게 저장할까요?](databases/neo4j/lessons/00-overview-first-graph.md) | Docker |
| [DB 내부 구조](databases/db-internals/learning-path.md)<br>CMU 15-445 | [가수와 앨범을 다른 표에 적고 다시 연결하려면요?](databases/db-internals/lessons/01-relational-sql.md) | SQL 기초와 Python |
| [OLAP 내부 구조](databases/olap-internals/learning-path.md)<br>CMU 15-721 | [분석 프로그램을 바꾸면 판매 기록도 모두 옮겨야 할까요?](databases/olap-internals/lessons/00-overview.md) | DB 기초, DuckDB와 Docker |

### [분산 스토리지](distributed-storage/README.md)

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [Ceph](distributed-storage/ceph/learning-path.md) | [영수증을 세 번 저장했는데 왜 한 장도 못 열까요?](distributed-storage/ceph/lessons/00-why-ceph.md) | 브라우저와 Python · [실제 데몬 교체는 Docker](distributed-storage/ceph/labs/process.md) · 다중 호스트는 별도 가상 머신 |

### [이벤트 스트리밍](streaming/README.md)

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [NATS](streaming/nats/learning-path.md) | [두 번 보냈는데 왜 한 번만 도착했을까요?](streaming/nats/lessons/00-overview-first-message.md) | 로컬 서버와 Python |
| [Apache Kafka](streaming/kafka/learning-path.md) | [배송 프로그램이 잠시 멈추면 어디부터 다시 읽을까요?](streaming/kafka/lessons/00-overview-first-message.md) | Docker Compose |

### [검색](search/README.md)

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [OpenSearch](search/opensearch/learning-path.md) | [책 제목을 소문자로 검색해도 대문자까지 찾아줄까요?](search/opensearch/lessons/00-overview-first-search.md) | Docker Compose |
| [Qdrant](search/qdrant/learning-path.md) | [비슷한 문서를 우리 팀 자료 안에서만 찾으면 순위가 어떻게 바뀔까요?](search/qdrant/lessons/00-overview-first-search.md) | Docker Compose, 예제 벡터 제공 |

### [데이터 처리·Lakehouse](data-processing/README.md)

이미 Spark를 써 봤다면 [Hadoop에서 Spark 돌리기](data-processing/hadoop/lessons/06-spark-on-yarn.md)와 [Spark가 쓴 파일 수 확인하기](data-processing/spark/lessons/08-tables-writes.md)를 이어 읽어 보세요.

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [Apache Spark](data-processing/spark/learning-path.md) | [주문 여섯 줄을 고객별로 묶으면 몇 줄이 될까요?](data-processing/spark/lessons/00-overview-first-job.md) | Python과 Java |
| [Apache Flink](data-processing/flink/README.md) | [같은 주문 두 건이 왜 다른 분에 집계될까요?](data-processing/flink/lessons/00-windows.md) | Python, Flink SQL은 Docker 선택 실습 |
| [Apache Hadoop](data-processing/hadoop/learning-path.md) | [여러 컴퓨터가 센 단어 수는 어디서 합쳐질까요?](data-processing/hadoop/lessons/00-overview-first-job.md) | Docker Compose, 여유 메모리 약 6GB |
| [Databricks](data-processing/databricks/learning-path.md) | [한 표가 여러 파일에 나뉘면 어떤 파일을 읽어야 할까요?](data-processing/databricks/lessons/00-overview-first-table.md) | Spark 기초, 로컬 실습 가능 |

## 로그인과 접근 권한 이해하기

쇼핑몰에 로그인하면 본인 이름이 뜹니다. 그다음 주문 목록을 열었을 때 다른 사람의 주문이 보이지 않게 하는 일도 남아 있습니다. 로그인 과정이 궁금하면 Okta를, 데이터에 접근하는 규칙이 궁금하면 Supabase를 열어 보세요.

### [앱 백엔드 플랫폼](platforms/README.md)

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [Supabase](platforms/supabase/learning-path.md) | [같은 주소에서 왜 내가 쓴 메모만 보일까요?](platforms/supabase/lessons/00-overview-first-request.md) | SQL 기초와 Docker Compose |

### [ID·접근 관리](identity/README.md)

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [Okta](identity/okta/learning-path.md) | [회사 계정으로 로그인했을 때 앱은 무엇을 받았을까요?](identity/okta/lessons/00-overview-first-token.md) | Docker와 Python, 로컬 Keycloak |
| [워크로드 신원과 접근 회수](identity/workload-identity/README.md) | [같은 저장소에서 시작한 배포인데 왜 역할을 받지 못할까요?](identity/workload-identity/lessons/01-claims.md) | Python 3.9 이상 |

### [비밀 관리](secrets-management/README.md)

두 제품은 첫 강의가 같습니다. 하나를 골라 끝까지 해 본 뒤 같은 명령을 다른 제품에서 비교하세요.

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [OpenBao](secrets-management/openbao/README.md) | [앱 설정에 비밀번호를 쓰지 않고 어떻게 가져올까요?](secrets-management/shared/lessons/00-overview-first-secret.md) | Docker, Vault와 공통 실습 |
| [Vault](secrets-management/vault/README.md) | [앱이 필요한 값만 금고에서 꺼내게 하려면요?](secrets-management/shared/lessons/00-overview-first-secret.md) | Docker, OpenBao와 공통 실습 |

## 오류와 사용자 행동 살펴보기

결제 창을 열고도 주문을 마치지 않은 사람이 늘었습니다. 결제 화면에서 오류가 났는지 보려면 Sentry를, 사람들이 어느 단계에서 나갔는지 보려면 Amplitude를 살펴봅니다. 두 기록에서 같은 시간을 비교하면 다음에 확인할 곳을 좁힐 수 있습니다.

### [관측](observability/README.md)

서버 한 대의 응답 시간은 Linux 모니터링에서 잽니다. 주문 한 건이 여러 서비스 중 어디서 늦어졌는지는 분산 시스템 성능 분석에서 추적합니다. 여러 서버의 기록을 모으려면 온프레미스 모니터링을, 커널에서 기다린 시간을 보려면 eBPF를 고르세요. 앱에서 발생한 오류를 찾을 때는 Sentry부터 시작합니다.

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [Linux 모니터링](observability/linux-monitoring/README.md) | [주문은 세 건인데 왜 답이 늦을까요?](observability/linux-monitoring/lessons/00-first-request.md) | Linux 또는 WSL2, Bash와 Python 3 |
| [분산 시스템 성능 분석](observability/distributed-performance/README.md) | [재고 조회를 4배 빠르게 해도 주문은 왜 그대로일까요?](observability/distributed-performance/lessons/00-orders.md) | Linux 또는 WSL2, Python 3.10 이상, Docker Compose 선택 |
| [온프레미스 모니터링](observability/onprem-monitoring/README.md) | [그래프가 끊겼을 때 서버와 수집기 중 어디를 먼저 볼까요?](observability/onprem-monitoring/lessons/00-overview.md) | Docker Compose |
| [eBPF](observability/ebpf/environment.md) | [어느 프로그램이 갑자기 파일을 많이 열었을까요?](observability/ebpf/lessons/00-overview.md) | 지원되는 Linux와 권한 |
| [Sentry](observability/sentry/learning-path.md) | [오류 번호를 받았는데 왜 화면에 기록이 없을까요?](observability/sentry/lessons/00-overview-first-event.md) | Node.js, 로컬에서 시작 |

### [제품 분석](product-analytics/README.md)

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [Amplitude](product-analytics/amplitude/learning-path.md) | [구매 과정은 세 단계인데 전송 기록은 왜 한 건일까요?](product-analytics/amplitude/lessons/00-overview-first-event.md) | 로컬 예제와 웹 SDK |

## 서버와 네트워크 이해하기

화면은 뜨지만 주문 조회가 느리다면 [Linux 한 대에서 응답 시간 재기](observability/linux-monitoring/lessons/00-first-request.md)부터 시작하세요. CPU, 메모리, 디스크, 네트워크 중 어디를 더 살펴볼지 판단하는 연습입니다.

요청은 도착하는데 파일을 보낼 때만 느려진다면 [CPU와 메모리 배치](foundations/numa/README.md)를 확인하고 [전송을 마치는 데 든 CPU 시간](foundations/acceleration/lessons/04-nic.md)을 비교해 보세요. 커널이 어느 순간에 기다렸는지 보고 싶다면 [eBPF](observability/ebpf/README.md)로 이어집니다.

주소를 입력해도 화면이 뜨지 않는다면 서버를 더 만들기 전에 [요청 한 번의 여행](service-network/basics/00-request-path.md)을 읽어 보세요. 이름을 찾는 데서 멈췄는지, 서버가 답을 보냈는지부터 구분합니다. 클라우드 실습은 [공통 00강](managed-cloud/shared/lessons/00-overview.md)을 읽고 한 곳만 고르세요. 예산 알림을 설정해도 요금이 자동으로 멈추지는 않습니다.

### [서비스 네트워킹](service-network/README.md)

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [Envoy](service-network/envoy/README.md) | [같은 답을 받아도 요청이 프록시를 거쳤는지 알 수 있을까요?](service-network/envoy/lessons/01-static-proxy.md) | Docker |
| [Cilium Gateway API](service-network/cilium-gateway/README.md) | [안에서는 열리는 앱이 밖에서 열리지 않는 이유는 뭘까요?](service-network/cilium-gateway/lessons/01-gateway-api-first-route.md) | Envoy 기초와 로컬 쿠버네티스 |
| [Istio](service-network/istio/README.md) | [설정을 바꿨는데 왜 실행 중인 앱은 그대로일까요?](service-network/istio/lessons/01-sidecar-traffic.md) | 쿠버네티스 기초 |

### [프로비저닝](provisioning/README.md)

서버와 네트워크처럼 앱을 띄우는 데 필요한 자원을 준비하는 일을 프로비저닝이라고 부릅니다.

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [Terraform](provisioning/terraform/learning-path.md) | [같은 설정을 두 번 적용하면 서버도 두 대가 될까요?](provisioning/terraform/lessons/01-language-values.md) | 터미널과 Terraform |
| [Terragrunt](provisioning/terragrunt/learning-path.md) | [개발용과 운영용 설정이 거의 같으면 어디까지 함께 쓸까요?](provisioning/terragrunt/lessons/01-evaluation-composition.md) | Terraform 기초 |
| [OpenStack](provisioning/openstack/learning-path.md) | [가상 컴퓨터가 켜졌는데도 접속이 안 되는 이유는 뭘까요?](provisioning/openstack/lessons/00-overview-first-vm.md) | 별도 가상 머신과 Linux |

### [매니지드 클라우드 운영](managed-cloud/README.md)

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [AWS](managed-cloud/aws/environment.md) | [연습용 계정에서 비용이 늘면 어떻게 알 수 있을까요?](managed-cloud/aws/lessons/00-account-guardrails.md) | AWS 계정, 과금 가능 |
| [AWS 운영 심화](managed-cloud/aws-reliability/README.md) | [캐시 적중률은 99%인데 DB 조회는 왜 100번과 1번일까요?](managed-cloud/aws-reliability/lessons/23-cache.md) | 로컬 Python과 SQLite, AWS 계정 없이 0원 |
| [Amazon Bedrock](managed-cloud/bedrock/README.md) | [JSON 형식은 맞는데 왜 7일로 안내했을까요?](managed-cloud/bedrock/lessons/05-schema.md) | 7개 분야 · 입문 8강과 기능별 실습 57편 · Python 3.10 이상 |
| [Amazon Connect](managed-cloud/connect/README.md) | [반품 1번을 누르면 어디로 갈까요?](managed-cloud/connect/lessons/01-call.md) | 4강 · 브라우저만으로 실습 가능 · AWS 계정 없이 0원 |
| [AWS Nitro Enclaves](managed-cloud/nitro-enclaves/README.md) | [관리자가 고객 메모를 볼 수 있는 순간은 언제일까요?](managed-cloud/nitro-enclaves/lessons/01-boundary.md) | 12강 · 로컬 Python 3.10 이상 · EC2·KMS·EKS는 유료 선택 |
| [GCP](managed-cloud/gcp/environment.md) | [연습용 자원과 비용을 어떤 프로젝트에 모을까요?](managed-cloud/gcp/lessons/00-project-guardrails.md) | GCP 계정, 과금 가능 |
| [GCP 운영 심화](managed-cloud/gcp-reliability/README.md) | [배포할 때만 주문 조회가 한 번 실패하는 이유는 무엇일까요?](managed-cloud/gcp-reliability/lessons/08-rollout.md) | 로컬 Python, 계정 없이 0원 |
| [Azure](managed-cloud/azure/environment.md) | [실습이 끝나면 어떤 자원을 함께 지워야 할까요?](managed-cloud/azure/lessons/00-subscription-guardrails.md) | Azure 구독, 과금 가능 |

## AI를 배우고 앱에 연결하기

[소프트웨어 엔지니어가 꿰뚫어야 할 AI 시스템 핵심 15선](ai-agents/ai-engineering/ai-systems-15.md)에서 검색, 모델 평가, 에이전트, 서비스 확장을 차례로 살펴보세요. [추천 순서](ai-agents/ai-engineering/ai-systems-15.md#route)는 언어 모델이 답을 만드는 원리부터 시작합니다.

[15 AI systems concepts for software engineers](ai-agents/ai-engineering/ai-systems-15.md) covers retrieval, model evaluation, agents and scaling. The [suggested reading order](ai-agents/ai-engineering/ai-systems-15.md#route) starts with how a language model generates an answer.

챗봇에 재고 조회 기능을 붙이는 일이 목표라면 맨 아래 MCP부터 읽어도 됩니다. 모델이 답을 만드는 원리가 궁금하면 [수학 진단](ai-models/math/diagnostic.md)에서 막히는 부분만 먼저 보충하고, 머신러닝(ML)과 딥러닝(DL)을 거쳐 언어 모델(LLM)로 넘어가세요. [AI 전체 지도](ai-models/ai-overview.md)에는 학습과 서비스 운영을 이어 보는 방법도 있습니다.

### [AI 모델 원리](ai-models/README.md)

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [수학 기초](ai-models/math/learning-path.md) | [정답과 오답 개수로 퀴즈 점수를 어떻게 계산할까요?](ai-models/math/lessons/01-vectors-matrices.md) | 종이와 연필, 검산은 Python |
| [ML 논문 실험](ai-models/ml-paper-lab/learning-path.md) | [스팸을 하나도 못 잡았는데 정확도가 95%일 수 있을까요?](ai-models/ml-paper-lab/lessons/00-overview.md) | 기초 수학과 Python |
| [DL 논문 실험](ai-models/dl-paper-lab/learning-path.md) | [같은 계산을 두 번 했더니 기울기가 왜 두 배가 됐을까요?](ai-models/dl-paper-lab/lessons/01-backprop-optimization.md) | 머신러닝 기초 |
| [트랜스포머와 LLM](ai-models/cme295/learning-path.md)<br>Stanford CME295 | [비슷한 영어 단어를 모델은 어떤 조각으로 읽을까요?](ai-models/cme295/lessons/01-transformers.md) | 행렬과 확률 기초 |
| [LLM 논문 실험](ai-models/llm-paper-lab/learning-path.md) | [문장의 뒷부분을 미리 보지 않고 다음 단어를 예측하려면요?](ai-models/llm-paper-lab/lessons/01-transformers-scaling.md) | 딥러닝 기초 |
| [LLM 직접 구현](ai-models/cs336/learning-path.md)<br>Stanford CS336 | [문장을 직접 쪼개 작은 언어 모델을 만들려면요?](ai-models/cs336/lessons/01-overview-tokenization.md) | Python과 PyTorch |
| [트랜스포머 강연](ai-models/cs25/learning-path.md)<br>Stanford CS25 | [없는 버튼을 누른 일과 길을 돌아간 일을 같은 실수로 셀까요?](ai-models/cs25/lessons/01-overview-of-transformers.md) | 트랜스포머 기초 |

### [MLOps](ai-mlops/README.md)

MLOps는 학습한 모델을 서비스에 연결하고, 같은 조건으로 다시 학습하고, 결과를 점검하는 일입니다.

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [ML 시스템 설계](ai-mlops/ml-systems/README.md) | [열두 문제 중 열한 개를 맞힌 모델을 바로 배포해도 될까요?](ai-mlops/ml-systems/learning-path.md) | 머신러닝 기초와 Python |
| [DL 시스템](ai-mlops/dl-systems/learning-path.md)<br>CMU 10-414 | [학습 도구는 각 숫자를 얼마나 바꿀지 어떻게 계산할까요?](ai-mlops/dl-systems/lessons/00-overview.md) | 딥러닝 기초와 NumPy |
| [Kubeflow](ai-mlops/kubeflow/README.md) | [작업 공간을 껐다가 다시 켜면 어제 만든 파일이 남아 있을까요?](ai-mlops/kubeflow/learning-path.md) | 로컬 쿠버네티스 환경 선택 |
| [GPT-2 × Kubeflow](ai-mlops/kubeflow/llm/README.md) | [내 PC에서 돌린 학습을 같은 설정으로 다시 실행하려면요?](ai-mlops/kubeflow/llm/learning-path.md) | Kubeflow 기본 실습과 딥러닝 |
| [GPU 용량 계획](ai-mlops/gpu-capacity-planning/README.md) | [모델을 올리기 전에 필요한 GPU 메모리를 계산할 수 있을까요?](ai-mlops/gpu-capacity-planning/lessons/00-overview.md) | Python, 계산에 GPU 불필요 |
| [분산 학습 인프라](ai-mlops/distributed-training/README.md) | [네 대가 나눠 학습하면 네 배로 빨라질까요?](ai-mlops/distributed-training/lessons/00-overview.md) | Docker, 클라우드 확장 시 과금 가능 |

### [AI 추론](ai-inference/README.md)

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [LiteLLM](ai-inference/litellm/learning-path.md) | [앱에서 쓰는 이름을 바꾸지 않고 모델을 교체하려면요?](ai-inference/litellm/lessons/00-overview-first-request.md) | Docker, 모의 응답으로 시작 |
| [효율적 AI](ai-inference/efficient-ai/learning-path.md)<br>MIT 6.5940 | [여러 질문을 한꺼번에 받으면 내 답변도 빨라질까요?](ai-inference/efficient-ai/lessons/00-overview-metrics.md) | 딥러닝 기초와 PyTorch, CPU 가능 |
| [GPT-2 구현 → 추론 → 배포](ai-inference/vllm/gpt2/README.md) | [모델을 다른 형식으로 저장해도 같은 답을 낼까요?](ai-inference/vllm/gpt2/learning-path.md) | 딥러닝 기초, CPU는 G02부터 |
| [vLLM](ai-inference/vllm/README.md) | [내가 띄운 모델이 첫 문장을 돌려줄 때까지 무엇이 필요할까요?](ai-inference/vllm/learning-path.md) | NVIDIA GPU와 Docker |
| [공용 AI 플랫폼 운영](ai-inference/ai-platform/README.md) | [가장 싼 모델이 살아 있는데 왜 요청을 보류할까요?](ai-inference/ai-platform/lessons/01-fallback.md) | Python 3.9 이상 |
| [llm-d](ai-inference/llm-d/README.md) | [질문 스무 건은 서버 두 대에 열 건씩 나뉠까요?](ai-inference/llm-d/learning-path.md) | 쿠버네티스, 모의 서버로 시작 |
| [GPU 관측](ai-inference/gpu-observability/README.md) | [응답이 느려진 순간 GPU는 무슨 일을 했을까요?](ai-inference/gpu-observability/learning-path.md) | 작동하는 모델 서버와 GPU |
| [클라우드 GPU 서빙](ai-inference/cloud-gpu-serving/README.md) | [모델 서버를 한 시간 더 켜 두면 비용이 얼마나 늘까요?](ai-inference/cloud-gpu-serving/lessons/00-overview.md) | 로컬 계산 가능, AWS 실습 유료 |

### [AI 에이전트](ai-agents/README.md)

[AI Engineering from Scratch 20단계 학습 지도](ai-agents/ai-engineering/roadmap.md)와 [원문 542편의 한국어 목차](ai-agents/ai-engineering/catalog.md)에서 필요한 주제를 찾을 수 있습니다. 직접 실행하려면 아래 AI 엔지니어링 실습부터 시작하세요.

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [MCP](ai-agents/mcp/learning-path.md) | [챗봇이 쓸 수 있는 재고 조회 도구는 어떻게 찾을까요?](ai-agents/mcp/lessons/00-overview-first-call.md) | Python, 모델 없이 시작 |
| [AgentCore Browser](ai-agents/agentcore-browser/README.md) | [주문 조회 버튼을 누르면 어디에서 브라우저가 열릴까요?](ai-agents/agentcore-browser/lessons/01-first-lookup.md) | 8강 · 브라우저로 체험, Python 3.10 이상과 Playwright로 자동화, AWS는 유료 선택 |
| [MCP Gateway & Registry](ai-agents/mcp-gateway-registry/README.md) | [이름이 같은 재고 조회 도구 두 개를 어떻게 구별할까요?](ai-agents/mcp-gateway-registry/lessons/00-virtual-tools.md) | Python 3.9 이상으로 로컬 실습 · [백엔드 온보딩 초안](ai-agents/mcp-gateway-registry/backend-onboarding.md) |
| [온톨로지](ai-agents/ontology/learning-path.md) | [같은 주문 번호가 두 줄이면 주문도 두 건일까요?](ai-agents/ontology/lessons/00-overview-first-graph.md) | Python, 일부 실습에 Docker |
| [서점 챗봇으로 배우는 RAG](ai-agents/rag/README.md) | [챗봇은 우리 서점의 반품 규정을 어떻게 알까요?](ai-agents/rag/lessons/01-first.md) | 60편 · Python 3.9 이상, 로컬 모델 연결은 선택 |
| [RAG 평가](ai-agents/rag-evaluation/README.md) | [반품 규정을 찾았는데 챗봇은 왜 기한을 틀릴까요?](ai-agents/rag-evaluation/lessons/00-retrieval-and-answer.md) | 2강 · Python, 모델과 API 없이 실행 |
| [AI 엔지니어링 실습](ai-agents/ai-engineering/README.md) | [JSON 형식은 맞는데 왜 반품 접수가 거절될까요?](ai-agents/ai-engineering/lessons/01-structured-output.md) | 9강 · Python과 SQLite, 모델 호출 없이 실행 |
| [LLM Agent Engineering](ai-agents/llm-agent-engineering/README.md) | [3만 원인데 왜 배송비가 붙을까요?](ai-agents/llm-agent-engineering/lessons/01-first-fix.md) | 코딩 에이전트와 STT·TTS 12강 · Python 3.10 이상, 모델 실행 선택 |

## 면접 준비

### [Job Interview](job-interview/README.md)

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [Coding Test](job-interview/coding-test/README.md) | [같은 숫자가 두 번 나와도 Two Sum을 풀 수 있을까요?](job-interview/coding-test/posts/01-two-sum.md) | Python 3 · [LeetCode 100문제 풀이](job-interview/coding-test/leetcode-top-100/README.md) · 12주 과정 |
| [SQL Test](job-interview/sql-test/README.md) | [부서별 급여 3위가 두 명이면 몇 명을 뽑을까요?](job-interview/sql-test/posts/01-top-three.md) | SQLite |
| [System Design](job-interview/system-design/README.md) | [주문 알림을 재시도하면 같은 문자가 두 번 갈까요?](job-interview/system-design/posts/01-notifications.md) | 종이와 펜 |
| [기술 면접](job-interview/technical/README.md) | [인덱스가 있는데도 왜 전체 행을 읽을까요?](job-interview/technical/posts/01-index.md) | SQLite |
| [가상 서점 장애 진단](job-interview/systems/README.md) | [주문 조회가 가끔 502를 반환하는 이유는?](job-interview/systems/posts/01-gateway.md) | 브라우저 / Browser · Linux, Python 3, Docker Compose 선택 / Optional |
| [실전 면접 복기](job-interview/review/README.md) | [틀린 풀이를 다음 면접에서 어떻게 고칠까요?](job-interview/review/posts/01-counterexample.md) | 예시와 복기 양식 |

## 서비스 배포와 운영 자동화

### [플랫폼 엔지니어링](platform-engineering/README.md)

가상 서점의 신규 서비스 신청부터 배포, 장애 대응까지 이어서 실습합니다. [접근 회수](identity/workload-identity/README.md), [공용 AI 운영](ai-inference/ai-platform/README.md), [설계 면접](job-interview/system-design/README.md)도 함께 볼 수 있습니다.

| 과정 | 처음 풀어 볼 질문 | 실습 준비 |
| --- | --- | --- |
| [Kubernetes 운영 심화](platform-engineering/kubernetes/README.md) | [CPU가 1,800m 남았는데 800m 파드는 왜 대기할까요?](platform-engineering/kubernetes/lessons/01-placement.md) | Python 3.9 이상 |
| [GitOps와 지속적 배포](platform-engineering/gitops/README.md) | [같은 v2 태그를 달았는데 왜 운영 배포가 멈췄을까요?](platform-engineering/gitops/lessons/01-promotion.md) | Python 3.9 이상 |
| [개발자 셀프서비스](platform-engineering/self-service/README.md) | [서비스 신청서에 노드 종류까지 물어봐야 할까요?](platform-engineering/self-service/lessons/01-template.md) | Python 3.9 이상 |
| [서비스 신뢰성 엔지니어링](platform-engineering/sre/README.md) | [한 시간 오류율이 높아도 지금 당직자를 깨워야 할까요?](platform-engineering/sre/lessons/01-burn.md) | Python 3.9 이상 |
| [Go 인프라 프로그래밍](platform-engineering/go/README.md) | [서버를 두 대에서 세 대로 바꿀 때 CLI는 무엇을 보여 줄까요?](platform-engineering/go/lessons/01-plan.md) | Go 1.22 이상 |

<a id="실습-뒤에-할-일"></a>
<a id="운영-지도"></a>
<a id="통합-연구"></a>

## 실습 자료

[실습 파일 받기](foundations/preparation.md#강의에-나온-파일은-어디에-있나요) · [실습 환경과 비용](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/) · [장애 진단](operations/README.md) · [실전 프로젝트](capstones/README.md) · [실습 자료 더 보기](REFERENCE.md)

실습 결과를 글로 정리할 때는 [기술 글쓰기](foundations/README.md)에서 실제 측정값을 해석하고 다음 질문으로 잇는 예를 볼 수 있습니다.
