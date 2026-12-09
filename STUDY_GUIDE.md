# 전체 학습 지도 — 여기부터 순서대로

이 문서는 **코스를 고른 뒤 설명을 읽고, 실행하고, 결과를 확인하며 다음 단계로 이동하는 입구**입니다. 모든 제품을 차례로 설치할 필요는 없습니다. 아래에서 목적에 맞는 코스 하나를 고르고 그 코스의 학습 순서를 끝까지 따릅니다.

## 카테고리 지도

코스는 학습하는 시스템 계층에 따라 아래 카테고리로 나뉩니다. 각 카테고리 README에 코스 표·권장 순서·다른 카테고리와의 연결이 있고, 코스 README 첫 줄의 경로(전체 지도 › 카테고리 › 코스)로 언제든 돌아올 수 있습니다.

| 카테고리 | 다루는 계층 | 코스 |
| --- | --- | --- |
| [공통 기초](foundations/README.md) | 모든 영역의 선수 기초·실험 방법·LAB 규격·보고서 양식 | — |
| [데이터베이스](databases/README.md) | 저장·트랜잭션·실행 엔진·복구 | PostgreSQL · ClickHouse · MySQL · DuckDB · Neo4j · DB 내부 구조(CMU 15-445) · OLAP 내부 구조(CMU 15-721) |
| [이벤트 스트리밍](streaming/README.md) | 로그·전달·재처리·복제 | Kafka · NATS |
| [검색](search/README.md) | 인덱스·relevance·벡터/하이브리드 검색 | OpenSearch · Qdrant |
| [데이터 처리·Lakehouse](data-processing/README.md) | 분산 저장·실행 엔진과 관리형 데이터 플랫폼 | Hadoop · Spark · Databricks |
| [앱 백엔드 플랫폼](platforms/README.md) | 인증·권한·API·Realtime·Storage | Supabase |
| [관측](observability/README.md) | 오류·trace·리눅스 커널·GPU 지표 관측, 자체 데이터센터의 지표·로그·트레이스·알림 | Sentry · eBPF · 온프레미스 모니터링 · GPU 관측 |
| [제품 분석](product-analytics/README.md) | 행동 이벤트·사용자 식별·전환·유지 분석 | Amplitude |
| [비밀 관리](secrets-management/README.md) | 비밀 수명·workload 인증·암호 서비스(CNCF Key Management) | OpenBao · Vault |
| [ID·접근 관리](identity/README.md) | 사용자 명부·SSO·MFA·OIDC/SAML·API 접근 범위·계정 프로비저닝(SCIM) | Okta |
| [프로비저닝](provisioning/README.md) | IaC·state·사설 클라우드(CNCF Provisioning) | Terraform · Terragrunt · OpenStack |
| [매니지드 클라우드 운영](managed-cloud/README.md) | 퍼블릭 클라우드 관리형 서비스 운영: IAM·네트워크·관리형 K8s·DB·관측·비용·장애 | AWS · GCP · Azure |
| [서비스 네트워킹](service-network/README.md) | 프록시·Gateway API·서비스 메시 | Envoy · Cilium Gateway API · Istio |
| [AI 모델 원리](ai-models/README.md) | 수학 기초·ML→DL→LLM 논문 실험 ([AI 전체 지도](ai-models/ai-overview.md)) | 수학 기초 · ML·DL·LLM 논문 실험 |
| [MLOps](ai-mlops/README.md) | ML 시스템 설계·학습 파이프라인·GPU 용량·분산 학습·DL 프레임워크 내부 | ML 시스템 · Kubeflow · GPU 용량 계획 · 분산 학습 · DL 시스템(CMU 10-414) |
| [AI 추론](ai-inference/README.md) | 모델 서빙·GPU 관측 (CNCF Inference) | vLLM · llm-d · LiteLLM · 클라우드 GPU 서빙 · GPU 관측 |
| [AI 에이전트](ai-agents/README.md) | 앱·도구 연동 프로토콜과 권한 경계 | MCP · 온톨로지 |
| [운영 지도](operations/README.md) | 제품별 관측·진단·복구 시작점 | 24개 제품·도구 |
| [통합 연구](capstones/README.md) | 여러 코스를 묶는 선택 8주 연구 | 캡스톤 9개 |

