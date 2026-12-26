# 00. 개요 — 클라우드 없이 데이터센터를 관측하는 지도

[코스 개요](../README.md) · [다음: 01 Prometheus·node_exporter →](01-prometheus-node-exporter.md) · [용어 사전](../glossary.md)

서버 네 대의 디스크 여유 공간을 보고 있는데 한 대의 그래프가 끊겼습니다. 디스크가 꽉 찬 걸까요? 아니면 그 서버에서 숫자를 가져오던 과정에 문제가 생겼을까요?

직접 운영하는 데이터센터에서는 서버의 상태를 알려 주는 도구도 우리가 돌봅니다. 그래서 빈 그래프를 만나면 먼저 **측정값이 어디서 와야 했는지** 거슬러 올라가 봅니다. 실습에서는 내 컴퓨터에 작은 가상 데이터센터를 띄우고 지표를 모으는 Prometheus에게 수집 대상이 몇 개인지 묻습니다.

예상한 서버가 네 대라면 `job=node`에 네 개가 보이는지부터 확인합니다. 이어서 `up == 0`으로 최근 수집에 실패한 대상이 있는지 찾아봅니다. 목록에서 아예 빠진 서버는 두 번째 질문만으로 발견할 수 없으니, 두 결과를 같이 읽어야 합니다.

이 강의를 마치면:

- 온프레미스 관측 대상 5종(서버, 네트워크 장비, 하드웨어, 애플리케이션, 모니터링 자신)과 각 수집 방법을 짝지어 설명합니다.
- 메트릭·로그·트레이스가 각각 어디서 생겨 어디에 저장되는지 LAB 구성도로 짚습니다.
- 클라우드 관리형 모니터링의 각 기능을 직접 운영하는 오픈소스 구성 요소에 대응시킵니다.
- LAB을 띄우고 수집 대상 40여 개가 모두 `up`인지 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 메트릭(metric) | 계기판 숫자 | CPU 사용률이나 팬 회전수처럼 같은 기준으로 반복해서 측정할 수 있는 수치 |
| 로그(log) | 일지 | 사건 한 줄. 앱 로그, 스위치 syslog(“포트 다운”), 커널 메시지 |
| 트레이스(trace) | 택배 배송 추적 | 요청 하나가 여러 서버를 거친 경로와 구간별 시간 |
| Pull(당겨 오기) | 검침원이 집집이 방문 | Prometheus가 주기적으로 대상의 `/metrics`를 가져감 |
| Push(밀어 넣기) | 주민이 직접 신고 | 대상이 수집기로 보냄. syslog, OTLP 트레이스, Zabbix active agent |
| Exporter | 통역사 | 원래 Prometheus 형식을 모르는 대상(리눅스 커널, SNMP 장비, BMC)의 값을 `/metrics`로 번역 |
| 에이전트 | 현장 상주 직원 | 서버마다 설치해 로그·지표를 모아 보내는 프로그램(Alloy, Zabbix agent) |
| OOB(대역 외 관리망) | 비상 계단 | 서비스망과 분리된 관리 전용 네트워크. 스위치 관리 IP, BMC가 여기에 붙음 |
| BMC | 서버 속 관리 칩 | 서버 전원이 꺼져도 동작하는 관리 컨트롤러(iDRAC·iLO·XClarity 등). 온도·팬·전원 상태를 IPMI나 Redfish로 알려 줌 |
| CMDB | 자산 대장 | 어떤 서버가 어느 랙·스위치 포트에 있는지 적힌 목록. 수집 대상을 자동으로 찾는 근거 |
| 알림 피로 | 양치기 소년 | 의미 없는 알림이 많아 진짜 알림을 놓치는 상태. 묶기·억제·침묵으로 줄임 |

## 2. 구조 — LAB의 가상 데이터센터 `dc1`

**그림 0-1. 물리 구조: LAB 호스트의 컨테이너와 Docker 네트워크**

