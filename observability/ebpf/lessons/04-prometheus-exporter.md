# 04. Prometheus로 상시 수집 — ebpf_exporter

[← 03 모니터링 시나리오](03-monitoring-scenarios.md) · [코스 개요](../README.md)

[cloudflare/ebpf_exporter](https://github.com/cloudflare/ebpf_exporter) · [Cloudflare 소개 글](https://blog.cloudflare.com/introducing-ebpf_exporter/) · [Prometheus 히스토그램](https://prometheus.io/docs/practices/histograms/)

잠깐 생겼다가 사라지는 지연은 문제가 끝난 뒤 측정을 시작하면 놓치기 쉽습니다. ebpf_exporter가 커널에서 측정한 값을 지표로 바꾸면 Prometheus가 주기적으로 수집해 시간별 변화를 남깁니다.

이 강의를 마치면:

- ebpf_exporter의 구성(설정 YAML + 컴파일된 eBPF 객체)과 지표가 만들어지는 경로를 설명합니다.
- Compose로 ebpf_exporter와 Prometheus를 띄우고 디스크 지연 히스토그램을 PromQL로 p99로 바꿉니다.
- eBPF 프로그램 자체가 쓰는 CPU 시간을 측정해 상시 수집의 비용을 판단합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Exporter | 계량기 판독기 | 측정값을 Prometheus가 읽을 수 있도록 HTTP의 `/metrics` 경로에 제공하는 프로그램 |
| ebpf_exporter | eBPF 계량기 판독기 | 커널의 eBPF 프로그램이 기록한 횟수와 분포를 Prometheus 지표로 바꾸는 프로그램. 기본 포트는 `9435`입니다. |
| 설정(config) | 계량기 종류 | `examples/biolatency.yaml` + `biolatency.bpf.o` 한 쌍. 어떤 map을 어떤 지표 이름·라벨로 바꿀지 정의 |
| Decoder | 번역표 | map 키(숫자)를 사람이 읽는 라벨로 바꿈. 예: 장치 번호 → `vda`, 커널 주소 → 함수 이름 |
| Counter | 누적 계량기 | 계속 증가하는 값. `rate()`로 초당 값으로 바꿔 봄 |
| Histogram | 구간별 계량기 | `_bucket{le="..."}` 구간별 누적 개수. `histogram_quantile()`로 p50·p99 계산 |
| Scrape | 검침 | Prometheus가 주기적으로 `/metrics`를 가져가는 것 |

## 2. 구조

**그림 4-1. 물리 구조: 커널 map에서 Prometheus까지**

```mermaid
flowchart LR
    subgraph HOST["리눅스 호스트"]
        subgraph K["커널"]
            TP["tracepoint<br/>block_rq_issue/complete<br/>timer_start"]
            PR["eBPF 프로그램<br/>(biolatency.bpf.o, timers.bpf.o)"]
            MP[("map<br/>장치·동작별 지연 구간 카운트")]
            TP --> PR --> MP
        end
        EX["ebpf_exporter :9435<br/>config YAML로 map → 지표 변환"]
        MP -- "scrape 때마다 읽기" --> EX
    end
    PROM["Prometheus :9090<br/>저장 · PromQL · 알림 규칙"]
    GRAF["Grafana (선택)"]
    EX -- "/metrics" --> PROM --> GRAF
```

**그림 4-2. 논리 구조: 설정 YAML과 지표의 대응**

```mermaid
flowchart LR
    CFG["config YAML<br/>biolatency.yaml"] -->|"programs"| OBJ["eBPF 객체<br/>biolatency.bpf.o"]
    OBJ -->|"정의"| MAP["map<br/>키: 장치 · 동작 · 구간"]
    CFG -->|"metrics.histograms"| MET["지표 ebpf_exporter_<br/>bio_latency_seconds<br/>라벨 device · operation"]
    MAP -->|"구간 카운트 → _bucket"| MET
    MET -->|"rate 후"| PQ["histogram_quantile(0.99, ...)"]
```

| 구성 | 이 LAB에서 | 파일 |
| --- | --- | --- |
| ebpf_exporter | 공식 이미지 `ghcr.io/cloudflare/ebpf_exporter:v2.5.1`, 내장 예제 `biolatency`·`timers` | [compose.yaml](../labs/prometheus/compose.yaml) |
| Prometheus | `prom/prometheus:v3.5.0`, 5초 간격 수집, 1일 보관 | [prometheus.yml](../labs/prometheus/prometheus.yml) |
| 알림 규칙 | p99 디스크 지연 기록 규칙 + 경고 | [alerts.yml](../labs/prometheus/alerts.yml) |

## 3. 동작 흐름: I/O 한 건이 p99 그래프가 되기까지

**그림 4-3a. 동작 흐름: 디스크 작업 시간을 구간별로 집계**

```mermaid
sequenceDiagram
    autonumber
    participant D as 디스크 I/O
    participant P as eBPF 프로그램
    participant M as map
    D->>P: block_rq_issue (시작 시각 저장)
    D->>P: block_rq_complete
    P->>M: 지연을 2의 거듭제곱 구간으로 바꿔 해당 칸 +1 (장치, 동작별)
```

누적 횟수만으로는 최근 지연을 알기 어렵습니다. Prometheus가 구간별 증가율을 구합니다.

**그림 4-3b. 동작 흐름: 누적 횟수에서 p99 계산**

```mermaid
sequenceDiagram
    autonumber
    participant M as map
    participant E as ebpf_exporter
    participant Q as Prometheus
    Q->>E: 5초마다 GET /metrics
    E->>M: map 전체 읽기
    E-->>Q: ebpf_exporter_bio_latency_seconds_bucket{device="vda",operation="write",le="3.2e-05"} 41075
    Q->>Q: rate()로 초당 증가량 → histogram_quantile(0.99)로 p99 계산
```

핵심은 03 강의의 `biolatency`와 **측정 원리가 같다**는 점입니다. 다른 점은 결과를 터미널에 찍고 끝내는 대신 누적 카운터로 계속 남겨, Prometheus가 시간 구간별로 잘라 볼 수 있게 한다는 것입니다.

## 4. 기능 한눈에

| 기능 | 방법 |
| --- | --- |
| 내장 예제 실행 | `--config.dir=examples --config.names=biolatency,timers` |
| 지표 확인 | `curl -s localhost:9435/metrics` |
| map 원본 보기 | `--debug` 실행 후 `localhost:9435/maps` |
| 프로그램 상태 | `ebpf_exporter_ebpf_program_attached`, `ebpf_exporter_enabled_configs` |
| 프로그램 비용 | `ebpf_exporter_ebpf_program_run_time_seconds`, `..._run_count_total` (커널 `bpf_stats_enabled=1` 필요) |
| 다른 예제 | 저장소 [examples/](https://github.com/cloudflare/ebpf_exporter/tree/master/examples): `cachestat`, `oomkill`, `tcp-syn-backlog` 등 |
| 내 지표 만들기 | libbpf C 코드(`.bpf.c`) + YAML 작성 후 `make`로 컴파일 (이 코스 범위 밖) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　수집 주기와 지표 형식 → 원본 이벤트 수와 노출된 메트릭

1. **Skydive에 요청** “이 실습에서 ‘수집 주기와 지표 형식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 4-1. 띄우기’입니다.
3. **결과 확인** **원본 이벤트 수와 노출된 메트릭**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** biolatency BCC 도구와 ebpf&#95;exporter의 biolatency 예제는 무엇이 같고 무엇이 다른가요?

실행기 계획 · 실행 후 직접 확인 10 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

Docker가 필요합니다.

<!-- lab: skip reason="패키지 설치(배포판마다 다름)" -->
```bash
# Ubuntu
sudo apt-get install -y docker.io docker-compose-v2
# Amazon Linux 2023 (Compose 플러그인은 별도 설치: https://docs.docker.com/compose/install/linux/)
sudo dnf install -y docker && sudo systemctl enable --now docker

sudo usermod -aG docker "$USER"   # 다시 로그인하면 sudo 없이 docker 사용
```

### LAB 4-1. 띄우기

저장소 루트에서:

```bash
sudo docker compose -f observability/ebpf/labs/prometheus/compose.yaml up -d
until curl -s localhost:9435/metrics >/dev/null; do sleep 1; done   # exporter가 뜰 때까지
sudo docker compose -f observability/ebpf/labs/prometheus/compose.yaml ps --format '{{.Service}} {{.State}}'
sudo docker compose -f observability/ebpf/labs/prometheus/compose.yaml logs ebpf-exporter | tail
```

예상: 두 서비스 `running`. exporter 로그에 설정 `biolatency`, `timers`를 연결(attach)했다는 내용, 오류 없음.

### LAB 4-2. 지표 읽기

```bash
curl -s localhost:9435/metrics | grep -E '^ebpf_exporter_(enabled_configs|ebpf_program_attached)'
curl -s localhost:9435/metrics | grep '^ebpf_exporter_bio_latency_seconds_count'
curl -s localhost:9435/metrics | grep '^ebpf_exporter_timer_starts_total' | sort -t' ' -k2 -n | tail -5
```

출력 예시:

```text
ebpf_exporter_enabled_configs{name="biolatency"} 1
ebpf_exporter_enabled_configs{name="timers"} 1
ebpf_exporter_bio_latency_seconds_count{device="vda",operation="write"} 1234
ebpf_exporter_timer_starts_total{function="tick_nohz_restart"} 98765
```

`bio_latency_seconds`는 장치(`device`)·동작(`operation`)별 히스토그램, `timer_starts_total`은 커널 타이머를 시작한 함수별 카운터입니다.

### LAB 4-3. PromQL로 보기

브라우저에서 `http://<VM IP>:9090` (VM 안이면 `http://localhost:9090`)을 열고 **Graph** 탭에 입력합니다. 터미널에서는:

```bash
q() { curl -s --get localhost:9090/api/v1/query --data-urlencode "query=$1" | python3 -m json.tool | head -30; }
q 'up'
q 'sum by (device, operation) (rate(ebpf_exporter_bio_latency_seconds_count[1m]))'
```

디스크 부하를 뒤에서 60초 줍니다(다른 터미널에서 `&` 없이 실행해도 됩니다).

```bash
bash observability/ebpf/labs/load.sh disk 60 >/dev/null 2>&1 &
```

부하가 30초쯤 쌓인 뒤 p50·p99를 계산합니다.

```bash
sleep 30
q 'histogram_quantile(0.50, sum by (le, device) (rate(ebpf_exporter_bio_latency_seconds_bucket[1m])))'
q 'histogram_quantile(0.99, sum by (le, device) (rate(ebpf_exporter_bio_latency_seconds_bucket[1m])))'
```

| 쿼리 | 뜻 |
| --- | --- |
| `rate(..._count[1m])` | 최근 1분 평균 초당 I/O 수 (IOPS) |
| `rate(..._sum[1m]) / rate(..._count[1m])` | 평균 지연. `iostat await`와 비슷 |
| `histogram_quantile(0.99, ...)` | 99%의 I/O가 이 시간 안에 끝남. 꼬리 지연 |

`sum by (le, device)`로 `operation` 라벨을 합친 것에 주의합니다. `le`(구간 경계)를 빼고 합치면 `histogram_quantile`이 계산할 수 없습니다. 03 강의의 `syncwrite` 시나리오를 함께 실행하면 p99가 크게 뛰는 것을 볼 수 있습니다.

### LAB 4-4. eBPF 프로그램 자체의 비용 측정

상시 수집에서는 "관측이 얼마나 비싼가"가 중요합니다. 커널의 BPF 실행 통계를 켭니다(약간의 오버헤드가 있어 기본값은 꺼짐).

```bash
sudo sysctl -w kernel.bpf_stats_enabled=1
sleep 30
curl -s localhost:9435/metrics | grep -E '^ebpf_exporter_ebpf_program_(run_time_seconds|run_count_total)'
sudo bpftool prog show | grep -E 'run_time_ns|run_cnt' | head
```

프로그램별 평균 실행 시간을 PromQL로 계산합니다.

```bash
q 'rate(ebpf_exporter_ebpf_program_run_time_seconds[1m]) / rate(ebpf_exporter_ebpf_program_run_count_total[1m])'
q 'sum(rate(ebpf_exporter_ebpf_program_run_time_seconds[1m]))'
```

| 쿼리 결과 | 해석 |
| --- | --- |
| 실행당 수백 ns | eBPF 프로그램 한 번의 비용 |
| 합계 `0.001` | 모든 프로그램이 CPU 1개의 0.1%를 사용 |

확인이 끝나면 통계를 끕니다.

```bash
sudo sysctl -w kernel.bpf_stats_enabled=0
```

### LAB 4-5. 알림 규칙 확인

[alerts.yml](../labs/prometheus/alerts.yml)에는 p99 기록 규칙과 "p99 > 50ms가 5분 지속" 경고가 있습니다.

```bash
curl -s localhost:9090/api/v1/rules | python3 -m json.tool | grep -E '"name"|"state"|"health"'
q 'device:bio_latency_seconds:p99_1m'
```

예상: 규칙 `DiskLatencyP99High`가 `inactive` 상태로 로드되고, 기록 규칙 값이 장치별로 나옵니다. 실습 VM에서 50ms를 넘기기는 어려우므로, 임계값을 `0.0001`(100µs)로 바꾼 뒤 `sudo docker compose -f observability/ebpf/labs/prometheus/compose.yaml restart prometheus` 하고 `load.sh disk` 부하를 5분 이상 주면 `pending` → `firing`으로 바뀌는 과정을 볼 수 있습니다.

### 정리

```bash
sudo docker compose -f observability/ebpf/labs/prometheus/compose.yaml down
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 권한 | eBPF 로드에 `CAP_BPF`·`CAP_PERFMON`(또는 root) 필요. 학습용 Compose는 `privileged` | 운영에서는 privileged 대신 필요한 capability만(`--capabilities.keep` 옵션 참고) |
| BTF 필요 | 예제는 CO-RE 객체라 `/sys/kernel/btf/vmlinux`가 없으면 로드 실패 | BTF 없는 커널은 `--btf.path`로 외부 BTF 파일 지정 |
| 커널 버전 | 공식 예제는 5.15 이상에서 동작하도록 작성됨 | 더 오래된 커널은 예제 일부가 실패할 수 있음 |
| 라벨 개수(카디널리티) | 프로세스 이름·cgroup·함수 이름을 라벨로 쓰면 시계열 수가 폭증 | 라벨은 장치·동작처럼 개수가 작은 것만. `timers`처럼 함수 라벨이 많은 예제는 수집 간격·보관 기간 조절 |
| 버킷 해상도 | `exp2` 버킷은 2배 간격이라 p99가 구간 경계값 근처로 계산됨 | 대략적 추세용으로 보고, 정밀한 값은 03 강의 도구로 확인 |
| 내 지표 추가 | YAML만으로는 안 되고 libbpf C 코드 컴파일 필요 | 우선 공식 예제 중 필요한 것을 고르고, 직접 작성은 별도 학습 |
| 비용 측정 자체의 비용 | `bpf_stats_enabled=1`은 모든 BPF 프로그램에 시간 측정을 추가 | 측정할 때만 켜고 끄기 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| exporter 컨테이너가 재시작 반복 | `docker compose logs ebpf-exporter`. `operation not permitted` → privileged·Secure Boot lockdown, `BTF` 관련 → `ls /sys/kernel/btf/vmlinux` |
| `/metrics`에 `bio_latency` 없음 | `enabled_configs`가 1인가. 디스크 I/O가 실제로 있었나(`load.sh disk`) |
| Prometheus `up{job="ebpf"} == 0` | `curl localhost:9435/metrics`가 되는가. 두 서비스 모두 `network_mode: host`인가 |
| `histogram_quantile` 결과가 `NaN` | 해당 구간에 I/O가 없음(`rate`가 0). 부하를 주고 1분 뒤 다시 |
| `run_time_seconds`가 0 | `kernel.bpf_stats_enabled=1`을 켰나 |
| AL2023에서 `docker compose` 없음 | Compose 플러그인을 [Docker 문서](https://docs.docker.com/compose/install/linux/)대로 설치 |

## 다른 선택지 (참고)

| 도구 | 성격 |
| --- | --- |
| [Grafana Beyla](https://grafana.com/docs/beyla/latest/) | eBPF로 HTTP/gRPC 요청 지표·trace를 코드 수정 없이 수집 |
| [Parca](https://www.parca.dev/) · [Pyroscope](https://grafana.com/oss/pyroscope/) | eBPF 기반 상시 CPU 프로파일링 |
| [Inspektor Gadget](https://www.inspektor-gadget.io/) | Kubernetes에서 BCC류 도구를 pod 단위로 실행 |
| [Cilium Hubble](https://docs.cilium.io/en/stable/observability/hubble/) | Cilium 네트워크 흐름 관측 ([서비스 네트워킹](../../../service-network/README.md)과 연결) |

## 확인 문제

1. `biolatency` BCC 도구와 ebpf_exporter의 `biolatency` 예제는 무엇이 같고 무엇이 다른가요?
2. `histogram_quantile(0.99, sum by (device) (rate(..._bucket[1m])))`가 틀린 이유는?
3. 프로세스 이름(`comm`)을 라벨로 넣은 지표를 상시 수집하면 어떤 문제가 생길까요?
4. eBPF 프로그램의 CPU 비용이 걱정된다는 질문에 어떤 숫자로 답할 수 있나요?

<details><summary>답 보기</summary>

1. 같은 tracepoint(`block_rq_issue`/`complete`)에서 지연을 재고 2의 거듭제곱 구간으로 센다는 원리는 같습니다. BCC 도구는 실행하는 동안만 터미널에 출력하고, ebpf_exporter는 계속 누적해 Prometheus가 시간대별로 비교·알림할 수 있게 합니다.
2. `le` 라벨을 합쳐 버려서 구간 정보가 사라집니다. `sum by (le, device)`처럼 `le`를 남겨야 합니다.
3. 짧게 사는 프로세스마다 새 시계열이 생겨 Prometheus 메모리·저장 공간이 급증합니다(카디널리티 폭증).
4. `kernel.bpf_stats_enabled=1`로 켠 뒤 `ebpf_exporter_ebpf_program_run_time_seconds`의 `rate`(CPU 초/초)와 실행당 평균 시간(run_time ÷ run_count)으로 답합니다.

</details>
