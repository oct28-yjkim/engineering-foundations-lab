# 08. 장기 보관·HA — Prometheus 두 대와 Thanos

[← 07 Grafana·Alertmanager](07-grafana-alertmanager.md) · [코스 개요](../README.md) · [다음: 09 Zabbix와 대안 비교 →](09-zabbix-alternatives.md)

[Thanos 구성 요소](https://thanos.io/tip/thanos/quick-tutorial.md/) · [Thanos Query 중복 제거](https://thanos.io/tip/components/query.md/#deduplication) · [Thanos Compactor·다운샘플링](https://thanos.io/tip/components/compact.md/) · [Grafana Mimir](https://grafana.com/docs/mimir/latest/) · [Prometheus 저장소 용량 계산](https://prometheus.io/docs/prometheus/latest/storage/#operational-aspects)

Prometheus 두 대가 같은 서버를 관찰하면 한 대가 멈춰도 수집이 이어집니다. Thanos로 두 기록을 중복 없이 조회하고 오래 보관할 데이터는 객체 저장소로 옮깁니다.

이 강의를 마치면:

- HA 쌍의 원리(두 대가 똑같이 수집, `replica` 라벨로 구분)와 알림·쿼리에서 중복을 없애는 방법을 설명합니다.
- Thanos Sidecar·Store·Query·Compactor가 각각 무엇을 하는지 실제 블록 목록으로 확인합니다.
- Prometheus 한 대를 꺼도 Thanos 쿼리와 알림이 계속되는 것, 다시 켰을 때 생긴 구멍이 메워지는 것을 봅니다.
- 수집량(초당 샘플)에서 디스크 용량을 계산하고, Thanos와 Mimir 중 선택 기준을 정리합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| HA 쌍 | 기록원 두 명 | 서로 독립적으로 같은 대상을 같은 간격으로 관찰하는 Prometheus 두 대 |
| external_labels | 기록원 이름표 | 그 Prometheus가 내보내는 모든 데이터에 붙는 라벨. LAB: `dc=dc1`, `replica=a|b` |
| 블록 | 묶은 장부 | 시간 구간별 측정값과 인덱스를 모아 둔 파일 묶음. 기본 2시간, 실습에서는 5분 단위로 만듭니다. |
| 객체 저장소 | 문서 보관 창고 | S3 호환 저장소. 온프레미스는 Ceph RGW, SeaweedFS, 상용 스토리지 어플라이언스 등 |
| Sidecar | 운반원 | Prometheus 옆에서 새 블록을 객체 저장소에 올리고, 최근 데이터 쿼리를 대신 받음 |
| Store Gateway | 창고 사서 | 객체 저장소의 오래된 블록을 쿼리에 응답 |
| Query | 안내 데스크 | 여러 Sidecar·Store에 동시에 묻고 결과를 합침. `replica` 라벨로 중복 제거 |
| Compactor | 장부 정리원 | 작은 블록을 큰 블록으로 합치고, 5분·1시간 해상도로 다운샘플링, 보관 기간 지난 블록 삭제 |
| 다운샘플링 | 요약본 | 1년치 그래프를 원본 15초 해상도로 그리면 느리므로 5분·1시간 요약을 미리 만듦 |

## 2. 구조

**물리 구조: 해당 없음** — 이 강의의 구성 요소는 모두 [00 강의 그림 0-1](00-overview.md)의 LAB 호스트 컨테이너로 실행됩니다.

**그림 8-1. 논리 구조: Prometheus 두 대와 Thanos**

```mermaid
flowchart LR
    T["수집 대상 (서버·스위치·BMC...)"]
    subgraph HA["HA 쌍 (같은 설정)"]
        PA["prom-a<br/>replica=a"] --- SA["sidecar-a"]
        PB["prom-b<br/>replica=b"] --- SB["sidecar-b"]
    end
    T --> PA & PB
    SA & SB -- "새 블록 업로드(5분마다)" --> OS[("객체 저장소<br/>(LAB: 파일시스템 볼륨)")]
    ST["thanos-store"] --> OS
    CP["thanos-compactor<br/>합치기 · 다운샘플링 · 보관 기간"] --> OS
    Q["thanos-query :10902<br/>--query.replica-label=replica"]
    Q -- "최근 데이터 (gRPC StoreAPI)" --> SA & SB
    Q -- "오래된 데이터" --> ST
    G["Grafana 기본 데이터 소스"] --> Q
    PA & PB -- "알림 (replica 라벨 제거)" --> AM["Alertmanager ×2"]
```

| 구성 | LAB |
| --- | --- |
| Prometheus 2대 | [compose.yaml](../labs/compose.yaml) `prom-a`·`prom-b`, 같은 [prometheus.yml](../labs/configs/prometheus/prometheus.yml), `replica: ${PROM_REPLICA}` |
| 블록 주기 | `--storage.tsdb.min/max-block-duration=5m`(학습용. 운영 기본 2h를 바꾸지 말 것) |
| Thanos v0.42.5 | sidecar ×2, store, query, compactor. 객체 저장소 설정 [objstore.yml](../labs/configs/thanos/objstore.yml)(`FILESYSTEM`) |

## 3. 동작 흐름 — "지난 1시간 db-01 up" 쿼리

**그림 8-2. 동작 흐름: 지난 1시간 db-01 up 쿼리**

```mermaid
sequenceDiagram
    autonumber
    participant G as Grafana
    participant Q as Thanos Query
    participant SA as sidecar-a (prom-a)
    participant SB as sidecar-b (prom-b)
    participant S as store (객체 저장소)
    G->>Q: up{instance="db-01"} 최근 1시간
    par 동시에
        Q->>SA: Series(시간 범위)
        Q->>SB: Series(시간 범위)
        Q->>S: Series(시간 범위)
    end
    SA-->>Q: replica=a 시계열 (prom-a 로컬)
    SB-->>Q: replica=b 시계열
    S-->>Q: replica=a·b 업로드된 블록
    Q->>Q: replica 라벨을 빼고 같은 시계열끼리 합침 (한쪽에 구멍이 있으면 다른 쪽 값 사용)
    Q-->>G: 시계열 1개
```

## 4. 기능 한눈에

| 하고 싶은 것 | 방법 |
| --- | --- |
| 수집 서버 HA | 같은 설정의 Prometheus 2대 + 서로 다른 `replica` 라벨 |
| 알림 중복 방지 | `alert_relabel_configs`로 `replica` 제거 → Alertmanager가 같은 알림으로 인식 |
| 쿼리 중복 제거 | Thanos Query `--query.replica-label=replica` (API에서 `dedup=false`로 끌 수 있음) |
| 장기 보관 | Sidecar가 블록을 객체 저장소로, Store가 응답 |
| 보관 기간·해상도 | Compactor `--retention.resolution-raw=30d --retention.resolution-5m=180d --retention.resolution-1h=2y` |
| 여러 데이터센터 통합 | 각 DC에 Prometheus+Sidecar, 중앙 Query가 모두에 쿼리(`dc` 라벨로 구분) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　복제 수와 보관 설정 → 조회한 표본의 중복과 공백

1. **Skydive에 요청** “이 실습에서 ‘복제 수와 보관 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 8-1. 두 대가 같은 것을 수집한다’입니다.
3. **결과 확인** **조회한 표본의 중복과 공백**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 두 Prometheus의 external&#95;labels를 똑같이 두면 Thanos와 Alertmanager에서 무슨 일이 생기는가?

실행기 계획 · 실행 후 직접 확인 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 8-1. 두 대가 같은 것을 수집한다

```bash
pq 'count(up)' 9090
pq 'count(up)' 9091
tq 'count(up)'
curl -s --noproxy '*' --get localhost:10902/api/v1/query --data-urlencode 'query=count(up)' --data-urlencode 'dedup=false' | jq -r '"dedup=false: \(.data.result[0].value[1])"'
tq 'count by (replica) (up)'
```

```text
  =>  43
  =>  43
  =>  43
dedup=false: 86
  =>  43
```

prom-a와 prom-b가 각각 같은 수의 대상을 수집합니다. Thanos Query는 기본으로 `replica` 라벨을 빼고 합쳐 같은 수를 보여 주고, `dedup=false`면 두 배가 됩니다. 마지막 줄은 결과에 `replica` 라벨이 사라졌음을 보여 줍니다.

### LAB 8-2. 블록이 객체 저장소로 올라간다

```bash
curl -s --noproxy '*' localhost:10902/api/v1/stores | jq -r '.data | to_entries[] | .key as $t | .value[] | "\($t)\t\(.name)\tmin=\(.minTime / 1000 | strftime("%H:%M"))\tlabels=\(.labelSets | map(to_entries | map("\(.key)=\(.value)") | join(",")) | join(" "))"' | _cols
dc exec -T thanos-store thanos tools bucket inspect --objstore.config-file=/etc/thanos/objstore.yml 2>/dev/null | cut -d'|' -f3,4,7,8,11,12 | head -8
dc exec -T thanos-store sh -c 'ls /objstore | wc -l; du -sh /objstore'
```

```text
sidecar  sidecar-a:10901     min=07:23  labels=dc=dc1,replica=a
sidecar  sidecar-b:10901     min=07:23  labels=dc=dc1,replica=b
store    thanos-store:10901  min=07:23  labels=dc=dc1,replica=a dc=dc1,replica=b
         FROM         |        UNTIL         | #SERIES | #SAMPLES | COMP-FAILED |      LABELS      
----------------------|----------------------|---------|----------|-------------|------------------
 2026-12-06T07:23:52Z | 2026-12-06T07:25:00Z | 14,652  | 59,048   | false       | dc=dc1,replica=b 
 2026-12-06T07:23:55Z | 2026-12-06T07:25:00Z | 15,191  | 58,953   | false       | dc=dc1,replica=a 
 2026-12-06T07:25:00Z | 2026-12-06T07:30:00Z | 17,081  | 304,014  | false       | dc=dc1,replica=a 
 2026-12-06T07:25:00Z | 2026-12-06T07:30:00Z | 16,943  | 300,016  | false       | dc=dc1,replica=b 
 2026-12-06T07:30:00Z | 2026-12-06T07:35:00Z | 17,298  | 314,914  | false       | dc=dc1,replica=a 
 2026-12-06T07:30:00Z | 2026-12-06T07:35:00Z | 17,160  | 312,690  | false       | dc=dc1,replica=b 
24
56.1M	/objstore
```

Sidecar는 prom-a·prom-b가 블록을 만들 때마다(LAB 5분) 올립니다. 블록마다 `replica=a` 또는 `b` 라벨이 있어, 장기 데이터도 쿼리 때 중복 제거됩니다.

### LAB 8-3. Prometheus 한 대가 죽으면

```bash
dc stop prom-a 2>&1 | tail -1
sleep 20
curl -s --noproxy '*' -o /dev/null -w 'prom-a 직접 질의: HTTP %{http_code}\n' localhost:9090/api/v1/query?query=up
tq 'count(up)'
pq 'count(ALERTS{alertstate="firing"})' 9091
sleep 100
dc start prom-a 2>&1 | tail -1
sleep 40
```

```text
 Container onprem-lab-prom-a-1 Stopped 
prom-a 직접 질의: HTTP 000
  =>  43
  =>  1
 Container onprem-lab-prom-a-1 Started
```

Grafana가 보는 Thanos는 prom-b 데이터로 계속 답하고, 알림 평가도 prom-b가 계속합니다(Watchdog이 그 증거). 이제 prom-a에 생긴 2분짜리 구멍을 봅니다. 지난 5분 동안 db-01 `up` 샘플 수를 세면 15초 간격이므로 20개가 정상입니다.

```bash
pq 'count_over_time(up{job="node", instance="db-01"}[5m])' 9090
pq 'count_over_time(up{job="node", instance="db-01"}[5m])' 9091
tq 'count_over_time(up{job="node", instance="db-01"}[5m])'
```

```text
instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  11
instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  20
instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  21
```

prom-a는 멈춘 동안의 샘플이 없고, prom-b는 온전합니다. Thanos의 중복 제거는 시계열 단위로 한쪽을 고르는데 한쪽에 빈 구간이 있으면 다른 쪽 값으로 채웁니다(penalty 알고리즘). 그래서 사용자는 구멍을 보지 않습니다. 수치가 정확히 20이 아닌 것은 두 복제본의 수집 시각이 몇 초씩 어긋나 있어서입니다.

### LAB 8-4. 용량 계산 — 얼마나 저장해야 하나

```bash
pq 'sum(rate(prometheus_tsdb_head_samples_appended_total[5m]))' 9091
pq 'prometheus_tsdb_head_series' 9091
pq 'prometheus_tsdb_compaction_chunk_size_bytes_sum / prometheus_tsdb_compaction_chunk_samples_sum' 9091
```

```text
  =>  1171.459649122807
instance=localhost:9090 job=prometheus  =>  18627
instance=localhost:9090 job=prometheus  =>  1.8217940254372003
```

Prometheus 문서의 공식은 `필요 디스크 ≈ 보관 초 × 초당 샘플 × 샘플당 바이트`입니다(샘플당 1~2바이트).

```bash
SPS=$(pq 'sum(rate(prometheus_tsdb_head_samples_appended_total[5m]))' 9091 | awk '{print $NF}')
BPS=$(pq 'prometheus_tsdb_compaction_chunk_size_bytes_sum / prometheus_tsdb_compaction_chunk_samples_sum' 9091 | awk '{print $NF}')
awk -v s="$SPS" -v b="$BPS" 'BEGIN {
  printf "초당 %.0f 샘플 × %.2f 바이트\n", s, b
  printf "  하루      %.1f MB\n", s*b*86400/1e6
  printf "  15일 보관 %.1f MB (Prometheus 로컬, 대략 x1.2 여유)\n", s*b*86400*15/1e6*1.2
  printf "  1년 원본  %.1f GB (객체 저장소, 다운샘플링 전, 복제본 2개면 x2)\n", s*b*86400*365/1e9
}'
```

```text
초당 1171 샘플 × 1.82 바이트
  하루      184.4 MB
  15일 보관 3319.0 MB (Prometheus 로컬, 대략 x1.2 여유)
  1년 원본  67.3 GB (객체 저장소, 다운샘플링 전, 복제본 2개면 x2)
```

LAB(서버 4대·스위치 2대)은 작지만 같은 계산이 서버 1,000대에도 그대로 적용됩니다. node_exporter 한 대가 약 1,000~2,000 시계열을 내므로, 1,000대 × 1,500 시계열 ÷ 15초 = 초당 10만 샘플 → 하루 약 15~20GB(로컬)입니다.

### LAB 8-5. Compactor — 합치기·다운샘플링·보관 기간

```bash
dc logs thanos-compactor 2>&1 | grep -E 'msg="(start sync|successfully synchronized|compaction|downsampl)' | tail -3 | sed 's/^.*msg=/msg=/' | cut -c1-120
dc exec -T thanos-compactor thanos tools bucket ls --objstore.config-file=/etc/thanos/objstore.yml -o wide 2>/dev/null | head -4 | cut -c1-140
```

```text
msg="downsampling iterations done"
msg="successfully synchronized block metadata" duration=1.290455ms duration_ms=1 cached=25 returned=14 partial=0
msg="successfully synchronized block metadata" duration=573.471µs duration_ms=0 cached=25 returned=25 partial=0
01M9549JM2VRE9P5KA4T5N8VH5 -- 2026-12-06T07:25:00Z - 2026-12-06T07:30:00Z Diff: 5m0s, Compaction: 1, Downsample: 0, Source: sidecar
01M955E5168CX2ZE69GK8QQNBX -- 2026-12-06T07:45:00Z - 2026-12-06T07:50:00Z Diff: 5m0s, Compaction: 1, Downsample: 0, Source: sidecar
01M956VXW7Q1JRF092DPJRQ8NE -- 2026-12-06T08:10:00Z - 2026-12-06T08:15:00Z Diff: 5m0s, Compaction: 1, Downsample: 0, Source: sidecar
01M95752V7ZTTYHCDRKK96AEZY -- 2026-12-06T08:15:00Z - 2026-12-06T08:20:00Z Diff: 5m0s, Compaction: 1, Downsample: 0, Source: sidecar
```

Compactor는 업로드 후 일정 시간(`--consistency-delay`, 기본 30분)이 지난 블록만 다루고, 5분 블록 여러 개를 2시간·8시간·2일·14일 블록으로 합칩니다. 원본이 40시간 이상 쌓이면 5분 해상도, 10일 이상이면 1시간 해상도 요약을 만듭니다. LAB에서는 이 단계까지 기다리지 않으므로 로그로 동작만 확인합니다. Compactor는 **한 버킷에 반드시 한 대만** 실행합니다.

## 6. Thanos와 Mimir, 그리고 다른 선택지

| 기준 | Thanos (이 LAB) | Grafana Mimir | VictoriaMetrics |
| --- | --- | --- | --- |
| 데이터 흐름 | Prometheus가 로컬에 쓰고 Sidecar가 블록 업로드(또는 Receive로 remote_write) | Prometheus·Alloy가 remote_write로 밀어 넣음 | remote_write 또는 자체 vmagent |
| 기존 Prometheus | 그대로 둠(옆에 Sidecar) | 수집기 역할만 남음(Agent 모드 가능) | 수집기 역할만 남음 |
| HA 중복 제거 | 쿼리 시(Query) | 수집 시(distributor HA tracker, Consul/etcd 필요) | 수집 시 `-dedup.minScrapeInterval` |
| 멀티 테넌시 | 약함(라벨로 구분) | 강함(테넌트별 한도) | 엔터프라이즈 기능 |
| 운영 규모 | 구성 요소 5종, 단순 | 마이크로서비스 다수(단일 바이너리 모드도 있음) | 단일 바이너리 쉬움, 클러스터 버전 별도 |
| 어울리는 곳 | 이미 Prometheus가 여러 곳에 있고 손대고 싶지 않을 때 | 중앙 지표 플랫폼, 많은 팀·테넌트 | 자원 효율 우선, 단순 운영 |

## 7. 제약사항

| 제약 | 내용 |
| --- | --- |
| HA 쌍은 데이터가 완전히 같지 않음 | 수집 시각이 달라 값이 미세하게 다름. 알림은 양쪽이 독립 평가하므로 발화 시점이 몇 초 다를 수 있음 |
| 객체 저장소가 새 의존성 | 저장소 장애 시 업로드 지연(Prometheus 로컬 보관 기간 안에서는 유실 없음). 저장소 자체 HA·용량 관리 필요 |
| Sidecar 업로드 | Prometheus 로컬 블록 압축(compaction)을 꺼야 함(min=max block duration) |
| 쿼리 비용 | 1년 범위 쿼리는 Store Gateway 메모리·디스크 캐시를 많이 씀 → 다운샘플링 데이터 사용(`max_source_resolution`) |
| LAB | 5분 블록과 파일시스템 객체 저장소는 학습용. 운영은 2시간 블록 + S3 호환 저장소 |

## 8. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| Grafana에 값이 두 줄씩 | 데이터 소스가 Prometheus 직접인가, Query의 `replica-label` | Thanos Query를 기본 데이터 소스로, 라벨 이름 일치 |
| 오래된 데이터가 안 보임 | `/api/v1/stores`의 store minTime | Store `--sync-block-duration`, 버킷 권한 |
| `thanos_objstore_bucket_operation_failures_total` 증가 | Sidecar 로그 | 저장소 주소·인증·용량 |
| Compactor `halted` | `thanos_compact_halted` = 1 | 겹치는 블록(복제본 라벨 누락 등) 원인 해결 후 재시작 |

## 9. 확인 문제

1. 두 Prometheus의 `external_labels`를 똑같이 두면 Thanos와 Alertmanager에서 무슨 일이 생기는가?
2. 객체 저장소가 3시간 동안 다운됐다. 데이터 유실이 생기는 조건은?
3. 서버 2,000대, 서버당 1,500 시계열, 15초 수집, 1년 원본 보관에 필요한 객체 저장소 용량을 어림해 보세요(샘플당 1.5바이트, 복제본 2개).

## 참고 자료

- [Thanos Sidecar](https://thanos.io/tip/components/sidecar.md/) · [Thanos Store](https://thanos.io/tip/components/store.md/) · [Thanos 객체 저장소 설정](https://thanos.io/tip/thanos/storage.md/)
- [Prometheus 원격 저장소 연동 목록](https://prometheus.io/docs/operating/integrations/#remote-endpoints-and-storage)
- [Grafana Mimir HA 중복 제거](https://grafana.com/docs/mimir/latest/configure/configure-high-availability-deduplication/) · [VictoriaMetrics](https://docs.victoriametrics.com/)
- [Ceph Object Gateway(RGW)](https://docs.ceph.com/en/tentacle/radosgw/)로 S3 호환 객체 저장소를 제공할 수 있습니다. [Ceph 07강](../../../distributed-storage/ceph/lessons/07-rgw.md)에서 버킷과 키를 살펴보고 [OpenStack 코스](../../../provisioning/openstack/README.md)의 블록 저장 방식과 비교해 보세요.
