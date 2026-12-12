# 관측 — 오류·Linux·커널·데이터센터·GPU 지표

[전체 지도](../STUDY_GUIDE.md) › 관측

“결제할 때 가끔 멈춰요.” 같은 증상을 듣고도 살펴볼 곳은 여러 군데입니다. 오류 화면이 떴다면 [Sentry](sentry/learning-path.md)로 어느 코드에서 멈췄는지 찾습니다. 여러 서버가 한꺼번에 느려졌다면 [모니터링 실습](onprem-monitoring/lessons/00-overview.md)에서 같은 시간대의 기록을 나란히 놓고 봅니다.

오류 기록도 없고 서버가 바빠 보이지도 않는데 여전히 느리다면 어떨까요? [eBPF](ebpf/lessons/00-overview.md)를 이용하면 리눅스 안에서 프로그램이 파일이나 네트워크를 기다린 시간을 조사할 수 있습니다. 모델 서버라면 [GPU 관측](../ai-inference/gpu-observability/learning-path.md)도 함께 살펴보세요.

## Linux 모니터링 시작점

서버 한 대에서 먼저 [주문 세 건의 응답 시간](linux-monitoring/lessons/00-first-request.md)을 재 보세요. 똑같이 120ms가 걸려도 CPU를 쓴 시간은 크게 다를 수 있습니다. Linux나 WSL2의 일반 사용자 터미널에서 시작합니다.