```mermaid
flowchart TB
    USER["학습자 셸·브라우저<br/>127.0.0.1"]
    subgraph HOST["LAB 호스트 (Docker Engine, Ubuntu 24.04·AL2023)"]
        subgraph SVC["Docker 네트워크 svc (서비스망)"]
            SRV["서버 컨테이너 4개<br/>web-01·web-02·api-01·db-01<br/>:9100 :8080"]
            LOGT["Loki :3100 · Tempo :3200<br/>OTel Collector :4318"]
            GF["Grafana<br/>:3000"]
        end
        subgraph BOTH["svc + oob 양쪽에 붙은 컨테이너"]
            PROM["Prometheus A·B :9090<br/>Thanos · Alertmanager ×2"]
            EXP["snmp · json · blackbox exporter<br/>Alloy :514"]
        end
        subgraph OOB["Docker 네트워크 oob (관리망)"]
            SW["스위치 컨테이너 2개<br/>sw-tor-a·sw-tor-b<br/>UDP 161"]
            BMC["BMC 컨테이너 2개<br/>bmc-api-01·bmc-db-01<br/>:8000"]
        end
        VOL[("Docker 볼륨<br/>prom-a·b-data · loki-data<br/>tempo-data · objstore")]
    end
    USER -->|"HTTP 127.0.0.1 포트"| GF
    USER -->|"PromQL API"| PROM
    PROM -->|"scrape :9100"| SRV
    PROM -->|"scrape"| EXP
    EXP -->|"SNMP UDP 161"| SW
    EXP -->|"Redfish HTTP"| BMC
    SRV -->|"OTLP·로그"| LOGT
    SW -.->|"syslog UDP 514"| EXP
    PROM -->|"블록 저장"| VOL
    LOGT -->|"청크 저장"| VOL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class SRV,LOGT,GF,PROM,EXP,SW,BMC proc
    class VOL store
    class USER ext
```

모든 장비와 모니터링 구성 요소가 호스트 한 대의 컨테이너입니다. 실제 데이터센터처럼 **서비스망(svc)과 관리망(oob)을 나눠**, 스위치·BMC는 관리망에만 붙고 Prometheus·exporter·Alloy가 두 망에 모두 붙습니다. 학습자는 `127.0.0.1`의 포트로만 접속합니다.

**그림 0-2a. 논리 구조: 어느 장비에서 지표를 가져오나**

```mermaid
flowchart TB
    C["CMDB · HTTP SD"] -.->|"대상 목록"| P["Prometheus A와 B"]
    P -->|"/metrics 요청"| N["서버 4대<br/>node_exporter"]
    P -->|"장비 지표 요청"| E["snmp_exporter<br/>json_exporter"]
    E -->|"SNMP"| S["스위치 2대"]
    E -->|"Redfish"| B["BMC 2대"]
```

각 Prometheus가 같은 대상을 조회합니다. `db-01`은 textfile로 추가 지표를 제공하고, blackbox_exporter는 서비스가 실제로 응답하는지 확인합니다.

**그림 0-2b. 논리 구조: 같은 지표를 조회하고 경보로 받는 경로**

```mermaid
flowchart TB
    P["Prometheus A와 B"] -->|"지표 제공"| T["Thanos Query / Store"]
    T -->|"조회 결과"| G["Grafana"]
    P -->|"경보 전달"| A["Alertmanager 2대"]
    A -->|"알림"| N["실습용 수신기"]
```

Grafana에서 지표가 보이는데 알림만 오지 않으면 경보 규칙과 Alertmanager의 전달 기록을 확인합니다.

**그림 0-2c. 논리 구조: 로그와 트레이스를 찾는 곳**

```mermaid
flowchart TB
    S["서버 · 스위치"] -->|"파일 · syslog"| A["Alloy"]
    A -->|"로그 저장"| L[("Loki")]
    W["웹 · API 서버"] -->|"OTLP"| O["OTel Collector"]
    O -->|"트레이스 저장"| T[("Tempo")]
```

