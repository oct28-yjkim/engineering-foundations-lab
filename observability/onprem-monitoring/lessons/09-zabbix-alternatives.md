# 09. Zabbix와 대안 비교 — 올인원 설치형 모니터링

[← 08 장기 보관·HA](08-long-term-ha.md) · [코스 개요](../README.md) · [다음: 10 장애 훈련 →](10-incident-drills.md)

[Zabbix 8.0 문서](https://www.zabbix.com/documentation/8.0/en/manual) · [Zabbix API](https://www.zabbix.com/documentation/8.0/en/manual/api) · [Zabbix Docker 이미지](https://www.zabbix.com/documentation/8.0/en/manual/installation/containers) · [Zabbix 템플릿 저장소](https://git.zabbix.com/projects/ZBX/repos/zabbix/browse/templates)

Zabbix에서는 서버 지표를 수집하고 저장하는 일부터 알림 규칙을 정하고 화면으로 확인하는 일까지 한 제품에서 관리합니다. 같은 가상 데이터센터를 Prometheus와 Zabbix로 각각 관찰해 운영 방법을 비교합니다.

이 강의를 마치면:

- Zabbix 구성(server, DB, web, agent, proxy)과 수집 방식(passive·active agent, SNMP, IPMI)을 Prometheus와 대응시킵니다.
- API로 서버(agent)와 스위치(SNMPv3)를 등록하고, 템플릿이 자동으로 만든 항목·트리거를 확인합니다.
- LLD(저수준 자동 발견)로 스위치 포트가 항목이 되고, 포트 다운이 Problem으로 뜨는 것을 봅니다.
- Zabbix, Prometheus 스택, 그 밖의 설치형 대안(Icinga, LibreNMS, Checkmk, Netdata, VictoriaMetrics)을 선택 기준표로 정리합니다.

## 1. 쉬운 말로 먼저

| 용어 | Zabbix | Prometheus 스택에서 비슷한 것 |
| --- | --- | --- |
| 호스트(host) | 감시 대상 하나(서버·스위치) | `instance` 라벨이 같은 대상 |
| 아이템(item) | 수집하는 값 하나(`system.cpu.load[all,avg1]`) | 시계열 하나 |
| 트리거(trigger) | 조건식 → Problem | 알림 규칙 |
| 템플릿 | 아이템·트리거·그래프 묶음(“Linux by Zabbix agent”) | exporter + 규칙 + 대시보드 묶음(mixin) |
| LLD | 포트·디스크·파일시스템을 자동 발견해 아이템 생성 | exporter가 라벨로 자동 구분 |
| passive agent | 서버가 에이전트(10050)에 물음 | pull |
| active agent | 에이전트가 서버(10051)에 보고 | push(remote_write) |
| proxy | 원격 사이트에서 대신 수집해 모아 보냄 | 사이트별 Prometheus + Thanos |
| action·media | 알림 조건·채널 | Alertmanager route·receiver |

## 2. 구조

**물리 구조: 해당 없음** — 이 강의의 구성 요소는 모두 [00 강의 그림 0-1](00-overview.md)의 LAB 호스트 컨테이너로 실행됩니다.

**그림 9-1. 논리 구조: Zabbix 구성 요소**

```mermaid
flowchart LR
    subgraph DC["가상 데이터센터 (같은 LAB)"]
        W1["web-01<br/>+ zabbix-agent2 :10050"]
        SB["sw-tor-b<br/>SNMPv3 :161"]
    end
    subgraph ZBX["Zabbix 8.0 LTS (profile zabbix)"]
        ZS["zabbix-server :10051<br/>poller · trapper · LLD · 트리거 평가"]
        DB[("PostgreSQL 18<br/>설정 + history + trends")]
        WEB["zabbix-web :8081<br/>(PHP + nginx) + API"]
        ZS -->|"값 저장·설정 읽기"| DB
        WEB -->|"화면용 조회"| DB
        WEB -- "작업 요청" --> ZS
    end
    ZS -- "passive: agent.ping, system.cpu.load ..." --> W1
    ZS -- "SNMP GETBULK (IF-MIB 템플릿)" --> SB
    YOU["zapi 도우미 (JSON-RPC)"] --> WEB
```

Prometheus 스택과의 가장 큰 차이는 **저장소**입니다. Zabbix는 모든 값을 관계형 DB(PostgreSQL·MySQL)에 쓰고(`history`), 오래된 값은 시간 단위 요약(`trends`)으로 바꿉니다. 큰 규모에서는 TimescaleDB 확장이나 DB 튜닝이 운영의 중심이 됩니다.

## 3. 동작 흐름 — 스위치 포트가 Problem이 되기까지

**그림 9-2. 동작 흐름: 스위치 포트가 Problem이 되기까지**

```mermaid
sequenceDiagram
    autonumber
    actor O as 운영자
    participant W as Zabbix API
    participant S as zabbix-server
    participant SW as sw-tor-b
    O->>W: host.create(sw-tor-b, SNMPv3 인터페이스, 템플릿 "Network Generic Device by SNMP")
    S->>SW: LLD 규칙 net.if.discovery (IF-MIB walk)
    SW-->>S: Gi1/0/1(api-01 eth0), Gi1/0/2(db-01 eth0), Te1/1/1 ...
    S->>S: 포트마다 아이템 생성(상태·bps·오류) + 트리거 "Link down"
    loop 1분마다
        S->>SW: ifOperStatus.1 GET
    end
    SW-->>S: 2 (down)
    S->>S: 트리거: 직전 값 1 → 지금 2 → Problem "Interface Gi1/0/1(api-01 eth0): Link down"
    S->>O: action → media(메일·Slack 등)
```

## 4. 기능 한눈에

| 하고 싶은 것 | Zabbix |
| --- | --- |
| 리눅스 서버 | 템플릿 `Linux by Zabbix agent`(+ agent2 설치) |
| 스위치 | `Network Generic Device by SNMP`, 벤더별 `Cisco IOS by SNMP` 등 수백 종 |
| 하드웨어 | `Dell iDRAC by SNMP`, `HPE iLO by HTTP`(Redfish), IPMI 아이템 |
| 웹 검사 | Web scenario(여러 단계 HTTP) |
| 대상 자동 등록 | 네트워크 discovery(IP 대역 스캔), agent 자동 등록(autoregistration) |
| 원격 사이트 | Zabbix proxy |
| 확장 | API(JSON-RPC), 스크립트 아이템, Prometheus 형식 수집(`HTTP agent` + Prometheus 전처리) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 장애를 보는 수집 방식 → 감지 시각과 경고 차이

1. **Skydive에 요청** “이 실습에서 ‘같은 장애를 보는 수집 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 9-1. Zabbix 띄우기’입니다.
3. **결과 확인** **감지 시각과 경고 차이**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 네트워크 장비 300대, 서버 50대, 개발팀 없음인 조직과, Kubernetes 위 마이크로서비스 200개인 조직에 각각 무엇을 권하겠는가?

실행기 계획 · 실행 후 직접 확인 5 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 9-1. Zabbix 띄우기

Zabbix는 기본 LAB과 별도 프로필입니다. DB 초기화에 1~2분 걸립니다.

```bash
dc --profile zabbix up -d --force-recreate zabbix-agent-web-01 2>&1 | tail -1
dc --profile zabbix up -d 2>&1 | tail -1
for i in $(seq 1 40); do curl -s --noproxy '*' -H 'Content-Type: application/json' localhost:8081/api_jsonrpc.php -d '{"jsonrpc":"2.0","method":"apiinfo.version","params":[],"id":1}' | grep -q result && break; sleep 3; done
unset ZBX_TOKEN
zapi apiinfo.version '[]' | jq -r '"Zabbix API " + .result'
dc ps --format '{{.Service}}\t{{.Status}}' | grep -E 'zab|zbx' | _cols
```

```text
 Container onprem-lab-zabbix-agent-web-01-1 Started 
 Container onprem-lab-db-01-1 Running 
Zabbix API 8.0.0
zabbix-agent-web-01  Up Less than a second
zabbix-server        Up 58 minutes
zabbix-web           Up 58 minutes (healthy)
zbx-db               Up 58 minutes
```

웹 화면은 http://localhost:8081 (`Admin` / `zabbix`). 처음 로그인하면 비밀번호를 바꾸라고 나옵니다(LAB에서는 그대로 둠). `--force-recreate zabbix-agent-web-01`은 web-01 컨테이너를 다시 만들었을 때 같은 네트워크 공간을 다시 붙이기 위한 것입니다.

### LAB 9-2. 서버와 스위치 등록 — API로

다시 실행해도 같은 결과가 나오도록 기존 호스트가 있으면 지우고 만듭니다.

```bash
OLD=$(zapi host.get '{"output":["hostid"],"filter":{"host":["web-01","sw-tor-b"]}}' | jq -c '[.result[].hostid]')
[ "$OLD" != "[]" ] && zapi host.delete "$OLD" | jq -c '{deleted: .result.hostids}'
LINUX_TPL=$(zapi template.get '{"output":["templateid"],"filter":{"host":["Linux by Zabbix agent"]}}' | jq -r '.result[0].templateid')
SNMP_TPL=$(zapi template.get '{"output":["templateid"],"filter":{"host":["Network Generic Device by SNMP"]}}' | jq -r '.result[0].templateid')
LINUX_GRP=$(zapi hostgroup.get '{"output":["groupid"],"filter":{"name":["Linux servers"]}}' | jq -r '.result[0].groupid')
NET_GRP=$(zapi hostgroup.get '{"output":["groupid"],"filter":{"name":["Network devices"]}}' | jq -r '.result[0].groupid // empty')
[ -z "$NET_GRP" ] && NET_GRP=$(zapi hostgroup.create '{"name":"Network devices"}' | jq -r '.result.groupids[0]')
echo "템플릿 linux=$LINUX_TPL snmp=$SNMP_TPL / 그룹 linux=$LINUX_GRP net=$NET_GRP"

zapi host.create "{\"host\":\"web-01\",\"groups\":[{\"groupid\":\"$LINUX_GRP\"}],\"templates\":[{\"templateid\":\"$LINUX_TPL\"}],
  \"interfaces\":[{\"type\":1,\"main\":1,\"useip\":0,\"ip\":\"\",\"dns\":\"web-01\",\"port\":\"10050\"}]}" | jq -c '{web01: .result.hostids}'
zapi host.create "{\"host\":\"sw-tor-b\",\"groups\":[{\"groupid\":\"$NET_GRP\"}],\"templates\":[{\"templateid\":\"$SNMP_TPL\"}],
  \"interfaces\":[{\"type\":2,\"main\":1,\"useip\":0,\"ip\":\"\",\"dns\":\"sw-tor-b\",\"port\":\"161\",
  \"details\":{\"version\":3,\"bulk\":1,\"securityname\":\"monitor\",\"securitylevel\":2,
    \"authprotocol\":1,\"authpassphrase\":\"auth-pass-123\",\"privprotocol\":1,\"privpassphrase\":\"priv-pass-123\",\"contextname\":\"public\"}}]}" | jq -c '{swtorb: .result.hostids}'
```

```text
{"deleted":["10818","10819"]}
템플릿 linux=10001 snmp=10226 / 그룹 linux=2 net=22
{"web01":["10820"]}
{"swtorb":["10821"]}
```

SNMPv3 인터페이스 값은 숫자 코드입니다: `securitylevel 2` = authPriv, `authprotocol 1` = SHA1, `privprotocol 1` = AES128. 02 강의의 snmp_exporter [auth.yml](../labs/configs/snmp/auth.yml)과 같은 계정입니다.

### LAB 9-3. 템플릿이 만든 것

```bash
sleep 90
zapi host.get '{"output":["host"],"selectInterfaces":["type","available","error"],"filter":{"host":["web-01","sw-tor-b"]}}' | jq -c '.result[] | {host, available: .interfaces[0].available, error: .interfaces[0].error}'
W=$(zapi host.get '{"output":["hostid"],"filter":{"host":["web-01"]}}' | jq -r '.result[0].hostid')
S=$(zapi host.get '{"output":["hostid"],"filter":{"host":["sw-tor-b"]}}' | jq -r '.result[0].hostid')
echo "web-01 아이템 $(zapi item.get "{\"hostids\":[\"$W\"],\"countOutput\":true}" | jq -r .result)개, 트리거 $(zapi trigger.get "{\"hostids\":[\"$W\"],\"countOutput\":true}" | jq -r .result)개"
zapi item.get "{\"output\":[\"name\",\"lastvalue\",\"units\"],\"hostids\":[\"$W\"],\"filter\":{\"key_\":[\"agent.ping\",\"system.cpu.load[all,avg1]\",\"system.uname\",\"vm.memory.size[available]\"]}}" | jq -r '.result[] | "  \(.name) = \(.lastvalue) \(.units)"'
```

```text
{"host":"web-01","available":"1","error":""}
{"host":"sw-tor-b","available":"1","error":""}
web-01 아이템 78개, 트리거 35개
  Zabbix agent ping = 1 
  Load average (1m avg) = 0.241211 
  System description = Linux web-01 6.18.44-fc-v1252 #1 SMP PREEMPT_DYNAMIC @0 x86_64 
  Available memory = 14239555584 B
```

`available: 1`은 정상, `2`는 연결 실패입니다. 템플릿 하나로 아이템 수십 개와 트리거가 생겼습니다. Prometheus에서는 node_exporter + 규칙 파일 + 대시보드를 따로 준비해야 했던 일입니다. 반대로 템플릿이 무엇을 하는지 모르면 알림이 왜 울리는지도 모르게 됩니다.

### LAB 9-4. LLD — 스위치 포트 자동 발견

LLD 규칙은 기본 1시간마다 돕니다. "지금 실행" 작업으로 앞당깁니다.

```bash
LLD=$(zapi discoveryrule.get "{\"output\":[\"itemid\",\"name\",\"delay\"],\"hostids\":[\"$S\"],\"filter\":{\"key_\":[\"net.if.discovery\"]}}" | jq -r '.result[0].itemid')
zapi task.create "[{\"type\":6,\"request\":{\"itemid\":\"$LLD\"}}]" | jq -c '{task: .result.taskids}'
sleep 100
zapi item.get "{\"output\":[\"name\",\"lastvalue\"],\"hostids\":[\"$S\"],\"search\":{\"key_\":\"net.if.status\"}}" | jq -r '.result[] | "  \(.name) = \(.lastvalue)"'
zapi item.get "{\"output\":[\"name\",\"lastvalue\",\"units\"],\"hostids\":[\"$S\"],\"search\":{\"key_\":\"net.if.in[\"}}" | jq -r '.result[] | "  \(.name) = \(.lastvalue) \(.units)"' | head -3
```

```text
{"task":["2"]}
  Interface Gi1/0/1(api-01 eth0): Operational status = 1
  Interface Gi1/0/2(db-01 eth0): Operational status = 1
  Interface Te1/1/1(uplink core-01 Te1/0/2): Operational status = 1
  Interface Gi1/0/1(api-01 eth0): Bits received = 0 bps
  Interface Gi1/0/2(db-01 eth0): Bits received = 0 bps
  Interface Te1/1/1(uplink core-01 Te1/0/2): Bits received = 0 bps
```

관리자가 끈 포트(Gi1/0/3, `ifAdminStatus`=2)는 템플릿의 LLD 필터가 제외했습니다. 02 강의에서 PromQL `and ifAdminStatus == 1`로 걸렀던 것과 같은 판단을 템플릿이 대신합니다. 값은 Zabbix가 직접 계산한 bps(`Change per second` 전처리 × 8)입니다.

### LAB 9-5. 포트 다운 → Problem

```bash
fault sw-tor-b port-down 1
sleep 100
zapi problem.get "{\"output\":[\"name\",\"severity\"],\"hostids\":[\"$S\"],\"recent\":true}" | jq -r '.result[] | "  severity=\(.severity)  \(.name)"'
alerts | grep InterfaceDown
fault sw-tor-b port-up 1
```

```text
ifIndex 1 (Gi1/0/1) -> down
  severity=3  Network Generic Device: Interface Gi1/0/1(api-01 eth0): Link down
firing  InterfaceDown  sw-tor-b  rack=b
ifIndex 1 (Gi1/0/1) -> up
```

같은 사건을 Zabbix(Problem)와 Prometheus(`InterfaceDown`)가 각각 잡았습니다. Zabbix 트리거는 "직전 값과 달라졌고 지금 down"이라는 변화 조건(템플릿 기본식)이라 1분 폴링 한두 번 만에 뜨고, Prometheus 규칙은 `for: 1m` 동안 유지돼야 firing입니다.

### LAB 9-6. 정리(선택)

<!-- lab: skip reason="선택 정리" -->
```bash
# 준비: Zabbix 실습을 마쳤다면 메모리를 돌려받기 위해 내립니다(데이터는 zbx-db 볼륨에 남음)
dc --profile zabbix stop zabbix-web zabbix-server zbx-db zabbix-agent-web-01
```

## 6. 선택 기준 — 설치형 모니터링 비교

**설치 방식과 저장소**

| 제품 | 형태 | 저장소 |
| --- | --- | --- |
| **Prometheus 스택**(이 코스) | 부품 조립(Prometheus·Alertmanager·Grafana·Loki·Tempo·Thanos) | TSDB + 객체 저장소 |
| **Zabbix** 8.0 LTS | 올인원 | 관계형 DB(+TimescaleDB) |
| Icinga 2 / Nagios | 검사(check) 결과 중심 | 상태 + 선택적 TSDB |
| LibreNMS | 네트워크 특화 | MySQL + RRD |
| Checkmk | 올인원(Nagios 계열 코어) | RRD |
| Netdata | 노드당 에이전트, 1초 해상도 | 로컬 + 부모 노드 |
| VictoriaMetrics | Prometheus 호환 저장소 | 자체 TSDB |

**제품별 장점과 주의점**

| 제품 | 강점 | 약점·주의 |
| --- | --- | --- |
| **Prometheus 스택**(이 코스) | 라벨 기반 쿼리, 클라우드 네이티브·Kubernetes 표준, 코드로 관리 | 부품이 많음, 네트워크 장비·하드웨어는 exporter 설정이 필요 |
| **Zabbix** 8.0 LTS | 템플릿·LLD·SNMP·IPMI 내장, 웹 UI로 운영, proxy | DB가 병목, 라벨 기반 쿼리 약함, 설정이 UI·DB에 있음(API로 자동화) |
| Icinga 2 / Nagios | 수천 개 플러그인, 서비스 상태(OK/WARN/CRIT) 모델 | 시계열 분석은 별도 도구 |
| LibreNMS | SNMP 자동 발견, 포트·토폴로지(LLDP/CDP) 지도 | 서버·앱 관측은 약함 |
| Checkmk | 자동 서비스 발견, 에이전트 배포 편함 | 고급 기능은 상용판 |
| Netdata | 설치 즉시 수백 개 지표·대시보드 | 장기 보관·중앙 집계는 구성 필요 |
| VictoriaMetrics | 자원 효율, 단일 바이너리, PromQL 호환(MetricsQL) | 생태계 일부 비표준 |

**어떤 조직에 맞나**

| 제품 | 어울리는 조직 |
| --- | --- |
| **Prometheus 스택**(이 코스) | 개발·SRE 조직, 컨테이너·마이크로서비스 |
| **Zabbix** 8.0 LTS | 인프라·네트워크 운영팀, 장비 종류가 많은 전통 DC |
| Icinga 2 / Nagios | 상태 검사 위주, 기존 Nagios 자산 |
| LibreNMS | 네트워크팀 |
| Checkmk | 중소 규모 인프라팀 |
| Netdata | 빠른 문제 분석 |
| VictoriaMetrics | Prometheus 저장 비용·규모 문제 |

### 클라우드 관리형과의 대응

| 온프레미스 선택 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| Prometheus + Thanos/Mimir | Amazon Managed Service for Prometheus | Managed Service for Prometheus | Azure Monitor managed Prometheus |
| Grafana | Amazon Managed Grafana | (Grafana Cloud 연동) | Azure Managed Grafana |
| Zabbix·Icinga(올인원) | CloudWatch(지표·알람·대시보드) | Cloud Monitoring | Azure Monitor |
| Loki·OpenSearch | CloudWatch Logs, OpenSearch Service | Cloud Logging | Log Analytics |
| Tempo·Jaeger | X-Ray | Cloud Trace | Application Insights |

[매니지드 클라우드 비교표](../../../managed-cloud/shared/comparison.md)와 함께 보면, 온프레미스에서 고른 도구가 하이브리드 환경으로 어떻게 이어지는지 판단할 수 있습니다.

## 7. 제약사항

| 제약 | 내용 |
| --- | --- |
| Zabbix DB 부하 | 아이템 수 × 수집 주기 = 초당 쓰기(NVPS). 수천 NVPS부터 DB 튜닝·파티셔닝·TimescaleDB 필요 |
| 설정 관리 | UI에서 만든 설정은 DB에 있음 → 템플릿 YAML export·API로 Git 관리 |
| 템플릿 의존 | 템플릿 트리거를 이해하지 못하면 알림 근거를 설명할 수 없음 |
| LAB | Zabbix는 web-01과 sw-tor-b 두 대만 등록. ICMP·IPMI 아이템은 동작하지 않음 |

## 8. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| agent `available: 2` | 인터페이스 error 메시지 | 10050 방화벽, agent `Server=` 설정, DNS |
| SNMP 인터페이스 빨간색 | `snmpwalk -v3`로 같은 계정 시험 | securitylevel·프로토콜 코드, contextname |
| LLD 결과 없음 | 규칙 상태·오류(`discoveryrule.get`의 `error`) | 필터 매크로(`{$NET.IF.IFNAME.MATCHES}` 등) |
| "Zabbix agent is not available" Problem | agent 로그 | 에이전트 재시작·네트워크 |

## 9. 확인 문제

1. 네트워크 장비 300대, 서버 50대, 개발팀 없음인 조직과, Kubernetes 위 마이크로서비스 200개인 조직에 각각 무엇을 권하겠는가?
2. Zabbix 트리거의 "변화 감지(직전 값과 비교)" 방식과 Prometheus `for` 방식의 장단점은?
3. Zabbix와 Prometheus를 함께 쓴다면 어떻게 역할을 나누겠는가?

## 참고 자료

- [Zabbix 8.0 새 기능](https://www.zabbix.com/documentation/8.0/en/manual/introduction/whatsnew) · [Zabbix 수명 주기(LTS)](https://www.zabbix.com/life_cycle_and_release_policy)
- [Zabbix SNMP 아이템](https://www.zabbix.com/documentation/8.0/en/manual/config/items/itemtypes/snmp) · [LLD](https://www.zabbix.com/documentation/8.0/en/manual/discovery/low_level_discovery)
- [Icinga](https://icinga.com/docs/) · [LibreNMS](https://docs.librenms.org/) · [Checkmk](https://docs.checkmk.com/) · [Netdata](https://learn.netdata.cloud/) · [VictoriaMetrics](https://docs.victoriametrics.com/)
