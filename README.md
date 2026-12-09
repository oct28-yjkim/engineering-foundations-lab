# Engineering Foundations Lab — Zero to Hero

> **처음이라면 [전체 학습 지도](STUDY_GUIDE.md)에서 코스 하나를 선택하세요.** 53개 학습 경로가 개념 설명 → 실행 → 결과 확인 → 다음 단계와 기능별 제공 범위를 연결합니다.

데이터·AI 시스템을 사용하는 단계에서 출발해 **동작을 예측하고, 내부 구현을 추적하며, 장애와 성능 문제를 증거로 설명하는 엔지니어**로 성장하기 위한 한국어 교육 과정입니다. 현재 PostgreSQL, ClickHouse, MySQL, DuckDB, Neo4j, DB 내부 구조(CMU 15-445), OLAP 내부 구조(CMU 15-721), Apache Kafka, NATS, Sentry, Amplitude, eBPF, 온프레미스 모니터링(Prometheus·Loki·Tempo·Thanos·Zabbix), Supabase, Apache Hadoop(HDFS·YARN·MapReduce), Apache Spark, Databricks, Terraform, Terragrunt, OpenStack, AWS·GCP·Azure 관리형 서비스 운영, OpenSearch, Qdrant, OpenBao, HashiCorp Vault, MCP(Model Context Protocol), 온톨로지(RDF·OWL·SHACL 기반 AI 에이전트), Kubeflow, vLLM, llm-d, LiteLLM(AI 게이트웨이), 효율적 AI(MIT 6.5940: 프루닝·양자화·KV 캐시·장문맥·분산 학습), AWS GPU 인프라(용량 계획·분산 학습·클라우드 GPU 서빙), DL 시스템(CMU 10-414)과 ML·DL·LLM 논문 실험 및 GPU 관측 트랙을 제공합니다.

SQL 작성, 저장 구조, 실행 엔진, 동시성, 복구, 복제, 이벤트 스트리밍, 관측, 인증·인가, 성능 측정, 소스 코드 분석을 연결합니다. 가장 높은 단계의 완료 기준은 낯선 현상을 최소 재현으로 줄이고, 원인을 코드와 측정값으로 설명하며, 수정안의 회귀를 검증하는 것입니다.

**제품·도구의 기본 LAB은 정상 기능 → 동작 원리 → 모니터링 → 제약 확인 → 흔한 문제의 진단·복구 순서**입니다. 기능과 관측을 익힌 뒤 장애를 경험하며, 조사한 사실과 실제 실행 증거를 구분합니다. [기본 LAB 규격](foundations/lab-contract.md)과 [제품별 시작점](operations/README.md)을 확인합니다. ML·DL·LLM 논문은 CPU 기본·GPU/API 선택 경로, 제품별 원리 모형은 선택 보조자료로 유지합니다.