## 문서를 읽는 규칙

1. **학습 순서**에서 도구의 역할·선수 조건·기능 지도를 읽습니다.
2. **환경 문서**에서 OS/셸·버전·자원을 준비합니다. 명령의 작업 디렉터리를 먼저 확인합니다.
3. 해당 단계의 **개념 설명**을 읽고, 작은 입력의 예상 결과를 적습니다.
4. 연결된 **LAB**을 한 구역씩 실행하고 예상값·실제값·로그/지표를 비교합니다. 오류가 나면 다음 명령을 계속 실행하지 말고 해당 운영/진단 절로 이동합니다.
5. **제약과 실패/회복**을 확인한 뒤 다음 설명으로 이동합니다. 강의 상단과 하단의 이전/다음 링크를 사용합니다.
6. 기본 실습이 끝나면 심화 모듈, 소스 추적, 평가 순서로 이어갑니다. 읽기 완료와 실행 완료를 따로 기록합니다.

`curriculum.md`는 전체 기간·모듈 계획이고 `learning-path.md`는 오늘 무엇을 읽고 실행할지 정하는 순서입니다. 처음부터 모든 강의를 읽은 뒤 실습하는 방식보다 **한 설명 → 연결된 실습 → 결과 해석**을 반복합니다.

## 제공 수준을 읽는 법

| 표시 | 따라가는 방법 | 완료로 인정할 증거 |
| --- | --- | --- |
| 제공 코드 | 저장소의 script/SQL/app을 안내된 환경에서 실행 | 실제 출력과 독립 기대값의 일치 |
| 수동 절차 | 문서의 명령·화면 조작을 순서대로 수행 | 본인 환경의 로그·결과·관측값 |
| 직접 구현 | 강의의 입력·출력·실패 조건에 맞춰 실험/앱을 작성 | 코드와 정상·실패·회복 증거 |
| 별도 환경 | GPU·클라우드 계정·다중 노드 등 조건을 준비 | 해당 환경의 지문과 실제 실행 결과 |
| 제공 모형 / 수기 | 작은 식·상태 전이·oracle를 계산 | 손계산/코드 동치와 모형의 한계 |

**제품이 지원하는 기능, 교재가 설명하는 기능, 저장소가 실행 코드를 제공하는 기능, 작성자가 실제 실행한 범위는 서로 다릅니다.** 각 코스의 기능 표와 검증 기록을 함께 읽습니다. 기본 수료에 필요한 정상 기능·관측·두 사건의 회복 기준은 [공통 LAB 규격](foundations/lab-contract.md)에 있습니다. 심화의 직접 구현 과제까지 전부 완성된 자동 실습이라는 뜻은 아닙니다.

## 목적별 권장 연결

