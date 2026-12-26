# 07. Grafana·Alertmanager — 보여 주고, 필요한 사람만 깨우기

[← 06 트레이스](06-traces-otel-tempo.md) · [코스 개요](../README.md) · [다음: 08 장기 보관·HA →](08-long-term-ha.md)

[Grafana provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/) · [Prometheus 알림 규칙](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) · [Alertmanager 설정](https://prometheus.io/docs/alerting/latest/configuration/) · [amtool](https://github.com/prometheus/alertmanager#amtool) · [Google SRE — 알림 원칙](https://sre.google/sre-book/monitoring-distributed-systems/)

한 장비의 장애로 여러 서비스에서 동시에 경보가 울릴 수 있습니다. Grafana에서 관련 지표와 로그를 함께 살펴보고, Alertmanager에서 같은 원인의 알림을 묶어 담당자에게 보냅니다.

이 강의를 마치면:

- Grafana 데이터 소스·대시보드를 파일로 관리(provisioning)하고 API로 확인합니다.
- 알림 규칙의 상태(inactive → pending → firing)와 `for`의 의미를 설명합니다.
- Alertmanager 라우팅 트리를 `amtool`로 시험하고, 묶기·억제·침묵을 실제로 일으켜 봅니다.
- **억제(inhibit)는 원인 알림이 먼저 firing이어야 동작한다**는 함정을 이 LAB에서 실제로 겪은 기록으로 확인합니다.
- Alertmanager 한 대를 꺼도 알림이 가고, Watchdog으로 "알림 경로 자체의 고장"을 잡는 방법을 익힙니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| provisioning | 설계도로 짓기 | Grafana가 시작할 때 데이터 소스와 대시보드를 설정 파일에서 불러오는 방식 |
| 알림 규칙 | 경보 조건 | 어떤 지표가 어느 조건을 얼마 동안 만족하면 알림을 보낼지 정한 기준 |
| pending | 경보 대기 | 조건은 충족했지만 알림을 보내기까지 정한 시간(`for`)이 지나지 않은 상태 |
| 라우팅 트리 | 우편 분류 | 라벨(`severity`, `team`)로 받는 사람(receiver)을 고름 |
| group_by | 한 봉투에 담기 | 같은 라벨 값의 알림을 한 번에 보냄. `group_wait` 동안 모았다가 발송 |
| inhibit | 원인만 알리기 | A 알림이 울리는 동안 관련 B 알림을 보내지 않음(스위치 다운 → 그 뒤 서버 다운 알림 생략) |
| silence | 방해 금지 | 정해진 시간 동안 조건에 맞는 알림을 보내지 않음(계획 작업) |
| Watchdog | 생존 신호 | 항상 울리는 알림. 이게 **안 오면** 알림 경로가 고장 난 것(dead man's switch) |
| 알림 피로 | 양치기 소년 | 쓸모없는 알림이 많아 진짜 알림을 무시하게 되는 상태 |

## 2. 구조

**물리 구조: 해당 없음** — 이 강의의 구성 요소는 모두 [00 강의 그림 0-1](00-overview.md)의 LAB 호스트 컨테이너로 실행됩니다.

**그림 7-1. 논리 구조: Grafana·Alertmanager 알림 경로**

```mermaid
flowchart LR
    PA["Prometheus A"] & PB["Prometheus B"] -- "같은 알림 2번<br/>(replica 라벨 제거)" --> AM1
    PA & PB --> AM2
    LR["Loki ruler"] --> AM1 & AM2
    subgraph AMC["Alertmanager 클러스터"]
        AM1["am-1 :9093"] -. "gossip :9094<br/>(침묵·발송 기록 공유)" .-> AM2["am-2 :9094→9093"]
        AM2 -. "gossip" .-> AM1
    end
    AM1 & AM2 --> RT{"라우팅 트리"}
    RT -- "alertname=Watchdog" --> D["deadman<br/>(1분마다)"]
    RT -- "severity=critical" --> PG["pager<br/>(PagerDuty 자리)"]
    RT -- "severity=warning" --> CH["chat<br/>(Slack 자리)"]
    G["Grafana :3000<br/>Thanos · Loki · Tempo · Alertmanager"] --> PA & AM1
```

| 구성 | LAB |
| --- | --- |
| Grafana 13.3.2 | [datasources.yaml](../labs/configs/grafana/provisioning/datasources/datasources.yaml), 대시보드 [dc1-overview.json](../labs/configs/grafana/dashboards/dc1-overview.json) |
| 알림 규칙 | [rules/](../labs/configs/prometheus/rules/node.yml) 6개 파일(node, network, probe, hardware, app, meta) + Loki 규칙 |
| Alertmanager v0.35.1 ×2 | [alertmanager.yml](../labs/configs/alertmanager/alertmanager.yml) |
| 알림 수신기 | [notify_sink.py](../labs/sim/notify_sink.py): 받은 알림을 `notify_log`로 보여 줌(`묶음=N건`은 한 번에 받은 개수) |

## 3. 동작 흐름 — 알림 하나의 일생

**그림 7-2. 동작 흐름: 알림 하나의 일생**

```mermaid
sequenceDiagram
    autonumber
    participant P as Prometheus A·B
    participant M as Alertmanager 클러스터
    participant R as receiver
    P->>P: expr 참 → pending (for 시작)
    P->>P: for 경과 → firing
    P->>M: POST /api/v2/alerts (두 Prometheus 모두, 주기적으로 재전송)
    M->>M: 같은 라벨 = 같은 알림(중복 제거)
    M->>M: 침묵 확인 → 억제 확인 → 라우팅 → 그룹에 넣기
    Note over M: group_wait 10s 동안 같은 그룹 알림을 더 모음
    M->>R: 묶음 1통 발송 (am-1이 보냈으면 gossip으로 am-2도 "보냈음" 기록)
    P->>M: 조건 해제 → resolved
    M->>R: RESOLVED 발송 (send_resolved: true)
```

## 4. 기능 한눈에

| 하고 싶은 것 | 설정 |
| --- | --- |
| 심각도별 채널 | `routes: - matchers: [severity = critical] → receiver: pager` |
| 같은 랙 알림 한 통으로 | `group_by: [alertname, dc, rack]` |
| 첫 알림을 빨리, 갱신은 천천히 | `group_wait: 10s`, `group_interval: 1m`, `repeat_interval: 4h` |
| 스위치 다운 시 뒤쪽 알림 생략 | `inhibit_rules: source SwitchDown → target InstanceDown·ProbeFailed, equal: [rack]` |
| 계획 작업 | `amtool silence add instance=db-01 --duration 2h --comment "..."` |
| 업무 시간에만 | `time_intervals` + `active_time_intervals` |
| 알림 경로 생존 확인 | `Watchdog` 알림 → 외부 dead man's switch 서비스 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　경고식과 지속 시간 → 상태 전환 시각과 알림 조건

1. **Skydive에 요청** “이 실습에서 ‘경고식과 지속 시간’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. Grafana — 파일로 만든 데이터 소스와 대시보드’입니다.
3. **결과 확인** **상태 전환 시각과 알림 조건**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** group&#95;by에 instance를 넣으면 랙 장애 때 알림이 어떻게 바뀌는가?

실행기 계획 · 실행 후 직접 확인 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 7-1. Grafana — 파일로 만든 데이터 소스와 대시보드

브라우저로 http://localhost:3000 → **Dashboards › 온프레미스 LAB › DC1 데이터센터 개요**를 열면 됩니다. 여기서는 API로 같은 내용을 확인합니다.

```bash
G() { curl -s --noproxy '*' -u admin:lab-admin "localhost:3000$1"; }
G /api/health | jq -c '{version, database}'
G /api/datasources | jq -r '.[] | "\(.uid)\t\(.type)\t\(.url)"' | _cols
G /api/dashboards/uid/dc1-overview | jq -r '.dashboard.panels[] | select(.type != "row") | "\(.type)\t\(.title)"' | _cols
```

```text
{"version":"13.3.2","database":"ok"}
alertmanager  alertmanager  http://am-1:9093
loki          loki          http://loki:3100
prom-a        prometheus    http://prom-a:9090
tempo         tempo         http://tempo:3200
thanos        prometheus    http://thanos-query:10902
state-timeline  수집 대상 상태 (0=실패)
timeseries      CPU 사용률
timeseries      /data 사용률
timeseries      스위치 포트 수신 bps
timeseries      포트 상태 (1=up 2=down) · 입력 오류/s
timeseries      온도 (℃)
timeseries      팬 RPM · 소비 전력(W)
timeseries      요청/s · 5xx 비율
timeseries      p99 지연 (exemplar → Tempo)
state-timeline  blackbox 검사 성공 (1/0)
```

Grafana가 실제로 데이터를 가져오는지도 데이터 소스 프록시로 확인합니다(Grafana → Thanos Query → Prometheus 두 대).

```bash
G '/api/datasources/proxy/uid/thanos/api/v1/query?query=count(up)' | jq -c '.data.result'
G /api/datasources/uid/tempo/health | jq -c '{status, message}'
```

```text
[{"metric":{},"value":[1796544954.179,"43"]}]
{"status":"OK","message":"Data source is working"}
```

UI에서 데이터 소스를 클릭해 만들면 Grafana DB에만 남아 재설치 때 사라집니다. provisioning 파일은 Git으로 리뷰·복구할 수 있습니다.

### LAB 7-2. 알림 규칙과 상태

```bash
curl -s --noproxy '*' localhost:9090/api/v1/rules?type=alert | jq -r '.data.groups[] | .name as $g | .rules[] | "\($g)\t\(.name)\t\(.state)\tfor=\(.duration)s"' | _cols
```

```text
app.alerts       HighErrorRate               inactive  for=60s
app.alerts       HighLatencyP99              inactive  for=60s
hardware.alerts  HardwareComponentUnhealthy  inactive  for=30s
hardware.alerts  TemperatureNearCritical     inactive  for=60s
meta.alerts      Watchdog                    firing    for=0s
meta.alerts      ScrapeTargetDown            inactive  for=120s
network.alerts   SwitchDown                  inactive  for=30s
network.alerts   InterfaceDown               inactive  for=60s
network.alerts   InterfaceErrors             inactive  for=60s
network.alerts   UplinkSaturated             inactive  for=300s
node.alerts      InstanceDown                inactive  for=120s
node.alerts      DataDiskAlmostFull          inactive  for=60s
node.alerts      DataDiskWillFillIn1h        inactive  for=120s
node.alerts      BackupStale                 inactive  for=60s
node.alerts      SmartDiskUnhealthy          inactive  for=60s
probe.alerts     ProbeFailed                 inactive  for=120s
probe.alerts     SlowHTTPProbe               inactive  for=120s
```

`for`는 "잠깐 튀는 값으로 깨우지 않기" 위한 대기 시간입니다. 길면 늦게 알고, 짧으면 시끄럽습니다. `Watchdog`만 항상 `firing`입니다.

### LAB 7-3. 라우팅 트리 시험 — amtool

```bash
AMT() { dc exec -T am-1 amtool --alertmanager.url=http://localhost:9093 "$@"; }
dc exec -T am-1 amtool check-config /etc/alertmanager/alertmanager.yml | head -8
dc exec -T am-1 amtool config routes show --config.file=/etc/alertmanager/alertmanager.yml
dc exec -T am-1 amtool config routes test --config.file=/etc/alertmanager/alertmanager.yml severity=critical alertname=InstanceDown
dc exec -T am-1 amtool config routes test --config.file=/etc/alertmanager/alertmanager.yml severity=warning alertname=BackupStale
dc exec -T am-1 amtool config routes test --config.file=/etc/alertmanager/alertmanager.yml alertname=Watchdog severity=none
```

```text
Checking '/etc/alertmanager/alertmanager.yml'  SUCCESS
Found:
 - global config
 - route
 - 2 inhibit rules
 - 3 receivers
 - 0 templates

Routing tree:
.
└── default-route  receiver: chat
    ├── {alertname="Watchdog"}  receiver: deadman
    ├── {severity="critical"}  receiver: pager
    └── {severity="warning"}  receiver: chat

pager
chat
deadman
```

라우팅을 바꿀 때는 운영에 올리기 전에 `routes test`로 대표 알림 몇 개가 원하는 채널로 가는지 확인합니다.

### LAB 7-4. 묶기 — 같은 랙의 같은 알림은 한 통

sw-tor-b의 포트 두 개(api-01, db-01 연결)를 동시에 내립니다.

```bash
fault sw-tor-b port-down 1; fault sw-tor-b port-down 2
sleep 100
alerts | grep InterfaceDown
notify_log 4 | grep InterfaceDown
fault sw-tor-b port-up 1; fault sw-tor-b port-up 2
```

```text
ifIndex 1 (Gi1/0/1) -> down
ifIndex 2 (Gi1/0/2) -> down
firing  InterfaceDown  sw-tor-b  rack=b
firing  InterfaceDown  sw-tor-b  rack=b
08:17:22 [pager] FIRING   InterfaceDown severity=critical instance=sw-tor-b receiver=pager 묶음=2건
08:17:22 [pager] FIRING   InterfaceDown severity=critical instance=sw-tor-b receiver=pager 묶음=2건
ifIndex 1 (Gi1/0/1) -> up
ifIndex 2 (Gi1/0/2) -> up
```

알림은 2개지만 `group_by: [alertname, dc, rack]`이 같아 **한 번의 발송(묶음=2건)**으로 왔습니다. 랙 전체 장애 때 수십 통 대신 한 통이 갑니다.

### LAB 7-5. 억제 — 원인 알림만 받기, 그리고 타이밍 함정

랙 A 스위치와 그 뒤의 web-01을 멈춥니다(전원·스위치 장애 흉내).

```bash
dc pause sw-tor-a web-01 2>&1 | tail -1
sleep 170
alerts | grep -E 'SwitchDown|InstanceDown|ProbeFailed'
amalerts | grep -E 'SwitchDown|InstanceDown|ProbeFailed'
notify_log 6 | grep -E 'SwitchDown|InstanceDown|ProbeFailed'
dc unpause sw-tor-a web-01 2>&1 | tail -1
```

```text
 Container onprem-lab-sw-tor-a-1 Paused 
firing  InstanceDown   web-01                     rack=a
firing  ProbeFailed    http://web-01:8080/health  rack=a
firing  SwitchDown     sw-tor-a                   rack=a
active      SwitchDown             sw-tor-a                   inhibitedBy=0  silencedBy=0
suppressed  InstanceDown           web-01                     inhibitedBy=1  silencedBy=0
suppressed  ProbeFailed            http://web-01:8080/health  inhibitedBy=1  silencedBy=0
08:18:37 [pager] FIRING   SwitchDown severity=critical instance=sw-tor-a receiver=pager 묶음=1건
 Container onprem-lab-sw-tor-a-1 Unpaused
```

Prometheus에서는 세 종류가 모두 firing이지만, Alertmanager에서 `InstanceDown`·`ProbeFailed`는 `suppressed`(inhibitedBy=1)이고 당번에게는 **`SwitchDown` 한 통**만 갔습니다.

이 결과는 설정 한 줄을 고친 뒤의 것입니다. LAB을 처음 만들 때는 모든 규칙이 `for: 1m`, SNMP 수집 간격이 30초였고, 같은 실험에서 아래처럼 **결과 알림이 원인보다 먼저 발송**됐습니다(실제 기록).

```text
07:26:50 [pager] FIRING   ProbeFailed severity=critical instance=http://web-01:8080/health receiver=pager
07:26:50 [pager] FIRING   ProbeFailed severity=critical instance=http://web-02:8080/health receiver=pager
07:26:52 [pager] FIRING   InstanceDown severity=critical instance=web-01 receiver=pager
07:26:52 [pager] FIRING   InstanceDown severity=critical instance=web-02 receiver=pager
07:27:07 [pager] FIRING   SwitchDown severity=critical instance=sw-tor-a receiver=pager
```

억제는 **발송 시점에 원인 알림이 이미 firing인 경우에만** 동작합니다. SNMP 수집이 30초 간격이라 `SwitchDown`이 늦게 firing되는 동안 서버 알림이 먼저 나간 것입니다. 그래서 지금 설정은 원인 쪽을 빠르게(`SwitchDown for: 30s`, SNMP 15초), 결과 쪽을 느리게(`InstanceDown`·`ProbeFailed for: 2m`) 맞췄습니다([network.yml](../labs/configs/prometheus/rules/network.yml), [node.yml](../labs/configs/prometheus/rules/node.yml)).

### LAB 7-6. 침묵 — 계획 작업 중에는 조용히

db-01 백업 서버 교체 작업을 가정해 백업 알림을 30분 침묵시킨 뒤 백업 실패를 일으킵니다.

```bash
SID=$(AMT silence add alertname=BackupStale instance=db-01 --duration=30m --author=onprem-lab --comment="백업 장비 교체 작업(CHG-0001)")
echo "silence id: $SID"
fault db-01 backup-fail
sleep 80
amalerts | grep BackupStale
curl -s --noproxy '*' localhost:9094/api/v2/silences | jq -r '.[] | select(.status.state=="active") | "am-2에도 복제됨: \(.id) \(.comment)"'
notify_log 20 | grep -c BackupStale
AMT silence expire "$SID"
fault db-01 backup-ok
```

```text
silence id: 7b4f3452-986c-4232-a984-bfe649fc6025
마지막 백업 성공을 30시간 전으로 고정
suppressed  BackupStale  db-01  inhibitedBy=0  silencedBy=1
am-2에도 복제됨: 7b4f3452-986c-4232-a984-bfe649fc6025 백업 장비 교체 작업(CHG-0001)
0
백업 정상
```

침묵은 am-1에 걸었지만 gossip으로 am-2에도 복제됐습니다. 그래서 어느 쪽이 발송을 맡아도 조용합니다. 침묵에는 **반드시 기간과 변경 번호를 남기고**, 작업이 끝나면 바로 해제합니다. "무기한 침묵"은 장애를 숨기는 가장 흔한 원인입니다.

### LAB 7-7. Alertmanager 한 대 장애

```bash
curl -s --noproxy '*' localhost:9093/api/v2/status | jq -c '{cluster: .cluster.status, peers: [.cluster.peers[].address]}'
dc stop am-1 2>&1 | tail -1
fault db-01 smart-fail /dev/sda
sleep 130   # textfile 15초 + 수집 15초 + for 1m + group_wait 10초
notify_log 1
fault db-01 smart-ok
dc start am-1 2>&1 | tail -1
```

```text
{"cluster":"ready","peers":["172.19.0.2:9094","172.19.0.6:9094"]}
 Container onprem-lab-am-1-1 Stopped 
SMART 이상: /dev/sda
08:25:07 [pager] FIRING   SmartDiskUnhealthy severity=critical instance=db-01 receiver=pager 묶음=1건
SMART 정상
 Container onprem-lab-am-1-1 Started
```

Prometheus는 알림을 **모든** Alertmanager에 보내고, Alertmanager끼리는 누가 보냈는지 공유합니다. 그래서 한 대가 죽어도 알림이 가고, 둘 다 살아 있어도 한 통만 갑니다. Alertmanager 앞에 로드 밸런서를 두지 않는 이유입니다.

### LAB 7-8. Watchdog — 알림이 안 오는 것도 장애

```bash
curl -s --noproxy '*' localhost:9099/log | grep deadman | tail -3
```

```text
08:19:58 [deadman] FIRING   Watchdog severity=none instance=- receiver=deadman 묶음=1건
08:21:28 [deadman] FIRING   Watchdog severity=none instance=- receiver=deadman 묶음=1건
08:22:58 [deadman] FIRING   Watchdog severity=none instance=- receiver=deadman 묶음=1건
```

1~2분마다(`repeat_interval: 1m` + `group_interval: 30s`) `Watchdog`이 옵니다. 운영에서는 이 webhook을 외부(다른 데이터센터·SaaS)의 dead man's switch 서비스로 보내고, **N분간 안 오면 그쪽이 사람을 깨웁니다**. Prometheus·Alertmanager·네트워크 중 하나라도 끊기면 아무 알림도 오지 않기 때문에, 같은 시스템 안에서는 자기 고장을 알릴 수 없습니다.

## 6. 제약사항

| 제약 | 내용 |
| --- | --- |
| 억제 타이밍 | 원인 알림이 먼저 firing이어야 함 → `for`·수집 간격 설계(LAB 7-5) |
| 억제 범위 | `equal` 라벨이 양쪽에 있어야 함. CMDB 라벨(`rack`)이 없는 알림은 억제되지 않음 |
| 침묵 남용 | 만료 없는 침묵, 넓은 매처(`instance=~".*"`)는 장애를 숨김 |
| Grafana 알림 | Grafana에도 자체 알림 기능이 있으나 이 코스는 규칙을 Git으로 관리하기 쉬운 Prometheus·Loki 규칙 + Alertmanager로 통일 |
| LAB | 알림 채널은 가짜 webhook. 실제 Slack·메일은 `slack_configs`, `email_configs`(SMTP 릴레이 필요) |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| 알림이 두 통씩 옴 | 알림 라벨에 `replica`가 남았나 | `alert_relabel_configs`로 `replica` 제거 |
| firing인데 안 옴 | `amalerts`의 silencedBy·inhibitedBy, `alertmanager_notifications_failed_total` | 침묵·억제 확인, receiver URL |
| 해결됐는데 계속 옴 | `send_resolved`, `resolve_timeout` | Prometheus가 계속 보내는지(규칙 상태) |
| 클러스터 분리 | `/api/v2/status`의 peers | 9094 TCP·UDP 방화벽 |
| 대시보드 "No data" | 데이터 소스 프록시 쿼리 | 데이터 소스 URL, 쿼리 라벨 |

## 8. 확인 문제

1. `group_by`에 `instance`를 넣으면 랙 장애 때 알림이 어떻게 바뀌는가?
2. 억제 규칙이 있는데도 결과 알림이 먼저 온다. 무엇을 조정하겠는가(두 가지 이상)?
3. Watchdog 알림을 같은 Alertmanager의 Slack 채널로 보내면 왜 의미가 없는가?

## 참고 자료

- [Alertmanager 개념 — grouping·inhibition·silences·HA](https://prometheus.io/docs/alerting/latest/alertmanager/)
- [Alertmanager 고가용성](https://github.com/prometheus/alertmanager#high-availability)
- [Grafana 데이터 소스 provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/#data-sources) · [대시보드 provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/#dashboards)
- [Awesome Prometheus alerts](https://samber.github.io/awesome-prometheus-alerts/): 자주 쓰는 규칙 모음(그대로 쓰지 말고 `for`·임계값을 환경에 맞게)
- [Healthchecks](https://github.com/healthchecks/healthchecks): 직접 설치 가능한 dead man's switch