Grafana에서 로그는 Loki로, 요청이 거친 경로는 Tempo로 조회합니다. 스위치의 syslog는 UDP 514번 포트로 들어옵니다.

| 관측 대상 | 무엇을 보나 | 수집 방법(이 코스) | 강의 |
| --- | --- | --- | --- |
| 리눅스 서버 | CPU·메모리·디스크·네트워크, 백업·SMART 같은 사용자 지표 | node_exporter(pull), textfile collector | [01](01-prometheus-node-exporter.md) |
| 네트워크 장비 | 포트 상태·트래픽·오류, 장비 생존 | SNMP → snmp_exporter, ICMP/TCP/HTTP → blackbox_exporter | [02](02-network-snmp-blackbox.md) |
| 하드웨어 | 온도·팬·PSU·전력, 디스크 건강 | BMC Redfish → json_exporter, IPMI → ipmi_exporter, smartctl | [03](03-hardware-ipmi-redfish.md) |
| (대상 목록) | 무엇을 수집할지, 어느 랙·스위치인지 | CMDB HTTP SD, file SD, DNS SD | [04](04-service-discovery.md) |
| 로그 | 앱 로그, 장비 syslog, journald | Alloy → Loki | [05](05-logs-loki-alloy.md) |
| 애플리케이션 | 요청 경로·지연·오류 | OpenTelemetry SDK → Collector → Tempo, 앱 `/metrics` | [06](06-traces-otel-tempo.md) |
| 사람에게 전달 | 화면, 알림 | Grafana, Alertmanager | [07](07-grafana-alertmanager.md) |
| 모니터링 자신 | 수집 서버 장애, 장기 보관 | Prometheus 2대 + Thanos, Alertmanager 클러스터, Watchdog | [08](08-long-term-ha.md) |

## 3. 동작 흐름 — 숫자 하나가 알림이 되기까지

**그림 0-3. 동작 흐름: 숫자 하나가 알림이 되기까지**

```mermaid
sequenceDiagram
    autonumber
    participant C as CMDB
    participant P as Prometheus
    participant N as node_exporter (db-01)
    participant A as Alertmanager
    participant R as 알림 채널
    P->>C: 30초마다 GET /sd/node (대상 목록 + 랙·스위치 라벨)
    P->>N: 15초마다 GET /metrics
    N-->>P: node_filesystem_avail_bytes{mountpoint="/data"} 6291456
    P->>P: 15초마다 규칙 평가: 남은 공간 < 15% ?
    Note over P: 조건 충족 → pending → for 1m 유지되면 firing
    P->>A: 알림 전송(두 Prometheus 모두)
    A->>A: 묶기(group_by) · 중복 제거 · 억제(inhibit) · 침묵(silence)
    A->>R: POST /pager  "DataDiskAlmostFull db-01"
```

## 4. 클라우드 관리형 모니터링과 대응

[매니지드 클라우드 05 모니터링](../../../managed-cloud/shared/lessons/05-observability.md)에서 배운 기능을 온프레미스에서는 아래 구성 요소로 직접 만듭니다.