| 목표 | 순서 | 이유 |
| --- | --- | --- |
| 서비스 네트워킹 | [공통 기초 → Envoy → Cilium Gateway API → Istio → 비교](service-network/learning-path.md) | 요청 처리부터 Kubernetes 진입·서비스 신원·mesh 정책으로 확장 |
| DB와 데이터 흐름 | 공통 기초 → PostgreSQL 또는 MySQL → Kafka 또는 NATS → ClickHouse → 통합 연구 | 저장·트랜잭션 다음 전달·재처리와 분석을 연결 |
| 검색 | SQL/데이터 모델 기초 → OpenSearch 또는 Qdrant → 품질/복구 연구 | 정확한 결과 집합을 정한 뒤 ranking·ANN·운영 확장 |
| 프로비저닝 | Terraform → Terragrunt, 가상화 플랫폼은 OpenStack 별도 경로 | 한 state의 변경부터 여러 unit·서비스 운영으로 확장 |
| 매니지드 클라우드 운영 | [업무 기반 학습 경로](managed-cloud/learning-path.md)(운영 리소스 기준) 또는 [공통 강의](managed-cloud/shared/README.md) 00 → 클라우드 하나(AWS·GCP·Azure) LAB 00~07 → 다른 클라우드 같은 번호 LAB, AWS는 업무 시나리오 08~13·많이 쓰는 서비스 14~22 | 같은 개념 축으로 IAM·네트워크·K8s·DB·관측·비용·장애를 운영하고 3사 차이를 비교 |
| 앱 플랫폼·관측 | Supabase → Sentry, 행동 분석은 Amplitude 병행 | 인증/데이터 경계와 오류/행동 관측을 연결 |
| 리눅스 성능 관측 | [eBPF](observability/ebpf/README.md): bpftrace → BCC 도구 → 시나리오 → Prometheus | 앱 로그·`top`이 못 보는 프로세스·파일·네트워크·디스크·CPU 대기를 커널에서 직접 측정 |
| 온프레미스 모니터링 | [온프레미스 모니터링](observability/onprem-monitoring/README.md): 서버·스위치·BMC 지표 → 서비스 디스커버리 → 로그·트레이스 → 알림·HA → Zabbix 비교 → 장애 훈련, 이후 eBPF로 커널 수준 원인 분석 | 클라우드 관리형 모니터링이 없는 데이터센터에서 수집·저장·알림을 직접 구성하고 감지 시간을 잰다 |
| Lakehouse | Spark → Databricks → Lakehouse 연구 | 실행 엔진 이해 후 관리형 권한·배포·비용으로 확장 |
| 비밀 관리 | Vault·OpenBao 통합 강의 00~08 → 제품 비교·전환 | 같은 API로 배우고 제품/edition 지원 차이를 따로 확인 |
| ID·접근 관리 | [Okta](identity/okta/learning-path.md): 명부 → OIDC → SAML → 세션·MFA → API 보호 → SCIM → 운영, 이후 비밀 관리로 비밀값·토큰 보관 | 로그인 한 번이 토큰·어설션·앱 계정으로 이어지는 흐름을 표준(OIDC·SAML·SCIM) 단위로 확인 |
| ML·DL·LLM 원리 | 수학 → ML → DL → LLM 논문, ML 이후 ML systems 병행 | 수식·학습·평가를 먼저 검산 |
| GPT 학습과 서빙 | DL 기초 → tiny GPT CPU 학습/export → vLLM GPU → llm-d CPU router → GPU backend | 모델 생성과 추론·라우팅을 별도 관문으로 확인 |
| Kubeflow | 환경 선택 → CPU 기본 8회 → GPT-2 × Kubeflow | 작은 모델로 플랫폼을 익힌 뒤 직접 학습기를 연결 |
| GPU 성능 조사 | vLLM 등 정상 서버 → GPU 관측 L0–L4 → profiler/분산 | 정상 응답과 측정 경로를 확보하고 병목을 조사 |

Kubeflow와 vLLM/llm-d는 서로의 필수 설치 조건이 아닙니다. GPU가 없으면 tiny GPT CPU 학습과 llm-d simulator 경로를 진행할 수 있으며 실제 GPU 서빙 단계는 별도 관문으로 남깁니다.

## 코스별 첫 문서

