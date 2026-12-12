# 실무 운영 학습: 실행·관측·진단·복구

[전체 지도](../STUDY_GUIDE.md) › 운영 지도

결제가 느려졌다는 연락을 받았습니다. 평소에 1초가 걸리던 화면이 5초가 됐다는 말과, 항상 5초쯤 걸렸다는 말은 전혀 다릅니다. 지금의 숫자와 나란히 놓고 볼 평소 기록이 먼저 필요합니다.

[Linux 모니터링 첫 실습](../observability/linux-monitoring/lessons/00-first-request.md)에서 주문 세 건으로 평소 기록을 만듭니다. [두 번의 지연을 진단하는 실습](../observability/linux-monitoring/lessons/07-drill.md)에서는 같은 입력으로 두 가설을 비교하고 회복 근거를 세 문장으로 남깁니다.

처음이라면 [전체 학습 지도](../STUDY_GUIDE.md)에서 고른 실습을 한 번 마치고, 같은 입력을 썼을 때의 결과와 걸린 시간을 적어 두세요. 아래에서 해당 제품을 찾은 뒤 조건을 하나만 바꿔 봅니다. 원래대로 돌렸을 때 결과와 시간도 돌아왔는지 확인하면 됩니다.

요청을 받는 프로세스가 아예 열리지 않았다면 [Linux 서비스 장애 실습](../foundations/posix-linux/lessons/07-incident-lab.md)에서 설정 누락과 접근 권한을 확인합니다. 백업 시간대에만 응답이 늦다면 [처리 시간과 CPU 비용을 나눠 보는 실습](../foundations/acceleration/labs/README.md)으로 이어가세요.

[기본 LAB 규격](../foundations/lab-contract.md)에 단계별 질문·결과물·조사 방법·완료 상태를 정의했습니다. 각 제품 README와 아래 운영 문서에는 제품별 기본 LAB 카드를 연결합니다. 28주 심화는 기본 LAB의 선수 과정이 아닙니다. MCP는 도구·프로토콜 LAB에 포함하고 LLM 논문 실험은 별도 경로로 둡니다.

모델과 제품 사이의 설계는 [ML 시스템 운영 경로](../ai-mlops/ml-systems/operations.md)로 연결합니다. feature/모델 버전·label 지연·서비스 오류·집단별 품질·배포/rollback을 나눠서 살펴봅니다. 작은 로컬 HTTP 실습과 실제 플랫폼 구성 과제도 구분합니다. Kubeflow·vLLM·llm-d는 별도 제품 LAB으로 포함합니다.

모델 실행 자원의 관측은 [GPU 관측·서빙/임베딩 LAB](../ai-inference/gpu-observability/README.md)으로 연결합니다. 사용자 지연→queue/tokenizer→runtime/KV→GPU/호스트를 따라 [지표](../ai-inference/gpu-observability/metrics.md), [PromQL/알림](../ai-inference/gpu-observability/dashboards.md), [증상별 진단](../ai-inference/gpu-observability/operations.md)을 다룹니다. [00–08 실행 LAB](../ai-inference/gpu-observability/labs/README.md)은 실제 부하 생성 → 동시 관측 → 제한/사건 → 복구 명령을 제공합니다. [실제 GPU 실행과 미검증 범위](../ai-inference/gpu-observability/validation.md)를 구분합니다.

여러 제품을 한 데이터센터에서 함께 감시하는 공통 기반은 [온프레미스 모니터링](../observability/onprem-monitoring/README.md)입니다. 서버·스위치·BMC·앱의 지표·로그·트레이스를 Prometheus·Loki·Tempo로 모으고 Alertmanager로 묶기·억제·침묵을 거쳐 알리며, [10 장애 훈련](../observability/onprem-monitoring/lessons/10-incident-drills.md)에서 감지 시간(TTD)을 재고 런북·포스트모템 양식을 채웁니다. 아래 제품별 운영 문서의 지표를 상시 수집할 때 이 스택을 재사용합니다.