- [기초 8강과 심화 8강](linux-monitoring/README.md) · [CPU와 실행 대기](linux-monitoring/lessons/01-cpu.md) · [메모리](linux-monitoring/lessons/02-memory.md) · [디스크](linux-monitoring/lessons/03-storage.md) · [TCP](linux-monitoring/lessons/04-network.md)
- [그룹 제한과 압박](linux-monitoring/lessons/05-pressure.md) · [로그와 시계열](linux-monitoring/lessons/06-timeline.md) · [두 가지 지연을 진단하고 회복 확인](linux-monitoring/lessons/07-drill.md)
- [Brendan Gregg의 Systems Performance 2판과 함께 읽기](linux-monitoring/README.md#systems-performance) · [USE 방법](linux-monitoring/lessons/08-use.md) · [p99 벤치마크](linux-monitoring/lessons/13-benchmark.md) · [Ftrace와 BPF](linux-monitoring/lessons/14-scheduler.md)

## 분산 시스템 성능 분석 시작점

재고가 먼저 도착해도 결제 조회가 끝나야 주문을 보여 줄 수 있습니다. [주문 한 건을 병렬로 처리](distributed-performance/lessons/00-orders.md)해 보고, [임계 경로](distributed-performance/lessons/06-critical-path.md)를 따라 어느 구간을 줄일지 결정합니다.

- [분산 시스템 성능 분석 16강](distributed-performance/README.md) · [전체 p99](distributed-performance/lessons/03-histograms.md) · [OpenTelemetry 문맥 전파](distributed-performance/lessons/04-context.md) · [DB 연결과 SQL](distributed-performance/lessons/09-database.md) · [Kafka 지연](distributed-performance/lessons/10-kafka.md)
- [Docker로 주문 API 세 대 실행](distributed-performance/labs/stack.md) · [실측 결과](distributed-performance/labs/validation.md) · [장애 분석과 회복 보고](distributed-performance/lessons/15-incident.md)

## 온프레미스 모니터링 시작점

Docker Compose로 만든 가상 데이터센터(서버 4대, 스위치 2대, BMC 2대, CMDB)를 Prometheus·Loki·Tempo·Grafana·Alertmanager·Thanos로 감시하고, 같은 데이터센터를 Zabbix로도 감시해 비교합니다. 마지막에 장애를 일부러 넣어 알림이 오기까지 걸린 시간을 잽니다. 로컬 비용 0원, 메모리 약 1.6GB.

| 묶음 | 강의 |
| --- | --- |
| 지표 수집 | [00 개요](onprem-monitoring/lessons/00-overview.md) · [01 Prometheus·node_exporter](onprem-monitoring/lessons/01-prometheus-node-exporter.md) · [02 SNMP·blackbox](onprem-monitoring/lessons/02-network-snmp-blackbox.md) · [03 IPMI·Redfish](onprem-monitoring/lessons/03-hardware-ipmi-redfish.md) · [04 서비스 디스커버리](onprem-monitoring/lessons/04-service-discovery.md) |
| 로그·트레이스 | [05 Loki·Alloy·syslog](onprem-monitoring/lessons/05-logs-loki-alloy.md) · [06 OTel Collector·Tempo](onprem-monitoring/lessons/06-traces-otel-tempo.md) |
| 알림·운영 | [07 Grafana·Alertmanager](onprem-monitoring/lessons/07-grafana-alertmanager.md) · [08 Thanos HA](onprem-monitoring/lessons/08-long-term-ha.md) · [09 Zabbix와 대안](onprem-monitoring/lessons/09-zabbix-alternatives.md) · [10 장애 훈련](onprem-monitoring/lessons/10-incident-drills.md) |

[코스 개요](onprem-monitoring/README.md) · [용어 사전](onprem-monitoring/glossary.md) · [검증 기록](onprem-monitoring/labs/validation.md). 지표로 "어느 서버"까지 좁힌 뒤 "어느 프로세스·syscall"은 eBPF로 내려갑니다.

## eBPF 시작점

앱 로그와 `top`·`iostat`이 보여 주지 못하는 것(짧게 사는 프로세스, 실패한 파일 열기, 끝난 TCP 연결, 디스크 지연 꼬리, CPU 실행 대기)을 **커널 이벤트로 직접** 봅니다. LAB은 bash이며 Ubuntu와 Amazon Linux 2023에서 같은 명령으로 실행합니다.

- [코스 개요](ebpf/README.md) · [환경 준비(Ubuntu·AL2023·Windows)](ebpf/environment.md)
- [00 개요와 첫 프로그램](ebpf/lessons/00-overview.md) · [01 bpftrace 기본](ebpf/lessons/01-bpftrace-basics.md) · [02 BCC·libbpf-tools](ebpf/lessons/02-bcc-tools.md)
- [03 모니터링 시나리오](ebpf/lessons/03-monitoring-scenarios.md): 원인을 숨긴 문제 앱 5종을 도구로 진단
- [04 Prometheus 상시 수집](ebpf/lessons/04-prometheus-exporter.md): ebpf_exporter, PromQL p99, eBPF 비용 측정
- [검증 기록](ebpf/labs/validation.md): 실제 실행한 범위와 직접 확인할 항목

## Sentry 시작점

- [28주 커리큘럼](sentry/curriculum.md): 14모듈, 원리·실험·내부 추적·운영
- [실제 관측·진단 실습](sentry/operations.md): 오류·trace·release·ingestion 지표, 경쟁 가설과 회복 검증
- [실습 준비와 선택 원리 부록](sentry/labs/local-lab.md): SDK/서버 준비, 검증 범위, 원본 분모와 표본
- [소스 지도](sentry/source-reading.md): 컴포넌트별 snapshot과 실제 runtime의 차이
- [평가](sentry/assessment.md): 오류 정확성·privacy·수집 손실·복구의 필수 관문
- [보안·관측 앱 캡스톤](../capstones/secure-observable-app.md): Supabase 기반 앱의 권한·상태·관측 검증

공통 [실험 방법](../foundations/experiment-method.md)과 [보고서 양식](../foundations/templates/experiment-report.md)을 재사용합니다. Sentry는 “에러가 있으면 알림이 온다”로만 배우지 않습니다. 이벤트가 없어도 앱에 오류가 없었다고 단정하지 않고, 입력 원장→수집 시도→처리/제외→가시성→사용자 조치의 경계를 분리합니다.

## GPU·모델 서버 관측 시작점

[GPU 관측 LAB](../ai-inference/gpu-observability/README.md)은 모델 서빙·LLM 생성·임베딩 작업의 지연/처리량을 GPU와 호스트 지표에 연결하는 14모듈 선택 트랙입니다. 기본 LAB은 정상 요청·관측 기준선부터 수집 누락/입력·부하 문제의 진단·복구까지 진행합니다.

- [00–08 순차 실행: 부하 생성부터 관측·복구](../ai-inference/gpu-observability/labs/README.md) · [플랫폼별 지원](../ai-inference/gpu-observability/platforms.md)
- [커리큘럼](../ai-inference/gpu-observability/curriculum.md) · [환경과 최초 수집](../ai-inference/gpu-observability/environment.md)
- [지표 사전](../ai-inference/gpu-observability/metrics.md) · [대시보드·PromQL·알림](../ai-inference/gpu-observability/dashboards.md)
- [운영 진단](../ai-inference/gpu-observability/operations.md) · [실제 검증 범위](../ai-inference/gpu-observability/validation.md)

[실행 LAB](../ai-inference/gpu-observability/labs/README.md)에 부하·관측 코드와 DCGM/Prometheus/Grafana 기동 명령·설정·dashboard를 제공합니다. [실제 WSL 실행 결과와 제한](../ai-inference/gpu-observability/validation.md)을 확인합니다. 요청 trace·오류 관측은 Sentry 경로와 연결할 수 있지만 GPU 장치 지표만으로 개별 사용자 요청의 품질을 판단하지 않습니다.

## 다른 트랙과 연결

| 연결 | 함께 검증할 질문 | 피할 오해 |
| --- | --- | --- |
| [Kafka](../streaming/kafka/README.md) | ingestion backlog·유실·중복·재처리가 검색 결과에 어떻게 나타나는가? | SDK flush 성공이면 downstream 처리도 완료 |
| [ClickHouse](../databases/clickhouse/README.md) | 저장·pruning·집계·TTL·조회 비용이 관측에 어떤 편향을 주는가? | 같은 DB 제품이면 임의 lab을 Sentry 내부 저장소로 교체 가능 |
| [Supabase](../platforms/supabase/README.md) | 인증 오류·권한 거절·DB 지연을 어떻게 비밀 없이 구별하는가? | Authorization header나 사용자 본문 전체를 보내야 진단 가능 |

Kafka/ClickHouse 전 과정을 먼저 끝내야 Sentry를 시작할 수 있는 것은 아닙니다. SDK·오류 분석부터 시작하고 내부 pipeline 과제에서 필요한 원리를 보충합니다. hosted 제품의 내부를 직접 관측하지 못했다면 그 부분은 추론/미검증으로 남깁니다. source 공개 여부와 사용·배포 조건도 각 컴포넌트의 실제 라이선스에서 확인합니다.

## 다른 카테고리와의 연결

| 카테고리 | 연결되는 주제 |
| --- | --- |
| [AI 추론](../ai-inference/README.md) | GPU 관측·모델 서버 지표 |
| [앱 백엔드 플랫폼](../platforms/README.md) | Supabase 앱의 오류·권한 관측 |
| [장애 진단](../operations/README.md) | 제품별 관측·진단 시작점 |
| [관리형 클라우드](../managed-cloud/README.md) | CloudWatch·Cloud Monitoring·Azure Monitor와 온프레미스 스택 대응 |
| [프로비저닝](../provisioning/README.md) | OpenStack 사설 클라우드 운영 상태를 온프레미스 스택으로 상시 감시 |
| [서비스 네트워킹](../service-network/README.md) | eBPF 기반 데이터 경로(Cilium)·Hubble 흐름 관측 |
| [제품 분석](../product-analytics/README.md) | 같은 앱의 행동 이벤트·전환 분석(Amplitude) |
| [실전 프로젝트](../capstones/README.md) | 보안·관측 앱 연구 |

[전체 카테고리 지도](../STUDY_GUIDE.md#카테고리-지도)