| 코스 | 처음 읽을 문서 | 이어지는 내용 |
| --- | --- | --- |
| Envoy | [딥다이브 강의 E-01~E-05](service-network/envoy/README.md) | 6주: listener/route/cluster → 라우팅 → timeout·retry → 과부하 보호 → TLS·xDS; Docker LAB 실측 |
| Cilium Gateway API | [딥다이브 강의 C-01~C-03](service-network/cilium-gateway/README.md) | 8주: Gateway API 첫 route → 라우팅·TLS → 정책·Hubble; kind + Cilium |
| Istio | [딥다이브 강의 I-01~I-04](service-network/istio/README.md) | 10주: sidecar → 트래픽 정책 → mTLS·인가 → ambient; YAML은 istioctl analyze 통과 |
| PostgreSQL | [순서·기능·실습](databases/postgresql/learning-path.md) | 00 구조·첫 쿼리 → 저장·WAL·MVCC·잠금·플래너·VACUUM·복제 딥다이브 → 07 운영·장애 훈련 → 심화 14모듈 |
| ClickHouse | [순서·기능·실습](databases/clickhouse/learning-path.md) | 00 구조·첫 쿼리 → 열 저장·MergeTree·쿼리 실행·쓰기 경로·엔진/MV·JOIN 딥다이브 → 07 운영·장애 훈련 |
| MySQL | [순서·기능·실습·지원 범위](databases/mysql/learning-path.md) | SQL·clustered index: PK와 secondary index의 접근 비용이 다르다 → 운영/평가 또는 다음 학습 |
| DuckDB | [순서·기능·실습](databases/duckdb/learning-path.md) | 00 구조·첫 쿼리 → 저장·실행·트랜잭션·외부 파일·메모리 딥다이브 → 06 Python·장애 훈련 |
| DB 내부 구조(CMU 15-445) | [학습 순서](databases/db-internals/learning-path.md) | 01 관계 모델 → 저장·버퍼 풀·압축 → 해시·B+트리·인덱스 동시성 → 정렬·조인·실행·최적화 → 2PL·MVCC·ARIES → 15 분산 (Fall 2025 영상, 무료 python3 LAB, PostgreSQL·MySQL 대응표) |
| OLAP 내부 구조(CMU 15-721) | [학습 순서](databases/olap-internals/learning-path.md) | 00 현대 OLAP → 저장·인코딩 → 실행 모델·SIMD·코드 생성·스케줄링 → 병렬·다중 조인 → UDF·네트워크 → 옵티마이저·비용 모델 → 12~13 BigQuery·Photon·Snowflake·DuckDB·Yellowbrick·Redshift (Spring 2024 영상, DuckDB·ClickHouse 실측 LAB) |
| Neo4j | [순서·기능·실습](databases/neo4j/learning-path.md) | 00 그래프 모델 → Cypher·저장 구조·인덱스/실행 계획·경로 딥다이브 → 05 트랜잭션·운영 |
| Apache Kafka | [순서·기능·실습·지원 범위](streaming/kafka/learning-path.md) | log·partition: 순서는 partition 안에서 정의된다 → 운영/평가 또는 다음 학습 |
| NATS | [순서·기능·실습·지원 범위](streaming/nats/learning-path.md) | Core·subject: 이름이 라우팅과 권한의 입력이다 → 운영/평가 또는 다음 학습 |
| Sentry | [순서·기능·실습·지원 범위](observability/sentry/learning-path.md) | telemetry 계약: 오류 건수와 issue 수는 다르다 → 운영/평가 또는 다음 학습 |
| Amplitude | [순서·기능·실습·지원 범위](product-analytics/amplitude/learning-path.md) | 이벤트 계약: 한 행동의 이름·속성·분모를 고정한다 → 운영/평가 또는 다음 학습 |
| eBPF | [환경 준비](observability/ebpf/environment.md) → [00 개요](observability/ebpf/lessons/00-overview.md) | 00 구조·첫 프로그램 → bpftrace 기본 → BCC 도구 → 증상별 모니터링 시나리오 → Prometheus 상시 수집 |
| 온프레미스 모니터링 | [코스 개요](observability/onprem-monitoring/README.md) → [00 개요](observability/onprem-monitoring/lessons/00-overview.md) | 00 가상 데이터센터 → Prometheus·SNMP·Redfish → 서비스 디스커버리 → Loki·Tempo → Alertmanager·Thanos → Zabbix 비교 → 10 장애 훈련 |
| Supabase | [순서·기능·실습·지원 범위](platforms/supabase/learning-path.md) | Postgres·API: 요청이 거치는 역할과 데이터 경계를 그린다 → 운영/평가 또는 다음 학습 |
| Apache Hadoop | [순서·기능·실습·지원 범위](data-processing/hadoop/learning-path.md) | 00 클러스터·첫 작업 → HDFS 블록·복제·장애 → NameNode 메타데이터 → YARN 자원 → MapReduce → Spark on YARN → 07 운영·장애 훈련 |
| Apache Spark | [순서·기능·실습·지원 범위](data-processing/spark/learning-path.md) | 실행 모델: lazy plan과 실행 attempt를 구분한다 → 운영/평가 또는 다음 학습 |
| Databricks | [순서·기능·실습·지원 범위](data-processing/databricks/learning-path.md) | 플랫폼·runtime: 실행 주체와 runtime 지문을 고정한다 → 운영/평가 또는 다음 학습 |
| Terraform | [순서·기능·실습·지원 범위](provisioning/terraform/learning-path.md) | 01 HCL·값 → 그래프·provider·state·plan·모듈·테스트·복구 딥다이브 → 07 내부 구조 |
| Terragrunt | [순서·기능·실습·지원 범위](provisioning/terragrunt/learning-path.md) | 01 unit·include → dependency·cache·stack·hook·부분 실패 딥다이브 → 07 내부 구조 |
| OpenStack | [순서·기능·실습·지원 범위](provisioning/openstack/learning-path.md) | 00 구조·첫 VM → Keystone·Glance·Nova·Placement·Neutron·Cinder 딥다이브 → 07 운영·장애 훈련 → 심화 |
| AWS 운영 | [환경 준비](managed-cloud/aws/environment.md) → [00 계정·예산](managed-cloud/aws/lessons/00-account-guardrails.md) | IAM 역할 위임 → VPC·NAT → EKS(eksctl) → RDS PITR → CloudWatch → Cost Explorer → 장애 훈련 → 멀티 계정 IAM·Transit Gateway·NLB→ALB·가중치 DNS·Flow Logs·CloudTrail 조사 → ECS·Glue·Athena·Resolver·StackSet·CodePipeline·이벤트·Bedrock·SageMaker·CloudFront·WAF → Control Tower 랜딩 존 |
| GCP 운영 | [환경 준비](managed-cloud/gcp/environment.md) → [00 프로젝트·예산](managed-cloud/gcp/lessons/00-project-guardrails.md) | SA impersonation → VPC·Cloud NAT → GKE → Cloud SQL 클론 → Monitoring·Logging → Recommender → 장애 훈련 |
| Azure 운영 | [환경 준비](managed-cloud/azure/environment.md) → [00 구독·RG·예산](managed-cloud/azure/lessons/00-subscription-guardrails.md) | RBAC·관리 ID → VNet·NAT → AKS → PostgreSQL 복원 → Azure Monitor → Cost Management → 장애 훈련 |
| OpenSearch | [순서·기능·실습·지원 범위](search/opensearch/learning-path.md) | schema·분석기: text와 keyword는 검색 계약이 다르다 → 운영/평가 또는 다음 학습 |
| Qdrant | [순서·기능·실습·지원 범위](search/qdrant/learning-path.md) | 벡터·filter: 표현 계약과 검색 자격 조건을 고정한다 → 운영/평가 또는 다음 학습 |
| OpenBao · Vault | [통합 딥다이브 순서·실습](secrets-management/README.md) | 00 구조·첫 비밀 → Seal·인증·KV·동적 DB·Transit·PKI·감사·Raft 딥다이브(두 제품 공통 LAB) → 제품 비교·전환 |
| Okta | [순서·기능·실습](identity/okta/learning-path.md) | 00 구조·첫 토큰 → Universal Directory·OIDC·SAML·세션·MFA·API 보호·SCIM 딥다이브(로컬 Keycloak LAB) → 07 운영·장애 훈련 |
| MCP | [순서·기능·실습·지원 범위](ai-agents/mcp/learning-path.md) | 구조·revision: 명세 세대와 SDK 동작을 고정한다 → 운영/평가 또는 다음 학습 |
| 온톨로지 | [순서·기능·실습](ai-agents/ontology/learning-path.md) | 00 구조·첫 그래프 → RDF·추론·SPARQL·SHACL 딥다이브 → 05 업무 행동 → 06 온톨로지 기반 에이전트 → 07 운영·장애 훈련 |
| Kubeflow | [순서·기능·실습·지원 범위](ai-mlops/kubeflow/learning-path.md) | 환경·Profile: 사용자 작업 공간과 cluster 자원을 구분한다 → 운영/평가 또는 다음 학습 |
| GPU 용량 계획 | [00 개요·결정표](ai-mlops/gpu-capacity-planning/lessons/00-overview.md) | 가속기 선택 → 메모리 계산(sizing.py) → 구매 옵션·요금표 → Capacity Block 가용량 확인 |
| 분산 학습 인프라 | [00 개요·통신량 계산](ai-mlops/distributed-training/lessons/00-overview.md) | Docker Slurm 3노드 → ring all-reduce·straggler → KubeRay LoRA(AWS) → 대규모 스택 읽기 |
| DL 시스템(CMU 10-414) | [학습 순서](ai-mlops/dl-systems/learning-path.md) | 자동미분 → nn 라이브러리 → strides·GPU → CNN·RNN·트랜스포머 구현 → 대규모 학습 → GAN → 맞춤·배포 (CMU 강의 23개, numpy needle-mini, 무료 LAB) |
| 클라우드 GPU 서빙 | [00 개요·비용 계산](ai-inference/cloud-gpu-serving/lessons/00-overview.md) | EKS GPU 노드 → vLLM 포화점·KEDA 오토스케일 → Dynamo KV-aware 라우팅 |
| LiteLLM | [순서·기능·실습](ai-inference/litellm/learning-path.md) | SDK·Proxy 구조 → 라우팅·fallback → 가상 키·예산 → 캐시·관측 → vLLM 백엔드 → 장애 훈련 |
| vLLM | [순서·기능·실습·지원 범위](ai-inference/vllm/learning-path.md) | 설치·artifact: driver/runtime/model/tokenizer를 맞춘다 → 운영/평가 또는 다음 학습 |
| llm-d | [순서·기능·실습·지원 범위](ai-inference/llm-d/learning-path.md) | 설치: CRD·chart·context의 역할을 구분한다 → 운영/평가 또는 다음 학습 |
| 수학 기초 | [순서·기능·실습·지원 범위](ai-models/math/learning-path.md) | 벡터·행렬: 내적과 행렬 곱의 크기를 먼저 정한다 → 운영/평가 또는 다음 학습 |
| ML 논문 실험 | [순서·기능·실습·지원 범위](ai-models/ml-paper-lab/learning-path.md) | 일반화: 학습과 평가가 본 정보를 분리한다 → 운영/평가 또는 다음 학습 |
| DL 논문 실험 | [순서·기능·실습·지원 범위](ai-models/dl-paper-lab/learning-path.md) | 역전파·최적화: graph의 gradient와 optimizer 상태가 다르다 → 운영/평가 또는 다음 학습 |
| LLM 논문 실험 | [순서·기능·실습·지원 범위](ai-models/llm-paper-lab/learning-path.md) | Transformer·scaling: causal 계산과 학습 예산을 구별한다 → 운영/평가 또는 다음 학습 |
| CME295 트랜스포머·LLM | [학습 순서](ai-models/cme295/learning-path.md) | 트랜스포머 → LLM 구조 → 학습·RL → 서빙 시스템 → 에이전트 → 평가 → 디퓨전 LLM (Stanford 강의 8개, 무료 LAB) |
| CS25 트랜스포머 연구 강연 | [학습 순서](ai-models/cs25/learning-path.md) | 트랜스포머 현황 → JEPA 월드 모델 → SSM → 초대규모 학습 → 사전학습의 미래 → 일반화 → 협업 에이전트 → 네이티브 멀티모달 → 서빙 (Stanford 연구 강연 9개, 무료 LAB) |
| CS336 LLM 밑바닥부터 | [학습 순서](ai-models/cs336/learning-path.md) | 토큰화 → 자원 계산 → 구조 → GPU·커널 → 병렬화 → 스케일링 법칙 → 추론 → 평가 → 데이터 → SFT·RLHF → GRPO → 멀티모달 (Stanford 강의 14개, 과제 A1~A5 CPU LAB) |
| ML 시스템 설계 | [순서·기능·실습·지원 범위](ai-mlops/ml-systems/learning-path.md) | 문제·데이터: 예측 시점에 사용 가능한 정보만 쓴다 → 운영/평가 또는 다음 학습 |
| GPU 관측 | [순서·기능·실습·지원 범위](ai-inference/gpu-observability/learning-path.md) | 측정 계약: 값의 단위·분모·수집 주기를 정한다 → 운영/평가 또는 다음 학습 |
| GPT-2 × Kubeflow | [순서·기능·실습·지원 범위](ai-mlops/kubeflow/llm/learning-path.md) | L00 실행 경로: 같은 코드/config를 Job으로 실행한다 → 운영/평가 또는 다음 학습 |
| GPT-2 구현 → 추론 → 배포 | [순서·기능·실습·지원 범위](ai-inference/vllm/gpt2/learning-path.md) | G01 공개 GPT-2: 서빙 경로의 기준선을 먼저 만든다 → 운영/평가 또는 다음 학습 |