| 기능 | AWS | 온프레미스(이 LAB) | 직접 운영할 때 새로 생기는 일 |
| --- | --- | --- | --- |
| 기본 인프라 지표 | EC2·EBS 지표 자동 수집 | node_exporter를 서버마다 설치 | 설치·버전 관리, 방화벽 9100 개방 |
| 네트워크 지표 | VPC Flow Logs, ELB 지표 | SNMP(스위치·라우터·방화벽) | 장비별 MIB·인증(SNMPv3) 관리 |
| 하드웨어 상태 | 보이지 않음(AWS 책임) | BMC(Redfish·IPMI) | 관리망 접근, BMC 계정·펌웨어 |
| 대상 찾기 | 리소스 태그 | CMDB·DNS·file SD | 자산 대장 정확도가 곧 수집 범위 |
| 지표 저장·쿼리 | CloudWatch Metrics | Prometheus(TSDB) | 디스크 용량·보관 기간 계산 |
| 장기 보관·HA | 기본 제공(15개월) | Thanos 또는 Mimir + 객체 저장소 | 객체 저장소(Ceph RGW 등) 운영 |
| 로그 | CloudWatch Logs | Loki(또는 OpenSearch) + Alloy | 라벨 설계, 보관 기간, 디스크 |
| 트레이스 | X-Ray | OpenTelemetry Collector + Tempo(또는 Jaeger) | 샘플링, 저장소 |
| 대시보드 | CloudWatch Dashboards | Grafana | 계정·권한·백업 |
| 경보·알림 | Alarm → SNS | Prometheus 규칙 → Alertmanager | 라우팅·억제·당번 연동 직접 설계 |
| 감시자 감시 | AWS가 보장 | Watchdog(dead man’s switch), 이중화 | 모니터링이 죽으면 아무도 모름 |

> 퍼블릭 클라우드에도 **관리형 Prometheus·Grafana**(Amazon Managed Service for Prometheus 등)가 있습니다. 온프레미스와 같은 PromQL·대시보드를 쓰므로, 이 코스에서 배운 규칙과 대시보드는 하이브리드 환경으로 그대로 옮겨 갈 수 있습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　서비스와 수집기 응답 → 표본 공백이 시작된 위치

1. **Skydive에 요청** “이 실습에서 ‘서비스와 수집기 응답’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 준비’입니다.
3. **결과 확인** **표본 공백이 시작된 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 온프레미스에서 "스위치 포트 다운"을 알려면 무엇이 필요한가? 클라우드에서는 왜 이 문제가 거의 없는가?

실행기 계획 · 실행 후 직접 확인 4 / 기본 제외 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 0-1. 준비

Ubuntu 22.04/24.04 또는 Amazon Linux 2023, **메모리 4GB 이상**, 디스크 여유 10GB. Windows라면 WSL2 Ubuntu나 Hyper-V VM 안에서 진행합니다.

<!-- lab: skip reason="설치 명령" -->
```bash
# 준비: Ubuntu
sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2 jq curl git
# 준비: Amazon Linux 2023 (Compose 플러그인은 https://docs.docker.com/compose/install/linux/)
sudo dnf install -y docker jq git && sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"   # 다시 로그인하면 sudo 없이 docker 사용

git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git ~/engineering-foundations-lab
```

### LAB 0-2. 가상 데이터센터 띄우기

저장소 루트에서 실행합니다. 처음에는 이미지 다운로드(약 4GB)와 시뮬레이터 이미지 빌드로 몇 분 걸립니다.

```bash
cd ~/engineering-foundations-lab 2>/dev/null || true
source observability/onprem-monitoring/labs/env.sh
lab_up
dc ps --format '{{.Service}}\t{{.Status}}' | sort | _cols | head -40
```

```text
Prometheus 준비 대기 완료
alloy                Up 18 minutes
am-1                 Up 18 minutes
am-2                 Up 18 minutes
api-01               Up 1 second
blackbox             Up 18 minutes
bmc-api-01           Up 1 second
bmc-db-01            Up Less than a second
cmdb                 Up Less than a second
db-01                Up 1 second
grafana              Up 18 minutes
json-exporter        Up 18 minutes
loadgen              Up 1 second
loki                 Up 18 minutes
notify               Up 1 second
otel-collector       Up 18 minutes
prom-a               Up 18 minutes
prom-b               Up 18 minutes
sidecar-a            Up 18 minutes
sidecar-b            Up 18 minutes
snmp-exporter        Up 18 minutes
sw-tor-a             Up 1 second
sw-tor-b             Up Less than a second
tempo                Up 18 minutes
thanos-compactor     Up 18 minutes
thanos-query         Up 18 minutes
thanos-store         Up 7 minutes
web-01               Up Less than a second
web-02               Up 1 second
zabbix-agent-web-01  Up 5 minutes
zabbix-server        Up 5 minutes
zabbix-web           Up 5 minutes (healthy)
zbx-db               Up 5 minutes
```

