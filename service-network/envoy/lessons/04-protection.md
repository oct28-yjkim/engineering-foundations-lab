# E-04. 과부하 보호 딥다이브 — circuit breaker와 outlier detection

[← E-03 timeout·retry](03-timeout-retry.md) · [학습 순서](../../learning-path.md) · [다음: E-05 TLS·동적 설정 →](05-tls-xds.md)

[circuit breaking](https://www.envoyproxy.io/docs/envoy/v1.40.2/intro/arch_overview/upstream/circuit_breaking) · [outlier detection](https://www.envoyproxy.io/docs/envoy/v1.40.2/intro/arch_overview/upstream/outlier) · [cluster 통계](https://www.envoyproxy.io/docs/envoy/v1.40.2/configuration/upstream/cluster_manager/cluster_stats)

요청이 너무 많이 몰리면 Envoy가 동시에 처리할 수를 제한합니다. 특정 서버에서만 실패가 반복될 때는 그 서버를 잠시 전송 대상에서 뺍니다. 두 조치가 각각 언제 작동하는지 살펴봅니다.

이 강의를 마치면:

- 동시 요청 10개 중 몇 개가 `UO`(overflow)로 거절되는지 세고, 어느 한도에 걸렸는지 통계로 구분합니다.
- 두 endpoint 중 하나가 계속 503을 내면 제외되는 과정을 `/clusters`의 `failed_outlier_check`로 확인합니다.
- `max_ejection_percent` 때문에 **모든 서버가 아파도 다 빼지 않는다**는 것을 직접 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Circuit breaker | 매장 입장 인원 제한 | 서버 그룹에 동시에 보낼 요청과 연결, 대기, 재시도 수를 제한하는 기능 |
| max_connections | 계산대 수 | 대상 서버 그룹에 동시에 열어 둘 수 있는 연결 수의 상한 |
| max_pending_requests | 대기 줄 길이 | 연결을 배정받기 위해 대기할 수 있는 요청 수의 상한 |
| max_requests | 동시에 처리 중인 주문 수 | 진행 중 요청 최대 수 (주로 HTTP/2) |
| max_retries | 동시 재시도 수 | 진행 중인 retry 최대 수. 호출 증폭 방지 |
| UO | 입장 거절 표시 | overflow로 Envoy가 바로 503 |
| Outlier detection | 실수 잦은 직원 잠깐 빼기 | 연속 5xx 등으로 특정 endpoint를 일정 시간 분배에서 제외 |
| ejection | 조퇴 | 제외. `base_ejection_time × 제외 횟수` 동안 |
| max_ejection_percent | 최소 근무 인원 | 전체 중 이 비율 넘게는 빼지 않음 |

## 2. 구조

**그림 4-1. 논리 구조: circuit breaker와 outlier detection이 놓이는 곳**

```mermaid
flowchart LR
    C["client"] --> E["Envoy"]
    E -->|/limited/*| CB{"app_limited<br/>circuit breaker<br/>conn 1 · pending 1 · rq 1"}
    CB -->|자리 있음| V1a["v1 :18081"]
    CB -->|가득 참| UO["즉시 503 UO"]
    E -->|그 외| OD["app_pool<br/>outlier detection<br/>연속 5xx 3번 → 30초 제외<br/>최대 50%"]
    OD --> V1b["v1 :18081"]
    OD --> V2["v2 :18082"]
```

**그림 4-2. 물리 구조: 클러스터별 연결 풀과 backend**

```mermaid
flowchart TB
    LOAD["부하 도구<br/>동시 요청 여러 개"]
    subgraph HOST["LAB 호스트"]
        subgraph CT["컨테이너 envoy-lab"]
            ENV["envoy listener :10000"]
            P1["연결 풀 app_limited<br/>conn 1 · pending 1"]
            P2["연결 풀 app_pool<br/>호스트별 상태"]
        end
        V1["backend.py v1 :18081"]
        V2["backend.py v2 :18082<br/>/fail 이면 503"]
    end
    LOAD -->|"HTTP"| ENV
    ENV -->|"/limited/*"| P1
    ENV -->|"그 외"| P2
    P1 -->|"HTTP"| V1
    P2 -->|"HTTP"| V1
    P2 -->|"HTTP (5xx 3번이면 30초 제외)"| V2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class ENV,P1,P2,V1,V2 proc
    class LOAD ext
```

| 구분 | Circuit breaker | Outlier detection |
| --- | --- | --- |
| 보는 것 | 지금 동시에 몇 개 진행 중인가 | 각 endpoint가 최근에 몇 번 실패했나 |
| 단위 | cluster 전체 (priority별) | endpoint 하나하나 |
| 결과 | 넘친 요청을 즉시 503 `UO` | 해당 endpoint를 잠시 분배 대상에서 제외 |
| 목적 | Envoy·backend가 함께 무너지지 않게 | 고장 난 서버로 계속 보내지 않게 |
| 통계 | `upstream_rq_pending_overflow`, `upstream_cx_overflow` | `outlier_detection.ejections_*` |

```yaml
# 04-protection.yaml
- name: app_limited
  circuit_breakers:
    thresholds:
    - { priority: DEFAULT, max_connections: 1, max_pending_requests: 1, max_requests: 1, max_retries: 1 }
- name: app_pool
  lb_policy: ROUND_ROBIN
  outlier_detection:
    consecutive_5xx: 3
    interval: 1s
    base_ejection_time: 30s
    max_ejection_percent: 50
```

## 3. 동작 흐름

**그림 4-3. 동작 흐름: outlier detection이 v2를 빼는 과정**

```mermaid
sequenceDiagram
    autonumber
    participant C as client
    participant E as Envoy
    participant V1 as v1
    participant V2 as v2 (아픔)
    C->>E: 요청 1
    E->>V2: (round robin)
    V2-->>E: 503
    C->>E: 요청 2~5
    E->>V1: 200
    E->>V2: 503 (연속 2, 3번째)
    Note over E: v2 연속 5xx 3번 → 제외(30초)
    C->>E: 요청 6~
    E->>V1: 모두 v1로
    Note over E: 30초 후 v2 복귀 시도<br/>또 실패하면 60초, 90초... 늘어남
```

- 제외는 영구가 아닙니다. 시간이 지나면 돌아오고, 또 실패하면 더 오래 빠집니다.
- 제외 전 3번의 503은 client에게 그대로 전달됩니다. 그 몇 번을 줄이고 싶으면 E-03의 retry(`previous_hosts`)와 함께 씁니다.

## 4. 기능 한눈에

| 기능 | 설정 |
| --- | --- |
| 동시 연결·대기·요청·재시도 상한 | `circuit_breakers.thresholds[]` |
| 재시도 총량을 비율로 | `thresholds[].retry_budget` |
| 연속 5xx·gateway 오류 제외 | `consecutive_5xx`, `consecutive_gateway_failure` |
| 성공률이 평균보다 낮은 endpoint 제외 | `success_rate_*` |
| 제외 시간·최대 비율 | `base_ejection_time`, `max_ejection_time`, `max_ejection_percent` |
| 주기적 상태 검사 | cluster `health_checks` (HTTP·TCP·gRPC) |
| 건강한 endpoint가 너무 적을 때 | panic threshold(기본 50%): 전부에 골고루 보냄 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　동시 요청 한도 → 처리·대기·거절 건수

1. **Skydive에 요청** “이 실습에서 ‘동시 요청 한도’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. circuit breaker — 동시 10개 중 몇 개가 들어가나’입니다.
3. **결과 확인** **처리·대기·거절 건수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 503 UO가 많이 나는데 backend CPU는 한가합니다. 무엇을 의심하나요?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
cd ~/netlab && source env.sh && backends_up
envoy_check 04-protection.yaml && envoy_up 04-protection.yaml
```

### LAB 4-1. circuit breaker — 동시 10개 중 몇 개가 들어가나

```bash
seq 10 | xargs -P 10 -I{} curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: shop.local' localhost:10000/limited/delay/1000 | sort | uniq -c
stat 'cluster.app_limited.(upstream_rq_pending_overflow|upstream_cx_overflow|upstream_rq_total)$'
access_log 20 | grep -m1 'flags=UO'
```

예상 출력:

<!-- lab: expect -->
```text
200
503
cluster.app_limited.upstream_cx_overflow:
cluster.app_limited.upstream_rq_pending_overflow:
cluster.app_limited.upstream_rq_total:
shop.local /delay/1000 code=503 flags=UO details=upstream_reset_before_response_started{overflow}
```

- 1개는 연결을 차지하고, 1개는 대기 줄에서 기다렸다 처리(합계 200 두 개). 나머지 8개는 `ms=0`, 즉 **기다리지 않고 바로** 거절됐습니다.
- `upstream_rq_total: 2`: backend는 2건만 받았습니다. 넘친 요청은 backend를 괴롭히지 않습니다.
- 넘친 8개가 `upstream_cx_overflow`(연결 한도)와 `upstream_rq_pending_overflow`(대기 줄 한도) 중 어디에 세지는지는 동시 도착 타이밍에 따라 달라집니다. 실측에서는 3:0, 3:5, 1:8이 모두 나왔고, 대기 줄에서 넘친 요청은 access log의 `upstream=`이 `-`로 찍힙니다. 200이 2개(타이밍에 따라 1개), 나머지는 503이면 정상입니다. 실측에서 첫 요청이 연결을 잡기 전에 나머지가 도착해 `1 200 / 9 503`, `upstream_rq_total: 1`이 나온 적도 있습니다.

### LAB 4-2. outlier detection — 아픈 서버 빼기

```bash
for i in $(seq 10); do curl -s -H 'Host: shop.local' localhost:10000/version | jq -r .version; done | sort | uniq -c
curl -s localhost:18082/admin/sick          # v2를 아프게 (이후 모든 요청 503)
for i in $(seq 20); do curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: shop.local' localhost:10000/version; done | sort | uniq -c
curl -s localhost:9901/clusters | grep -E 'app_pool::.*health_flags'
stat 'cluster.app_pool.outlier_detection.(ejections_active|ejections_enforced_total|ejections_consecutive_5xx)$'
for i in $(seq 10); do curl -s -H 'Host: shop.local' localhost:10000/version | jq -r .version; done | sort | uniq -c
```

예상 출력:

<!-- lab: expect -->
```text
v1
v2
{"version": "v2", "sick": true}
     17 200
      3 503
app_pool::127.0.0.1:18081::health_flags::healthy
app_pool::127.0.0.1:18082::health_flags::/failed_outlier_check
cluster.app_pool.outlier_detection.ejections_active: 1
cluster.app_pool.outlier_detection.ejections_consecutive_5xx: 1
cluster.app_pool.outlier_detection.ejections_enforced_total: 1
     10 v1
```

- 처음엔 round robin으로 v1·v2에 반씩(실측 5:5) 나뉩니다. Envoy worker 스레드마다 round robin 순서를 따로 가지므로 CPU가 많은 머신에서는 6:4처럼 조금 어긋날 수 있습니다.
- v2가 아파진 뒤 **503 3번**(연속 5xx 3)이 client에게 보였고, 그다음부터 v2가 빠져 모두 v1.
- `health_flags::/failed_outlier_check`가 "outlier로 제외됨" 표시입니다. health check를 따로 안 켜도 실제 응답만으로 판단했습니다.

### LAB 4-3. 사건 — 둘 다 아프면

```bash
curl -s localhost:18081/admin/sick
for i in $(seq 10); do curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: shop.local' localhost:10000/version; done | sort | uniq -c
curl -s localhost:9901/clusters | grep -E 'app_pool::.*health_flags'
```

예상 출력:

<!-- lab: expect -->
```text
{"version": "v1", "sick": true}
     10 503
app_pool::127.0.0.1:18081::health_flags::healthy
app_pool::127.0.0.1:18082::health_flags::/failed_outlier_check
```

v1도 계속 503인데 제외되지 않았습니다. `max_ejection_percent: 50`이라 2대 중 1대까지만 뺄 수 있기 때문입니다. **전부 빼면 갈 곳이 아예 없어지니** 일부러 남겨 둡니다. 이때는 Envoy가 아니라 backend 자체를 고쳐야 합니다.

### LAB 4-4. 회복

```bash
curl -s localhost:18081/admin/heal; curl -s localhost:18082/admin/heal
sleep 31
for i in $(seq 10); do curl -s -H 'Host: shop.local' localhost:10000/version | jq -r .version; done | sort | uniq -c
```

예상: 30초(`base_ejection_time`)가 지나면 v2가 돌아와 다시 5:5 근처로 나뉩니다. 30초 전에는 계속 v1만 나옵니다.

### 정리

```bash
envoy_down
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 기본 한도가 1,024 | 아주 큰 트래픽에선 정상 요청도 `UO` | 실제 동시성 측정 후 조정, `remaining_*` gauge 확인 |
| 한도는 Envoy 인스턴스마다 따로 | Envoy 10대면 backend가 받는 총량은 10배 | backend 용량 ÷ Envoy 수로 계산 |
| 제외 전 실패는 client에 보임 | 연속 N번의 오류가 사용자에게 감 | retry + `previous_hosts`와 함께 |
| `max_ejection_percent` | 전부 아파도 일부는 계속 받음 | 경보는 outlier가 아니라 오류율로 |
| endpoint가 1~2대뿐 | panic threshold(50%) 아래면 제외를 무시하고 전부에 보냄 | 최소 3대 이상, panic 통계 확인 |
| outlier는 응답이 와야 판단 | 트래픽이 없으면 고장을 모름 | active `health_checks` 병행 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 503 `UO`, `ms=0` | `upstream_rq_pending_overflow`·`upstream_cx_overflow`·`upstream_rq_retry_overflow` 중 무엇이 늘었나 |
| 고장 난 endpoint로 계속 감 | outlier 설정 유무, `consecutive_5xx` 값, `max_ejection_percent` |
| 제외됐다가 금방 다시 실패 | 제외 시간이 너무 짧음, backend가 복구되지 않음 |
| 전부 healthy인데 실패 | health check 미설정. `cx_connect_fail`, response flag |
| 트래픽이 한 대로 쏠림 | 다른 endpoint가 제외됐는지 `/clusters` health_flags |

## 확인 문제

1. 503 `UO`가 많이 나는데 backend CPU는 한가합니다. 무엇을 의심하나요?
2. endpoint 4대에 `max_ejection_percent: 50`이면 최대 몇 대까지 빠지나요?
3. "circuit breaker가 아픈 서버를 빼 줬다"는 말이 정확하지 않은 이유는?

<details><summary>답 보기</summary>

1. Envoy의 circuit breaker 한도가 실제 동시성보다 낮습니다. `upstream_*_overflow` 통계로 어느 한도인지 보고 조정합니다.
2. 2대입니다.
3. 서버를 빼는 것은 outlier detection입니다. circuit breaker는 cluster 전체의 동시 요청 수를 제한할 뿐 특정 서버를 구분하지 않습니다.

</details>

---

[← E-03 timeout·retry](03-timeout-retry.md) · [학습 순서](../../learning-path.md) · [다음: E-05 TLS·동적 설정 →](05-tls-xds.md)
