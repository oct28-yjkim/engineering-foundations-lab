# 온프레미스 모니터링 — 서버·스위치·BMC·앱을 직접 관측하기

<!-- reading:start -->

<a id="read"></a>

## 그래프가 끊겼을 때 서버와 수집기 중 어디를 볼까?

**Did the server fail or did monitoring go dark?**

**해설 / Reading**　기초 / Basic

그래프 열 개가 12시 정각에 함께 끊겼습니다. 서버 열 대가 공유하는 수집기가 멈춰도 같은 모양이 나옵니다.

Ten charts go blank at noon. A single stalled collector can produce the same pattern as a fleet outage.

수집기를 거치지 않은 응답 기록과 마지막 수집 시각을 맞춰 봅니다. 값이 0인 구간과 값이 없는 구간은 다른 사건입니다.

Compare an independent probe with the last successful scrape. A zero and a missing sample describe different events.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

장애 기록에서 대상과 수집 경로를 구분할 근거를 두 개 고른다.

Use two pieces of evidence to distinguish a failed target from a broken collection path.

[과제 자료 / Exercise material](lessons/10-incident-drills.md) · [원리 더 읽기 / Further reading](lessons/00-overview.md)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [관측](../README.md) › 온프레미스 모니터링

> **처음이라면 [00 개요](lessons/00-overview.md)에서 LAB을 띄우고 01부터 차례로 진행하세요.**

클라우드에서는 CloudWatch·Cloud Monitoring·Azure Monitor가 지표와 로그를 기본으로 모아 줍니다. 자체 데이터센터(온프레미스)에서는 **무엇을, 어떻게 수집하고, 어디에 저장하고, 누구를 깨울지**를 모두 직접 정하고 운영해야 합니다. 이 코스는 Docker Compose로 **가상 데이터센터 `dc1`**(서버 4대, 스위치 2대, BMC 2대, 자산 대장 CMDB)을 만들고, 그 위에 Prometheus·Loki·Tempo·Grafana·Alertmanager·Thanos를 직접 구성해 봅니다. 마지막에는 같은 데이터센터를 Zabbix로도 감시해 비교하고, 장애를 일부러 넣어 감지 시간을 잽니다.

각 강의는 "쉬운 말 표 → 구조 다이어그램 → 동작 흐름 → 기능 → 복사해서 실행하는 LAB → 제약사항 → 문제 해결 → 확인 문제" 순서입니다. LAB은 **bash**이며 Ubuntu와 Amazon Linux 2023에서 같은 명령으로 실행합니다. 강의 안의 출력은 모두 이 LAB에서 실제로 실행한 결과입니다.

## 가상 데이터센터

**그림 R-1a. 물리 구조: 실습 장비가 놓인 두 랙**

```mermaid
flowchart TB
    subgraph RA["랙 A"]
        W["web-01 · web-02"]
        SA["sw-tor-a<br/>SNMP"]
    end
    subgraph RB["랙 B"]
        A["api-01 · db-01"]
        SB["sw-tor-b<br/>SNMPv3"]
        B["bmc-api-01 · bmc-db-01<br/>Redfish"]
    end
```

랙 B에서만 수집이 끊기면 두 서버와 관리 장치가 공유하는 경로부터 확인합니다.

**그림 R-1b. 논리 구조: Grafana에서 조회하는 세 가지 신호**

```mermaid
flowchart TB
    G["Grafana"] -->|"지표"| T["Thanos · Prometheus A/B"]
    G -->|"로그"| L["Loki"]
    G -->|"트레이스"| P["Tempo"]
```

Prometheus는 CMDB에서 대상을 받아 지표를 가져옵니다. 로그는 Alloy, 트레이스는 OTel Collector가 전달합니다. 경보가 발생하면 Alertmanager 두 대가 실습용 알림 수신기로 보냅니다.

## 강의