컨테이너 28개가 모두 `Up`이면 성공입니다. 역할별로 보면 가상 서버 4대(web-01·web-02·api-01·db-01), 스위치 2대, BMC 2대, 자산 대장(cmdb), 부하 생성기(loadgen), 알림 수신기(notify)가 "데이터센터"이고 나머지가 모니터링 스택입니다.

### LAB 0-3. 수집 대상이 모두 살아 있나

`targets`는 Prometheus가 지금 수집 중인 대상과 성공 여부를 보여 줍니다. 대상이 많으니 job별로 셉니다.

```bash
sleep 30   # 첫 수집이 한 바퀴 돌 때까지
targets | awk '{print $1, $3}' | sort | uniq -c
```

```text
      3 app up
      1 blackbox_dns up
      3 blackbox_http up
      8 blackbox_icmp up
      1 blackbox_tcp up
     11 monitoring up
      4 node up
      2 node_dns_demo up
      1 otel-spanmetrics up
      1 prometheus up
      6 redfish up
      2 snmp up
```

| job | 수집 방식 | 대상 |
| --- | --- | --- |
| `node` | node_exporter pull, 대상은 CMDB가 알려 줌 | 서버 4대 |
| `app` | 앱 `/metrics` pull | web-01·web-02·api-01 |
| `snmp` | snmp_exporter가 대신 SNMP 쿼리 | 스위치 2대 |
| `redfish` | json_exporter가 BMC Redfish API 호출 | BMC 2대 × (온도·전원·시스템) |
| `blackbox_*` | 밖에서 HTTP·ICMP·TCP·DNS로 두드림 | 서버·스위치·BMC·DB 포트 |
| `monitoring`·`prometheus` | 모니터링 구성 요소 자신 | Alertmanager, Loki, Tempo 등 |

### LAB 0-4. 첫 PromQL 두 줄

`pq`는 Prometheus HTTP API에 PromQL을 보내고 `라벨 => 값`으로 출력하는 도우미입니다.

```bash
pq 'count by (job) (up)'
pq 'up == 0'
pq 'node_filesystem_avail_bytes{mountpoint="/data"} / 1024 / 1024'
```

```text
job=app  =>  3
job=node  =>  4
job=redfish  =>  6
job=snmp  =>  2
job=blackbox_dns  =>  1
job=node_dns_demo  =>  3
job=monitoring  =>  11
job=blackbox_icmp  =>  8
job=blackbox_tcp  =>  1
job=blackbox_http  =>  3
job=prometheus  =>  1
job=otel-spanmetrics  =>  1
bmc=bmc-api-01 dc=dc1 device=tmpfs env=prod fstype=tmpfs hostname=api-01 instance=api-01 job=node mountpoint=/data rack=b role=api switch=sw-tor-b switch_port=Gi1/0/1  =>  64
bmc=bmc-db-01 dc=dc1 device=tmpfs env=prod fstype=tmpfs hostname=db-01 instance=db-01 job=node mountpoint=/data rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  64
dc=dc1 device=tmpfs env=prod fstype=tmpfs hostname=web-01 instance=web-01 job=node mountpoint=/data rack=a role=web switch=sw-tor-a switch_port=Gi1/0/1  =>  64
dc=dc1 device=tmpfs env=prod fstype=tmpfs hostname=web-02 instance=web-02 job=node mountpoint=/data rack=a role=web switch=sw-tor-a switch_port=Gi1/0/2  =>  64
device=tmpfs fstype=tmpfs instance=172.19.0.20:9100 job=node_dns_demo mountpoint=/data  =>  64
device=tmpfs fstype=tmpfs instance=172.19.0.24:9100 job=node_dns_demo mountpoint=/data  =>  64
device=tmpfs fstype=tmpfs instance=172.19.0.4:9100 job=node_dns_demo mountpoint=/data  =>  64
```