**실습 환경은 제품별 디렉터리에 있습니다.** PostgreSQL·ClickHouse도 각각 독립 Compose를 사용하며 루트에는 Compose 파일을 두지 않습니다. [실습 환경 지도](#실습-환경과-compose-위치)에서 대상을 선택합니다. 기존 루트 Compose로 데이터를 만들었다면 새 환경을 시작하기 전에 [기존 데이터 전환 안내](databases/shared/compose-migration.md)를 확인합니다.

## 시작할 곳

코스별 첫 문서·읽기 순서·완료 기준은 [전체 학습 지도](STUDY_GUIDE.md)에 한 번만 정리하고, 아래 카테고리 README가 영역별 코스 표와 다른 카테고리와의 연결을 담습니다.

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
| [AI 추론](ai-inference/README.md) | 모델 서빙·GPU 관측 (CNCF Inference) | vLLM · llm-d · LiteLLM · 효율적 AI(MIT 6.5940) · 클라우드 GPU 서빙 · GPU 관측 |
| [AI 에이전트](ai-agents/README.md) | 앱·도구 연동 프로토콜과 권한 경계 | MCP · 온톨로지 |
| [운영 지도](operations/README.md) | 제품별 관측·진단·복구 시작점 | 24개 제품·도구 |
| [통합 연구](capstones/README.md) | 여러 코스를 묶는 선택 8주 연구 | 캡스톤 9개 |

자주 찾는 문서:

- [기본 LAB 진행 규격](foundations/lab-contract.md): 정상 동작·원리·관측·제약을 먼저 배우고 대표 사건을 진단·복구하는 공통 순서
- [LAB 표준](foundations/lab-standard.md)과 [LAB 운영 방침](foundations/lab-operations.md): 모든 코스 LAB의 공통 형식(`labs/lab.yaml`, `lab_up`·`lab_down`·`lab_check`, 공통 러너, CI)과 추가·검증·폐기 규칙. 코스별 비용·실행 환경·검증 상태는 사이트의 [LAB 목록](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/)에 모여 있습니다
- [실험 방법](foundations/experiment-method.md): 재현성, 측정 오차, 정확성 oracle, 반증
- [전체 실습 환경 지도](#실습-환경과-compose-위치): 제품별 Compose 위치, 대체 실행 방식, 관측 환경의 제공 범위
- [PostgreSQL·ClickHouse 환경](databases/shared/environment.md): 제품별 DB Compose 실행 명령, 버전 고정, 데이터 보존·기존 환경 전환
- [링크 검사](scripts/check_links.py): `python3 scripts/check_links.py`로 문서 안의 상대 링크와 앵커를 확인

## 실습 환경과 Compose 위치

**제품별 기본 `compose.yaml` 8개가 각각 한 제품을 담당합니다.** 프로젝트·기본 network·volume의 수명 주기를 분리하며 필요한 제품만 실행합니다. PG·ClickHouse에는 기존 데이터 연결용 선택 override가 각각 하나씩 별도로 있습니다. 아래 목록은 기본 실행 구성의 위치이며 이미지 다운로드·엔진 기동·운영 검증이 완료됐다는 뜻은 아닙니다.

OpenSearch에는 **선택 [3→4노드 Compose](search/opensearch/compose.cluster.yaml)**, Qdrant에는 **선택 [3노드 Compose](search/qdrant/compose.cluster.yaml)**가 별도 프로젝트로 있습니다. 각각 [OpenSearch 확장 조건](search/opensearch/labs/scaling-incidents.md)과 [Qdrant 복제·일관성 LAB](search/qdrant/labs/cluster.md)을 확인해 따로 실행합니다. 제품별 기본 파일 8개와 선택 topology/override를 구분하며 서로 합치지 않습니다.

| 제품 | 현재 Compose 파일 | 제공 범위 |
| --- | --- | --- |
| PostgreSQL | [databases/postgresql/compose.yaml](databases/postgresql/compose.yaml) | 단일 노드, SQL 초기 데이터·관찰 쿼리, 전용 기본 volume |
| ClickHouse | [databases/clickhouse/compose.yaml](databases/clickhouse/compose.yaml) | 단일 노드, SQL 초기 데이터·관찰 쿼리, 전용 기본 volume; Keeper·replica 없음 |
| MySQL | [databases/mysql/compose.yaml](databases/mysql/compose.yaml) | 단일 노드, 전용 volume, host 포트 없이 container 내부 접속 |
| Kafka | [streaming/kafka/compose.yaml](streaming/kafka/compose.yaml) | 단일 broker/controller KRaft, 전용 volume; HA 아님 |
| OpenSearch | [search/opensearch/compose.yaml](search/opensearch/compose.yaml) | 단일 노드, loopback HTTP, 보안 플러그인 off인 합성 데이터 전용 환경 |
| Qdrant | [search/qdrant/compose.yaml](search/qdrant/compose.yaml) | 단일 노드, loopback REST, 전용 data/snapshot volume; 합성 벡터·무인증 학습 환경 |
| OpenBao | [secrets-management/openbao/compose.yaml](secrets-management/openbao/compose.yaml) | 비영속 dev, network none, Docker exec로 접근; TLS·Raft 없음 |
| Vault | [secrets-management/vault/compose.yaml](secrets-management/vault/compose.yaml) | 비영속 dev, network none, Docker exec로 접근; TLS·Raft 없음 |

### 실행할 파일을 명시하기

아래 명령은 **저장소 루트에서** 실행하는 읽기 전용 구성 확인입니다. 순서대로 `postgres`, `clickhouse`, `kafka` 한 서비스씩 표시합니다. 컨테이너나 이미지 다운로드를 시작하지 않습니다.

```bash
docker compose -f databases/postgresql/compose.yaml config --services
docker compose -f databases/clickhouse/compose.yaml config --services
docker compose -f streaming/kafka/compose.yaml config --services
```

실제 기동·접속·정지 명령은 아래 [제품별 시작점](#첫-실습-제품-관측과-트러블슈팅)을 따르며, Compose를 사용할 때는 해당 파일을 `-f`로 명시합니다. `-f` 없는 실행은 현재/상위 디렉터리의 파일 검색에 의존하므로 저장소 루트에서 사용하는 공통 실행 방법으로 안내하지 않습니다. [Docker의 파일 선택 규칙](https://docs.docker.com/compose/how-tos/multiple-compose-files/merge/)

제품별 Compose를 모두 실행해도 DB → Kafka → ClickHouse 파이프라인은 자동 구성되지 않습니다. 통합 실습은 [별도 연구 과제](capstones/data-pipeline-pg-kafka-ch.md)에서 connector·network·복구 범위를 설계합니다. 서로 다른 제품의 Compose를 하나의 `-f ... -f ...` 목록으로 합쳐 실행하지 않습니다.

기존 루트 프로젝트와 새 DB 프로젝트의 기본 volume 이름은 다릅니다. **새 기본 환경은 기존 데이터를 자동으로 이어받지 않습니다.** 기존 volume을 삭제·복사·자동 연결하지 않으며, 재사용이 필요하면 [전환 안내](databases/shared/compose-migration.md)에 따라 백업·실제 image/volume·기존 컨테이너 정지를 확인한 뒤 해당 제품의 `compose.legacy-volume.yaml`을 명시적으로 추가합니다.

### Compose가 없는 트랙과 추가 준비

- **OpenStack:** [DevStack 설치](provisioning/openstack/devstack-setup.md)(Windows Hyper-V VM) 후 [00 강의](provisioning/openstack/lessons/00-overview-first-vm.md)부터 컴포넌트별 LAB을 진행합니다. 서버·계정·HA·모니터링 스택은 미제공이며, 강의 명령은 저장소에서 실제 클라우드로 실행 검증하지 않았습니다.

- **Kubeflow:** [WSL2 + kind 권장 환경](ai-mlops/kubeflow/wsl2.md)과 [Vagrant 대안](ai-mlops/kubeflow/environment.md)을 제공합니다. x86_64 호스트 RAM 32GB 이상·Docker engine 8 CPU/24GiB를 기준으로 하며 [선택 이유](ai-mlops/kubeflow/environment-choice.md)와 [검증 범위](ai-mlops/kubeflow/validation.md)를 확인합니다. [GPT-2 확장](ai-mlops/kubeflow/llm/README.md)은 기존 구현 코스와 연결하고 본격 GPU 사전학습은 별도 환경입니다.
- **vLLM·llm-d:** [vLLM 환경](ai-inference/vllm/environment.md)은 WSL2/Linux GPU에서 고정 Docker image를 실행합니다. [llm-d 환경](ai-inference/llm-d/environment.md)은 별도 kind의 실제 router+공식 simulator로 시작하고 [GPT-2 GPU Deployment](ai-inference/llm-d/gpt2.md)로 확장합니다. 제품별 Compose 개수에는 합산하지 않습니다. [제공 코드와 검증 범위](ai-inference/common/validation.md)를 확인합니다.
- **온프레미스 모니터링:** [compose.yaml](observability/onprem-monitoring/labs/compose.yaml) 하나로 가상 데이터센터(서버 4·스위치 2·BMC 2)와 Prometheus·Loki·Tempo·Grafana·Alertmanager·Thanos를 띄웁니다. `source observability/onprem-monitoring/labs/env.sh && lab_up`, 메모리 약 1.6GB(Zabbix 비교 시 약 1.9GB). [검증 범위](observability/onprem-monitoring/labs/validation.md)를 확인합니다.
- **eBPF:** [환경 준비](observability/ebpf/environment.md)에서 Ubuntu 22.04/24.04 또는 Amazon Linux 2023 VM·EC2에 bpftrace·BCC를 설치합니다(Windows는 Hyper-V VM 또는 WSL2). LAB 스크립트는 bash이며, [04 강의](observability/ebpf/lessons/04-prometheus-exporter.md)의 ebpf_exporter + Prometheus Compose는 코스 디렉터리에 별도로 있습니다. [검증 범위](observability/ebpf/labs/validation.md)를 확인합니다.
- **NATS:** [서버 바이너리 + SDK runner](streaming/nats/labs/native.md)를 제공합니다. 자신의 서버를 잠시 실행하고 종료하는 정확성 실습이며, 지속 서버·monitoring endpoint는 별도 준비합니다.
- **Hadoop:** [compose.yaml](data-processing/hadoop/labs/compose.yaml) 하나로 NameNode·ResourceManager·JobHistory·워커 3대(랙 2개)·게이트웨이 Hadoop 3.5.0 클러스터를 띄웁니다. `source data-processing/hadoop/labs/env.sh && lab_up`, 메모리 약 6GB. 06 강의는 같은 클러스터에 Spark 4.3.0을 올립니다. [검증 범위](data-processing/hadoop/labs/validation.md)를 확인합니다.
- **Spark:** [PySpark + JVM 로컬 runner](data-processing/spark/labs/README.md)를 제공합니다. 기본 runner는 UI를 끄므로 [UI·event log·History Server 관측](data-processing/spark/operations.md)은 추가 구성이 필요합니다.
- **GPU 관측:** [00–08 실행 LAB](ai-inference/gpu-observability/labs/README.md)에서 CUDA·임베딩·vLLM/TEI 부하와 관측을 함께 실행합니다. [수집 스택](ai-inference/gpu-observability/labs/05-metrics.md)은 별도 Docker 명령·Prometheus/Grafana 설정을 사용하며 Compose는 필요 없습니다.

- **MCP / Terraform / Terragrunt:** [MCP SDK stdio](ai-agents/mcp/labs/README.md), [실제 IaC CLI·로컬 state](provisioning/shared/environment.md)를 사용합니다. 이 기본 경로에는 Compose가 필요하지 않습니다.
- **Sentry / Supabase:** [Sentry 준비 지침](observability/sentry/labs/local-lab.md), [Supabase CLI local 준비 지침](platforms/supabase/labs/local-lab.md)과 일부 학습 fixture를 제공합니다. 전체 스택·완성 SDK 앱은 포함하지 않으며 다른 트랙의 DB를 두 제품의 내부 서비스로 재사용하는 구성이 아닙니다.
- **Amplitude:** [웹 SDK 앱과 모바일 수동 LAB](product-analytics/amplitude/labs/README.md)을 제공합니다. 로컬 웹 앱은 허가된 테스트 프로젝트를 명시적으로 선택해야 SDK를 로드합니다. Amplitude 서버·계정·native 모바일 앱은 제공하지 않으며 Compose로 SaaS를 대신하지 않습니다. HTTP V2 fixture는 SDK 경로와 비교하는 보조 도구입니다.
- **Databricks:** [허가된 관리형 환경](data-processing/databricks/labs/README.md)을 별도로 준비합니다. 계정·compute·Unity Catalog는 제공하지 않으며 로컬 Spark가 이를 대신하지 않습니다.
- **ML·DL·LLM 논문:** [ML/DL CPU 환경](ai-models/shared/environment.md)과 [LLM CPU 환경](ai-models/llm-paper-lab/environment.md)은 Python으로 실행합니다. ML/DL은 실제 작은 모델 학습을 포함하고 기존 LLM은 수학 모형입니다. GPU/API는 선택 확장이며 DB Compose와 독립적입니다.
- **수학·ML 시스템 설계:** [수학 LAB](ai-models/math/labs/README.md)은 오프라인 검산, [시스템 LAB](ai-mlops/ml-systems/labs/README.md)은 명시적 `--run`에서 짧게 실행하는 loopback HTTP 서비스입니다. 외부 모델/API·cloud·별도 Compose는 필요 없습니다. 두 실험의 목적과 실행 경계는 다릅니다.

**운영 지침이 있다는 것과 관측 환경이 준비됐다는 것은 다릅니다.** exporter·dashboard·Prometheus/Grafana·지속 부하는 일괄 제공하지 않습니다. 다중 노드는 OpenSearch·Qdrant 선택 LAB 외에는 해당 트랙에서 추가 구성해야 합니다. 각 트랙의 실제 실행 기록과 미검증 범위를 확인하고, 별도 준비가 필요한 실습은 준비 전까지 실행 완료로 표시하지 않습니다. 특히 NATS 지속 관측과 Spark UI는 위 기본 runner 실행만으로 제공되지 않습니다.

## 시간 계획

[서비스 네트워킹](service-network/curriculum.md)은 **세 기술을 연결하는 총 28주·336시간**의 선택 과정입니다. [Envoy](service-network/envoy/README.md) → [Cilium Gateway API](service-network/cilium-gateway/README.md) → [Istio](service-network/istio/README.md)를 배우고 《Istio in Action》의 주제와 ambient/waypoint 보완 학습을 연결합니다. 기존 기간에 자동 합산하지 않습니다. 제공물은 학습 문서와 수동/직접 구현 과제이며 완성된 설치 코드·manifest·dashboard와 실제 실행 검증은 포함하지 않습니다. [환경·버전](service-network/environment.md), [검증 범위](service-network/reference/validation.md)를 확인합니다.

아래는 **심화 학습 계획**입니다. 기본 LAB을 시작하기 위해 28주 과정을 먼저 마칠 필요는 없습니다. 제품 하나를 골라 정상 기능·동작 설명·관측·제약과 대표 사건 두 개를 경험한 뒤, 필요한 모듈로 깊이를 확장합니다.

데이터베이스 두 트랙은 공통 기반 8주 + PostgreSQL 28주 + ClickHouse 28주 + 통합 연구 8주, 총 **72주·약 864시간**입니다. Kafka까지 순차로 포함하면 공통 기반 8주 + PostgreSQL 28주 + Kafka 28주 + ClickHouse 28주 + 통합 연구 8주, 총 **100주·약 1,200시간**을 기준으로 합니다. 공통 기반과 통합 연구는 한 번만 이수합니다.

주 12시간 가정이며 기간은 보장치가 아닙니다. 이미 익힌 내용은 진단 과제를 통과하면 줄이고, 복구·분산 실험에 실패하면 해당 모듈을 반복합니다.

Sentry와 Supabase도 각각 **28주·14모듈·약 336시간**의 선택 트랙입니다. 백엔드·보안·관측이 우선이면 PostgreSQL → Supabase → Sentry → 보안·관측 앱 연구를 선택할 수 있습니다. 이 3트랙 경로도 공통 8주 + 트랙 84주 + 선택한 캡스톤 8주 = 100주입니다. 통합 연구 주제를 모두 필수로 더하지 않습니다. 기존 다섯 제품(PostgreSQL·ClickHouse·Kafka·Sentry·Supabase)을 모두 순차 이수하는 경우에만 공통 8주 + 140주 + 선택 캡스톤 8주 = **156주·약 1,872시간**입니다. 모든 트랙을 끝내야 실무에 적용할 수 있다는 뜻은 아닙니다.

LLM 논문 실험은 별도의 **28주·336시간 선택 트랙**입니다. [논문 20편](ai-models/llm-paper-lab/papers.md)을 원리·구현·평가와 연결하며 CPU 오프라인부터 시작합니다. 기존 156주 경로에 자동으로 더하지 않으며 GPU/API는 필요할 때만 확장합니다. 행렬·미분·확률·Python은 별도 선수 지식입니다.

처음부터 이어 배우는 [ML → DL → LLM](ai-models/roadmap.md)은 **ML 16주·192시간 + DL 20주·240시간 + LLM 28주·336시간 = 64주·768시간**입니다. 선택 기초 4주까지 포함하면 68주·816시간입니다. 기간 대신 단계별 검산/평가 관문으로 진입하며 기존 제품별 경로에 자동 가산하지 않습니다.

[수학 보충](ai-models/math/README.md)의 4주는 빠른 진단/순환 예산입니다. 처음 배우는 영역은 추가 학습한 뒤 재검산하고 복귀합니다. [ML 시스템 설계](ai-mlops/ml-systems/curriculum.md)는 ML 기본 이후 병행할 수 있는 별도 **16주·192시간 선택 과정**이며 64주에 자동 합산하지 않습니다. 참고한 Stanford CS329S는 공개 Winter 2022 자료이며 우리 과정은 독자 설계입니다.

Spark와 Databricks도 각각 **28주·14모듈·336시간**의 선택 트랙입니다. [분산 처리 경로](data-processing/README.md)는 Spark 원리 → Databricks 플랫폼 순서를 권장하며, 두 트랙만 순차로 56주입니다. 공통 기초·선택 8주 통합 연구는 별도이고 기존 경로에 자동 가산하지 않습니다. Spark 4.0.4 로컬 실습과 Databricks Runtime의 관리형 기능을 동일 환경으로 취급하지 않습니다.

기술 한 개의 심화 과정에 집중하는 경우 공통 기반 8주와 해당 트랙 28주를 선택합니다. 소스 빌드, 별도 복제 환경 구성, 실제 업무 경험을 더하면 기간이 늘어날 수 있습니다. 숙련도는 자료를 읽은 횟수보다 재현 가능한 결과물로 평가합니다.

Terraform과 Terragrunt는 각각 **28주·14모듈·336시간**의 선택 과정입니다. [인프라 경로](provisioning/README.md)는 Terraform 실행·state 원리 → Terragrunt의 여러 unit 운영 순서이며 순차 56주입니다. 다른 제품 경로나 캡스톤 기간에 자동 합산하지 않습니다.

OpenSearch도 **28주·14모듈·7강·336시간**의 선택 트랙입니다. [검색 경로](search/README.md)는 Lucene 인덱스/reader → relevance → 분산 실행/복구 → 벡터·하이브리드 평가를 연결합니다. 기본 트랙 마지막 2주 미니 캡스톤과 별도 선택 연구 8주는 다른 과정이며 기존 전체 기간에 자동 가산하지 않습니다.

MySQL도 **28주·14모듈·7강·336시간**의 선택 트랙입니다. InnoDB의 저장·동시성·실행·복구를 깊이 있게 다루며 MySQL 8.4 LTS를 기준으로 합니다. 기존 72주 경로에 자동 추가하지 않고, PostgreSQL과 같은 isolation 이름도 실제 보장과 내부 구현을 따로 비교합니다.

OpenBao와 HashiCorp Vault는 API·개념이 거의 같아 **하나의 통합 딥다이브(공통 강의 00~08, 약 40시간)**로 배우고, 제품 차이는 [실측 비교표](secrets-management/shared/comparison.md)와 제품별 안내에 따로 정리합니다. LAB은 `PRODUCT=openbao|vault` 하나로 두 제품에서 같은 명령을 실행합니다.

MCP도 **28주·14모듈·7강·336시간**의 선택 트랙입니다. protocol 2026-07-28의 stateless core와 2025-11-25 classic 방식을 비교하고, SDK 구현과 앱의 권한/승인을 분리합니다. LLM 논문 경로에 자동 가산하지 않으며 기본 실습에 모델·유료 API가 필요하지 않습니다.

NATS도 **28주·14모듈·7강·336시간**의 선택 트랙입니다. Core NATS와 JetStream의 전달·보존·복구 경계를 구분하고 Kafka와 비교합니다. 기존 100주 PG/Kafka/CH 경로에 자동 가산하지 않으며, 마지막 2주 미니 연구와 별도 8주 캡스톤은 구분합니다.

Amplitude도 **28주·14모듈·7강·336시간**의 선택 트랙입니다. [웹·모바일 SDK 기본 LAB](product-analytics/amplitude/labs/README.md)에서 합성 행동 → 수집 → identity → 분석 결과를 먼저 검산한 뒤, 공개 SDK 내부 동작과 데이터 품질·분석 정의·운영 연구로 확장합니다. 다른 트랙 기간에 자동 가산하지 않습니다.

Qdrant도 **28주·14모듈·7강·336시간**의 선택 트랙입니다. [기능 지도](search/qdrant/feature-map.md)에서 사용 여부와 학습 필요를 구분하고, 실제 벡터 검색·필터·hybrid·복구 기본 LAB에서 고급 기능과 분산 제약으로 확장합니다. 모델 학습/embedding API는 기본 실습에 필요하지 않으며 다른 트랙 기간에 자동 가산하지 않습니다.

OpenStack은 **기본 트랙 약 6주(컴포넌트별 딥다이브 8강) + 심화 트랙 약 12주**의 선택 트랙입니다. [일정](provisioning/openstack/curriculum.md)처럼 Keystone·Glance·Nova·Placement·Neutron·Cinder를 하나씩 LAB으로 익힌 뒤 운영·장애 훈련으로 묶고, Kolla·다중 노드·자동화·소스 연구는 심화에서 확장합니다. 다른 과정 기간에 자동 합산하지 않습니다.

[GPU 관측 LAB](ai-inference/gpu-observability/README.md)은 **28주·14모듈·336시간**의 선택 트랙입니다. 모델 서빙·LLM·임베딩의 사용자 지연을 GPU/호스트/runtime 지표와 연결합니다. 먼저 시작하는 **12–18시간 기본 LAB**과 단일 GPU→프로파일링→Kubernetes/다중 GPU 확장 경로를 제공하며 기존 학습 시간에 자동 합산하지 않습니다. CUDA·임베딩·HTTP 부하 생성기와 관측 스크립트, 서버 실행 명령, Prometheus 설정·Grafana dashboard를 제공합니다. GPU·driver·Python/Docker는 별도 준비하며 [현재 WSL 실측과 제약](ai-inference/gpu-observability/validation.md)을 확인합니다.

**GPU LAB 따라가기:** [00 환경](ai-inference/gpu-observability/labs/00-prepare.md) → [01 기준선](ai-inference/gpu-observability/labs/01-baseline.md) → [02 CUDA 부하](ai-inference/gpu-observability/labs/02-cuda-load.md) → [03 임베딩](ai-inference/gpu-observability/labs/03-embedding.md) → [04 서빙 부하](ai-inference/gpu-observability/labs/04-serving.md) → [05 모니터링](ai-inference/gpu-observability/labs/05-metrics.md) → [06 공유·분할](ai-inference/gpu-observability/labs/06-sharing.md) → [07 profiler](ai-inference/gpu-observability/labs/07-profiling.md) → [08 복구·제출](ai-inference/gpu-observability/labs/08-recovery.md). [전체 순서와 준비물](ai-inference/gpu-observability/labs/README.md), [플랫폼별 지원표](ai-inference/gpu-observability/platforms.md).

## 첫 실습: 제품 관측과 트러블슈팅

제품별로 **정상 기능 → 동작 원리 → 정상 관측 → 제약 → 증상 재현·진단 → 조치·회복 확인**을 기본 경로로 사용합니다. [기본 LAB 규격](foundations/lab-contract.md)과 [기록 양식](foundations/templates/incident-report.md)을 먼저 봅니다. 각 제품 README와 운영 문서의 기본 LAB 카드에서 실제 제공 코드·수동 절차·추가 환경을 구분합니다. 원리 모형은 선택 보조자료이며 실제 실습의 선수 조건이나 완료 증거가 아닙니다.

| 트랙 | 환경·실행 시작점 | 기본 운영 실습 |
| --- | --- | --- |
| Envoy / Cilium Gateway API / Istio | [딥다이브 강의 순서](service-network/learning-path.md), Envoy는 [실행 파일](service-network/envoy/labs/backend.py)·Docker LAB 제공 | [route·endpoint·TLS·권한·ambient 진단](service-network/project/operations.md) |
| PostgreSQL / ClickHouse | [제품별 DB Compose와 SQL](databases/shared/environment.md) | [PG 세션·잠금·plan](databases/postgresql/operations.md), [CH query log·merge·복제](databases/clickhouse/operations.md) |
| MySQL | [단일 엔진·SQL](databases/mysql/labs/README.md) | [Performance Schema·InnoDB·복제 진단](databases/mysql/operations.md) |
| DuckDB | [CLI 설치·실습 데이터](databases/duckdb/labs/README.md) (서버·Compose 없음) | [잠금·CSV·OOM·버전·백업 사건 훈련](databases/duckdb/lessons/06-python-operations.md) |
| DB 내부 구조(CMU 15-445) | [python3 LAB 31개](databases/db-internals/labs/README.md) (설치·서버 없음) | [버퍼 풀·B+트리·조인·2PL·ARIES·분산 원리 재현](databases/db-internals/learning-path.md) |
| OLAP 내부 구조(CMU 15-721) | [DuckDB CLI + ClickHouse Compose + python3](databases/olap-internals/labs/README.md) | [벡터화·조인 알고리즘·옵티마이저 측정](databases/olap-internals/learning-path.md) |
| Neo4j | [Docker 컨테이너·실습 그래프](databases/neo4j/labs/README.md) | [교착·메모리 한도·백업·supernode 훈련](databases/neo4j/lessons/05-operations.md) |
| Kafka | [KRaft Compose·로컬 실습](streaming/kafka/labs/local-lab.md) | [lag·ISR·request latency·장애 대응](streaming/kafka/operations.md) |
| NATS | [격리 서버·SDK](streaming/nats/labs/README.md) | [소비자·ACK·slow 소비자·stream 상태](streaming/nats/operations.md) |
| OpenSearch | [정상 기능·원리·관측부터](search/opensearch/labs/README.md) | [5개 단계형 사건](search/opensearch/labs/incidents.md), [query 관측](search/opensearch/labs/observation.md), [3→4노드 확장](search/opensearch/labs/scaling-incidents.md) |
| Qdrant | [고정 벡터·실제 REST](search/qdrant/labs/README.md) | [필터·hybrid·오류 복구](search/qdrant/operations.md), [고급 기능](search/qdrant/labs/advanced.md), [3노드 복제](search/qdrant/labs/cluster.md) |
| Hadoop | [Hadoop 3.5.0 Compose 클러스터](data-processing/hadoop/labs/README.md) | [노드 손실·손상 복제본·디커미션·복구 멈춤 훈련](data-processing/hadoop/lessons/07-operations-incidents.md) |
| Spark / Databricks | [실제 Spark](data-processing/spark/labs/README.md), [관리형 환경 준비](data-processing/databricks/labs/README.md) | [Spark UI·skew·spill](data-processing/spark/operations.md), [query/job·권한·비용](data-processing/databricks/operations.md) |
| Sentry / Supabase | [Sentry 준비](observability/sentry/labs/local-lab.md), [Supabase 준비](platforms/supabase/labs/local-lab.md) | [오류·trace·ingestion](observability/sentry/operations.md), [DB/pool·Auth/RLS·서비스별 오류](platforms/supabase/operations.md) |
| Amplitude | [웹 SDK 앱·모바일 실습](product-analytics/amplitude/labs/README.md), [테스트 프로젝트 준비](product-analytics/amplitude/environment.md) | [수집 누락·중복·identity·분석 수치 불일치·확장 제약](product-analytics/amplitude/operations.md) |
| OpenStack | [실제 CLI·cloud-init·관측 도구](provisioning/openstack/labs/README.md) | [인증·배치·패킷 경로·볼륨 진단](provisioning/openstack/operations.md) |
| Terraform / Terragrunt | [격리 local CLI 환경](provisioning/shared/environment.md) | [plan/state·lock·부분 적용](provisioning/terraform/operations.md), [unit·dependency·실행 원장](provisioning/terragrunt/operations.md) |
| OpenBao / Vault | [LAB 도구 env.sh](secrets-management/shared/labs/README.md) | [seal·unseal](secrets-management/shared/lessons/01-seal-unseal.md), [감사 로그](secrets-management/shared/lessons/07-audit-agent.md), [Raft 장애·복원](secrets-management/shared/lessons/08-raft-ha-snapshot.md) |
| Kubeflow | [CPU 기본 8회 순서](ai-mlops/kubeflow/learning-path.md) | Workspace·Pipeline·Katib·KServe와 [운영](ai-mlops/kubeflow/operations.md) |
| AWS GPU 인프라 | [용량 계획 sizing.py](ai-mlops/gpu-capacity-planning/lessons/02-memory-sizing.md), [Docker Slurm](ai-mlops/distributed-training/lessons/01-slurm.md), [로컬 KEDA 경로](ai-inference/cloud-gpu-serving/lessons/02-autoscaling.md) | [Slurm 노드 장애](ai-mlops/distributed-training/lessons/01-slurm.md), [straggler](ai-mlops/distributed-training/lessons/02-collectives.md), [비용 정리](ai-inference/cloud-gpu-serving/lessons/00-overview.md) |
| vLLM / llm-d | [vLLM GPU](ai-inference/vllm/learning-path.md), [llm-d CPU router](ai-inference/llm-d/learning-path.md) | API·batching·KV·요청 분배·[GPT-2 연결](ai-inference/vllm/gpt2/learning-path.md) |
| LiteLLM | [AI 게이트웨이](ai-inference/litellm/learning-path.md) | 공급자 통일·라우팅·fallback·가상 키·예산·캐시·Prometheus·장애 훈련 (가짜 공급자, 무료) |
| MCP | [실제 SDK stdio](ai-agents/mcp/labs/README.md) | [요청 지연·오류 층·timeout·권한 경계](ai-agents/mcp/operations.md) |

각 트랙은 **제공된 실행 코드 / 직접 구성할 관측·장애 과제 / 실제 검증 이력**을 구분합니다. 이 표가 모든 제품의 exporter·dashboard·다중 노드·cloud 환경을 자동 제공한다는 뜻은 아닙니다. 실제 계정·비용·권한이 필요한 단계는 사용자가 선택한 허가된 환경에서만 진행하며, 기본 재편 작업이 환경을 자동 실행하거나 자원을 만들지 않습니다.

ML·DL·LLM 논문 트랙은 **CPU 기본 + GPU/API 선택 확장**을 사용합니다. [새 ML/DL LAB](ai-models/roadmap.md)은 소규모 실제 학습을 포함하며, 기존 LLM 수학 모형·실제 대형 모델 학습·원논문 benchmark 재현과 구분합니다.

```bash
python3 ai-models/llm-paper-lab/labs/lab.py --lab all
python3 -B -m unittest discover -s ai-models/llm-paper-lab/labs -p test_lab.py -v
```

제품별 기존 `offline_lab.py`와 테스트는 삭제하지 않습니다. [원리 모형의 역할](operations/README.md)에 따라 필요한 개념의 보조 자료로 사용하고, 테스트 PASS나 모형의 속도를 제품 운영 숙련도·실제 처리량으로 보고하지 않습니다.

## 저장소에 제공되는 것

- OpenStack 컴포넌트별 딥다이브 8강(쉬운 용어 사전·DevStack 설치 포함)과 심화 3강·고정 소스 지도, CLI 기본/장애/볼륨 복구 수동 LAB, cloud-init·배포 설정 예시, 읽기 전용 관측 도구와 로컬 테스트; 실제 OpenStack 배포·HA·클라우드 검증은 별도 준비

- PostgreSQL 18 및 ClickHouse 26.8의 제품별 독립 단일 노드 Compose, 결정적으로 생성되는 합성 데이터, 기존 volume 선택 연결 지침
- Apache Kafka 4.3.1 단일 broker/controller KRaft Compose, 상태 관측 및 정확성 smoke 실습
- NATS 심화 과정, 고정 서버/SDK fixture와 운영 진단 지침, Core/JetStream 소스·Raft 원전·선택 원리 모형
- Sentry의 네트워크 없는 sampling 모델, Supabase의 18개 권한 기대 결과 fixture와 제품별 준비 지침
- Amplitude의 고정 버전 웹 SDK 앱·모바일 수동 실습·HTTP V2 진단 fixture, 수집/identity/차트 정합성 관측·사건별 복구 지침; 실제 SaaS·모바일 실행은 미검증
- ML 핵심 논문 11편·DL 핵심 논문 12편과 각각 CPU LAB 4개, 수학 기초·단계별 관문·LLM 연결 경로
- 벡터/행렬·미분·확률·최적화의 진단 12문항·해설·공식 보충 자료·수학 LAB 4개, ML 시스템 설계의 로컬 serving/계약 오류·품질 gate/rollback 실습
- LLM 핵심 논문 20편의 읽기·실험 지도, CPU 모형 6개와 단위 테스트, GPU/API 확장·재현 보고서 지침; Transformer는 DL과 같은 원전
- Spark의 로컬 배치·스트리밍 runner, 별도 UI·event log 준비 및 실행 계획 진단 지침과 선택 원리 모형
- Databricks의 관리형 환경 준비 지침·Delta SQL fixture·query/job·비용 진단 과제; 실행 환경 자체는 미제공
- Terraform/Terragrunt built-in 실제 테스트·로컬 2-unit 실습, plan/state·실행 로그·부분 실패 진단과 선택 원리 모형
- OpenSearch 정상 REST fixture·5개 단계형 사건 runner·query/지표 관측 runner, 별도 3→4노드 Compose·수동 확장/복구 카드; 실제 엔진 신규 시나리오 실행은 미검증
- Qdrant 단일/선택 3노드 Compose·실제 REST runner, 기능별 지도·nested/multivector/strict/alias/snapshot 수동 LAB·복제/일관성 사건; 실제 엔진 실행은 미검증
- MySQL 단일 노드 Compose·SQL fixture, Performance Schema/InnoDB 진단·소스·복구 연구와 선택 원리 모형
- OpenBao/Vault 통합 딥다이브: 공통 강의 00~08(두 제품 실측 LAB), 제품별 차이·전환 점검표, 격리 dev Compose·KV/ACL fixture·선택 원리 모형
- MCP 공식 SDK stdio fixture, 요청·오류·timeout 진단·명세/SDK 소스·호환성·선택 원리 모형
- 기술별 커리큘럼, 원리·실험 강의, 소스 탐색 지도, 단계별 평가
- 기초 SQL 문제/답안, 읽기 전용 내부 상태 관찰 SQL
- 실험 기록 양식과 통합 연구 프로젝트 요구사항

DB·메시징 트랙에서 OpenSearch·Qdrant 선택 복제 LAB 외의 복제 클러스터, Keeper, 다중 controller KRaft, CDC connector, Streams 애플리케이션, 지속 부하 생성기, 디버그 빌드, 모니터링 스택은 심화 단계에서 학습자가 구성할 과제입니다. 제품별 기본 Compose만으로 이 구성들이 만들어지지는 않습니다. DB와 Kafka Compose 사이에도 네트워크·connector가 자동 연결되지는 않습니다. GPU 관측 트랙은 별도로 [제한된 부하 생성기·모니터링 설정](ai-inference/gpu-observability/labs/README.md)을 제공합니다. 문서에 기재한 기대 관찰값과 실행 계획은 실측 결과와 구분합니다.

Sentry/Supabase의 hosted와 self-hosted 기능·버전·운영 책임은 동일하지 않습니다. 소스 읽기 snapshot과 실제 실행 이미지·SDK·CLI 버전을 분리해 기록합니다. 클라우드 계정·프로젝트 생성, 외부 telemetry 전송, 원격 migration·배포는 자동 수행하지 않습니다. 합성 데이터만 사용하고 실제 토큰·사용자 payload·실습에서 생성한 secret은 커밋하지 않습니다. Compose의 공개 dummy 자격 증명은 폐기 가능한 로컬 fixture용이며 실제 인증 정보로 재사용하지 않습니다.

기존 `sql/00_setup.sql`~`02_solutions.sql`은 입문 진단 및 워밍업 자료로 유지합니다. 기존 볼륨에는 바뀐 초기 데이터가 자동 반영되지 않습니다. 보존·재초기화 절차는 [환경 안내](databases/shared/environment.md)에 있습니다.
