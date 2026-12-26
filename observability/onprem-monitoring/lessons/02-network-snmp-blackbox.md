# 02. 네트워크 장비 — SNMP와 blackbox로 스위치·포트·서비스 보기

[← 01 Prometheus·node_exporter](01-prometheus-node-exporter.md) · [코스 개요](../README.md) · [다음: 03 하드웨어 →](03-hardware-ipmi-redfish.md)

[snmp_exporter](https://github.com/prometheus/snmp_exporter) · [snmp_exporter generator](https://github.com/prometheus/snmp_exporter/tree/main/generator) · [blackbox_exporter](https://github.com/prometheus/blackbox_exporter) · [RFC 2863 IF-MIB](https://www.rfc-editor.org/rfc/rfc2863) · [RFC 3414 SNMPv3 USM](https://www.rfc-editor.org/rfc/rfc3414)

스위치의 포트가 정상이어도 사용자가 서비스에 접속하지 못할 수 있습니다. SNMP로 장비에서 읽은 포트 상태와 외부에서 직접 연결을 시도한 결과를 비교합니다.

이 강의를 마치면:

- OID·MIB·walk·Counter64의 뜻을 알고, 포트 수신 bps를 손으로 계산한 값과 PromQL 값을 비교합니다.
- snmp_exporter의 모듈(무엇을 물을지)과 인증(어떻게 물을지)을 구분하고, SNMPv2c와 v3의 차이를 실제로 확인합니다.
- blackbox_exporter의 HTTP·ICMP·TCP·DNS 검사를 직접 실행하고 실패 원인을 `debug=true`로 읽습니다.
- 포트 다운을 일으켜 `InterfaceDown` 알림이 pending → firing으로 바뀌는 것을 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| SNMP | 장비에 묻는 표준 질문지 | 스위치 같은 장비에 상태를 묻거나 장비에서 알림을 받는 통신 규약. 조회는 UDP 161, 알림은 UDP 162를 씁니다. |
| OID | 주소록 번호 | 장비에서 읽을 항목을 지정하는 번호. 예를 들어 `1.3.6.1.2.1.31.1.1.1.6.1`처럼 점으로 구분합니다. |
| MIB | 주소록 | 각 OID가 무엇을 뜻하고 어떤 형식의 값을 돌려주는지 정의한 파일 |
| ifIndex | 포트 번호표 | 장비 안 인터페이스 번호. OID 마지막 숫자. 재부팅하면 바뀌는 장비도 있음 |
| ifHCInOctets | 64비트 수신 바이트 계량기 | `HC`=High Capacity. 32비트 `ifInOctets`는 10Gbps에서 약 3.4초마다 0으로 돌아감 |
| community | 공용 비밀번호 | SNMPv1/v2c 인증. 평문으로 전송되고 기본값 `public`이 흔함 |
| SNMPv3 USM | 사용자 계정 + 암호화 | 사용자 이름, 인증(SHA), 암호화(AES). 운영 환경 권장 |
| walk | 서랍 통째로 열기 | 어떤 OID 아래의 모든 값을 차례로 GETNEXT/GETBULK |
| 합성 모니터링(blackbox) | 손님인 척 방문 | 내부 지표 대신 실제 접속을 시도해 성공·지연을 측정 |

## 2. 구조

**물리 구조: 해당 없음** — 이 강의의 구성 요소는 모두 [00 강의 그림 0-1](00-overview.md)의 LAB 호스트 컨테이너로 실행됩니다.

**그림 2-1. 논리 구조: SNMP·blackbox 수집 경로**

```mermaid
flowchart LR
    subgraph OOB["관리망 (oob)"]
        SA["sw-tor-a<br/>SNMP 에이전트 :161/udp"]
        SB["sw-tor-b<br/>SNMP 에이전트 :161/udp"]
    end
    subgraph SVC["서비스망 (svc)"]
        W["web-01:8080 /health"]
        D["db-01:5432"]
    end
    SE["snmp_exporter :9116<br/>모듈 if_mib, system<br/>인증 dc1_v3"]
    BB["blackbox_exporter :9115<br/>http · icmp · tcp · dns"]
    P["Prometheus"]
    P -- "GET /snmp?target=sw-tor-a&module=if_mib,system&auth=dc1_v3" --> SE
    SE -- "SNMPv3 GETBULK" --> SA & SB
    P -- "GET /probe?target=...&module=icmp" --> BB
    BB -- "ICMP echo" --> SA & SB
    BB -- "HTTP GET" --> W
    BB -- "TCP connect" --> D
    SA & SB -- "syslog UDP 514 (05 강의)" --> L["Alloy → Loki"]
```

이 두 exporter는 **대상 하나당 프로세스 하나가 아니라 "대리 쿼리" 방식**입니다. Prometheus가 `target` 파라미터에 장비 이름을 넣어 exporter에 요청하면, exporter가 그때 장비에 쿼리하고 결과를 돌려줍니다. 그래서 설정에 `relabel_configs`로 `__address__ → __param_target` 바꾸기가 들어갑니다([prometheus.yml](../labs/configs/prometheus/prometheus.yml) `job_name: snmp`).

| 구성 | LAB |
| --- | --- |
| 가상 스위치 | snmpsim 1.3.0(파이썬 SNMP 시뮬레이터) + [데이터 파일](../labs/snmp/sw-tor-a.snmprec). 포트 4개, 카운터는 초당 일정량씩 증가 |
| snmp_exporter v0.31.0 | 이미지 기본 `snmp.yml`(모듈 50여 개) + [auth.yml](../labs/configs/snmp/auth.yml)(SNMPv3 계정) |
| blackbox_exporter v0.30.0 | [blackbox.yml](../labs/configs/blackbox/blackbox.yml) 모듈 5개 |

## 3. 동작 흐름 — 포트 트래픽 한 점이 bps가 되기까지

**그림 2-2. 동작 흐름: 포트 트래픽 한 점이 bps가 되기까지**

```mermaid
sequenceDiagram
    autonumber
    participant P as Prometheus
    participant E as snmp_exporter
    participant S as sw-tor-a
    P->>E: 15초마다 /snmp?target=sw-tor-a&module=if_mib,system&auth=dc1_v3
    E->>S: SNMPv3 (user monitor, SHA 인증, AES 암호화) GETBULK 1.3.6.1.2.1.2 / 1.3.6.1.2.1.31.1.1
    S-->>E: ifHCInOctets.1 = 2531857123 (Counter64), ifName.1 = Gi1/0/1, ifAlias.1 = "web-01 eth0" ...
    E->>E: OID → 메트릭 이름, ifIndex → ifName·ifAlias 라벨(lookup)
    E-->>P: ifHCInOctets{ifIndex="1",ifName="Gi1/0/1",ifAlias="web-01 eth0"} 2.531857123e+09
    P->>P: rate(ifHCInOctets[1m]) * 8 = 수신 bps
```

## 4. 기능 한눈에

| 하고 싶은 것 | 방법 |
| --- | --- |
| 포트별 트래픽(bps) | `rate(ifHCInOctets[1m]) * 8`, 사용률은 `/ (ifHighSpeed * 1e6)` |
| 포트 상태 | `ifOperStatus` 1=up 2=down. 관리자가 끈 포트(`ifAdminStatus`=2)는 알림에서 제외 |
| 포트 오류 | `rate(ifInErrors[5m])`: CRC·프레임 오류 → 케이블·SFP·속도 불일치 |
| 장비 재부팅 | `sysUpTime`이 작아짐 → `resets(sysUpTime[1h])` |
| 다른 장비 종류 | 기본 `snmp.yml` 모듈: `cisco_device`, `arista_sw`, `juniper`, `paloalto_fw`, `apcups`, `synology` 등 |
| 새 MIB 추가 | generator로 벤더 MIB + `generator.yml` → `snmp.yml` 생성 |
| 서비스 생존 | blackbox `http_2xx`, 본문 검사 `fail_if_body_not_matches_regexp` |
| 인증서 만료 | blackbox HTTPS 검사의 `probe_ssl_earliest_cert_expiry - time()` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　인터페이스 카운터와 표본 간격 → 초당 비트 수와 누락된 표본

1. **Skydive에 요청** “이 실습에서 ‘인터페이스 카운터와 표본 간격’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. SNMP로 직접 물어보기’입니다.
3. **결과 확인** **초당 비트 수와 누락된 표본**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** ifOperStatus == 2만으로 알림을 만들면 왜 시끄러운가?

실행기 계획 · 실행 후 직접 확인 10 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 2-1. SNMP로 직접 물어보기

`swalk`는 관리망에 있는 장비에서 SNMP walk를 실행하는 도우미입니다(net-snmp `snmpwalk`와 같은 결과).

```bash
swalk sw-tor-a 1.3.6.1.2.1.1          # system 그룹: 설명·가동 시간·이름·위치
swalk sw-tor-a 1.3.6.1.2.1.31.1.1.1.1  # ifName: 포트 이름
swalk sw-tor-a 1.3.6.1.2.1.31.1.1.1.18 # ifAlias: 포트 설명(어느 서버에 연결됐나)
```

```text
SNMPv2-MIB::sysDescr.0 = DisplayString: SimSwitch 48G Software, Version 17.9.5, sw-tor-a
SNMPv2-MIB::sysObjectID.0 = ObjectIdentity: SNMPv2-SMI::enterprises.8072.3.2.10
SNMPv2-MIB::sysUpTime.0 = TimeTicks: 38008
SNMPv2-MIB::sysContact.0 = DisplayString: noc@example.internal
SNMPv2-MIB::sysName.0 = DisplayString: sw-tor-a
SNMPv2-MIB::sysLocation.0 = DisplayString: DC1 Row1 Rack A U42
SNMPv2-SMI::mib-2.31.1.1.1.1.1 = OctetString: Gi1/0/1
SNMPv2-SMI::mib-2.31.1.1.1.1.2 = OctetString: Gi1/0/2
SNMPv2-SMI::mib-2.31.1.1.1.1.3 = OctetString: Gi1/0/3
SNMPv2-SMI::mib-2.31.1.1.1.1.4 = OctetString: Te1/1/1
SNMPv2-SMI::mib-2.31.1.1.1.18.1 = OctetString: web-01 eth0
SNMPv2-SMI::mib-2.31.1.1.1.18.2 = OctetString: web-02 eth0
SNMPv2-SMI::mib-2.31.1.1.1.18.3 = OctetString: unused
SNMPv2-SMI::mib-2.31.1.1.1.18.4 = OctetString: uplink core-01 Te1/0/1
```

`mib-2.31.1.1.1.18.1`처럼 이름 대신 숫자가 보이는 것은 이 도구가 IF-MIB 정의 파일을 읽지 않았기 때문입니다. snmp_exporter는 generator 단계에서 MIB를 미리 해석해 두므로 `ifAlias` 같은 이름으로 내보냅니다.

### LAB 2-2. bps를 손으로 계산하고 PromQL과 비교

```bash
a=$(swalk sw-tor-a 1.3.6.1.2.1.31.1.1.1.6 | awk 'NR==1 {print $NF}'); sleep 10   # 첫 줄 = ifIndex 1
b=$(swalk sw-tor-a 1.3.6.1.2.1.31.1.1.1.6 | awk 'NR==1 {print $NF}')
echo "a=$a  b=$b"
echo "손 계산: ($b - $a) * 8 / 10 = $(( (b - a) * 8 / 10 )) bps"
pq 'rate(ifHCInOctets{instance="sw-tor-a", ifName="Gi1/0/1"}[1m]) * 8'
```

```text
a=953061624  b=978976716
손 계산: (978976716 - 953061624) * 8 / 10 = 20732073 bps
ifAlias=web-01 eth0 ifDescr=Gi1/0/1 ifIndex=1 ifName=Gi1/0/1 instance=sw-tor-a job=snmp rack=a role=switch  =>  19998900.799999997
```

두 값이 거의 같습니다(약 20Mbps). PromQL `rate()`는 이 계산을 1분 창의 모든 점으로 하고, 카운터가 0으로 돌아간 경우(재부팅·32비트 넘침)도 보정합니다.

### LAB 2-3. snmp_exporter에 직접 요청 — 모듈과 인증

```bash
curl -s --noproxy '*' 'localhost:9116/snmp?target=sw-tor-a&module=if_mib&auth=dc1_v3' | grep -E '^(ifOperStatus|ifHighSpeed)\{'
curl -s --noproxy '*' 'localhost:9116/snmp?target=sw-tor-a&module=if_mib&auth=dc1_v3' | grep -cE '^[a-zA-Z]'
```

```text
ifHighSpeed{ifAlias="unused",ifDescr="Gi1/0/3",ifIndex="3",ifName="Gi1/0/3"} 1000
ifHighSpeed{ifAlias="uplink core-01 Te1/0/1",ifDescr="Te1/1/1",ifIndex="4",ifName="Te1/1/1"} 10000
ifHighSpeed{ifAlias="web-01 eth0",ifDescr="Gi1/0/1",ifIndex="1",ifName="Gi1/0/1"} 1000
ifHighSpeed{ifAlias="web-02 eth0",ifDescr="Gi1/0/2",ifIndex="2",ifName="Gi1/0/2"} 1000
ifOperStatus{ifAlias="unused",ifDescr="Gi1/0/3",ifIndex="3",ifName="Gi1/0/3"} 2
ifOperStatus{ifAlias="uplink core-01 Te1/0/1",ifDescr="Te1/1/1",ifIndex="4",ifName="Te1/1/1"} 1
ifOperStatus{ifAlias="web-01 eth0",ifDescr="Gi1/0/1",ifIndex="1",ifName="Gi1/0/1"} 1
ifOperStatus{ifAlias="web-02 eth0",ifDescr="Gi1/0/2",ifIndex="2",ifName="Gi1/0/2"} 1
50
```

이제 인증을 바꿔 봅니다. `public_v2`는 기본 설정에 있는 SNMPv2c community `public`, `wrong_v3`는 비밀번호가 틀린 v3 계정입니다.

```bash
curl -s --noproxy '*' 'localhost:9116/snmp?target=sw-tor-a&module=system&auth=public_v2' | grep -E '^sysName|^sysUpTime'
curl -s --noproxy '*' 'localhost:9116/snmp?target=sw-tor-a&module=system&auth=wrong_v3' | head -3
```

```text
sysName{sysName="sw-tor-a"} 1
sysUpTime 39169
An error has occurred while serving metrics:

error collecting metric Desc{fqName: "snmp_error", help: "Error scraping target", unit: "", constLabels: {module="system"}, variableLabels: {}}: error walking target sw-tor-a: incoming packet is not authentic, discarding
```

첫 줄은 **누구나 `public`만 알면 장비 정보를 읽을 수 있다**는 뜻입니다(이 시뮬레이터는 v2c도 열어 둠). 실제 장비에서는 v2c를 끄거나 관리망 ACL로 막고 SNMPv3 authPriv만 허용합니다. 둘째 줄은 v3 인증 실패가 `incoming packet is not authentic`로 보이는 모습입니다. Prometheus에서는 이 대상이 `up=0`이 됩니다.

### LAB 2-4. 포트 지표를 PromQL로

```bash
pq 'ifname:if_in_bits:rate1m{instance="sw-tor-b"} / 1e6'
pq 'ifname:if_in_utilisation:ratio1m{ifAlias=~"uplink.*"}'
pq 'ifOperStatus{instance="sw-tor-a"}'
```

```text
ifAlias=api-01 eth0 ifDescr=Gi1/0/1 ifIndex=1 ifName=Gi1/0/1 instance=sw-tor-b job=snmp rack=b role=switch  =>  24.00119182222222
ifAlias=db-01 eth0 ifDescr=Gi1/0/2 ifIndex=2 ifName=Gi1/0/2 instance=sw-tor-b job=snmp rack=b role=switch  =>  48.00238648888889
ifAlias=unused ifDescr=Gi1/0/3 ifIndex=3 ifName=Gi1/0/3 instance=sw-tor-b job=snmp rack=b role=switch  =>  0
ifAlias=uplink core-01 Te1/0/2 ifDescr=Te1/1/1 ifIndex=4 ifName=Te1/1/1 instance=sw-tor-b job=snmp rack=b role=switch  =>  57.6028752
ifAlias=uplink core-01 Te1/0/1 ifDescr=Te1/1/1 ifIndex=4 ifName=Te1/1/1 instance=sw-tor-a job=snmp rack=a role=switch  =>  0.002799925706666666
ifAlias=uplink core-01 Te1/0/2 ifDescr=Te1/1/1 ifIndex=4 ifName=Te1/1/1 instance=sw-tor-b job=snmp rack=b role=switch  =>  0.00576028752
ifAlias=unused ifDescr=Gi1/0/3 ifIndex=3 ifName=Gi1/0/3 instance=sw-tor-a job=snmp rack=a role=switch  =>  2
ifAlias=uplink core-01 Te1/0/1 ifDescr=Te1/1/1 ifIndex=4 ifName=Te1/1/1 instance=sw-tor-a job=snmp rack=a role=switch  =>  1
ifAlias=web-01 eth0 ifDescr=Gi1/0/1 ifIndex=1 ifName=Gi1/0/1 instance=sw-tor-a job=snmp rack=a role=switch  =>  1
ifAlias=web-02 eth0 ifDescr=Gi1/0/2 ifIndex=2 ifName=Gi1/0/2 instance=sw-tor-a job=snmp rack=a role=switch  =>  1
```

`ifAlias`(포트 설명)에 연결 대상을 적어 두는 습관이 모니터링 품질을 좌우합니다. "Gi1/0/2 다운"보다 "db-01 eth0 다운"이 훨씬 빨리 조치로 이어집니다.

### LAB 2-5. 포트 다운 → 알림

sw-tor-b의 Gi1/0/2(db-01 연결 포트)를 내립니다. 실제로는 케이블 분리, SFP 고장, 상대편 NIC 장애에 해당합니다.

```bash
fault sw-tor-b port-down 2
sleep 20
pq 'ifOperStatus{instance="sw-tor-b"} == 2'
alerts
```

```text
ifIndex 2 (Gi1/0/2) -> down
ifAlias=db-01 eth0 ifDescr=Gi1/0/2 ifIndex=2 ifName=Gi1/0/2 instance=sw-tor-b job=snmp rack=b role=switch  =>  2
ifAlias=unused ifDescr=Gi1/0/3 ifIndex=3 ifName=Gi1/0/3 instance=sw-tor-b job=snmp rack=b role=switch  =>  2
pending  InterfaceDown  sw-tor-b  rack=b
```

`ifIndex=3`(unused)도 2지만 `ifAdminStatus`도 2(관리자가 끈 포트)라서 알림 규칙 `ifOperStatus == 2 and ifAdminStatus == 1`에 걸리지 않습니다. `for: 1m`이 지나면 firing이 됩니다.

```bash
sleep 70
alerts
lq '{source="syslog", host="sw-tor-b"}' 5m 3
fault sw-tor-b port-up 2
```

```text
firing  InterfaceDown  sw-tor-b  rack=b
07:49:07 sw-tor-b  %LINK-3-UPDOWN: Interface Gi1/0/2, changed state to down
07:48:46 sw-tor-b  %LINK-3-UPDOWN: Interface Gi1/0/2, changed state to up
07:47:15 sw-tor-b  %LINK-3-UPDOWN: Interface Gi1/0/2, changed state to down
ifIndex 2 (Gi1/0/2) -> up
```

같은 사건이 **SNMP 지표(상태 값)**와 **syslog(사건 기록)** 두 경로로 들어왔습니다. 지표는 15초 간격 폴링이라 짧은 깜빡임(flapping)을 놓칠 수 있고, syslog는 UDP라 유실될 수 있습니다. 둘을 같이 봅니다.

### LAB 2-6. blackbox — 밖에서 두드리기

```bash
bb() { curl -s --noproxy '*' "localhost:9115/probe?module=$1&target=$2" | grep -E "^probe_(success|duration_seconds|http_status_code|icmp_duration_seconds|dns_answer_rrs)"; }
bb http_health_json http://web-01:8080/health
bb icmp sw-tor-a
bb tcp_connect db-01:5432
bb dns_web01 127.0.0.11
```

```text
probe_duration_seconds 0.001581688
probe_http_status_code 200
probe_success 1
probe_duration_seconds 0.000735891
probe_icmp_duration_seconds{phase="resolve"} 0.000547079
probe_icmp_duration_seconds{phase="rtt"} 0.000108314
probe_icmp_duration_seconds{phase="setup"} 3.0114e-05
probe_success 1
probe_duration_seconds 0.000596901
probe_success 1
probe_dns_answer_rrs 1
probe_duration_seconds 0.00034443
probe_success 1
```

실패하는 경우를 봅니다. 없는 포트, 없는 경로입니다. `debug=true`를 붙이면 검사 과정 로그가 나옵니다.

```bash
bb tcp_connect db-01:3306
curl -s --noproxy '*' 'localhost:9115/probe?module=http_health_json&target=http://web-01:8080/nope&debug=true' | grep -E 'msg=|probe_success ' | sed 's/^.*level=//' | head -8
```

```text
probe_duration_seconds 0.000432921
probe_success 0
DEBUG source=handler.go:130 msg="Beginning probe" module=http_health_json target=http://web-01:8080/nope probe=http timeout_seconds=5
DEBUG source=utils.go:61 msg="Resolving target address" module=http_health_json target=http://web-01:8080/nope target=web-01 ip_protocol=ip4
DEBUG source=utils.go:96 msg="Resolved target address" module=http_health_json target=http://web-01:8080/nope target=web-01 ip=172.19.0.24
DEBUG source=http.go:199 msg="Making HTTP request" module=http_health_json target=http://web-01:8080/nope url=http://172.19.0.24:8080/nope host=web-01:8080
DEBUG source=http.go:607 msg="Received HTTP response" module=http_health_json target=http://web-01:8080/nope status_code=404
ERROR source=http.go:619 msg="Invalid HTTP response status code, wanted 2xx" module=http_health_json target=http://web-01:8080/nope status_code=404
DEBUG source=http.go:729 msg="Response timings for roundtrip" module=http_health_json target=http://web-01:8080/nope roundtrip=0 start=2026-12-06T07:50:38.037Z dnsDone=2026-12-06T07:50:38.037Z connectDone=2026-12-06T07:50:38.037Z gotConn=2026-12-06T07:50:38.037Z responseStart=2026-12-06T07:50:38.038Z tlsStart=0001-01-01T00:00:00.000Z tlsDone=0001-01-01T00:00:00.000Z end=2026-12-06T07:50:38.038Z
ERROR source=handler.go:145 msg="Probe failed" module=http_health_json target=http://web-01:8080/nope duration_seconds=0.001391651
```

HTTP 검사는 단계별 시간도 줍니다. "느리다"가 DNS·연결·서버 처리 중 어디인지 나눌 수 있습니다.

```bash
pq 'probe_http_duration_seconds{instance="http://web-01:8080/health"}'
```

```text
instance=http://web-01:8080/health job=blackbox_http phase=connect rack=a service=shop-web  =>  0.000189814
instance=http://web-01:8080/health job=blackbox_http phase=processing rack=a service=shop-web  =>  0.000616109
instance=http://web-01:8080/health job=blackbox_http phase=resolve rack=a service=shop-web  =>  0.000475323
instance=http://web-01:8080/health job=blackbox_http phase=tls rack=a service=shop-web  =>  0
instance=http://web-01:8080/health job=blackbox_http phase=transfer rack=a service=shop-web  =>  0.000074836
```

## 6. 제약사항

| 제약 | 내용 |
| --- | --- |
| 폴링 간격 | 15~60초 폴링 사이의 짧은 링크 깜빡임은 놓침. `ifLastChange`·syslog·trap으로 보완 |
| trap은 snmp_exporter가 받지 않음 | trap 수신은 snmptrapd → 로그(05 강의) 또는 [snmp_notifier](https://github.com/maxwo/snmp_notifier) 같은 별도 도구 |
| 장비 CPU | 대형 섀시를 짧은 간격으로 walk하면 장비 관리 CPU가 올라감. 모듈을 필요한 OID로 좁히고 간격을 30~60초로 |
| ifIndex 변동 | 재부팅 후 번호가 바뀌는 장비가 있음. 대시보드·알림은 `ifName`·`ifAlias`로 식별 |
| 32비트 카운터 | `ifInOctets`는 고속 링크에서 수 초 만에 넘침. 항상 `ifHC*` 사용 |
| 시뮬레이터 | LAB 스위치는 snmpsim이라 트래픽이 일정한 비율로만 늘어남. 실제 장비는 벤더 MIB·광 모듈 온도(`juniper_optics` 등)까지 제공 |
| blackbox ICMP | 컨테이너는 비특권 ICMP(`net.ipv4.ping_group_range`)를 쓰고, 서버에 직접 설치하면 `CAP_NET_RAW`가 필요 |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| `snmp` 대상 `up=0`, `request timeout` | 장비 ACL, UDP 161 방화벽, 관리망 라우팅 | exporter 위치에서 `snmpwalk -v3 ...` 시험 |
| `not authentic` / `unknown user name` | auth.yml의 사용자·비밀번호·프로토콜 | 장비 설정(`snmp-server user ...`)과 SHA/AES 일치 |
| 메트릭은 있는데 ifName 라벨이 빔 | 모듈의 lookup 대상 OID를 장비가 지원하는지 | 지원하는 OID로 generator 다시 생성 |
| 스크레이프가 10초를 넘김 | `snmp_scrape_duration_seconds` | walk 범위 축소, `max_repetitions`·`timeout` 조정 |
| blackbox HTTP `probe_success 0`인데 브라우저는 됨 | `debug=true` 로그의 상태 코드·리다이렉트·IPv6 | `preferred_ip_protocol: ip4`, `valid_status_codes` |

## 8. 확인 문제

1. 10Gbps 업링크를 `ifInOctets`(32비트)로 60초마다 수집하면 무슨 일이 생기는가? 계산해 보세요(2³² 바이트 ÷ 1.25GB/s).
2. `ifOperStatus == 2`만으로 알림을 만들면 왜 시끄러운가?
3. 스위치 SNMP는 정상(`up=1`)인데 그 뒤의 서버 HTTP 검사가 실패한다. 다음에 볼 지표 두 가지는?
4. SNMPv2c를 계속 써야 하는 오래된 장비가 있다면 어떤 보완책을 쓰겠는가?

## 참고 자료

- [snmp_exporter README — 모듈·인증 분리, 여러 config 파일](https://github.com/prometheus/snmp_exporter#configuration)
- [snmp_exporter generator — MIB에서 snmp.yml 만들기](https://github.com/prometheus/snmp_exporter/blob/main/generator/README.md)
- [blackbox_exporter 설정 문서](https://github.com/prometheus/blackbox_exporter/blob/master/CONFIGURATION.md)
- [snmpsim 문서](https://docs.lextudio.com/snmpsim/) — LAB 스위치 시뮬레이터
- [Net-SNMP 튜토리얼](http://www.net-snmp.org/wiki/index.php/Tutorials) — 실제 서버에서 `snmpwalk`·`snmptrapd`