`up == 0`이 아무것도 출력하지 않으면 실패한 대상이 없다는 뜻입니다. 마지막 줄의 `rack`, `switch`, `switch_port` 라벨은 서버가 보낸 값이 아니라 **CMDB가 붙인 라벨**입니다([04 강의](04-service-discovery.md)).

### LAB 0-5. 신호 3종이 모두 들어오나

```bash
pq 'sum by (service) (rate(http_requests_total[1m]))'          # 메트릭: 서비스별 초당 요청
lq '{source="syslog"}' 15m 4                                     # 로그: 장비·서버 syslog
curl -s --noproxy '*' 'localhost:3200/api/search?limit=2' | jq -c '.traces[] | {rootServiceName, rootTraceName, durationMs}'   # 트레이스
```

```text
service=shop-web  =>  2.5555555555555554
service=shop-api  =>  2.2666666666666666
  =>  0
07:42:36 web-01  Started node_exporter and web app on web-01
07:42:36 sw-tor-b  %SYS-5-RESTART: System restarted
07:42:35 sw-tor-a  %SYS-5-RESTART: System restarted
07:42:35 api-01  Started node_exporter and api app on api-01
{"rootServiceName":"shop-web","rootTraceName":"GET /","durationMs":44}
{"rootServiceName":"shop-web","rootTraceName":"GET /","durationMs":34}
```

### LAB 0-6. 웹 화면

| 주소 | 화면 | 계정 |
| --- | --- | --- |
| http://localhost:3000 | Grafana: 대시보드 **온프레미스 LAB › DC1 데이터센터 개요**, Explore(Loki·Tempo) | 보기는 익명, 편집은 `admin` / `lab-admin` |
| http://localhost:9090 | Prometheus A: Graph, Status › Targets, Alerts | 없음 |
| http://localhost:10902 | Thanos Query: 두 Prometheus를 합친 쿼리 | 없음 |
| http://localhost:9093 | Alertmanager: 알림·침묵 | 없음 |
| http://localhost:12345 | Alloy: 로그 파이프라인 그래프 | 없음 |
| http://localhost:9099/log | 알림 수신기가 받은 알림 목록 | 없음 |

원격 VM이라면 `ssh -L 3000:localhost:3000 -L 9090:localhost:9090 <VM>`처럼 포트를 터널링합니다. 모든 포트는 `127.0.0.1`에만 열려 있습니다.

대시보드가 비었다면 실습 VM 안에서 화면 서버와 지표 수집기를 따로 점검합니다.

<!-- lab: skip reason="온프레미스 스택 시작 후 로컬 HTTP 엔드포인트 확인" -->
```bash
curl -fsS http://127.0.0.1:3000/api/health
curl -fsS http://127.0.0.1:9090/-/ready
curl -fsS http://127.0.0.1:9090/api/v1/targets | python3 -c '
import json, sys
targets = json.load(sys.stdin)["data"]["activeTargets"]
print("targets", len(targets))
for t in targets:
    print(t["labels"].get("job"), t["health"], t["lastError"])
'
```

Grafana 응답의 `database`가 `ok`이고 Prometheus가 준비된 상태인데 대상이 0개면 수집 설정을 먼저 봅니다. `down`인 행이 있으면 해당 job과 마지막 오류를 Status의 Targets 화면과 대조합니다.

### LAB 0-7. 정리

<!-- lab: skip reason="LAB 삭제(러너가 entry.down으로 수행)" -->
```bash
# 준비: 실습을 모두 마친 뒤에만 실행(수집 데이터까지 삭제)
lab_down
```