## 왜 학습 경로를 바꾸는가

기존 “CPU 실험”은 제품 자체를 실행하는 것이 아니라 주로 Python으로 상태 전이를 계산하는 **원리 모형**이었습니다. GPU가 필요 없다는 실행 조건과 제품 실무 역량이라는 학습 목표를 혼동하기 쉬운 이름입니다. DB·broker·IaC 도구도 CPU에서 실행되므로 CPU/GPU로 커리큘럼을 분류하지 않습니다. 실제 CPU 사용률은 여전히 중요한 관측 지표입니다.

| 학습 유형 | 기본 경로 | 보조/확장 |
| --- | --- | --- |
| LLM 논문 | 기존 CPU 수학·알고리즘 실험과 독립 평가 | GPU/API 재현은 선택 확장, 기존 선호 유지 |
| DB·검색·메시징·처리 엔진 | 실제 엔진, 실행 계획·상태·로그·지표, 장애·복구 | 메모리 원리 모형은 이해가 막힐 때만 |
| 관리형 플랫폼·관측·제품 분석 | 허가된 환경의 UI/API/SQL, 제품별 운영 신호 | 계정/비용 없으면 정제된 기존 기록으로 진단 연습; 실측 완료와 구분 |
| OpenStack | 실제 클라우드의 VM·네트워크·볼륨·권한과 사용자 workload 검산 | DevStack/Kolla·다중 노드·HA는 별도 환경, 설계와 실측 구분 |
| Terraform·Terragrunt | 실제 CLI, plan/state·대상/승인·실행 로그·부분 실패 | 그래프/CAS 모형은 보조, 클라우드 생성은 별도 선택 |
| MCP | 실제 client/server, 요청 단위 계측·오류 층·권한·복구 | 합성 계약 모형 보조; 모델/GPU/API 불필요 |

기존 `offline_lab.py`·테스트·과거 `validation.md`는 삭제하지 않습니다. 코드 경로와 기록을 보존하되 **선택 원리 보조자료/회귀 테스트**로 재분류합니다. 테스트 수가 많다는 사실로 관측·운영·트러블슈팅 과제를 대체하지 않습니다.

이전 운영 문서 개편의 검사 결과는 [기존 검증 기록](validation.md)에 보존합니다. 기본 LAB 규격·제품별 카드·OpenSearch 실행형 추가의 검사는 [OpenSearch 검증 기록](../search/opensearch/labs/incident-validation.md)에, 웹·모바일 SDK 중심 제품 분석 트랙의 검사는 [Amplitude 검증 기록](../product-analytics/amplitude/labs/validation.md)에 분리합니다. 벡터 검색·복제·복구 트랙의 코드/구성과 실제 엔진 검증 경계는 [Qdrant 검증 기록](../search/qdrant/labs/validation.md)에서 확인합니다.

OpenStack의 문서·수집기 로컬 검사와 실제 클라우드 미실행 범위는 [OpenStack 검증 기록](../provisioning/openstack/labs/validation.md)에 별도로 기록합니다.

## 제품별 시작점

아래는 runbook과 학습 지침입니다. 모든 dashboard/exporter/장애 주입기가 자동 배포되어 있다는 뜻은 아닙니다. 각 문서의 “제공/수동 과제/실제 검증” 경계를 확인합니다.