## 공통 기초·연구 문서는 언제 읽는가

| 문서 | 읽는 시점 | 따라갈 순서 |
| --- | --- | --- |
| [데이터/시스템 기초](foundations/systems-foundations.md) | DB·스트리밍·검색·인프라의 선수 지식이 부족할 때 | SQL/자료구조 → OS/I/O → 확률/측정 → 분산 기초, 필요한 모듈부터 보충 |
| [AI 선수 기초](ai-models/math/four-week-plan.md) | ML 진입 전 | Python·행렬·미분·확률 진단 → 수학 강의/LAB → ML 진입 |
| [실험 방법](foundations/experiment-method.md) | 첫 실험 전, 성능 주장 전 재확인 | 가설 → 독립 정답 → 한 변인 → 반복/오차 → 반증 |
| [운영 지도](operations/README.md) | 정상 기능과 관측 기준선 확보 후 | 선택 제품 runbook → 사건 재현 → 진단 → 조치 → 동일 정답 회복 |
| [사건 기록 양식](foundations/templates/incident-report.md) | 운영 LAB마다 | 증상/환경 → 가설 → 증거 → 조치/원복 → 회복/한계 |
| [ML→DL→LLM 로드맵](ai-models/roadmap.md) | 논문 과정의 단계 전환 시 | 이전 관문 평가 → 다음 선수 확인 → 새 과정 |

