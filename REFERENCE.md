# 실습 환경과 심화 과정 안내

[처음으로](README.md) · [학습 지도](STUDY_GUIDE.md) · [실습 목록](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/)

고른 강의에서 직접 명령을 실행할 때 펼쳐 보세요. 먼저 [작업할 폴더와 실행 도구](#실습-환경과-compose-위치)를 찾고, 기본 예제에서 예상한 값이 나오면 [운영 실습](#첫-실습-제품-관측과-트러블슈팅)을 골라 보세요. [시간 계획](#시간-계획)은 한 주제를 몇 달에 걸쳐 깊게 공부할 때 쓰는 선택 일정입니다.

## 실습 환경과 Compose 위치

운영체제 실습은 [Ubuntu Server 24.04 환경](foundations/posix-linux/environment.md)에서 시작합니다. [NUMA 실습](foundations/numa/environment.md)은 CPU와 메모리 배치를 관찰합니다. 이어지는 [하드웨어 가속 실습](foundations/acceleration/environment.md)에서는 직접 부팅할 이미지의 빌드 환경과 성능을 측정할 장비를 구분합니다.

아래 8개 제품은 **제품 폴더 바로 아래**에 `compose.yaml`이 있습니다. Hadoop 등 `labs/` 안에 실행 파일을 둔 과정은 [도구별 추가 준비](#도구별-추가-준비)를 확인하세요. 프로젝트·기본 network·volume의 수명 주기를 분리하며 필요한 제품만 실행합니다. PG·ClickHouse에는 기존 데이터 연결용 선택 override가 각각 하나씩 별도로 있습니다. 아래 목록은 기본 실행 구성의 위치이며 이미지 다운로드·엔진 기동·운영 검증이 완료됐다는 뜻은 아닙니다.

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

### 도구별 추가 준비

- **Linux 모니터링**은 [실습 준비](observability/linux-monitoring/README.md#실습-준비)에서 시작합니다. Linux나 WSL2에서 Bash와 Python 표준 라이브러리로 주문을 조회합니다. Docker나 관리자 권한은 필요 없습니다. [실측 기록과 범위](observability/linux-monitoring/labs/validation.md)도 함께 확인하세요.

- **Ceph** [설치 없이 사본 배치 보기](distributed-storage/ceph/lessons/00-why-ceph.md)부터 시작합니다. [열두 가지 원리 실습](distributed-storage/ceph/labs/README.md)은 Python 표준 라이브러리를 사용합니다. 실제 클러스터 구축에는 격리된 가상 머신과 전용 빈 디스크가 따로 필요합니다.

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
- **Databricks** 00~07은 [내 PC에서 실행](data-processing/databricks/labs/README.md)할 수 있습니다. 실제 클라우드 권한과 비용을 확인하는 단계에서만 해당 환경을 따로 준비합니다.
- **ML·DL·LLM 논문:** [ML/DL CPU 환경](ai-models/shared/environment.md)과 [LLM CPU 환경](ai-models/llm-paper-lab/environment.md)은 Python으로 실행합니다. ML/DL은 실제 작은 모델 학습을 포함하고 기존 LLM은 수학 모형입니다. GPU/API는 선택 확장이며 DB Compose와 독립적입니다.
- **수학·ML 시스템 설계:** [수학 LAB](ai-models/math/labs/README.md)은 오프라인 검산, [시스템 LAB](ai-mlops/ml-systems/labs/README.md)은 명시적 `--run`에서 짧게 실행하는 loopback HTTP 서비스입니다. 외부 모델/API·cloud·별도 Compose는 필요 없습니다. 두 실험의 목적과 실행 경계는 다릅니다.

**운영 지침이 있다는 것과 관측 환경이 준비됐다는 것은 다릅니다.** exporter·dashboard·Prometheus/Grafana·지속 부하는 일괄 제공하지 않습니다. 다중 노드는 OpenSearch·Qdrant 선택 LAB 외에는 해당 트랙에서 추가 구성해야 합니다. 각 트랙의 실제 실행 기록과 미검증 범위를 확인하고, 별도 준비가 필요한 실습은 준비 전까지 실행 완료로 표시하지 않습니다. 특히 NATS 지속 관측과 Spark UI는 위 기본 runner 실행만으로 제공되지 않습니다.

## 시간 계획

[서비스 네트워킹](service-network/curriculum.md)은 **세 기술을 연결하는 총 28주·336시간**의 선택 과정입니다. [Envoy](service-network/envoy/README.md) → [Cilium Gateway API](service-network/cilium-gateway/README.md) → [Istio](service-network/istio/README.md)를 배우고 《Istio in Action》의 주제와 ambient/waypoint 보완 학습을 연결합니다. 기존 기간에 자동 합산하지 않습니다. Envoy 기본 실습은 전체 실행 기록이 있습니다. Cilium Gateway API와 Istio는 자동 점검에서 기동과 기본 응답을 확인했으며, 각 강의의 전체 실행 여부는 검증 기록에서 구분합니다. [환경·버전](service-network/environment.md), [검증 범위](service-network/reference/validation.md)를 확인합니다.

아래는 **심화 학습 계획**입니다. 기본 LAB을 시작하기 위해 28주 과정을 먼저 마칠 필요는 없습니다. 제품 하나를 골라 정상 기능·동작 설명·관측·제약과 대표 사건 두 개를 경험한 뒤, 필요한 모듈로 깊이를 확장합니다.

데이터베이스 두 트랙은 공통 기반 8주 + PostgreSQL 28주 + ClickHouse 28주 + 통합 연구 8주, 총 **72주·약 864시간**입니다. Kafka까지 순차로 포함하면 공통 기반 8주 + PostgreSQL 28주 + Kafka 28주 + ClickHouse 28주 + 통합 연구 8주, 총 **100주·약 1,200시간**을 기준으로 합니다. 공통 기반과 통합 연구는 한 번만 이수합니다.

주 12시간 가정이며 기간은 보장치가 아닙니다. 이미 익힌 내용은 진단 과제를 통과하면 줄이고, 복구·분산 실험에 실패하면 해당 모듈을 반복합니다.

Sentry와 Supabase도 각각 **28주·14모듈·약 336시간**의 선택 트랙입니다. 백엔드·보안·관측이 우선이면 PostgreSQL → Supabase → Sentry → 보안·관측 앱 연구를 선택할 수 있습니다. 이 3트랙 경로도 공통 8주 + 트랙 84주 + 선택한 캡스톤 8주 = 100주입니다. 통합 연구 주제를 모두 필수로 더하지 않습니다. 기존 다섯 제품(PostgreSQL·ClickHouse·Kafka·Sentry·Supabase)을 모두 순차 이수하는 경우에만 공통 8주 + 140주 + 선택 캡스톤 8주 = **156주·약 1,872시간**입니다. 모든 트랙을 끝내야 실무에 적용할 수 있다는 뜻은 아닙니다.

LLM 논문 실험은 별도의 **28주·336시간 선택 트랙**입니다. [논문 20편](ai-models/llm-paper-lab/papers.md)을 원리·구현·평가와 연결하며 CPU 오프라인부터 시작합니다. 기존 156주 경로에 자동으로 더하지 않으며 GPU/API는 필요할 때만 확장합니다. 행렬·미분·확률·Python은 별도 선수 지식입니다.

처음부터 이어 배우는 [ML → DL → LLM](ai-models/roadmap.md)은 **ML 16주·192시간 + DL 20주·240시간 + LLM 28주·336시간 = 64주·768시간**입니다. 선택 기초 4주까지 포함하면 68주·816시간입니다. 기간 대신 단계별 검산/평가 관문으로 진입하며 기존 제품별 경로에 자동 가산하지 않습니다.

[수학 보충](ai-models/math/README.md)의 4주는 빠른 진단/순환 예산입니다. 처음 배우는 영역은 추가 학습한 뒤 재검산하고 복귀합니다. [ML 시스템 설계](ai-mlops/ml-systems/curriculum.md)는 ML 기본 이후 병행할 수 있는 별도 **16주·192시간 선택 과정**이며 64주에 자동 합산하지 않습니다. 참고한 Stanford CS329S는 공개 Winter 2022 자료이며 우리 과정은 독자 설계입니다.

Spark와 Databricks도 각각 **28주·14모듈·336시간**의 선택 트랙입니다. [분산 처리 경로](data-processing/README.md)는 Spark 원리 → Databricks 플랫폼 순서를 권장하며, 두 트랙만 순차로 56주입니다. 공통 기초·선택 8주 통합 연구는 별도이고 기존 경로에 자동 가산하지 않습니다. Spark 4.3.0 로컬 실습과 Databricks Runtime의 관리형 기능을 동일 환경으로 취급하지 않습니다.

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
| Okta | [내 PC에서 Keycloak 준비](identity/okta/labs/README.md) | [로그인·권한·계정 동기화 문제](identity/okta/lessons/07-operations-incidents.md) |
| Hadoop | [Hadoop 3.5.0 Compose 클러스터](data-processing/hadoop/labs/README.md) | [노드 손실·손상 복제본·디커미션·복구 멈춤 훈련](data-processing/hadoop/lessons/07-operations-incidents.md) |
| Ceph | [저장 위치와 사본 수 실습](distributed-storage/ceph/labs/README.md) | [장애와 복구](distributed-storage/ceph/lessons/11-recovery.md) |
| Spark / Databricks | [실제 Spark](data-processing/spark/labs/README.md), [내 PC에서 준비](data-processing/databricks/labs/README.md) | [Spark UI·skew·spill](data-processing/spark/operations.md), [query/job·권한·비용](data-processing/databricks/operations.md) |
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
- Qdrant 단일/선택 3노드 Compose·실제 REST runner, 기능별 지도·nested/multivector/strict/alias/snapshot 수동 LAB·복제/일관성 사건; [기본 실습 검증 범위](search/qdrant/labs/README.md) 확인
- MySQL 단일 노드 Compose·SQL fixture, Performance Schema/InnoDB 진단·소스·복구 연구와 선택 원리 모형
- OpenBao/Vault 통합 딥다이브: 공통 강의 00~08(두 제품 실측 LAB), 제품별 차이·전환 점검표, 격리 dev Compose·KV/ACL fixture·선택 원리 모형
- MCP 공식 SDK stdio fixture, 요청·오류·timeout 진단·명세/SDK 소스·호환성·선택 원리 모형
- 기술별 커리큘럼, 원리·실험 강의, 소스 탐색 지도, 단계별 평가
- 기초 SQL 문제/답안, 읽기 전용 내부 상태 관찰 SQL
- 실험 기록 양식과 통합 연구 프로젝트 요구사항

DB·메시징 트랙에서 OpenSearch·Qdrant 선택 복제 LAB 외의 복제 클러스터, Keeper, 다중 controller KRaft, CDC connector, Streams 애플리케이션, 지속 부하 생성기, 디버그 빌드, 모니터링 스택은 심화 단계에서 학습자가 구성할 과제입니다. 제품별 기본 Compose만으로 이 구성들이 만들어지지는 않습니다. DB와 Kafka Compose 사이에도 네트워크·connector가 자동 연결되지는 않습니다. GPU 관측 트랙은 별도로 [제한된 부하 생성기·모니터링 설정](ai-inference/gpu-observability/labs/README.md)을 제공합니다. 문서에 기재한 기대 관찰값과 실행 계획은 실측 결과와 구분합니다.

Sentry/Supabase의 hosted와 self-hosted 기능·버전·운영 책임은 동일하지 않습니다. 소스 읽기 snapshot과 실제 실행 이미지·SDK·CLI 버전을 분리해 기록합니다. 클라우드 계정·프로젝트 생성, 외부 telemetry 전송, 원격 migration·배포는 자동 수행하지 않습니다. 합성 데이터만 사용하고 실제 토큰·사용자 payload·실습에서 생성한 secret은 커밋하지 않습니다. Compose의 공개 dummy 자격 증명은 폐기 가능한 로컬 fixture용이며 실제 인증 정보로 재사용하지 않습니다.

기존 `sql/00_setup.sql`~`02_solutions.sql`은 입문 진단 및 워밍업 자료로 유지합니다. 기존 볼륨에는 바뀐 초기 데이터가 자동 반영되지 않습니다. 보존·재초기화 절차는 [환경 안내](databases/shared/environment.md)에 있습니다.

## 함께 읽을 자료

- [기본 LAB 진행 규격](foundations/lab-contract.md): 정상 동작·원리·관측·제약을 먼저 배우고 대표 사건을 진단·복구하는 공통 순서
- [LAB 표준](foundations/lab-standard.md)과 [LAB 운영 방침](foundations/lab-operations.md): 모든 코스 LAB의 공통 형식(`labs/lab.yaml`, `lab_up`·`lab_down`·`lab_check`, 공통 러너, CI)과 추가·검증·폐기 규칙. 코스별 비용·실행 환경·검증 상태는 사이트의 [LAB 목록](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/)에 모여 있습니다
- [실험 방법](foundations/experiment-method.md): 재현성, 측정 오차, 정확성 oracle, 반증
- [전체 실습 환경 지도](#실습-환경과-compose-위치): 제품별 Compose 위치, 대체 실행 방식, 관측 환경의 제공 범위
- [PostgreSQL·ClickHouse 환경](databases/shared/environment.md): 제품별 DB Compose 실행 명령, 버전 고정, 데이터 보존·기존 환경 전환
- [링크 검사](scripts/check_links.py): `python3 scripts/check_links.py`로 문서 안의 상대 링크와 앵커를 확인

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
| Linux 모니터링 | [한 대에서 시작하는 8강](observability/linux-monitoring/README.md) · 기준선 → CPU·메모리·디스크·TCP → 자원 제한 → 로그·회복 | 같은 응답 시간 안에서 계산과 대기를 구별하고 원인을 가르는 증거를 찾기 |
| 리눅스 성능 관측 | [eBPF](observability/ebpf/README.md): bpftrace → BCC 도구 → 시나리오 → Prometheus | 앱 로그·`top`이 못 보는 프로세스·파일·네트워크·디스크·CPU 대기를 커널에서 직접 측정 |
| 온프레미스 모니터링 | [온프레미스 모니터링](observability/onprem-monitoring/README.md): 서버·스위치·BMC 지표 → 서비스 디스커버리 → 로그·트레이스 → 알림·HA → Zabbix 비교 → 장애 훈련, 이후 eBPF로 커널 수준 원인 분석 | 클라우드 관리형 모니터링이 없는 데이터센터에서 수집·저장·알림을 직접 구성하고 감지 시간을 잰다 |
| Lakehouse | [Spark](data-processing/spark/learning-path.md) → [Databricks](data-processing/databricks/learning-path.md) → Lakehouse 연구 | 실행 엔진 이해 후 관리형 권한·배포·비용으로 확장 |
| 분산 저장과 계산 | [Hadoop](data-processing/hadoop/learning-path.md) 00~05 → [Spark on YARN](data-processing/hadoop/lessons/06-spark-on-yarn.md) → [쓰기 결과 비교](data-processing/spark/lessons/08-tables-writes.md) | 파일 위치와 계산 위치를 연결한 뒤 결과 파일 수를 예측 |
| 비밀 관리 | Vault·OpenBao 통합 강의 00~08 → 제품 비교·전환 | 같은 API로 배우고 제품/edition 지원 차이를 따로 확인 |
| ID·접근 관리 | [Okta](identity/okta/learning-path.md): 명부 → OIDC → SAML → 세션·MFA → API 보호 → SCIM → 운영, 이후 비밀 관리로 비밀값·토큰 보관 | 로그인 한 번이 토큰·어설션·앱 계정으로 이어지는 흐름을 표준(OIDC·SAML·SCIM) 단위로 확인 |
| ML·DL·LLM 원리 | 수학 → ML → DL → LLM 논문, ML 이후 ML systems 병행 | 수식·학습·평가를 먼저 검산 |
| GPT 학습과 서빙 | DL 기초 → tiny GPT CPU 학습/export → vLLM GPU → llm-d CPU router → GPU backend | 모델 생성과 추론·라우팅을 별도 관문으로 확인 |
| Kubeflow | 환경 선택 → CPU 기본 8회 → GPT-2 × Kubeflow | 작은 모델로 플랫폼을 익힌 뒤 직접 학습기를 연결 |
| GPU 성능 조사 | vLLM 등 정상 서버 → GPU 관측 L0–L4 → profiler/분산 | 정상 응답과 측정 경로를 확보하고 병목을 조사 |

Kubeflow와 vLLM/llm-d는 서로의 필수 설치 조건이 아닙니다. GPU가 없으면 tiny GPT CPU 학습과 llm-d simulator 경로를 진행할 수 있으며 실제 GPU 서빙 단계는 별도 관문으로 남깁니다.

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