| 강의 | 주제 | 한 줄 설명 | LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview.md) | 개요 | 관측 대상 5종과 수집 방법 지도, 클라우드 관리형과 대응, LAB 띄우기 | 7 | 1시간 |
| [01](lessons/01-prometheus-node-exporter.md) | Prometheus·node_exporter | pull 수집, PromQL, 기록 규칙, textfile collector(백업·SMART) | 7 | 2시간 |
| [02](lessons/02-network-snmp-blackbox.md) | 네트워크 장비 | snmp_exporter(v2c·v3), 포트 상태·트래픽·오류, blackbox(HTTP·ICMP·TCP·DNS) | 6 | 2시간 |
| [03](lessons/03-hardware-ipmi-redfish.md) | 하드웨어 | BMC·Redfish를 json_exporter로, IPMI·SMART 수집 설정, 팬 고장 알림 | 6 | 1.5시간 |
| [04](lessons/04-service-discovery.md) | 서비스 디스커버리 | CMDB(HTTP SD)·file_sd·DNS SD, relabel로 랙·역할 라벨, 새 서버 자동 수집 | 7 | 1.5시간 |
| [05](lessons/05-logs-loki-alloy.md) | 로그 | Alloy로 syslog(UDP·TCP)·파일·journald 수집, Loki 라벨 설계, LogQL, 로그 알림 | 8 | 2시간 |
| [06](lessons/06-traces-otel-tempo.md) | 트레이스 | OTel SDK·Collector, Tempo TraceQL, spanmetrics(RED), exemplar로 지표 → 트레이스 → 로그 | 6 | 2시간 |
| [07](lessons/07-grafana-alertmanager.md) | Grafana·Alertmanager | provisioning, 라우팅·묶기·억제·침묵, Alertmanager HA, Watchdog | 8 | 2시간 |
| [08](lessons/08-long-term-ha.md) | 장기 보관·HA | Prometheus 두 대 + Thanos(sidecar·store·query·compactor), 중복 제거, Mimir 비교 | 5 | 1.5시간 |
| [09](lessons/09-zabbix-alternatives.md) | Zabbix와 대안 | Zabbix 8.0으로 같은 서버·스위치 감시(API·템플릿·LLD), Icinga·LibreNMS·Checkmk 비교 | 6 | 1.5시간 |
| [10](lessons/10-incident-drills.md) | 장애 훈련 | API 지연·업링크 CRC·디스크·수집기 정지를 처음부터 끝까지, 감지 시간 실측, 런북·포스트모템 | 6 | 2시간 |

용어는 [용어 사전](glossary.md), 실제로 실행한 범위는 [검증 기록](labs/validation.md)에 있습니다.

## 빠른 시작

```bash
# 저장소 루트에서
source observability/onprem-monitoring/labs/env.sh
lab_up                 # 이미지 빌드 + 컨테이너 약 30개 기동(처음 5~10분)
lab_check              # 수집 대상 전부 up, 울리는 알림 없음 → 종료 코드 0
targets snmp           # job 이름으로 수집 대상 보기
pq 'up == 0'           # PromQL 즉시 질의
lab_down               # 전부 삭제(수집 데이터 볼륨 포함)
```

| 주소 | 용도 | 로그인 |
| --- | --- | --- |
| http://localhost:3000 | Grafana(대시보드 "DC1 데이터센터 개요") | 익명 보기 가능, 편집은 `admin` / `lab-admin` |
| http://localhost:9090 · :9091 | Prometheus A · B | 없음 |
| http://localhost:10902 | Thanos Query | 없음 |
| http://localhost:9093 · :9094 | Alertmanager 1 · 2 | 없음 |
| http://localhost:9099/log | 알림 수신기가 받은 알림 | 없음 |
| http://localhost:8081 | Zabbix(09 강의, `--profile zabbix`) | `Admin` / `zabbix` |

## LAB 자료

