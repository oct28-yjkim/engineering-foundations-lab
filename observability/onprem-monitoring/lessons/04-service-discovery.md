# 04. 서비스 디스커버리 — 무엇을 수집할지 자산 대장이 알려 주게 하기

[← 03 하드웨어](03-hardware-ipmi-redfish.md) · [코스 개요](../README.md) · [다음: 05 로그 →](05-logs-loki-alloy.md)

[Prometheus http_sd_config](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#http_sd_config) · [HTTP SD 응답 형식](https://prometheus.io/docs/prometheus/latest/http_sd/) · [file_sd_config](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#file_sd_config) · [relabel_config](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#relabel_config)

서버를 추가할 때마다 Prometheus 설정에 주소를 직접 적으면 빠뜨리기 쉽습니다. 자산 대장이나 DNS에서 수집 대상을 찾아 등록하고 각 서버에 랙과 포트 정보를 붙입니다.

이 강의를 마치면:

- static·file·HTTP·DNS·Consul SD의 차이와 선택 기준을 설명합니다.
- CMDB가 내놓는 HTTP SD 응답이 relabel을 거쳐 시계열 라벨이 되는 과정을 직접 확인합니다.
- 새 서버를 "입고"(CMDB 상태 변경)하면 수집이 자동으로 시작되고, "폐기"하면 멈추는 것을 봅니다.
- CMDB가 고장 나도 Prometheus가 마지막 목록을 유지한다는 것을 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 서비스 디스커버리(SD) | 출석부 | 새 서버가 생기거나 사라지면 지표를 수집할 대상 목록을 자동으로 갱신하는 기능 |
| static_configs | 손으로 쓴 명단 | 설정 파일에 수집할 주소를 직접 적는 방식. 주소가 바뀌면 설정을 다시 읽어야 합니다. |
| file_sd | 공유 엑셀 | 지정한 JSON이나 YAML 파일의 변경을 감지해 수집 대상을 갱신하는 방식 |
| http_sd | 대장 API | URL을 주기적으로 GET. CMDB·NetBox 같은 시스템이 응답 |
| dns_sd | 전화번호부 | A/AAAA/SRV 레코드로 대상 찾기. 라벨 정보는 없음 |
| `__meta_*` 라벨 | 임시 메모 | SD가 붙여 주는 원재료 라벨. relabel이 끝나면 사라짐 |
| relabel | 메모 정리 | `__meta_*`를 실제 라벨로 옮기거나, 대상 주소를 바꾸거나, 대상을 버림 |
| 입고·폐기 | 전입·전출 신고 | 자산 대장에서 서버 상태를 `active`/`retired`로 바꾸는 운영 절차 |

## 2. 구조

**물리 구조: 해당 없음** — 이 강의의 구성 요소는 모두 [00 강의 그림 0-1](00-overview.md)의 LAB 호스트 컨테이너로 실행됩니다.

**그림 4-1. 논리 구조: CMDB 기반 서비스 디스커버리**

```mermaid
flowchart LR
    subgraph SRC["대상 목록의 원천"]
        CMDB["CMDB :8000<br/>inventory.json<br/>/sd/node · /sd/app"]
        FILE["targets/*.json<br/>(snmp, blackbox, redfish)"]
        DNS["DNS: web → A 레코드 2~3개"]
    end
    subgraph PROM["Prometheus"]
        SDM["SD 관리자<br/>http(30초) · file(감시) · dns(30초)"]
        RL["relabel_configs<br/>labelmap __meta_cmdb_(.+)<br/>instance ← hostname"]
        SC["scrape"]
        SDM -- "대상 + __meta_* 라벨" --> RL --> SC
    end
    CMDB --> SDM
    FILE --> SDM
    DNS --> SDM
    SC --> T["시계열 up{instance=#quot;web-01#quot;, rack=#quot;a#quot;, switch=#quot;sw-tor-a#quot;, ...}"]
```

| 방식 | LAB job | 붙는 정보 | 쓰기 좋은 곳 |
| --- | --- | --- | --- |
| http_sd | `node`, `app` | CMDB의 랙·역할·스위치·포트·BMC | 자산 대장이 있는 조직(NetBox, 사내 CMDB) |
| file_sd | `snmp`, `blackbox_*`, `redfish` | 파일에 적은 라벨 | 장비 목록을 Ansible·스크립트로 생성 |
| dns_sd | `node_dns_demo` | 주소뿐(라벨 없음) | 서비스 이름으로 묶인 서버 무리 |
| static | `prometheus`, `monitoring` | 직접 적은 라벨 | 거의 바뀌지 않는 모니터링 자신 |
| consul_sd | (LAB 없음) | 서비스 태그·메타 | 서비스가 스스로 등록하는 환경 |

## 3. 동작 흐름 — 서버 입고

**그림 4-2. 동작 흐름: 서버 입고**

```mermaid
sequenceDiagram
    autonumber
    actor O as 운영자
    participant C as CMDB
    participant P as Prometheus
    participant W as web-03
    O->>W: 서버 설치, node_exporter 기동
    O->>C: inventory.json 의 web-03 status: planned → active
    P->>C: (30초 주기) GET /sd/node
    C-->>P: [... {"targets":["web-03:9100"],"labels":{"__meta_cmdb_rack":"a",...}}]
    P->>P: relabel: rack="a", switch="sw-tor-a", instance="web-03"
    P->>W: GET /metrics → up{instance="web-03"} = 1
    Note over P: 설정 파일·재시작 없이 수집 시작. 폐기는 반대로 retired → 목록에서 빠짐
```

## 4. 기능 한눈에 — relabel 동작

| action | 하는 일 | LAB 예 |
| --- | --- | --- |
| `labelmap` | 정규식에 맞는 라벨 이름을 바꿔 복사 | `__meta_cmdb_rack` → `rack` |
| `replace`(기본) | 원본 라벨 값을 다른 라벨에 씀 | `__meta_cmdb_hostname` → `instance` |
| `keep` / `drop` | 조건에 맞는 대상만 남기기/버리기 | `__meta_cmdb_env`가 `prod`인 것만 |
| `labeldrop` | 라벨 삭제 | 알림에서 `replica` 제거(08 강의) |
| `__param_*`, `__address__` | 요청 파라미터·접속 주소 바꾸기 | SNMP·blackbox 대리 쿼리(02 강의) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　발견한 서비스와 라벨 조건 → 최종 수집 대상 목록

1. **Skydive에 요청** “이 실습에서 ‘발견한 서비스와 라벨 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. CMDB가 주는 것’입니다.
3. **결과 확인** web-03이 수집 대상에서 빠진 다음 서버를 멈추고 남은 정상 대상과 경보 건수를 세세요. Skydive에 “내 결과와 아래 재검증 기록을 비교하고, 차이가 있으면 처음 달라진 단계에서 멈춰 줘.”라고 요청하세요.

**마무리 질문** 서버 폐기 절차에서 "대장에서 제외"와 "전원 차단"의 순서를 바꾸면 무슨 일이 생기는가?

실행기 계획 · 실행 후 직접 확인 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 4-1. CMDB가 주는 것

```bash
curl -s --noproxy '*' localhost:8000/inventory | jq -c '.servers[] | {hostname, rack, role, switch, switch_port, status: (.status // "active")}'
curl -s --noproxy '*' localhost:8000/sd/node | jq '.[0]'
curl -s --noproxy '*' localhost:8000/sd/node | jq -r '.[].targets[0]'
```

```text
{"hostname":"web-01","rack":"a","role":"web","switch":"sw-tor-a","switch_port":"Gi1/0/1","status":"active"}
{"hostname":"web-02","rack":"a","role":"web","switch":"sw-tor-a","switch_port":"Gi1/0/2","status":"active"}
{"hostname":"api-01","rack":"b","role":"api","switch":"sw-tor-b","switch_port":"Gi1/0/1","status":"active"}
{"hostname":"db-01","rack":"b","role":"db","switch":"sw-tor-b","switch_port":"Gi1/0/2","status":"active"}
{"hostname":"web-03","rack":"a","role":"web","switch":"sw-tor-a","switch_port":"Gi1/0/3","status":"planned"}
{
  "targets": [
    "web-01:9100"
  ],
  "labels": {
    "__meta_cmdb_dc": "dc1",
    "__meta_cmdb_rack": "a",
    "__meta_cmdb_role": "web",
    "__meta_cmdb_env": "prod",
    "__meta_cmdb_switch": "sw-tor-a",
    "__meta_cmdb_switch_port": "Gi1/0/1",
    "__meta_cmdb_hostname": "web-01"
  }
}
web-01:9100
web-02:9100
api-01:9100
db-01:9100
```

`web-03`은 `status: planned`(입고 예정)라 SD 응답에서 빠져 있습니다. `/sd/app`은 `app_port`가 있는 서버만 돌려줍니다(db-01 제외).

### LAB 4-2. relabel 전과 후

Prometheus는 대상마다 "발견된 라벨(relabel 전)"과 "최종 라벨"을 함께 보관합니다.

```bash
curl -s --noproxy '*' 'localhost:9090/api/v1/targets?state=active' |
  jq '.data.activeTargets[] | select(.labels.job=="node" and .labels.instance=="db-01") | {discoveredLabels, labels}'
```

```text
{
  "discoveredLabels": {
    "__address__": "db-01:9100",
    "__always_scrape_classic_histograms__": "false",
    "__convert_classic_histograms_to_nhcb__": "false",
    "__meta_cmdb_bmc": "bmc-db-01",
    "__meta_cmdb_dc": "dc1",
    "__meta_cmdb_env": "prod",
    "__meta_cmdb_hostname": "db-01",
    "__meta_cmdb_rack": "b",
    "__meta_cmdb_role": "db",
    "__meta_cmdb_switch": "sw-tor-b",
    "__meta_cmdb_switch_port": "Gi1/0/2",
    "__meta_url": "http://cmdb:8000/sd/node",
    "__metrics_path__": "/metrics",
    "__scheme__": "http",
    "__scrape_interval__": "15s",
    "__scrape_native_histograms__": "false",
    "__scrape_timeout__": "10s",
    "job": "node"
  },
  "labels": {
    "bmc": "bmc-db-01",
    "dc": "dc1",
    "env": "prod",
    "hostname": "db-01",
    "instance": "db-01",
    "job": "node",
    "rack": "b",
    "role": "db",
    "switch": "sw-tor-b",
    "switch_port": "Gi1/0/2"
  }
}
```

`__meta_cmdb_*`는 relabel 뒤에 사라지고 `rack`, `switch` 같은 라벨만 남습니다. `__address__`(db-01:9100)는 접속에만 쓰고, `instance`는 사람이 읽기 좋게 `db-01`로 바꿨습니다.

### LAB 4-3. 같은 서버, DNS로 찾으면

```bash
pq 'up{job="node", role="web"}'
pq 'up{job="node_dns_demo"}'
```

```text
instance=web-01 job=node rack=a role=web switch=sw-tor-a switch_port=Gi1/0/1  =>  1
instance=web-02 job=node rack=a role=web switch=sw-tor-a switch_port=Gi1/0/2  =>  1
instance=172.19.0.24:9100 job=node_dns_demo  =>  1
instance=172.19.0.29:9100 job=node_dns_demo  =>  0
instance=172.19.0.4:9100 job=node_dns_demo  =>  1
```

DNS SD는 대상은 찾지만 IP 주소만 남고 랙·역할 정보가 없습니다. 알림에서 "172.19.0.20 다운"은 조치하기 어렵습니다. 그래서 DNS SD를 쓸 때도 relabel로 이름을 붙이거나, 라벨은 CMDB에서 가져오는 구성을 씁니다.

### LAB 4-4. 서버 입고 — 설정 변경 없이 수집 시작

랙 A에 web-03을 설치하고(컨테이너 기동), CMDB 상태를 `active`로 바꿉니다.

```bash
INV=observability/onprem-monitoring/labs/configs/cmdb/inventory.json
cp "$INV" /tmp/inventory.backup.json
dc --profile scale up -d web-03 2>&1 | tail -1
sed -i 's/"switch_port": "Gi1\/0\/3", "node_port": 9100, "app_port": 8080, "status": "planned"/"switch_port": "Gi1\/0\/3", "node_port": 9100, "app_port": 8080, "status": "active"/' "$INV"
curl -s --noproxy '*' localhost:8000/sd/node | jq -r '.[].targets[0]'
sleep 40
targets '^(node|app)$'
pq 'up{instance="web-03"}'
```

```text
 Container onprem-lab-web-03-1 Started 
web-01:9100
web-02:9100
api-01:9100
db-01:9100
web-03:9100
app   api-01  up
app   web-01  up
app   web-02  up
app   web-03  up
node  api-01  up
node  db-01   up
node  web-01  up
node  web-02  up
node  web-03  up
instance=web-03 job=app rack=a role=web switch=sw-tor-a switch_port=Gi1/0/3  =>  1
instance=web-03 job=node rack=a role=web switch=sw-tor-a switch_port=Gi1/0/3  =>  1
```

Prometheus 설정도 재시작도 건드리지 않았습니다. DNS SD 쪽은 `web` 별칭(A 레코드)이 하나 늘어 3개가 되는데, 다시 묻는 주기와 수집 주기 때문에 HTTP SD보다 늦게 반영됩니다.

```bash
sleep 45   # DNS SD는 30초마다 다시 묻고, 이 job은 60초마다 수집
pq 'count(up{job="node_dns_demo"})'
```

```text
  =>  3
```

### LAB 4-5. CMDB가 고장 나면

자산 대장 파일이 깨진 상황(잘못된 편집, CMDB 서버 장애)을 만듭니다.

```bash
echo '{ broken json' > "$INV"
curl -s --noproxy '*' -o /dev/null -w 'CMDB 응답: HTTP %{http_code}\n' localhost:8000/sd/node
sleep 35
pq 'prometheus_sd_http_failures_total'
pq 'count(up{job="node"})'
```

```text
CMDB 응답: HTTP 500
instance=localhost:9090 job=prometheus  =>  4
  =>  5
```

HTTP SD가 실패해도 Prometheus는 **마지막으로 성공한 목록을 유지**하므로 수집은 계속됩니다. 대신 이 상태에서는 새 서버가 자동으로 추가되지 않으므로 `increase(prometheus_sd_http_failures_total[10m]) > 0`을 알림으로 걸어 둡니다.

<a id="lab-recheck"></a>

### LAB 4-6. 서버 폐기

> **재검증 통과 · 2026-12-27**　web-03을 수집 대상에서 뺀 뒤 중지했습니다. api-01·db-01·web-01·web-02가 모두 `up`이었고 `InstanceDown`은 0건이었습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639563)

