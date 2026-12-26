# 03. 하드웨어 — BMC(IPMI·Redfish)와 디스크 건강

[← 02 네트워크 장비](02-network-snmp-blackbox.md) · [코스 개요](../README.md) · [다음: 04 서비스 디스커버리 →](04-service-discovery.md)

[DMTF Redfish](https://www.dmtf.org/standards/redfish) · [Redfish 스키마 가이드(DSP2046)](https://www.dmtf.org/dsp/DSP2046) · [json_exporter](https://github.com/prometheus-community/json_exporter) · [ipmi_exporter](https://github.com/prometheus-community/ipmi_exporter) · [smartctl_exporter](https://github.com/prometheus-community/smartctl_exporter)

운영체제가 멈췄을 때도 서버의 온도와 팬 상태를 확인할 방법이 있습니다. 별도 관리 장치인 BMC의 센서 값을 읽고, 운영체제에서 확인할 수 있는 디스크 상태와 구분합니다.

이 강의를 마치면:

- BMC가 OS와 별개로 동작한다는 점과, 그래서 **서버가 멈춰도 하드웨어 상태를 볼 수 있다**는 점을 설명합니다.
- Redfish 트리(`/redfish/v1` → Chassis → Thermal·Power)를 curl로 탐색합니다.
- json_exporter로 Redfish JSON을 지표로 바꾸고, 문자열 상태(`OK`/`Critical`)를 다루는 방법을 익힙니다.
- 팬 고장을 일으켜 `HardwareComponentUnhealthy` 알림을 확인하고, IPMI·SMART 수집 설정을 실제 서버용으로 준비합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| BMC | 건물 관리실 | 서버의 전원과 온도, 팬 등을 관리하는 독립된 장치. 대기 전력이 공급되면 서버 본체가 꺼져도 작동합니다. |
| IPMI | 옛날 무전기 | BMC에서 센서 값과 전원 상태 등을 읽는 통신 규약. 이 실습에서는 `ipmitool`을 씁니다. |
| Redfish | 웹 API | DMTF 표준. HTTPS + JSON. `GET /redfish/v1/Chassis/1/Thermal` |
| 센서(SDR) | 계기판 | 온도·전압·팬 RPM 값과 임계값 목록 |
| SEL | 블랙박스 기록 | System Event Log. "PSU2 입력 끊김", "메모리 ECC 오류" 같은 하드웨어 사건 |
| Health | 신호등 | Redfish 상태 문자열 `OK` / `Warning` / `Critical` |
| SMART | 디스크 자가 진단 | 디스크 펌웨어가 기록하는 재할당 섹터, 온도, 수명(%) |
| 이중화 PSU | 예비 발전기 | 전원 공급 장치 2개 중 하나가 죽어도 서버는 계속 동작 → **알림 없으면 아무도 모름** |

## 2. 구조

**물리 구조: 해당 없음** — 이 강의의 구성 요소는 모두 [00 강의 그림 0-1](00-overview.md)의 LAB 호스트 컨테이너로 실행됩니다.

**그림 3-1. 논리 구조: BMC·Redfish·SMART 수집 경로**

```mermaid
flowchart LR
    subgraph SERVER["db-01 물리 서버"]
        OS["OS (리눅스)<br/>node_exporter · smartctl"]
        BMC["BMC (별도 칩, 관리 포트)<br/>센서 · SEL · Redfish/IPMI"]
        HW["팬 · 온도 센서 · PSU · 디스크"]
        HW --> BMC
        HW -- "SMART" --> OS
    end
    subgraph OOB["관리망"]
        JE["json_exporter :7979<br/>(Redfish → 지표)"]
        IE["ipmi_exporter :9290<br/>(IPMI → 지표, 이 LAB에서는 설정만)"]
    end
    P["Prometheus"]
    BMC -- "HTTPS JSON (Basic 인증)" --> JE
    BMC -. "IPMI LAN 2.0 UDP 623" .-> IE
    JE & IE --> P
    OS -- "textfile / smartctl_exporter" --> P
```

| 구성 | LAB |
| --- | --- |
| BMC 2대 | [bmc_sim.py](../labs/sim/bmc_sim.py): Redfish 스키마 필드 이름을 그대로 쓰는 시뮬레이터, Basic 인증 `monitor`/`monitor-pass`. 호스트에서 `localhost:8001`(bmc-db-01), `8002`(bmc-api-01) |
| json_exporter v0.8.0 | [redfish.yml](../labs/configs/json-exporter/redfish.yml): 모듈 3개(thermal, power, system) |
| Prometheus job | `job_name: redfish`, 대상 목록 [targets/redfish.json](../labs/configs/prometheus/targets/redfish.json) |
| IPMI | [ipmi_remote.yml](../labs/configs/ipmi/ipmi_remote.yml), [job 예시](../labs/configs/ipmi/prometheus-ipmi-job.yml) — 실제 BMC용, LAB 미실행 |
| SMART | db-01 textfile에 `smartmon_*` 지표(실제로는 smartctl 결과) |

## 3. 동작 흐름 — 팬 하나가 멈췄을 때

**그림 3-2a. 동작 흐름: 팬이 멈췄을 때 관리 장치의 판단**

```mermaid
sequenceDiagram
    autonumber
    participant F as Fan1
    participant B as BMC
    F->>B: 회전수 0 RPM
    B->>B: 센서 임계값 비교 → Fans[0].Status.Health = "Critical", SEL에 기록
```

관리 장치에 기록된 팬 상태를 다음 수집 주기에 읽어 옵니다.

**그림 3-2b. 동작 흐름: 센서 상태 수집과 알림 전송**

```mermaid
sequenceDiagram
    autonumber
    participant B as BMC
    participant J as json_exporter
    participant P as Prometheus
    participant A as Alertmanager
    P->>J: 30초마다 /probe?module=redfish_thermal&target=https://bmc/redfish/v1/Chassis/1/Thermal
    J->>B: GET (Basic 인증)
    B-->>J: {"Fans":[{"Name":"Fan1","Reading":0,"Status":{"Health":"Critical"}}, ...]}
    J-->>P: redfish_fan_rpm{fan="Fan1",health="Critical"} 0
    P->>P: health!="OK" 30초 유지 → HardwareComponentUnhealthy firing
    P->>A: 알림 → pager
    Note over B: 남은 Fan2는 9800 RPM으로 보상 회전, 서버는 정상 동작 중
```

## 4. 기능 한눈에

| 보고 싶은 것 | Redfish 경로(DSP2046) | IPMI(FreeIPMI·ipmi_exporter) |
| --- | --- | --- |
| 온도 | `Chassis/{id}/Thermal` → `Temperatures[].ReadingCelsius` (신규: `ThermalSubsystem`, `Sensors`) | `ipmi_temperature_celsius` |
| 팬 | `Thermal` → `Fans[].Reading` | `ipmi_fan_speed_rpm` |
| PSU·전력 | `Chassis/{id}/Power` → `PowerSupplies[]`, `PowerControl[].PowerConsumedWatts` (신규: `PowerSubsystem`) | `ipmi_dcmi_power_consumption_watts` |
| 전체 상태·전원 | `Systems/{id}` → `Status.Health`, `PowerState` | `ipmi_chassis_power_state` |
| 이벤트 로그 | `Managers/{id}/LogServices/Sel/Entries` | `ipmi_sel_logs_count` |
| 펌웨어 버전 | `UpdateService/FirmwareInventory` | — |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　센서 값과 장비 상태 → 경고 임계값과 실제 측정 단위

1. **Skydive에 요청** “이 실습에서 ‘센서 값과 장비 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. Redfish 트리 탐색’입니다.
3. **결과 확인** **경고 임계값과 실제 측정 단위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** PSU 2개 중 1개가 죽었는데 서버 서비스가 정상이면, 이 알림은 critical인가 warning인가? 어떤 근거로 정하겠는가?

실행기 계획 · 실행 후 직접 확인 7 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 3-1. Redfish 트리 탐색

실무에서는 점프 호스트에서 BMC 관리 IP로 HTTPS 접속합니다. LAB은 `localhost:8001`이 bmc-db-01입니다.

```bash
R() { curl -s --noproxy '*' -u monitor:monitor-pass "localhost:8001$1"; }
R /redfish/v1 | jq '{RedfishVersion, Systems, Chassis}'
R /redfish/v1/Systems/1 | jq '{HostName, Model, SerialNumber, PowerState, Status}'
R /redfish/v1/Chassis/1 | jq '{ChassisType, Thermal, Power}'
```

```text
{
  "RedfishVersion": "1.17.0",
  "Systems": {
    "@odata.id": "/redfish/v1/Systems"
  },
  "Chassis": {
    "@odata.id": "/redfish/v1/Chassis"
  }
}
{
  "HostName": "db-01",
  "Model": "SimServer R650",
  "SerialNumber": "SIM-DB-01",
  "PowerState": "On",
  "Status": {
    "State": "Enabled",
    "Health": "OK"
  }
}
{
  "ChassisType": "RackMount",
  "Thermal": {
    "@odata.id": "/redfish/v1/Chassis/1/Thermal"
  },
  "Power": {
    "@odata.id": "/redfish/v1/Chassis/1/Power"
  }
}
```

링크(`@odata.id`)를 따라가며 자원을 찾는 구조입니다. 인증 없이 보면 어떻게 되는지도 확인합니다.

```bash
curl -s --noproxy '*' -o /dev/null -w '인증 없이: HTTP %{http_code}\n' localhost:8001/redfish/v1/Chassis/1/Thermal
R /redfish/v1/Chassis/1/Thermal | jq -c '.Temperatures[] | {Name, ReadingCelsius, UpperThresholdCritical, Health: .Status.Health}'
R /redfish/v1/Chassis/1/Thermal | jq -c '.Fans[] | {Name, Reading, Health: .Status.Health}'
R /redfish/v1/Chassis/1/Power | jq -c '.PowerSupplies[] | {Name, PowerInputWatts, Health: .Status.Health}'
```

```text
인증 없이: HTTP 401
{"Name":"CPU1 Temp","ReadingCelsius":53.7,"UpperThresholdCritical":90,"Health":"OK"}
{"Name":"Inlet Temp","ReadingCelsius":23.1,"UpperThresholdCritical":42,"Health":"OK"}
{"Name":"Fan1","Reading":7197,"Health":"OK"}
{"Name":"Fan2","Reading":7282,"Health":"OK"}
{"Name":"PSU1","PowerInputWatts":160,"Health":"OK"}
{"Name":"PSU2","PowerInputWatts":160,"Health":"OK"}
```

### LAB 3-2. json_exporter — JSON을 지표로

Prometheus가 하는 요청을 그대로 해 봅니다.

```bash
T=http://bmc-db-01:8000/redfish/v1/Chassis/1/Thermal
curl -s --noproxy '*' "localhost:7979/probe?module=redfish_thermal&target=$T" | grep -v '^#'
curl -s --noproxy '*' "localhost:7979/probe?module=redfish_power&target=http://bmc-db-01:8000/redfish/v1/Chassis/1/Power" | grep -v '^#'
```

```text
redfish_fan_rpm{fan="Fan1",health="OK"} 7207
redfish_fan_rpm{fan="Fan2",health="OK"} 7348
redfish_temperature_celsius{health="OK",sensor="CPU1 Temp"} 54.4
redfish_temperature_celsius{health="OK",sensor="Inlet Temp"} 23
redfish_temperature_critical_celsius{health="OK",sensor="CPU1 Temp"} 90
redfish_temperature_critical_celsius{health="OK",sensor="Inlet Temp"} 42
redfish_power_consumed_watts 315
redfish_psu_info{health="OK",psu="PSU1"} 1
redfish_psu_info{health="OK",psu="PSU2"} 1
redfish_psu_input_watts{health="OK",psu="PSU1"} 160
redfish_psu_input_watts{health="OK",psu="PSU2"} 160
```

[redfish.yml](../labs/configs/json-exporter/redfish.yml)의 `type: object`는 배열 원소마다 지표를 만들고, `labels`의 JSONPath로 센서 이름과 **상태 문자열을 라벨**로 붙입니다. json_exporter는 `"OK"` 같은 문자열을 숫자 값으로 바꾸지 못하므로, `redfish_psu_info{health="OK"} 1`처럼 **값은 1, 상태는 라벨**로 두는 "info 지표" 패턴을 씁니다. 알림은 `health!="OK"`로 겁니다.

### LAB 3-3. PromQL로 하드웨어 보기

```bash
pq 'redfish_temperature_celsius'
pq 'redfish_temperature_celsius / redfish_temperature_critical_celsius'
pq 'sum by (server) (redfish_power_consumed_watts)'
pq 'count by (server, health) (redfish_psu_info)'
```

```text
health=OK instance=bmc-db-01 job=redfish module=redfish_thermal rack=b sensor=CPU1 Temp server=db-01  =>  54.3
health=OK instance=bmc-db-01 job=redfish module=redfish_thermal rack=b sensor=Inlet Temp server=db-01  =>  22.5
health=OK instance=bmc-api-01 job=redfish module=redfish_thermal rack=b sensor=CPU1 Temp server=api-01  =>  54.2
health=OK instance=bmc-api-01 job=redfish module=redfish_thermal rack=b sensor=Inlet Temp server=api-01  =>  23.2
health=OK instance=bmc-db-01 job=redfish module=redfish_thermal rack=b sensor=CPU1 Temp server=db-01  =>  0.6033333333333333
health=OK instance=bmc-db-01 job=redfish module=redfish_thermal rack=b sensor=Inlet Temp server=db-01  =>  0.5357142857142857
health=OK instance=bmc-api-01 job=redfish module=redfish_thermal rack=b sensor=CPU1 Temp server=api-01  =>  0.6022222222222222
health=OK instance=bmc-api-01 job=redfish module=redfish_thermal rack=b sensor=Inlet Temp server=api-01  =>  0.5523809523809524
server=api-01  =>  314
server=db-01  =>  308
health=OK server=api-01  =>  2
health=OK server=db-01  =>  2
```

임계값 대비 비율(`/ critical_celsius`)로 보면 센서마다 다른 임계값을 한 규칙으로 다룰 수 있습니다(`TemperatureNearCritical`: 90% 초과).

### LAB 3-4. 팬 고장 → 알림

```bash
fault bmc-db-01 fan
sleep 40
pq 'redfish_fan_rpm{server="db-01"}'
alerts
```

```text
BMC 상태 = fan
fan=Fan1 health=Critical instance=bmc-db-01 job=redfish module=redfish_thermal rack=b server=db-01  =>  0
fan=Fan2 health=OK instance=bmc-db-01 job=redfish module=redfish_thermal rack=b server=db-01  =>  9755
pending  HardwareComponentUnhealthy  bmc-db-01  rack=b
```

Fan1은 0 RPM·`Critical`, Fan2는 보상 회전으로 9800 RPM 근처입니다. 서버는 멀쩡히 동작하므로 **OS 지표나 서비스 검사로는 이 고장을 알 수 없습니다.** 하나 더 죽으면 과열로 서버가 스스로 꺼집니다.

```bash
sleep 45
notify_log 3
fault bmc-db-01 ok
```

```text
07:50:22 [pager] FIRING   InterfaceDown severity=critical instance=sw-tor-b receiver=pager
07:50:27 [pager] RESOLVED InterfaceDown severity=critical instance=sw-tor-b receiver=pager
07:52:54 [pager] FIRING   HardwareComponentUnhealthy severity=critical instance=bmc-db-01 receiver=pager
BMC 상태 = ok
```

### LAB 3-5. 디스크 SMART와 textfile

db-01의 textfile에는 실제 서버에서 `smartctl -A` 결과를 변환한 것과 같은 형태의 지표가 있습니다.

```bash
pq 'smartmon_device_smart_healthy'
fault db-01 smart-fail /dev/sdb
sleep 35
pq 'smartmon_reallocated_sector_ct_raw_value > 0'
alerts | grep -i smart
fault db-01 smart-ok
```

```text
disk=/dev/sda instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  1
disk=/dev/sdb instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  1
SMART 이상: /dev/sdb
disk=/dev/sdb instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  312
pending  SmartDiskUnhealthy  db-01  rack=b
SMART 정상
```

실제 서버에서는 두 가지 방법이 있습니다.

| 방법 | 설치 | 장단점 |
| --- | --- | --- |
| [smartctl_exporter](https://github.com/prometheus-community/smartctl_exporter) | 서버마다 데몬(root 또는 `CAP_SYS_RAWIO`), 포트 9633 | 지표 이름이 표준화(`smartctl_device_smart_status` 등), 설치 대상이 하나 늘어남 |
| textfile 스크립트([node-exporter-textfile-collector-scripts](https://github.com/prometheus-community/node-exporter-textfile-collector-scripts) `smartmon.py`) | cron/systemd timer | node_exporter 하나로 끝남, 스크립트 실패 감시 필요 |

하드웨어 RAID 컨트롤러 뒤의 디스크는 OS에서 SMART가 보이지 않는 경우가 많습니다. 이때는 `smartctl -d megaraid,N`, 벤더 CLI(`storcli`, `ssacli`), 또는 BMC Redfish의 `Systems/1/Storage`를 씁니다.

### LAB 3-6. IPMI — 실제 BMC에서 (참고, LAB 미실행)

컨테이너에는 IPMI 칩이 없어 실행하지 않습니다. 실제 서버에서 확인할 명령입니다.

<!-- lab: skip reason="실제 BMC 필요" -->
```bash
# 준비: 실제 BMC가 있는 환경에서만 (Ubuntu: apt install ipmitool freeipmi-tools / AL2023: dnf install ipmitool freeipmi)
ipmitool -I lanplus -H 10.10.0.21 -U monitor -P 'change-me' sdr type Temperature
ipmitool -I lanplus -H 10.10.0.21 -U monitor -P 'change-me' sel list last 5
ipmimonitoring -h 10.10.0.21 -u monitor -p 'change-me' -l user --driver-type=LAN_2_0
```

ipmi_exporter는 이 FreeIPMI 도구를 내부에서 실행합니다. 설정은 [ipmi_remote.yml](../labs/configs/ipmi/ipmi_remote.yml), Prometheus job은 [prometheus-ipmi-job.yml](../labs/configs/ipmi/prometheus-ipmi-job.yml)에 있습니다. Redfish와 IPMI 중 선택 기준은 아래 제약사항을 봅니다.

## 6. 제약사항

| 제약 | 내용 |
| --- | --- |
| BMC는 느리고 약함 | 동시 요청·짧은 간격에 응답이 늦거나 BMC가 재시작됨. 30초~1분 간격, 동시 수집기 1개 |
| 벤더별 차이 | Redfish 표준 필드 외에 `Oem` 확장이 벤더마다 다름. 경로 id도 `1`, `System.Embedded.1`(Dell)처럼 다름 → 대상마다 경로를 확인 |
| 스키마 변화 | `Thermal`·`Power`는 Redfish 2020년 이후 `ThermalSubsystem`·`PowerSubsystem`·`Sensors`로 대체 중(구형도 대부분 유지) |
| IPMI 보안 | IPMI 1.5·cipher 0은 인증 우회 취약점. LAN 2.0 + 강한 cipher, 관리망 격리, 읽기 전용 계정 |
| 인증서 | 실제 BMC는 자체 서명 인증서가 기본 → json_exporter `tls_config: {ca_file: ...}` 또는 사내 CA로 교체 |
| LAB 한계 | BMC는 시뮬레이터. SEL·펌웨어·Storage 경로는 구현하지 않음 |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| `redfish` 대상 `up=0`, 401 | 계정·비밀번호, BMC 계정 잠금 | 읽기 전용 계정 재생성, password_file 경로 |
| `x509: certificate signed by unknown authority` | BMC 인증서 | CA 지정(운영) 또는 `insecure_skip_verify`(시험만) |
| 지표가 일부만 나옴 | JSONPath가 벤더 응답과 다름 | curl과 jq로 실제 응답을 보고 `path` 수정 |
| 스크레이프마다 수 초 | `scrape_duration_seconds{job="redfish"}` | 간격 늘리기, 필요한 자원만 요청 |
| SMART 값이 전부 0 또는 없음 | RAID 컨트롤러 뒤 디스크 | `smartctl -d megaraid,N`, 벤더 CLI |

## 8. 확인 문제

1. PSU 2개 중 1개가 죽었는데 서버 서비스가 정상이면, 이 알림은 critical인가 warning인가? 어떤 근거로 정하겠는가?
2. 서버 OS가 멈춰(kernel panic) node_exporter가 응답하지 않을 때, BMC 지표로 확인할 수 있는 것은?
3. json_exporter로 `Status.Health`를 숫자 0/1/2로 바꾸지 않고 라벨로 둔 이유는? 이 방식의 대시보드 표현은?

## 참고 자료

- [DMTF Redfish 표준과 Mockup](https://www.dmtf.org/standards/redfish) · [Redfish-Mockup-Server](https://github.com/DMTF/Redfish-Mockup-Server): 실제 서버 응답 샘플로 연습
- [prometheus-community/ipmi_exporter — 원격·로컬 모드](https://github.com/prometheus-community/ipmi_exporter/blob/master/docs/configuration.md)
- [FreeIPMI 문서](https://www.gnu.org/software/freeipmi/) · [ipmitool](https://github.com/ipmitool/ipmitool)
- [smartmontools](https://www.smartmontools.org/) · [smartctl_exporter](https://github.com/prometheus-community/smartctl_exporter)