Envoy·Cilium Gateway API·Istio는 공통 2주와 비교 프로젝트 2주를 포함해 총 28주·336시간입니다. [제공 수준과 실제 검증 범위](service-network/reference/validation.md)를 확인합니다.

## 통합 연구로 넘어가기

아래는 기본 실습을 끝낸 뒤의 **설계·직접 구현·별도 환경 과제**입니다. 문서에 적힌 주차 순서대로 진행하며 실행 환경 전체가 자동 제공되는 과정으로 보지 않습니다. 처음부터 여러 제품을 묶지 말고 각 제품의 정상 결과와 복구를 먼저 확인합니다.

| 연구 | 선수 코스 → 연구 문서 | 최종 확인 |
| --- | --- | --- |
| 서비스 네트워킹 | Envoy·Cilium Gateway API·Istio → [비교 프로젝트](service-network/project/capstone.md) | 전체 28주 안의 마지막 2주; 동일 요청·정책 경계·복구·설계 선택 |
| 데이터 흐름 | PostgreSQL·Kafka·ClickHouse → [통합 연구](capstones/data-pipeline-pg-kafka-ch.md) | 원본/sink ID·재처리·복구 |
| 보안·관측 앱 | Supabase·Sentry → [앱 연구](capstones/secure-observable-app.md) | tenant 격리·privacy·전체 상태 복원 |
| Lakehouse | Spark·Databricks → [Lakehouse 연구](capstones/governed-lakehouse.md) | version·권한·재처리·비용 |
| 프로비저닝 | Terraform·Terragrunt → [인프라 연구](capstones/reproducible-infrastructure.md) | state 소유권·부분 적용·회복 |
| 검색 | OpenSearch → [검색 연구](capstones/search-quality-recovery.md) | relevance·freshness·복원 |
| MySQL | MySQL → [트랜잭션 연구](capstones/mysql-transaction-recovery.md) | 업무 불변식·복제 지연·복구 |
| 비밀·신원 | OpenBao 또는 Vault → [비밀 관리 연구](capstones/secrets-identity-recovery.md) | 회수·키 수명·audit·복원 |
| MCP | MCP → [도구 경계 연구](capstones/mcp-tool-boundary-recovery.md) | principal 격리·취소·멱등성 |
| NATS | NATS → [전달·복구 연구](capstones/nats-delivery-recovery.md) | 업무 원장·ACK·quorum |

## 오늘의 완료 기록

```text
코스 / 단계 / 실행 환경과 버전:
이 기능이 하는 일과 내부 흐름:
입력·설정 / 예상한 값 / 실제 값:
차이가 난 이유와 확인한 로그·지표:
실패를 만들었다면 조치와 같은 입력의 회복 결과:
제공 범위 밖이라 아직 실행하지 않은 것:
다음에 읽을 문서와 시작 구역:
```

작성자의 기존 실행 기록은 각 코스 validation 문서에 있고, 이 학습 경로 개정의 확인 범위는 [문서 점검 기록](operations/documentation-validation.md)에 있습니다. 자신의 실습 결과와 구분해서 사용합니다.