대장을 복구하고 web-03을 `retired`로 바꾼 뒤 컨테이너를 내립니다.

```bash
cp /tmp/inventory.backup.json "$INV"
sed -i 's/"status": "planned"/"status": "retired"/' "$INV"
curl -s --noproxy '*' localhost:8000/sd/node | jq -r '.[].targets[0]'
(
  set -e -o pipefail
  # 실제 수집 대상에서 web-03이 사라지고 나머지 네 대가 모두 정상일 때까지 기다립니다.
  ready=no
  for attempt in {1..24}; do
    active=$(targets '^node$')
    if [ "$(awk '{print $2, $3}' <<< "$active" | LC_ALL=C sort)" = \
         "$(printf '%s up\n' api-01 db-01 web-01 web-02)" ]; then
      ready=yes
      break
    fi
    sleep 5
  done
  [ "$ready" = yes ] || { echo "수집 대상 확인 실패"; echo "$active"; exit 1; }
  dc --profile scale stop web-03 2>&1 | tail -1
  echo "$active"
  curl -fsS --noproxy '*' localhost:9090/api/v1/alerts |
    jq -e 'select(.status == "success" and (.data.alerts | type == "array"))
           | [.data.alerts[] | select(.labels.alertname == "InstanceDown")] | length
           | if . == 0 then . else error("InstanceDown \(.)건") end'
)
```