## 6. 비용과 자원

| 항목 | 값 |
| --- | --- |
| 금액 | **0원**. 모든 구성 요소가 오픈소스이고 로컬 Docker에서 실행 |
| 메모리 | 실측 약 1.6GB(Zabbix 프로필까지 32개 컨테이너, 기동 30분 후 `docker stats` 합계) |
| 디스크 | 이미지 약 4GB + 수집 데이터 수백 MB(2일 보관) |
| 클라우드에서 실행할 경우 | 4 vCPU·16GB VM 1대면 충분. 예: AWS `t3.xlarge` 서울 리전 시간당 약 0.21 USD([EC2 요금](https://aws.amazon.com/ec2/pricing/on-demand/)) |

## 7. 제약사항

| 제약 | 이유 | 실제 환경에서는 |
| --- | --- | --- |
| 서버 4대의 CPU·메모리 값이 거의 같음 | 컨테이너는 호스트 커널을 공유하고 `/proc/stat`·`/proc/meminfo`가 호스트 값 | 물리 서버·VM마다 값이 다름. `/data` 디스크, 네트워크 카운터, textfile 지표는 LAB에서도 서버별로 다름 |
| 스위치·BMC는 시뮬레이터 | 실제 장비 없이 프로토콜(SNMP, Redfish)만 재현 | 장비 벤더 MIB·Redfish 확장 필드가 더 많음 |
| journald·IPMI는 설정만 제공 | 컨테이너에 systemd·BMC 칩이 없음 | [05](05-logs-loki-alloy.md)·[03](03-hardware-ipmi-redfish.md)의 설정을 실제 서버에 적용 |
| TLS·인증 생략(BMC·SNMPv3 제외) | 학습 편의 | Prometheus·Loki·Grafana 앞에 TLS와 인증을 둠 |

## 8. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| `lab_up`이 이미지 빌드에서 실패 | `dc build` 출력의 pip 오류 | 사내 프록시가 TLS를 가로채면 [README](../README.md#사내-프록시-환경) 참고 |
| `permission denied ... docker.sock` | `groups`에 docker 없음 | `sudo usermod -aG docker $USER` 후 다시 로그인, 또는 env.sh가 자동으로 `sudo docker` 사용 |
| 일부 컨테이너 `Restarting` | `dc logs <서비스>`의 마지막 줄 | 포트 충돌이면 같은 포트를 쓰는 다른 프로그램 종료 |
| `targets`에 `down`이 남음 | `lastError` 열 | 기동 직후 30초 정도는 정상. 계속되면 해당 컨테이너 로그 확인 |

## 9. 확인 문제

1. 온프레미스에서 "스위치 포트 다운"을 알려면 무엇이 필요한가? 클라우드에서는 왜 이 문제가 거의 없는가?
2. `up == 0`이 빈 결과일 때 "모든 것이 정상"이라고 말할 수 없는 경우를 하나 드세요. (힌트: 수집 대상 목록 자체가 비었다면?)
3. 이 LAB에서 Prometheus를 두 대 띄운 이유는 무엇이고, 같은 알림이 두 번 오지 않는 이유는 무엇인가? ([08](08-long-term-ha.md)에서 확인)

## 참고 자료

- [Prometheus 개요](https://prometheus.io/docs/introduction/overview/) · [Grafana Loki 문서](https://grafana.com/docs/loki/latest/) · [Grafana Tempo 문서](https://grafana.com/docs/tempo/latest/) · [OpenTelemetry 문서](https://opentelemetry.io/docs/)
- [Thanos 문서](https://thanos.io/tip/thanos/getting-started.md/) · [Alertmanager 문서](https://prometheus.io/docs/alerting/latest/alertmanager/)
- [Google SRE Book — Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/): 4가지 황금 신호, 알림 설계 원칙