| 파일 | 역할 |
| --- | --- |
| [labs/compose.yaml](labs/compose.yaml) | 가상 데이터센터와 모니터링 스택. 프로필 `scale`(04 강의 web-03), `zabbix`(09 강의) |
| [labs/env.sh](labs/env.sh) | `lab_up`·`lab_down`·`lab_check`와 단축 함수 `pq`·`tq`·`targets`·`alerts`·`amalerts`·`notify_log`·`lq`·`trace`·`fault`·`swalk`·`zapi`·`wait_alert`·`wait_clear` |
| [labs/sim/](labs/sim/Dockerfile) | 시뮬레이터 이미지 하나로 서버(node_exporter + 앱 + 로그), 스위치(snmpsim), BMC(Redfish), CMDB, 알림 수신기 역할을 함. 장애 주입은 [fault.sh](labs/sim/fault.sh) |
| [labs/snmp/](labs/snmp/gen_snmprec.py) | 스위치 SNMP 응답 데이터(snmprec) 생성기 |
| [labs/configs/](labs/configs/prometheus/prometheus.yml) | Prometheus(규칙 6개 파일)·Alertmanager·blackbox·snmp·json_exporter·Loki·Alloy·OTel Collector·Tempo·Thanos·Grafana 설정 |
| [labs/configs/ipmi/](labs/configs/ipmi/ipmi_remote.yml) | 실제 BMC용 ipmi_exporter 설정 예(LAB에서는 실행하지 않음) |
| [labs/run_lessons.py](labs/run_lessons.py) | 강의의 bash 블록을 차례로 실행하고 출력 칸을 실측값으로 채움 |
| [labs/lab.yaml](labs/lab.yaml) | LAB 메타데이터([LAB 표준](../../foundations/lab-standard.md)) |

## 버전

| 구성 요소 | 버전 | 구성 요소 | 버전 |
| --- | --- | --- | --- |
| Prometheus | v3.16.0 | Grafana | 13.3.2 |
| Alertmanager | v0.35.1 | Loki | 3.7.11 |
| node_exporter | v1.13.1 | Alloy | v1.22.0 |
| snmp_exporter | v0.31.0 | OTel Collector contrib | 0.166.0 |
| blackbox_exporter | v0.30.0 | Tempo | 3.1.1 |
| json_exporter | v0.8.0 | Thanos | v0.42.5 |
| Zabbix | 8.0.0 LTS | PostgreSQL(Zabbix DB) | 18.7 |
| snmpsim · pysnmp | 1.3.0 · 7.1.35 | OpenTelemetry Python SDK | 1.46.1 |

## 준비물과 비용