```text
web-01:9100
web-02:9100
api-01:9100
db-01:9100
 Container onprem-lab-web-03-1 Stopped 
node  api-01  up
node  db-01   up
node  web-01  up
node  web-02  up
0
```

**순서가 중요합니다.** 대장에서 먼저 빼고(수집 중단) 서버를 내리면 `InstanceDown` 알림이 울리지 않습니다. 거꾸로 하면 "폐기 작업"이 장애 알림으로 오고, 이런 일이 반복되면 당번이 알림을 무시하게 됩니다. 원래 대장으로 되돌립니다.

```bash
cp /tmp/inventory.backup.json "$INV"
dc --profile scale rm -f web-03 2>&1 | tail -1
curl -s --noproxy '*' localhost:8000/sd/node | jq -r '.[].targets[0]'
```

```text
 Container onprem-lab-web-03-1 Removed 
web-01:9100
web-02:9100
api-01:9100
db-01:9100
```

### LAB 4-7. file_sd — 파일을 고치면 바로 반영

```bash
TF=observability/onprem-monitoring/labs/configs/prometheus/targets/blackbox-tcp.json
cp "$TF" /tmp/blackbox-tcp.backup.json
python3 - "$TF" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
d.append({"targets": ["loki:3100", "tempo:3200"], "labels": {"rack": "mon", "service": "observability"}})
json.dump(d, open(p, "w"), indent=2)
PY
sleep 15
targets blackbox_tcp
cp /tmp/blackbox-tcp.backup.json "$TF"
```