| 제품 | 관측·진단에서 먼저 보는 것 |
| --- | --- |
| [Envoy](../service-network/project/operations.md) | listener·route·cluster·upstream·timeout/retry·active config; 직접 구성 LAB |
| [Cilium Gateway API](../service-network/project/operations.md) | Gateway/Route condition·참조·endpoint·외부 도달성·Hubble; 수동 LAB |
| [Istio](../service-network/project/operations.md) | proxy config·mTLS·principal·인가·ztunnel/waypoint 경로; 수동 LAB |
| [PostgreSQL](../databases/postgresql/operations.md) | active session·wait·blocking·계획·vacuum·복제/WAL |
| [ClickHouse](../databases/clickhouse/operations.md) | query log·parts/merges·memory·replication queue·Keeper |
| [MySQL](../databases/mysql/operations.md) | Performance Schema·lock·InnoDB·statement digest·복제 |
| [OpenSearch](../search/opensearch/operations.md) | shard allocation·heap/GC·rejection·index/search latency |
| [Qdrant](../search/qdrant/operations.md) | query/filter 계약·index/optimizer·메모리/IO·replica/consistency·snapshot 복구 |
| [Kafka](../streaming/kafka/operations.md) | lag·ISR·offline partition·request latency·생산자(producer) 오류 |
| [NATS](../streaming/nats/operations.md) | 소비자(consumer) pending/ACK·redelivery·slow 소비자·stream/storage·quorum |
| [Hadoop](../data-processing/hadoop/lessons/07-operations-incidents.md) | 파일을 읽을 수 있는지 확인한 뒤 손상된 블록과 복제본 수를 살펴봅니다. |
| [Ceph](../distributed-storage/ceph/lessons/11-recovery.md) | [디스크 정비](../distributed-storage/ceph/maintenance.md)와 [돌발 장애](../distributed-storage/ceph/incidents.md)를 구분하고, [앱별 경로](../distributed-storage/ceph/continuity.md)와 [작업 중 주문 기록](../distributed-storage/ceph/rehearsal.md)을 대조합니다. |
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
| [vLLM](../ai-inference/vllm/operations.md) | completion/stream·TTFT·queue·KV·VRAM·모델 계약·취소/재시작 |
| [llm-d](../ai-inference/llm-d/operations.md) | InferencePool·backend readiness·EPP/proxy·prefix/load·rollout/복구 |

[서비스 네트워킹 검증 기록](../service-network/reference/validation.md)에서 Envoy 강의 전체 실행과 Cilium·Istio 기본 기동 점검의 범위를 확인할 수 있습니다.

## 공통 실습 루프

장애 루프를 시작하기 전에 **합성 입력과 정답으로 정상 기능을 확인하고, 요청의 주요 단계와 그 단계를 볼 API/SQL/UI를 설명하며, 현재 환경의 제약을 적습니다.** 조사한 공식 설명과 실제 관측을 구분하고, 기준선 실패 시 장애를 추가하지 않습니다.

1. **대상 확인:** version·실제 endpoint·principal·namespace·edition·데이터 소유권·변경 범위를 기록합니다. 운영 계정이 연결된 도구에서 제공 예제를 그대로 실행하지 않습니다.
2. **기준선:** 동일한 합성 workload와 관측 구간에서 정상 결과·지연·오류·자원·관련 상태를 수집합니다. 단일 health 응답은 기준선의 일부입니다.
3. **증상 하나:** 예를 들어 p95 상승·lag 누적·lock 대기·403 증가·plan 실패 중 하나를 고릅니다. 관련 없는 실패를 동시에 넣지 않습니다.
4. **경쟁 가설:** 최소 두 원인을 구분할 수 있는 관측을 고릅니다. “CPU가 높다”에서 끝내지 말고 workload 증가·bad plan·retry·GC 등 해당 제품의 경로를 좁힙니다.
5. **원리·소스 연결:** 지표를 만든 자료구조·queue·lock·저장/전송 경로와 대조합니다. 상관관계만으로 원인을 확정하지 않습니다.
6. **조치:** 변경 하나와 예상 효과·부작용·되돌리는 방법을 먼저 씁니다. 읽기 전용 진단에서 변경 작업으로 넘어갈 때 권한을 다시 확인합니다.
7. **회복 확인:** 원래 workload로 재검증하고 정확성·오류율·tail·backlog·권한이 같이 회복됐는지 확인합니다. process 재시작이나 오류 메시지 소멸만으로 완료하지 않습니다.