| 항목 | 내용 |
| --- | --- |
| 필요한 것 | Docker Engine + Compose v2, bash, curl, jq, python3 |
| 자원 | 기본 스택 메모리 약 1.6GB(실측), Zabbix 프로필 포함 약 1.9GB(Zabbix 컨테이너 4개 약 0.2GB, 실측). 디스크 약 3GB(이미지) |
| 로컬 비용 | **0원**. 모든 구성 요소가 오픈소스이고 외부 유료 API를 쓰지 않습니다 |
| 클라우드 VM으로 할 때 | 메모리 8GB 이상 VM 한 대. 예: AWS 서울 리전 t3.large(2vCPU·8GB) 온디맨드 약 $0.10/시간, t3.xlarge(4vCPU·16GB) 약 $0.21/시간 + gp3 30GB 약 $2.7/월. 하루 4시간씩 일주일이면 t3.large 기준 약 $3(4,000원대). 끝나면 인스턴스와 볼륨을 삭제하세요. 요금: [EC2 온디맨드](https://aws.amazon.com/ec2/pricing/on-demand/), [EBS](https://aws.amazon.com/ebs/pricing/) |
| Windows | WSL2(Ubuntu) + Docker, 또는 Hyper-V Ubuntu VM. [eBPF 환경 준비](../ebpf/environment.md)의 VM 만들기 절차와 같습니다 |

## 사내 프록시 환경

회사망처럼 프록시가 TLS를 다시 암호화하는 곳에서는 시뮬레이터 이미지를 만들 때 `pip install`이 인증서 오류로 실패합니다. 그럴 땐 회사 CA 파일을 BuildKit secret으로 넘겨 직접 빌드한 뒤 `lab_up`을 실행합니다. CA는 빌드 중에만 쓰이고 이미지에 남지 않습니다.

```bash
# 준비: CA 파일 경로는 환경에 맞게 바꿉니다
sudo DOCKER_BUILDKIT=1 docker build -q --secret id=pipca,src=/path/to/corp-ca.crt \
  -t onprem-lab/sim:1.0.0 observability/onprem-monitoring/labs/sim
```

Docker Hub 이미지 받기가 막혔다면 `mirror.gcr.io/<이름>` 미러나 사내 레지스트리 주소로 compose의 `image:`를 바꿉니다.

## 클라우드 관리형과 무엇이 다른가

| 관측 기능 | AWS | GCP | Azure | 이 코스(온프레미스) |
| --- | --- | --- | --- | --- |
| 서버 지표 | CloudWatch 에이전트 | Ops Agent | Azure Monitor Agent | node_exporter + Prometheus (01) |
| 네트워크 장비 | (해당 없음, VPC 지표) | (해당 없음) | (해당 없음) | snmp_exporter (02) |
| 하드웨어 | 클라우드 책임 | 클라우드 책임 | 클라우드 책임 | BMC Redfish·IPMI, SMART (03) |
| 로그 | CloudWatch Logs | Cloud Logging | Log Analytics | Alloy + Loki (05) |
| 트레이스 | X-Ray / ADOT | Cloud Trace | Application Insights | OTel Collector + Tempo (06) |
| 알림 | CloudWatch 알람 + SNS | Alerting 정책 | Action Group | Alertmanager (07) |
| 장기 보관 | 관리형(보존 기간 설정) | 관리형 | 관리형 | Thanos + 객체 저장소 (08) |
| 관리형 Prometheus | Amazon Managed Prometheus | Managed Service for Prometheus | Azure Monitor managed Prometheus | Prometheus 직접 운영 |

클라우드 쪽 자세한 대응은 [관리형 클라우드 — 관측](../../managed-cloud/shared/lessons/05-observability.md)과 [서비스 대응표](../../managed-cloud/shared/comparison.md)를 보세요.

## 관련 코스

수집한 숫자의 의미부터 확인하려면 [Linux 한 대의 메모리와 디스크](../linux-monitoring/README.md)부터 살펴보세요. [수집이 끊긴 1분](../linux-monitoring/lessons/06-timeline.md)에서는 주문 로그와 `up`을 함께 읽습니다.

| 코스 | 연결 |
| --- | --- |
| [eBPF](../ebpf/README.md) | 이 코스의 지표로 "어느 서버"까지 좁힌 뒤, 커널 이벤트로 "어느 프로세스·어느 syscall"까지 내려감. ebpf_exporter로 Prometheus에 합치기 |
| [Sentry](../sentry/README.md) | 앱 오류·사용자 영향 쪽. 이 코스의 트레이스·로그와 같은 trace_id로 연결 가능 |
| [OpenStack](../../provisioning/openstack/README.md) | 직접 운영하는 사설 클라우드. [07 운영·장애 훈련](../../provisioning/openstack/lessons/07-operations.md)의 서비스 상태 점검을 이 코스의 Prometheus·Loki로 상시화 |
| [관리형 클라우드](../../managed-cloud/README.md) | 같은 질문을 CloudWatch·Cloud Monitoring·Azure Monitor로 푸는 법 |
| [OpenSearch](../../search/opensearch/README.md) | 로그 저장소의 다른 선택(전문 검색 인덱스). Loki와의 비교는 05 강의 |

## 참고 자료

- [Prometheus 문서](https://prometheus.io/docs/introduction/overview/) · [Alertmanager](https://prometheus.io/docs/alerting/latest/overview/) · [exporter 목록](https://prometheus.io/docs/instrumenting/exporters/)
- [Grafana Loki](https://grafana.com/docs/loki/latest/) · [Grafana Alloy](https://grafana.com/docs/alloy/latest/) · [Grafana Tempo](https://grafana.com/docs/tempo/latest/) · [Grafana](https://grafana.com/docs/grafana/latest/)
- [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) · [Thanos](https://thanos.io/tip/thanos/getting-started.md/) · [Grafana Mimir](https://grafana.com/docs/mimir/latest/)
- [Zabbix 8.0 매뉴얼](https://www.zabbix.com/documentation/8.0/en/manual) · [DMTF Redfish](https://www.dmtf.org/standards/redfish)
- [Google SRE — 분산 시스템 모니터링](https://sre.google/sre-book/monitoring-distributed-systems/)