```text
blackbox_tcp  db-01:5432  up
blackbox_tcp  loki:3100   up
blackbox_tcp  tempo:3200  up
```

file_sd는 파일 변경을 감시(inotify)하므로 몇 초 안에 반영됩니다. 장비 목록을 Ansible 인벤토리나 NetBox에서 생성해 이 파일로 떨어뜨리는 구성이 흔합니다.

## 6. 제약사항

| 제약 | 내용 |
| --- | --- |
| 대장의 정확도 = 감시 범위 | 대장에 없는 서버는 아무도 감시하지 않음. 반대로 대장에만 있고 실물이 없으면 거짓 알림. 주기적으로 "대장 vs 실제 응답" 대조(`up` 없는 대장 항목, 대장에 없는 스위치 포트 MAC) |
| HTTP SD 응답 크기·주기 | 수천 대면 응답이 커짐. `refresh_interval`과 CMDB 부하 조절 |
| 라벨 변경 = 새 시계열 | 랙 이동으로 `rack` 값이 바뀌면 이전 시계열과 끊김. 자주 바뀌는 정보는 라벨 대신 info 지표로 두고 `group_left` 조인 |
| DNS SD | TTL·캐시 때문에 반영이 늦고 라벨이 없음 |
| file_sd 원자성 | 파일을 쓰는 중에 읽히면 일시적으로 대상이 빠짐. 임시 파일 → rename |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| 새 서버가 안 잡힘 | `curl CMDB/sd/node`에 있는가, `prometheus_sd_http_failures_total` | 대장 상태·응답 형식 |
| 대상은 있는데 라벨이 빔 | Status › Service Discovery의 discovered labels | relabel 정규식과 `__meta_` 이름 |
| 폐기한 서버 알림 | 대장에 남아 있음 | 폐기 절차 순서(대장 먼저) |
| 같은 서버가 두 번 수집 | 두 job이 같은 대상을 찾음 | job 간 `keep`/`drop`으로 분리 |

## 8. 확인 문제

1. 서버 폐기 절차에서 "대장에서 제외"와 "전원 차단"의 순서를 바꾸면 무슨 일이 생기는가?
2. 랙 이동이 잦은 환경에서 `rack` 라벨을 모든 시계열에 붙이면 생기는 문제와 대안은?
3. CMDB가 다운된 상태로 하루가 지났다. 수집에는 문제가 없었는데 무엇을 놓쳤을 수 있는가?

## 참고 자료

- [Prometheus 설정 — SD 종류 전체 목록](https://prometheus.io/docs/prometheus/latest/configuration/configuration/)
- [NetBox](https://netboxlabs.com/docs/netbox/) · [netbox-plugin-prometheus-sd](https://github.com/FlxPeters/netbox-plugin-prometheus-sd): 오픈소스 CMDB를 HTTP SD 원천으로
- [Consul 서비스 디스커버리](https://developer.hashicorp.com/consul/docs/use-case/service-discovery) · [consul_sd_config](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#consul_sd_config)
- [Relabeling 해설(Prometheus 블로그·문서)](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#relabel_config)