[장애 보고 양식](../foundations/templates/incident-report.md)에 기준선·실패·조치 후 값을 나란히 남깁니다. 기존 [실험 방법](../foundations/experiment-method.md)의 독립 정답·반증·반복 원칙을 그대로 적용합니다.

## 지표를 읽는 계약

- **counter:** 동일 대상의 누적값 차이/시간으로 rate를 계산합니다. restart/reset·label 변경을 먼저 처리하며 음수 차이를 처리량으로 쓰지 않습니다.
- **gauge:** 현재 pending·연결 수·heap 등은 관측 시점의 상태입니다. 이름에 `total`이 없어도 의미를 확인하고, gauge를 누적 counter처럼 해석하지 않습니다.
- **latency:** 단위와 측정 시작/끝, 표본 수·sampling·성공/실패 포함 여부를 기록합니다. 여러 instance p99의 단순 평균은 전체 p99가 아닙니다.
- **오류율:** 오류 분류와 분모를 고정합니다. 요청 수·유효 요청 수·trace 표본 수·고유 사용자 수는 서로 다른 분모입니다. 의도적 거부 실습은 실제 장애와 구분합니다.
- **capacity/lag:** 절대량뿐 아니라 유입률·처리율·최고 오래된 항목의 나이·여유 공간을 같이 봅니다. 사용률 하나를 모든 제품의 보편적 임계값으로 쓰지 않습니다.
- **부재:** 지표 미제공·권한 부족·extension 비활성·수집 지연은 0이 아닙니다. exporter 이름과 native API 필드의 변환도 기록합니다.

학습용 관측 구간은 예를 들어 정상 60초 → 제한된 재현 60초 → 회복 60초로 정할 수 있습니다. 제품 startup·retention·batch 주기에 맞춰 바꾸고, 이를 운영 SLO/경보 임계값으로 복사하지 않습니다. 운영 경보는 실제 사용자 영향과 정상 분포·보존/오류 예산에 근거해야 합니다.

## 안전과 완료 기준

읽기 전용 API도 부하·권한·민감 정보 위험이 있습니다. 쿼리에 행수/시간 제한을 두고 payload·token·query literal·state/plan 원문을 공유하지 않습니다. `EXPLAIN ANALYZE`, Terraform plan, 일부 진단 도구는 이름과 달리 실행/부작용이 있으므로 제품별 주의사항을 따릅니다. 부하·disk-full·quorum 상실·권한 변경은 전용 폐기 환경에서만 수동 선택합니다. 자동 cloud 생성·모니터링 포트 공개·운영 장애 주입은 하지 않습니다.

기존 28주·14모듈의 이론·소스 깊이는 유지합니다. 기본 LAB은 **정상 기능·정답 + 동작 설명 + 직접 관측한 기준선 + 제약 + 서로 다른 증상 2개 + 원인을 가르는 증거 + 조치/회복 비교**를 요구합니다. 정상 기능만 익힌 상태도 단계별 성과로 남기되 전체 기본 LAB 완료와 구분합니다. 정답 데이터·권한 불변식이 깨진 성능 개선은 통과하지 않습니다.

환경이 없으면 “원리 학습” 또는 “제공된 기록을 이용한 진단 연습”으로 제출할 수 있습니다. 실제 제품 검증·운영 완료와 같은 상태를 부여하지 않습니다. DB·broker를 모두 설치하거나 모든 cloud 계정을 만들 필요는 없으며 업무 우선순위의 트랙 하나부터 선택합니다.

## 다른 카테고리와의 연결

| 카테고리 | 연결되는 주제 |
| --- | --- |
| [학습 가이드](../foundations/README.md) | 실습 준비·실험 방법·보고서 양식 |
| [통합 연구](../capstones/README.md) | 여러 제품의 장애·복구 연구 |

[전체 카테고리 지도](../STUDY_GUIDE.md#카테고리-지도)
