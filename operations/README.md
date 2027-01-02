# 장애 진단

[전체 학습 지도](../STUDY_GUIDE.md) · [제품별 시작점](#제품별-시작점) · [운영 실습 보고서](../foundations/templates/incident-report.md)

결제 화면이 뜨는 데 5초가 걸렸습니다. 평소에는 1초였는지, 늘 5초였는지에 따라 조사할 내용이 달라집니다. 먼저 같은 입력으로 정상일 때의 결과와 시간을 기록하세요.

## 어떤 증상이 보이나요?

[가상 서점 장애 진단 8편 / Eight bookstore incidents](../job-interview/systems/README.md) · [실습 준비 / Setup](../job-interview/systems/labs/README.md)

| 증상 | 처음 확인할 것 |
| --- | --- |
| 간헐적인 502 / Intermittent 502 | [연결과 헤더 시간 / Connection and header times](../job-interview/systems/posts/01-gateway.md) |
| 디스크 공간 부족 / Disk full | [삭제 뒤의 파일 참조 / Open references](../job-interview/systems/posts/03-log.md) |
| 새 연결 실패 / New connections fail | [워커의 파일과 소켓 / Worker files and sockets](../job-interview/systems/posts/04-sockets.md) |
| PHP 화면 지연 / Slow PHP pages | [대기열과 워커 / Queue and workers](../job-interview/systems/posts/06-php.md) |
| 서비스가 시작되지 않습니다. | [Linux 서비스 장애 실습](../foundations/posix-linux/lessons/07-incident-lab.md)에서 설정 파일과 접근 권한을 살펴봅니다. |
| 주문 조회가 느려졌습니다. | [평소 응답 시간](../observability/linux-monitoring/lessons/00-first-request.md)을 기록하고 [계산에 쓴 시간과 기다린 시간](../observability/linux-monitoring/lessons/07-drill.md)을 구분합니다. |
| 백업 중에만 응답이 늦습니다. | [하드웨어 가속 실습](../foundations/acceleration/labs/README.md)에서 완료 시간과 CPU 사용량을 따로 비교합니다. |
| AI 응답의 첫 단어가 늦게 나옵니다. | [GPU 관측](../ai-inference/gpu-observability/operations.md)에서 대기열과 실제 실행 시간을 구분하고 [모델과 서비스의 버전](../ai-mlops/ml-systems/operations.md)을 대조합니다. |
| 여러 서버에서 알림이 함께 옵니다. | [온프레미스 장애 훈련](../observability/onprem-monitoring/lessons/10-incident-drills.md)에서 최초 증상과 후속 알림의 시각을 비교합니다. |

## 진단 순서

1. **재현하기** — 실습 환경에서 문제가 생긴 입력을 다시 실행합니다. 정상일 때와 지금의 결과, 오류, 걸린 시간을 나란히 적습니다.
2. **원인 좁히기** — 가능성 두 가지를 적고 둘을 구분할 증거를 찾습니다. 예를 들어 요청이 많아졌는지, 같은 요청 한 건이 오래 걸리는지 비교합니다.
3. **회복 확인하기** — 바꿀 조건 한 가지와 되돌리는 방법을 먼저 정합니다. 조치 후 같은 입력을 보내 결과와 응답 시간이 모두 회복됐는지 확인합니다.

장애 재현은 별도 실습 환경에서 진행하세요. 정상 상태부터 확인하기 어렵다면 [기본 실습 순서](../foundations/lab-contract.md)를 먼저 읽습니다. 확인한 값은 [운영 실습 보고서](../foundations/templates/incident-report.md)에 남기세요.

## 제품별 시작점

제품 이름을 누르면 해당 과정의 진단 방법이 열립니다. 수집 도구를 따로 설치해야 하는 경우에는 지표가 실제로 들어오는지 먼저 확인하세요.

| 제품 | 관측·진단에서 먼저 보는 것 |
| --- | --- |
| [Envoy](../service-network/project/operations.md) | listener·route·cluster·upstream·timeout/retry·active config; 직접 구성 LAB |
| [Cilium Gateway API](../service-network/project/operations.md) | Gateway/Route condition·참조·endpoint·외부 도달성·Hubble; 수동 LAB |
| [Istio](../service-network/project/operations.md) | proxy config·mTLS·principal·인가·ztunnel/waypoint 경로; 수동 LAB |
| [DuckDB](../databases/duckdb/lessons/06-python-operations.md) | 파일 잠금, CSV 입력 오류, 메모리 부족과 백업 상태를 확인합니다. |
| [Neo4j](../databases/neo4j/lessons/05-operations.md) | 교착 상태와 메모리 한도를 살펴보고 백업에서 복구할 수 있는지 점검합니다. |
| [PostgreSQL](../databases/postgresql/operations.md) | active session·wait·blocking·계획·vacuum·복제/WAL |
| [ClickHouse](../databases/clickhouse/operations.md) | query log·parts/merges·memory·replication queue·Keeper |
| [MySQL](../databases/mysql/operations.md) | Performance Schema·lock·InnoDB·statement digest·복제 |
| [OpenSearch](../search/opensearch/operations.md) | shard allocation·heap/GC·rejection·index/search latency |
| [Qdrant](../search/qdrant/operations.md) | query/filter 계약·index/optimizer·메모리/IO·replica/consistency·snapshot 복구 |
| [Kafka](../streaming/kafka/operations.md) | lag·ISR·offline partition·request latency·생산자(producer) 오류 |
| [NATS](../streaming/nats/operations.md) | 소비자(consumer) pending/ACK·redelivery·slow 소비자·stream/storage·quorum |
| [Hadoop](../data-processing/hadoop/lessons/07-operations-incidents.md) | 파일을 읽을 수 있는지 확인한 뒤 손상된 블록과 복제본 수를 살펴봅니다. |
| [Ceph](../distributed-storage/ceph/lessons/11-recovery.md) | [디스크 정비](../distributed-storage/ceph/maintenance.md)와 [돌발 장애](../distributed-storage/ceph/incidents.md)를 구분하고, [앱별 경로](../distributed-storage/ceph/continuity.md)와 [작업 중 주문 기록](../distributed-storage/ceph/rehearsal.md)을 대조합니다. [데몬별 변경 조건과 실습](../distributed-storage/ceph/lessons/12-daemons.md)에서 프로세스만 교체하는 경우를 살펴봅니다. |
| [Okta](../identity/okta/lessons/07-operations-incidents.md) | 로그인에 실패한 시각과 기록을 대조하고 키 교체나 요청 제한의 영향을 확인합니다. |
| [Spark](../data-processing/spark/operations.md) | SQL/DAG/Stage·task skew·shuffle/spill·GC·streaming backlog |
| [Databricks](../data-processing/databricks/operations.md) | query profile·job timeline·권한·compute·freshness·비용 |
| [Sentry](../observability/sentry/operations.md) | 사용자 영향·오류·trace·release·ingestion/drop·sampling |
| [Amplitude](../product-analytics/amplitude/operations.md) | 앱 행동 원장·SDK queue/전송·수집 오류·identity·funnel/retention·schema/volume |
| [Supabase](../platforms/supabase/operations.md) | DB/pool·Auth·RLS·Realtime·Storage별 실패 층 |
| [OpenBao](../secrets-management/openbao/operations.md) | seal/health·auth·lease·audit·storage/Raft |
| [Vault](../secrets-management/vault/operations.md) | seal/standby·policy·lease·audit·storage/Raft·edition |
| [OpenStack](../provisioning/openstack/operations.md) | project scope·배치/포트·SG/FIP·guest readiness·volume attachment·데이터 검산 |
| [Terraform](../provisioning/terraform/operations.md) | plan 결과·lock 대기·provider 지연·drift·부분 적용 |
| [Terragrunt](../provisioning/terragrunt/operations.md) | 선택 unit·dependency·실행 시간·실패/조기 종료·서로 다른 state |
| [MCP](../ai-agents/mcp/operations.md) | transport/RPC/tool/business 오류·timeout·종료·권한/부작용 |
| [Kubeflow](../ai-mlops/kubeflow/operations.md) | 파드/PVC·인증/권한·Pipeline task·artifact·Katib Trial·KServe 응답/모델 버전 |
| [분산 학습](../ai-mlops/distributed-training/lessons/01-slurm.md) | 노드 상태를 확인한 뒤 [일부 작업만 늦어지는 상황](../ai-mlops/distributed-training/lessons/02-collectives.md)을 구분합니다. |
| [LiteLLM](../ai-inference/litellm/learning-path.md) | 공급자별 오류와 대체 경로를 확인하고 가상 키의 예산 한도를 점검합니다. |
| [vLLM](../ai-inference/vllm/operations.md) | completion/stream·TTFT·queue·KV·VRAM·모델 계약·취소/재시작 |
| [llm-d](../ai-inference/llm-d/operations.md) | InferencePool·backend readiness·EPP/proxy·prefix/load·rollout/복구 |

[서비스 네트워킹 검증 기록](../service-network/reference/validation.md)에서 Envoy 강의 전체 실행과 Cilium·Istio 기본 기동 점검의 범위를 확인할 수 있습니다.

<a id="공통-실습-루프"></a>
<a id="지표를-읽는-계약"></a>

## 지표를 해석할 때

- **누적 횟수**는 같은 대상에서 두 번 읽은 값의 차이를 경과 시간으로 나눠 초당 발생 횟수로 바꿉니다. 값이 줄었다면 재시작이나 수집 대상 변경부터 확인합니다.
- **현재 상태**를 나타내는 연결 수나 대기열 길이는 그 시점의 값으로 비교합니다.
- **응답 시간**은 측정 시작점과 끝점, 단위, 표본 수를 맞춥니다. 서버마다 가장 느린 1%의 경계값(p99)을 구해 단순 평균하면 전체 요청의 p99와 달라질 수 있습니다.
- **오류율**은 오류로 분류한 조건과 전체 요청 수를 함께 적습니다. 권한 확인을 위해 의도적으로 거부된 요청은 따로 셉니다.
- **처리 지연**이 늘면 새로 들어오는 양과 처리하는 양, 가장 오래 기다린 항목의 대기 시간을 대조합니다.
- **빈 그래프**는 수집이 중단됐을 수도 있습니다. 0으로 기록하기 전에 수집 시각과 권한, 지표 이름을 확인합니다.

예를 들어 정상일 때, 문제가 생겼을 때, 조치한 뒤에 각각 60초씩 관측할 수 있습니다. 실제 구간은 제품의 시작 시간과 데이터 수집 주기에 맞추세요.

## 안전과 완료 기준

운영 계정과 분리된 실습 환경을 사용합니다. 변경은 한 번에 하나씩 적용하고, 필요한 권한과 되돌릴 방법을 먼저 확인합니다. 보고서에는 인증 정보나 민감한 원문을 넣지 마세요.

[기본 실습](../foundations/lab-contract.md)을 마치려면 정상일 때의 동작과 제약을 설명하고 서로 다른 두 증상을 관찰합니다. 각 증상의 원인을 구별한 근거와 조치 후의 결과를 제시하세요. 실행 시간이 줄어도 정답이나 접근 권한이 달라졌다면 원인을 다시 확인합니다.

<a id="왜-학습-경로를-바꾸는가"></a>
<a id="다른-카테고리와의-연결"></a>

## 검증 범위와 다음 단계

모형이나 예제 기록으로 진단한 경우에는 보고서에 그 범위를 적으세요. [운영 실습 검증 기록](validation.md)과 [교재 점검 기록](documentation-validation.md)에서 앞서 확인한 범위를 볼 수 있습니다.

여러 시스템을 연결해 장애와 복구를 검증하려면 [실전 프로젝트](../capstones/README.md)에서 주제를 고르세요.
