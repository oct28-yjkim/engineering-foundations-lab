# 01. Prometheus·node_exporter — 서버 지표를 당겨 와서 묻기

[← 00 개요](00-overview.md) · [코스 개요](../README.md) · [다음: 02 네트워크 장비 →](02-network-snmp-blackbox.md)

[Prometheus 데이터 모델](https://prometheus.io/docs/concepts/data_model/) · [PromQL 기초](https://prometheus.io/docs/prometheus/latest/querying/basics/) · [node_exporter](https://github.com/prometheus/node_exporter) · [textfile collector](https://github.com/prometheus/node_exporter#textfile-collector)

서버의 디스크 여유 공간이 언제부터 줄었을까요? node_exporter가 현재 값을 `/metrics`에 공개하면 Prometheus가 일정한 간격으로 읽어 시각과 함께 저장합니다.

이 강의를 마치면:

- 시계열 하나(메트릭 이름 + 라벨 묶음)가 어떻게 식별되고 저장되는지 설명합니다.
- node_exporter `/metrics`를 직접 읽고, 같은 값을 PromQL `rate()`·`by`·`predict_linear()`로 가공합니다.
- 백업 성공 시각처럼 커널이 모르는 값을 textfile collector로 내보냅니다.
- 기록 규칙(recording rule)과 USE 방법으로 서버 대시보드의 기본 쿼리를 만듭니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 시계열(series) | 엑셀의 한 줄 | 같은 지표 이름과 라벨 조합에 대해 시간순으로 기록한 측정값 |
| 라벨 | 엑셀 열 이름 | 어느 서버의 어느 항목인지 구별하는 값. 예를 들어 `instance="db-01"`은 서버를, `mountpoint="/data"`는 파일시스템 위치를 나타냅니다. |
| Scrape(수집) | 검침 | Prometheus가 주기적으로 `/metrics`에 접속해 현재 값을 읽는 일. 실습에서는 15초마다 수집합니다. |
| Counter | 누적 주행 거리계 | 계속 커지는 값(`*_total`). 재시작하면 0부터. `rate()`로 초당 값으로 바꿔서 봄 |
| Gauge | 속도계 | 오르내리는 현재 값(남은 디스크, 온도) |
| Histogram | 구간별 개수 표 | `_bucket{le="0.1"}`처럼 "0.1초 이하가 몇 건" 누적. 백분위 계산용 |
| TSDB | 시계열 전용 창고 | Prometheus 로컬 저장소. 2시간 단위 블록 + WAL(쓰기 로그) |
| 기록 규칙 | 미리 계산한 요약표 | 자주 쓰는 무거운 식을 15초마다 계산해 새 시계열로 저장 |
| USE 방법 | 자원 점검표 | 자원마다 사용률(Utilisation)·포화(Saturation)·오류(Errors)를 봄 |

## 2. 구조

**물리 구조: 해당 없음** — 이 강의의 구성 요소는 모두 [00 강의 그림 0-1](00-overview.md)의 LAB 호스트 컨테이너로 실행됩니다.

**그림 1-1. 논리 구조: Prometheus와 node_exporter 수집 경로**

```mermaid
flowchart LR
    subgraph SRV["db-01 (가상 서버)"]
        K["리눅스 커널<br/>/proc · /sys"]
        TF["/var/lib/node_exporter/<br/>textfile/*.prom<br/>(백업·SMART 스크립트가 씀)"]
        NE["node_exporter :9100<br/>collector: cpu, meminfo, filesystem,<br/>netdev, textfile ..."]
        K --> NE
        TF --> NE
    end
    subgraph P["Prometheus A·B"]
        SD["서비스 디스커버리<br/>(CMDB HTTP SD)"]
        SC["scrape 관리자"]
        DB[("TSDB<br/>head(메모리)+WAL → 블록")]
        RE["규칙 평가<br/>기록·알림 규칙"]
        API["HTTP API · PromQL"]
        SD --> SC --> DB --> RE --> DB
        DB --> API
    end
    NE -- "GET /metrics (15초)" --> SC
    API --> G["Grafana · pq 도우미"]
```

| 구성 | LAB 위치 |
| --- | --- |
| node_exporter v1.13.1 | 가상 서버 이미지 안 `node_exporter --collector.textfile.directory=...` ([entry.sh](../labs/sim/entry.sh)) |
| textfile 작성기 | [textfile.py](../labs/sim/textfile.py): 15초마다 `sim.prom`을 임시 파일 → rename |
| Prometheus v3.16.0 | [prometheus.yml](../labs/configs/prometheus/prometheus.yml) `job_name: node` |
| 기록·알림 규칙 | [rules/node.yml](../labs/configs/prometheus/rules/node.yml) |

## 3. 동작 흐름 — 한 번의 scrape

**그림 1-2. 동작 흐름: 한 번의 scrape**

```mermaid
sequenceDiagram
    autonumber
    participant P as Prometheus
    participant N as node_exporter (db-01)
    participant K as 커널 /proc
    P->>N: GET /metrics (Accept: OpenMetrics, text)
    N->>K: /proc/stat, /proc/meminfo, statfs("/data"), /proc/net/dev ... 읽기
    N-->>P: 텍스트 수백 줄 (node_cpu_seconds_total{cpu="0",mode="idle"} 12345.6 ...)
    P->>P: 대상 라벨(job, instance, rack...) 붙이기 → 시계열별로 head에 추가
    P->>P: up=1, scrape_duration_seconds, scrape_samples_scraped 자동 기록
    Note over P: 응답이 없거나 10초(scrape_timeout) 넘으면 up=0
```

## 4. 기능 한눈에

| 하고 싶은 것 | PromQL |
| --- | --- |
| 카운터를 초당 값으로 | `rate(node_network_receive_bytes_total[1m])` |
| 라벨로 묶어 합계 | `sum by (instance) (...)`, 특정 라벨만 빼고 합치기 `sum without (cpu) (...)` |
| 비율 | `node_filesystem_avail_bytes / node_filesystem_size_bytes` (라벨이 같은 시계열끼리 나눔) |
| 앞으로 예측 | `predict_linear(node_filesystem_avail_bytes[10m], 3600)` = 지금 추세면 1시간 뒤 값 |
| 오래된 값과 비교 | `... offset 1h` |
| 상위 N개 | `topk(3, ...)` |
| 수집 자체 상태 | `up`, `scrape_duration_seconds`, `scrape_samples_scraped` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　수집 간격과 원본 카운터 → 관측 구간별 증가율

1. **Skydive에 요청** “이 실습에서 ‘수집 간격과 원본 카운터’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. node&#95;exporter가 내놓는 원본 보기’입니다.
3. **결과 확인** **관측 구간별 증가율**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** node&#95;network&#95;receive&#95;bytes&#95;total을 그대로 그래프로 그리면 왜 계속 오르는 선이 되는가? 무엇으로 바꿔야 하는가?

실행기 계획 · 실행 후 직접 확인 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

LAB이 떠 있어야 합니다([00 강의 LAB 0-2](00-overview.md#lab-0-2-가상-데이터센터-띄우기)). 새 터미널마다 먼저 `source observability/onprem-monitoring/labs/env.sh`.

### LAB 1-1. node_exporter가 내놓는 원본 보기

`vcurl`은 LAB 내부망 주소를 대신 호출하는 도우미입니다(Prometheus가 보는 것과 같은 화면).

```bash
vcurl http://db-01:9100/metrics | wc -l
vcurl http://db-01:9100/metrics | grep -E '^node_filesystem_(avail|size)_bytes\{.*mountpoint="/data"'
vcurl http://db-01:9100/metrics | grep -E '^# (HELP|TYPE) node_network_receive_bytes_total'
vcurl http://db-01:9100/metrics | grep -E '^node_network_receive_bytes_total\{device="eth0"'
```

```text
1139
node_filesystem_avail_bytes{device="tmpfs",device_error="",fstype="tmpfs",mountpoint="/data"} 6.7108864e+07
node_filesystem_size_bytes{device="tmpfs",device_error="",fstype="tmpfs",mountpoint="/data"} 6.7108864e+07
# HELP node_network_receive_bytes_total Network device statistic receive_bytes.
# TYPE node_network_receive_bytes_total counter
node_network_receive_bytes_total{device="eth0"} 39346
```

한 서버가 수천 줄을 내놓습니다. 각 줄이 시계열 하나의 현재 값입니다. `# TYPE ... counter`는 누적값이라는 뜻입니다.

### LAB 1-2. 카운터는 `rate()`로

```bash
pq 'node_network_receive_bytes_total{instance="db-01", device="eth0"}'
pq 'rate(node_network_receive_bytes_total{instance="db-01", device="eth0"}[1m])'
pq 'sum by (instance) (rate(node_network_receive_bytes_total{job="node", device!="lo"}[1m])) * 8'
```

```text
device=eth0 instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  33199
device=eth0 instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  122.79999999999998
instance=api-01  =>  17281.066666666666
instance=db-01  =>  982.3999999999999
instance=web-01  =>  17829.688888888886
instance=web-02  =>  17633.24444444444
```

첫 줄은 부팅 후 누적 바이트라 그 자체로는 의미가 없습니다. `rate(...[1m])`이 "최근 1분 평균 초당 증가량"입니다. 마지막 줄은 서버별 수신 bps입니다. web·api 서버는 loadgen 트래픽 때문에 db-01보다 큽니다.

### LAB 1-3. CMDB가 붙인 라벨로 묶기

```bash
pq 'count by (rack, role) (up{job="node"})'
pq 'avg by (rack) (1 - node_filesystem_avail_bytes{mountpoint="/data"} / node_filesystem_size_bytes{mountpoint="/data"})'
```

```text
rack=b role=api  =>  1
rack=b role=db  =>  1
rack=a role=web  =>  2
rack=b  =>  0
rack=a  =>  0
  =>  0
```

서버가 보낸 지표에는 랙 정보가 없지만, 수집할 때 CMDB 라벨을 붙였기 때문에 "랙 B의 디스크 사용률" 같은 질문이 가능합니다.

### LAB 1-4. 디스크가 차오르는 속도로 예측하기

db-01의 `/data`(64MB)에 10초마다 6MB씩 씁니다. 실제로는 로그 폭주나 덤프 파일이 원인인 상황입니다.

```bash
for i in 1 2 3 4 5 6; do dc exec -T db-01 sh -c "dd if=/dev/zero of=/data/grow-$i.bin bs=1M count=6 status=none"; sleep 10; done
pq 'node_filesystem_avail_bytes{instance="db-01", mountpoint="/data"} / 1024 / 1024'
pq 'predict_linear(node_filesystem_avail_bytes{instance="db-01", mountpoint="/data"}[2m], 600) / 1024 / 1024'
pq 'deriv(node_filesystem_avail_bytes{instance="db-01", mountpoint="/data"}[2m]) / 1024'
```

```text
device=tmpfs fstype=tmpfs instance=db-01 job=node mountpoint=/data rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  34
device=tmpfs fstype=tmpfs instance=db-01 job=node mountpoint=/data rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  -141.2672
device=tmpfs fstype=tmpfs instance=db-01 job=node mountpoint=/data rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  -302.32380952380953
```

`predict_linear(...[2m], 600)`이 음수면 "지금 속도라면 10분 안에 가득 찬다"는 뜻입니다. `deriv`는 초당 변화량(KB/s)입니다. 알림 규칙 `DataDiskWillFillIn1h`가 같은 원리를 씁니다(창은 10분, 예측은 1시간). 정리합니다.

```bash
dc exec -T db-01 sh -c 'rm -f /data/grow-*.bin; df -h /data | tail -1'
```

```text
tmpfs            64M     0   64M   0% /data
```

### LAB 1-5. textfile collector — 커널이 모르는 값 내보내기

백업 스크립트, RAID 컨트롤러 CLI, `smartctl` 결과처럼 커널이 모르는 값은 스크립트가 `.prom` 파일로 쓰고 node_exporter가 함께 내보냅니다.

```bash
dc exec -T db-01 cat /var/lib/node_exporter/textfile/sim.prom
pq 'time() - backup_last_success_timestamp_seconds'
pq 'node_textfile_scrape_error'
```

```text
# HELP backup_last_success_timestamp_seconds 마지막 백업 성공 시각(유닉스 초).
# TYPE backup_last_success_timestamp_seconds gauge
backup_last_success_timestamp_seconds{job_name="nightly"} 1796540400
# HELP smartmon_device_smart_healthy SMART 전체 상태(1=정상).
# TYPE smartmon_device_smart_healthy gauge
# HELP smartmon_reallocated_sector_ct_raw_value 재할당된 섹터 수.
# TYPE smartmon_reallocated_sector_ct_raw_value gauge
smartmon_device_smart_healthy{disk="/dev/sda"} 1
smartmon_reallocated_sector_ct_raw_value{disk="/dev/sda"} 0
smartmon_device_smart_healthy{disk="/dev/sdb"} 1
smartmon_reallocated_sector_ct_raw_value{disk="/dev/sdb"} 0
instance=api-01 job=node job_name=nightly rack=b role=api switch=sw-tor-b switch_port=Gi1/0/1  =>  2823.65700006485
instance=db-01 job=node job_name=nightly rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  2823.65700006485
instance=web-01 job=node job_name=nightly rack=a role=web switch=sw-tor-a switch_port=Gi1/0/1  =>  2823.65700006485
instance=web-02 job=node job_name=nightly rack=a role=web switch=sw-tor-a switch_port=Gi1/0/2  =>  2823.65700006485
instance=172.19.0.4:9100 job=node_dns_demo job_name=nightly  =>  2823.65700006485
instance=172.19.0.24:9100 job=node_dns_demo job_name=nightly  =>  2823.65700006485
instance=api-01 job=node rack=b role=api switch=sw-tor-b switch_port=Gi1/0/1  =>  0
instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  0
instance=web-01 job=node rack=a role=web switch=sw-tor-a switch_port=Gi1/0/1  =>  0
instance=web-02 job=node rack=a role=web switch=sw-tor-a switch_port=Gi1/0/2  =>  0
instance=172.19.0.4:9100 job=node_dns_demo  =>  0
instance=172.19.0.24:9100 job=node_dns_demo  =>  0
```

규칙은 두 가지입니다. (1) 쓰는 도중 읽히지 않게 **임시 파일에 쓰고 `mv`(rename)** 합니다. (2) 값은 "마지막 성공 시각"처럼 **스크립트가 죽어도 티가 나는 형태**로 냅니다. "성공=1"만 내면 스크립트가 아예 안 돌아도 마지막 1이 계속 남습니다. 알림은 `time() - backup_last_success_timestamp_seconds > 26h`입니다.

### LAB 1-6. 기록 규칙과 USE

```bash
curl -s --noproxy '*' localhost:9090/api/v1/rules | jq -r '.data.groups[] | select(.name=="node.records") | .rules[] | "\(.name)\n    = \(.query)"'
pq 'instance:node_cpu_utilisation:rate5m'
pq 'instance:node_memory_utilisation:ratio'
```

```text
instance:node_cpu_utilisation:rate5m
    = 1 - avg without (cpu, mode) (rate(node_cpu_seconds_total{job="node",mode="idle"}[5m]))
instance:node_memory_utilisation:ratio
    = 1 - node_memory_MemAvailable_bytes{job="node"} / node_memory_MemTotal_bytes{job="node"}
instance:node_network_receive_bytes:rate1m
    = sum without (device) (rate(node_network_receive_bytes_total{device!="lo",job="node"}[1m]))
instance=api-01 job=node rack=b role=api switch=sw-tor-b switch_port=Gi1/0/1  =>  0.059728070175438575
instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  0.05987719298245642
instance=web-01 job=node rack=a role=web switch=sw-tor-a switch_port=Gi1/0/1  =>  0.0598859649122806
instance=web-02 job=node rack=a role=web switch=sw-tor-a switch_port=Gi1/0/2  =>  0.05988596491228093
instance=api-01 job=node rack=b role=api switch=sw-tor-b switch_port=Gi1/0/1  =>  0.1532951498122066
instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  0.15384124150510547
instance=web-01 job=node rack=a role=web switch=sw-tor-a switch_port=Gi1/0/1  =>  0.15387232186824062
instance=web-02 job=node rack=a role=web switch=sw-tor-a switch_port=Gi1/0/2  =>  0.15387232186824062
```

| 자원 | 사용률(U) | 포화(S) | 오류(E) |
| --- | --- | --- | --- |
| CPU | `instance:node_cpu_utilisation:rate5m` | `node_load1 / count(cpu)`, PSI `node_pressure_cpu_waiting_seconds_total` | — |
| 메모리 | `instance:node_memory_utilisation:ratio` | `rate(node_vmstat_pswpin[5m])`, OOM | `node_vmstat_oom_kill` |
| 디스크 용량 | `1 - avail/size` | `predict_linear` | `node_filesystem_device_error` |
| 디스크 I/O | `rate(node_disk_io_time_seconds_total[5m])` | `rate(node_disk_io_time_weighted_seconds_total[5m])` | SMART([03](03-hardware-ipmi-redfish.md)) |
| 네트워크 | `rate(..._bytes_total) * 8 / 링크 속도` | `rate(node_network_receive_drop_total[5m])` | `rate(node_network_receive_errs_total[5m])` |

CPU 값이 서버 4대에서 거의 같게 나오는 것은 LAB의 한계입니다(컨테이너가 호스트 커널을 공유). 실제 서버에서는 서버마다 다릅니다.

### LAB 1-7. Prometheus가 감당하는 양 — 카디널리티

시계열 수가 곧 메모리 사용량입니다. 어떤 메트릭이 시계열을 많이 만드는지 봅니다.

```bash
pq 'prometheus_tsdb_head_series'
pq 'topk(5, count by (__name__) ({job="node"}))'
pq 'sum by (job) (scrape_samples_scraped)'
```

```text
instance=localhost:9090 job=prometheus  =>  17994
__name__=node_scrape_collector_success  =>  196
__name__=node_scrape_collector_duration_seconds  =>  196
__name__=node_cpu_seconds_total  =>  128
__name__=node_cpu_guest_seconds_total  =>  32
__name__=node_disk_discard_time_seconds_total  =>  24
job=blackbox_icmp  =>  80
job=blackbox_http  =>  54
job=blackbox_tcp  =>  8
job=node  =>  2336
job=monitoring  =>  11637
job=prometheus  =>  1511
job=app  =>  36
job=otel-spanmetrics  =>  150
job=blackbox_dns  =>  13
job=snmp  =>  122
job=node_dns_demo  =>  1166
job=redfish  =>  24
```

라벨 값의 종류가 끝없이 늘어나는 것(사용자 ID, 요청 URL 전체, trace_id)을 라벨로 넣으면 시계열이 폭발합니다. node_exporter는 `--collector.<이름>`으로 필요 없는 collector를 끄고, Prometheus는 `metric_relabel_configs`로 수집 직후 버릴 수 있습니다.

## 6. 제약사항

| 제약 | 내용 |
| --- | --- |
| pull 모델 | Prometheus가 대상에 접속할 수 있어야 함. 방화벽 너머·NAT 뒤 대상은 Prometheus를 그 구역에 하나 더 두거나(federation·Thanos), Alloy·OTel Collector가 수집해 remote_write로 밀어 넣음 |
| 짧게 사는 작업 | 15초 사이에 끝나는 배치 작업은 수집 전에 사라짐. 마지막 결과를 textfile이나 Pushgateway에 남김 |
| 해상도 | 15초 간격이면 그 사이의 순간 급등은 평균에 묻힘. 순간 이벤트는 로그·eBPF로 봄 |
| 로컬 TSDB | 한 대의 디스크에만 저장(복제 없음). 기본 보관 15일. 장기 보관·HA는 [08](08-long-term-ha.md) |
| 정확도 | `rate()`는 외삽(extrapolation)으로 근사. 청구서처럼 정확한 합계가 필요하면 로그·DB를 씀 |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| `up == 0`, `lastError: connection refused` | 서버에서 `ss -lntp` 로 9100 확인 | node_exporter 미기동·방화벽 |
| `context deadline exceeded` | `scrape_duration_seconds` | 느린 collector 끄기, `scrape_timeout` 조정 |
| textfile 값이 안 보임 | `node_textfile_scrape_error` = 1 | `.prom` 문법 오류(같은 이름에 다른 TYPE, 중복 라벨) |
| `rate()` 결과 없음 | 범위 `[1m]` 안에 샘플이 2개 이상인지 | 범위를 scrape 간격의 4배 이상으로 |
| 메모리 증가 | `prometheus_tsdb_head_series` 추세 | 높은 카디널리티 라벨 제거 |

## 8. 확인 문제

1. `node_network_receive_bytes_total`을 그대로 그래프로 그리면 왜 계속 오르는 선이 되는가? 무엇으로 바꿔야 하는가?
2. 백업 스크립트가 `backup_success 1`을 내도록 만들었다. 스크립트가 cron에서 빠져 3일간 안 돌았을 때 무슨 일이 생기는가? 어떻게 바꾸면 되는가?
3. `predict_linear(node_filesystem_avail_bytes[10m], 3600) < 0` 알림이 큰 파일 하나를 복사할 때마다 울린다면 무엇을 조정하겠는가?

## 참고 자료

- [Prometheus 설정 문서 — scrape_config](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#scrape_config)
- [PromQL 함수 목록](https://prometheus.io/docs/prometheus/latest/querying/functions/) · [기록 규칙](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/)
- [Brendan Gregg — USE Method](https://www.brendangregg.com/usemethod.html)
- [node_exporter collector 목록](https://github.com/prometheus/node_exporter#collectors) · [Prometheus 저장소(TSDB) 문서](https://prometheus.io/docs/prometheus/latest/storage/)
