# 10. 장애 훈련 — 알림에서 원인까지, 시간을 재며

[← 09 Zabbix와 대안](09-zabbix-alternatives.md) · [코스 개요](../README.md)

[Google SRE — 비상 대응](https://sre.google/sre-book/emergency-response/) · [Google SRE — 사후 분석 문화](https://sre.google/sre-book/postmortem-culture/) · [Google SRE 워크북 — 사고 대응](https://sre.google/workbook/incident-response/) · [AWS Well-Architected — 게임 데이](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/rel_testing_resiliency_game_days_resiliency.html) · [Prometheus 알림 모범 사례](https://prometheus.io/docs/practices/alerting/)

장애가 시작된 시각, 알림이 도착한 시각, 정상 복구를 확인한 시각을 기록합니다. 실습 환경에서 네 가지 장애를 재현하고 지표와 로그, 요청 기록을 따라가며 어느 단계에서 시간이 걸렸는지 확인합니다.

이 강의를 마치면:

- 감지(TTD)·확인·완화·복구(TTR)로 장애 대응 시간을 나누어 재고, 어디서 시간이 새는지 말할 수 있습니다.
- "사용자 신고 → 지표 → 트레이스 → 로그"와 "장비 알림 → 영향 범위 → 원인 장비" 두 가지 추적 경로를 손에 익힙니다.
- 감지 시간이 `scrape_interval` + 기록 규칙 창 + `for` + `group_wait`의 합이라는 것을 실측으로 확인합니다.
- 모니터링 자체가 고장 난 경우(로그 수집기 정지)를 잡는 장치를 시험합니다.
- 런북과 사후 분석(포스트모템) 양식을 이 LAB 결과로 채워 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 장애 훈련(game day) | 소방 훈련 | 실습 환경에서 장애를 재현하고 알림부터 복구까지 대응 과정을 점검하는 연습 |
| TTD(time to detect) | 화재 감지기가 울리기까지 | 장애가 시작된 때부터 알림이 도착할 때까지 걸린 시간 |
| TTR(time to resolve) | 불을 끄기까지 | 장애가 시작된 때부터 서비스가 정상으로 돌아왔음을 확인할 때까지 걸린 시간 |
| 완화(mitigation) | 방화문 닫기 | 원인을 몰라도 피해를 줄이는 조치(트래픽 우회, 재시작, 롤백) |
| 영향 범위(blast radius) | 불이 번진 방 | 장애로 영향받는 서버·서비스·사용자 |
| 런북(runbook) | 소화기 사용법 | 알림마다 "무엇을 보고, 무엇을 할지" 적은 절차서. 알림 annotation에 링크 |
| 인시던트 지휘자(IC) | 현장 지휘관 | 직접 고치지 않고 역할 분배·의사 결정·기록을 맡는 사람 |
| 포스트모템 | 화재 조사 보고서 | 누구 탓이 아니라 "무엇이 왜 일어났고 무엇을 바꿀지" 쓰는 사후 문서 |

## 2. 구조 — 훈련에 쓰는 장치

**물리 구조: 해당 없음** — 이 강의의 구성 요소는 모두 [00 강의 그림 0-1](00-overview.md)의 LAB 호스트 컨테이너로 실행됩니다.

**그림 10-1. 논리 구조: 훈련에 쓰는 장치**

```mermaid
flowchart LR
    subgraph INJ["장애 주입"]
        F1["fault api-01 app slow"]
        F2["fault sw-tor-b crc 4 300"]
        F3["fault db-01 disk-fill"]
        F4["dc stop alloy"]
    end
    subgraph OBS["관측"]
        P["Prometheus<br/>규칙 평가"] --> AM["Alertmanager"]
        L["Loki"] -.-> AM
        T["Tempo"]
    end
    INJ --> OBS
    AM --> N["notify<br/>(가짜 Slack·PagerDuty)"]
    W["wait_alert / wait_clear<br/>(감지·해소 시간 측정)"] -. "5초마다 확인" .-> P & AM & N
    C["lab_check<br/>(훈련 전후 기준선)"] -.-> P
```

| 도구 | 하는 일 | 위치 |
| --- | --- | --- |
| `fault <장비> <명령>` | 서버·스위치·BMC에 장애 주입 | [fault.sh](../labs/sim/fault.sh) |
| `lab_check` | 수집 실패 대상·울리는 알림이 없는지 확인(없으면 종료 코드 0) | [env.sh](../labs/env.sh) |
| `wait_alert <알림> [초]` | pending → firing → 알림 도착까지 경과 초 출력 | [env.sh](../labs/env.sh) |
| `wait_clear <알림> [초]` | 알림 해소와 RESOLVED 통보 도착까지 경과 초 출력 | [env.sh](../labs/env.sh) |
| `pq`·`lq`·`trace` | 지표·로그·트레이스 조회 | 01·05·06 강의 |

## 3. 동작 흐름 — 대응 한 번의 시간표

**그림 10-2. 동작 흐름: 대응 한 번의 시간표**

```mermaid
sequenceDiagram
    autonumber
    participant X as 장애
    participant M as 모니터링
    participant O as 당직자
    participant S as 시스템
    X->>M: 증상 발생(지연·오류·카운터 증가)
    Note over M: 수집 주기 15초 + 규칙 창 1~2분 + for 1~2분
    M->>O: 알림 도착 (여기까지 TTD)
    O->>M: 확인: 진짜인가? 영향 범위는? (대시보드·pq)
    O->>M: 추적: 지표 → 트레이스 → 로그 / 장비 → CMDB
    O->>S: 완화: 우회·재시작·롤백
    O->>S: 원인 제거
    S->>M: 지표 정상화
    M->>O: RESOLVED 통보 (여기까지 TTR)
    O->>O: 포스트모템: 무엇을 바꿀까
```

감지 시간은 설정으로 거의 계산됩니다. 예를 들어 `HighLatencyP99`(1분 창 p99 > 0.5초, `for: 1m`)는 대략 "느려진 요청이 1분 창에 충분히 쌓일 때까지 수십 초 + `for` 60초 + 규칙 평가 주기 15초 + `group_wait` 10초"입니다. 아래 LAB에서 실제 숫자를 재고 이 계산과 맞춰 봅니다.

## 4. 훈련 진행법

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　장애 전후의 수집 경로 → 서비스와 관측이 각각 돌아온 시점

1. **Skydive에 요청** “이 실습에서 ‘장애 전후의 수집 경로’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 10-1. 기준선’입니다.
3. **결과 확인** **서비스와 관측이 각각 돌아온 시점**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 훈련 1에서 web과 api가 함께 느릴 때 api부터 본 이유는? 반대 순서로 봤다면 무엇을 오해할 수 있었나?

실행기 계획 · 실행 후 직접 확인 18 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

| 단계 | 할 일 | 이 LAB에서 |
| --- | --- | --- |
| 1. 범위 정하기 | 어떤 장애를, 어디에(운영? 스테이징?), 언제 멈출지(중단 조건) | 가상 데이터센터, 각 훈련 끝에 복구 명령 |
| 2. 기준선 | 훈련 전 모든 것이 정상인지 | `lab_check` |
| 3. 역할 | 주입자(장애를 넣는 사람, 대응자에게 내용 비밀), 대응자, 기록자 | 혼자라면 주입 명령을 보지 않고 동료에게 부탁 |
| 4. 주입·측정 | 장애 시작 시각부터 알림·확인·복구 시각 기록 | `wait_alert`·`wait_clear` |
| 5. 복구 확인 | 알림 해소뿐 아니라 기준선으로 돌아왔는지 | `wait_clear` + `lab_check` |
| 6. 회고 | 놓친 신호, 늦은 알림, 없던 런북 → 개선 항목 | 7절 양식 |

혼자 공부할 때는 각 LAB의 "상황"만 읽고, 명령을 보기 전에 "나라면 무엇부터 볼까"를 먼저 적어 보세요.

## 5. LAB

<!-- lab: skip reason="LAB 기동(러너가 entry.up으로 수행)" -->
```bash
# 준비: 저장소 루트에서 LAB을 띄우고 도우미를 불러옵니다(00 강의). Zabbix 프로필은 필요 없습니다.
source observability/onprem-monitoring/labs/env.sh
lab_up
```

### LAB 10-1. 기준선

```bash
lab_check && echo "기준선 정상: 훈련을 시작해도 됩니다"
```

```text
수집 대상 43개, down 0개, 알림(Watchdog 제외) 0개
기준선 정상: 훈련을 시작해도 됩니다
```

기준선이 깨진 채로 시작하면 훈련 중 알림이 원래 있던 것인지 새로 생긴 것인지 구분할 수 없습니다.

### 훈련 1. "주문 화면이 느려요" — 사용자 신고에서 원인 쿼리까지

**상황:** 고객센터에서 "주문 목록이 몇 초씩 걸린다"는 연락이 왔습니다. 알림은 아직 없습니다.

**먼저 생각해 볼 것:** 느린 곳이 web인가 api인가? 서버 자원 문제인가, 애플리케이션 문제인가?

```bash
fault api-01 app slow                          # 주입자가 넣는 장애(대응자는 모른다고 가정)
wait_alert HighLatencyP99 300                  # 알림이 오기까지
```

```text
app fault = slow
  +30초 pending  HighLatencyP99 (조건 충족, for 대기)
  +90초 firing   HighLatencyP99
  +100초 알림 도착 09:12:32 [chat] FIRING   HighLatencyP99 severity=warning instance=- receiver=chat 묶음=2건
```

1단계 확인 — 어느 서비스가, 얼마나:

```bash
pq 'service:http_latency_seconds:p99_1m'
pq 'service:http_errors:ratio1m'
```

```text
service=shop-api  =>  2.4699999999999998
service=shop-web  =>  2.4699999999999998
service=shop-web  =>  0
```

web과 api가 함께 느리고 오류는 없습니다. web은 api를 부르므로 **더 안쪽(api)**부터 봅니다. 2단계 — api 안에서 어느 구간이 느린가(트레이스에서 만든 span별 지연, 06 강의):

```bash
pq 'topk(3, histogram_quantile(0.99, sum by (service_name, span_name, le) (rate(traces_span_metrics_duration_milliseconds_bucket[2m]))) > 0)'
```

```text
service_name=shop-web span_name=GET api /items  =>  2412.9999999999995
service_name=shop-web span_name=GET /  =>  2412.9999999999995
service_name=shop-api span_name=db.query  =>  2410.8823529411766
```

web 요청 전체(`GET /`)와 api의 `db.query` span의 p99가 거의 같습니다. 지연의 거의 전부가 DB 쿼리 구간이라는 뜻입니다. `> 0`은 요청이 없던 span의 NaN(0으로 나눔)을 걸러 냅니다. 3단계 — DB 서버 자원이 부족한가?

```bash
pq 'instance:node_cpu_utilisation:rate5m{instance="db-01"}'
pq 'node_load1{instance="db-01"}'
pq 'probe_success{instance="db-01:5432"}'
```

```text
instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  0.05826315789473624
instance=db-01 job=node rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  0.18
instance=db-01:5432 job=blackbox_tcp rack=b service=postgres  =>  1
```

DB 서버의 CPU·부하는 낮고 포트도 열려 있습니다. 4단계 — 느린 요청 하나를 골라 트레이스와 로그를 같이 봅니다:

```bash
SLOW=$(curl -s --noproxy '*' -G localhost:3200/api/search --data-urlencode 'q={ resource.service.name = "shop-api" && name = "db.query" && duration > 1s }' \
  --data-urlencode limit=1 --data-urlencode start=$(( $(date +%s) - 300 )) --data-urlencode end=$(date +%s) | jq -r '.traces[0].traceID')
trace "$SLOW"
lq "{source=\"app\"} | trace_id=\"$SLOW\" | json | line_format \"{{.service}} {{.path}} {{.status}} {{.duration_ms}}ms\"" 5m 5
```

```text
  시작     길이    span
    0.0ms  1231.6ms  shop-web@web-02  GET /
    0.0ms  1231.5ms    shop-web@web-02  GET api /items
    1.2ms  1229.6ms      shop-api@api-01  GET /items
    1.4ms  1229.3ms        shop-api@api-01  db.query
09:11:47 web-02  shop-web / 200 1231.7ms
09:11:47 api-01  shop-api /items 200 1229.7ms
```

**판단:** 서버 자원·네트워크는 정상, 특정 쿼리 자체가 느림 → DB 잠금·실행 계획·인덱스를 의심하고 DBA에게 넘깁니다(완화: 해당 기능 캐시·타임아웃 단축). 복구:

```bash
fault api-01 app ok
wait_clear HighLatencyP99 300
```

```text
app fault = ok
  +65초 해소      HighLatencyP99
  +120초 해소 통보 09:14:32 [chat] RESOLVED HighLatencyP99 severity=warning instance=- receiver=chat 묶음=2건
```

### 훈련 2. 업링크 CRC 오류 — 장비 알림에서 영향 범위까지

**상황:** 채팅 채널에 스위치 알림이 하나 왔습니다.

```bash
fault sw-tor-b crc 4 300                       # 업링크 Te1/1/1 입력 오류 초당 300개
wait_alert InterfaceErrors 300
```

```text
ifIndex 4 (Te1/1/1) 입력 오류 초당 300 개
  +25초 pending  InterfaceErrors (조건 충족, for 대기)
  +86초 firing   InterfaceErrors
  +96초 알림 도착 09:16:07 [chat] FIRING   InterfaceErrors severity=warning instance=sw-tor-b receiver=chat 묶음=1건
```

1단계 — 어느 포트, 어떤 포트인가(ifAlias가 연결 대상):

```bash
pq 'rate(ifInErrors{job="snmp"}[2m]) > 0'
```

```text
ifAlias=uplink core-01 Te1/0/2 ifDescr=Te1/1/1 ifIndex=4 ifName=Te1/1/1 instance=sw-tor-b job=snmp rack=b role=switch  =>  257.1428571428571
```

2단계 — 장비 로그에도 같은 시각 기록이 있나(05 강의 syslog):

```bash
lq '{source="syslog", host="sw-tor-b"} |= "CRC"' 5m 3
```

```text
09:14:35 sw-tor-b  %ETH-4-CRC: Interface Te1/1/1, CRC errors increasing
```

3단계 — 영향 범위: 이 스위치 뒤에 무엇이 있나(CMDB)와, 지금 실제로 끊겼나(blackbox):

```bash
vcurl http://cmdb:8000/sd/node | jq -r '.[].labels | select(.__meta_cmdb_switch == "sw-tor-b") | "\(.__meta_cmdb_hostname) \(.__meta_cmdb_role) 포트=\(.__meta_cmdb_switch_port)"'
pq 'probe_success{rack="b", job=~"blackbox_http|blackbox_tcp"}'
```

```text
api-01 api 포트=Gi1/0/1
db-01 db 포트=Gi1/0/2
instance=http://api-01:8080/health job=blackbox_http rack=b service=shop-api  =>  1
instance=db-01:5432 job=blackbox_tcp rack=b service=postgres  =>  1
```

**판단:** 랙 B(api-01, db-01)의 업링크 품질 저하, 아직 단절은 아님. 실제 환경이라면 재전송 때문에 랙 B 서비스 지연이 늘 수 있으므로 케이블·SFP 교체를 계획 작업으로 잡고, 이중화 링크가 있다면 그쪽으로 트래픽을 돌립니다(완화). 복구(SFP 교체 = 오류 카운터 증가 멈춤):

```bash
fault sw-tor-b crc 4 0
wait_clear InterfaceErrors 400
```

```text
ifIndex 4 (Te1/1/1) 입력 오류 초당 0 개
  +126초 해소      InterfaceErrors
  +181초 해소 통보 09:19:07 [chat] RESOLVED InterfaceErrors severity=warning instance=sw-tor-b receiver=chat 묶음=1건
```

### 훈련 3. 디스크가 찬다 — 미리 알기와 늦게 알기

**상황:** 밤사이 DB 서버에 큰 파일이 쌓이기 시작합니다. 디스크(`/data`)는 64MB입니다.

```bash
fault db-01 disk-fill 30                       # 1차: 30MB (약 47%)
wait_alert DataDiskWillFillIn1h 400
```

```text
tmpfs            64M   30M   34M  47% /data
  +50초 pending  DataDiskWillFillIn1h (조건 충족, for 대기)
  +166초 firing   DataDiskWillFillIn1h
  +176초 알림 도착 09:22:07 [chat] FIRING   DataDiskWillFillIn1h severity=warning instance=db-01 receiver=chat 묶음=1건
```

아직 절반이 남았지만 `predict_linear`가 "이 속도면 1시간 안에 가득"이라고 경고했습니다(warning, 채팅). 대응하지 않고 더 찹니다:

```bash
fault db-01 disk-fill 56                       # 2차: 56MB (약 88%)
wait_alert DataDiskAlmostFull 300
pq 'node_filesystem_avail_bytes{instance="db-01", mountpoint="/data"} / node_filesystem_size_bytes{instance="db-01", mountpoint="/data"}'
dc exec -T db-01 du -sh /data/fill.bin
```

```text
tmpfs            64M   56M  8.0M  88% /data
  +20초 pending  DataDiskAlmostFull (조건 충족, for 대기)
  +75초 알림 도착 09:23:22 [pager] FIRING   DataDiskAlmostFull severity=critical instance=db-01 receiver=pager 묶음=1건
device=tmpfs fstype=tmpfs instance=db-01 job=node mountpoint=/data rack=b role=db switch=sw-tor-b switch_port=Gi1/0/2  =>  0.125
56M	/data/fill.bin
```

이번엔 critical이라 호출(pager)로 갔습니다. 첫 경고 때 처리했다면 새벽 호출은 없었습니다 — **추세 알림은 낮에 처리할 기회를 주는 장치**입니다. 복구:

```bash
fault db-01 disk-clear
wait_clear DataDiskAlmostFull 300
```

```text
tmpfs            64M     0   64M   0% /data
  +20초 해소      DataDiskAlmostFull
  +60초 해소 통보 09:24:22 [pager] RESOLVED DataDiskAlmostFull severity=critical instance=db-01 receiver=pager 묶음=1건
```

### 훈련 4. 로그가 조용하다 — 모니터링 자체의 고장

**상황:** 아무 알림도 없습니다. 정말 아무 일이 없는 걸까요, 아니면 보는 눈이 멀었을까요? 로그 수집기(Alloy)를 멈춥니다.

```bash
dc stop alloy 2>&1 | tail -1
wait_alert ScrapeTargetDown 300
lq 'sum(count_over_time({source="app"} [3m]))' 2m      # 최근 3분 앱 로그 줄 수(평소 약 1,200줄)
```

```text
 Container onprem-lab-alloy-1 Stopped 
  +5초 pending  ScrapeTargetDown (조건 충족, for 대기)
  +126초 firing   ScrapeTargetDown
  +136초 알림 도착 09:26:38 [chat] FIRING   ScrapeTargetDown severity=warning instance=alloy:12345 receiver=chat 묶음=1건
  =>  291
```

Prometheus가 Alloy의 `/metrics`를 못 긁어서 `ScrapeTargetDown`이 울렸습니다. Loki 쪽에서 보면 최근 3분 앱 로그가 평소(분당 약 400줄, 3분 약 1,200줄)보다 크게 줄었습니다(이 실행에서 291줄). 로그 기반 알림(`AppErrorLogBurst` 등)은 이 동안 절대 울리지 않습니다 — **"알림 없음"이 "정상"을 뜻하지 않는 순간**입니다. 수집기를 다시 켜면 파일 로그는 위치 기록(positions)부터 이어 읽습니다:

```bash
dc start alloy 2>&1 | tail -1
sleep 30
lq 'sum(count_over_time({source="app"} [3m]))' 2m      # 같은 질의를 다시
wait_clear ScrapeTargetDown 300
```

```text
 Container onprem-lab-alloy-1 Started 
  =>  1214
  +0초 해소      ScrapeTargetDown
  +30초 해소 통보 09:27:38 [chat] RESOLVED ScrapeTargetDown severity=warning instance=alloy:12345 receiver=chat 묶음=1건
```

같은 3분 창의 줄 수가 평소 수준(1,214줄)으로 돌아왔습니다. 멈춘 동안 파일에 쌓인 로그가 **원래 시각 그대로** 뒤늦게 들어와 빈 구간을 채운 것입니다. UDP syslog는 이런 따라잡기가 없다는 점은 05 강의에서 확인했습니다.

### LAB 10-6. 훈련 후 기준선

```bash
sleep 30
lab_check && echo "모든 훈련 복구 완료"
notify_log 12 | awk '{print $1, $2, $3, $4}'
```

```text
수집 대상 43개, down 0개, 알림(Watchdog 제외) 0개
모든 훈련 복구 완료
09:12:32 [chat] FIRING HighLatencyP99
09:12:32 [chat] FIRING HighLatencyP99
09:14:32 [chat] RESOLVED HighLatencyP99
09:14:32 [chat] RESOLVED HighLatencyP99
09:16:07 [chat] FIRING InterfaceErrors
09:19:07 [chat] RESOLVED InterfaceErrors
09:22:07 [chat] FIRING DataDiskWillFillIn1h
09:23:22 [pager] FIRING DataDiskAlmostFull
09:24:07 [chat] RESOLVED DataDiskWillFillIn1h
09:24:22 [pager] RESOLVED DataDiskAlmostFull
09:26:38 [chat] FIRING ScrapeTargetDown
09:27:38 [chat] RESOLVED ScrapeTargetDown
```

## 6. 결과 정리 — 이 LAB에서 잰 감지 시간

**어떤 조건에서 경보가 울리나**

| 훈련 | 알림 | 설정(창·for) |
| --- | --- | --- |
| 1 API 지연 | HighLatencyP99 (warning) | p99 1분 창, `for: 1m` |
| 2 업링크 CRC | InterfaceErrors (warning) | rate 2분 창, `for: 1m` |
| 3a 디스크 추세 | DataDiskWillFillIn1h (warning) | predict_linear 10분, `for: 2m` |
| 3b 디스크 임박 | DataDiskAlmostFull (critical) | 즉시 값, `for: 1m` |
| 4 로그 수집기 정지 | ScrapeTargetDown (warning) | `for: 2m` |

**알림이 도착하기까지 걸린 시간**

| 훈련 | 실측 TTD(알림 도착) 1차 / 2차 | 계산과 비교 |
| --- | --- | --- |
| 1 API 지연 | 96초 / 100초 | 느린 요청이 1분 창에 쌓여 p99가 0.5초를 넘기까지 약 30초 + 60초 + `group_wait` 10초 |
| 2 업링크 CRC | 75초 / 96초 | SNMP 수집(15초 주기) 두 번이 쌓여야 rate 계산 + 60초 + 10초 |
| 3a 디스크 추세 | 171초 / 176초 | 수집 1~3회 + 120초 + 10초 |
| 3b 디스크 임박 | 75초 / 75초 | 수집 1회 + 60초 + 10초 |
| 4 로그 수집기 정지 | 146초 / 136초 | 수집 실패 1회 + 120초 + 10초 |

1차·2차는 같은 강의를 두 번 실행한 값입니다(2026-12-06, 이 LAB). 수집 주기와 규칙 평가 시점이 어긋나는 정도에 따라 20초 안팎 차이가 납니다. 해소도 공짜가 아닙니다. 훈련 2에서 오류가 멈춘 뒤 알림이 사라지기까지 126초, RESOLVED 통보까지 181초가 걸렸습니다(rate 2분 창 + `group_interval` 1분).

실측은 실행마다 몇 초씩 달라집니다. 줄이고 싶다면 `for`를 줄이는 것이 가장 크지만, 그만큼 순간적인 흔들림에도 울립니다. 반대로 "장애가 시작된 지 2분 동안 아무도 몰랐다"가 허용되는지가 판단 기준입니다(SLO와 에러 버짓, 참고: [Google SRE 워크북 — SLO 기반 알림](https://sre.google/workbook/alerting-on-slos/)).

## 7. 런북·포스트모템 양식

알림 규칙 annotation에 `runbook_url`을 넣고, 그 문서를 아래 양식으로 씁니다.

```markdown
# 런북: InterfaceErrors
- 의미: 스위치 포트 입력 오류(CRC 등)가 초당 1개 이상 1분 넘게 지속
- 영향: 그 포트 뒤 서버의 재전송·지연 증가. 업링크면 랙 전체
- 확인: pq 'rate(ifInErrors{job="snmp"}[2m]) > 0' 로 포트와 ifAlias(연결 대상) 확인
         lq '{source="syslog", host="<장비>"} |= "CRC"' 로 장비 로그 확인
         CMDB에서 그 스위치에 붙은 서버 목록, blackbox probe_success{rack="<랙>"} 로 단절 여부
- 완화: 이중화 링크로 우회, 포트 shutdown 후 반대편 확인
- 해결: 케이블·SFP 교체(계획 작업 → Alertmanager silence 먼저)
- 에스컬레이션: 네트워크팀 당직
```

```markdown
# 포스트모템: 2026-12-06 랙 B 업링크 CRC
- 요약(한 문장): 업링크 SFP 불량으로 랙 B 입력 오류가 약 3분간 증가, 서비스 단절 없음
- 시간표: 09:14:35 첫 syslog CRC / 09:16:07 알림 도착(TTD 92초) / 09:17 영향 범위 확인(랙 B, 단절 없음) / 09:19:07 해소 통보
- 잘된 점: syslog와 SNMP 지표가 같은 시각을 가리켜 원인 확정이 빨랐음
- 아쉬운 점: 오류율이 아닌 오류 개수 기준이라 트래픽이 큰 포트에선 너무 늦을 수 있음
- 개선 항목(담당·기한): 오류율(errors / packets) 기준 규칙 추가 / 런북 링크를 알림에 붙이기
```

포스트모템은 "누가 실수했나"가 아니라 "시스템이 왜 그 실수를 허용했나"를 씁니다(blameless).

## 8. 다른 장애도 훈련해 보기

앞 강의의 LAB이 그대로 훈련 시나리오가 됩니다. `wait_alert`를 붙여 시간을 재 보세요.

| 시나리오 | 주입 | 기대 알림 | 강의 |
| --- | --- | --- | --- |
| 랙 전체 정전 | `dc pause sw-tor-a web-01` | SwitchDown만 호출, InstanceDown·ProbeFailed는 억제 | [07](07-grafana-alertmanager.md) |
| 스위치 포트 다운 | `fault sw-tor-b port-down 1` | InterfaceDown + NetworkLinkDownLogged(syslog) | [02](02-network-snmp-blackbox.md)·[05](05-logs-loki-alloy.md) |
| 팬·전원 고장 | `fault bmc-db-01 fan` 또는 `psu` | HardwareComponentUnhealthy | [03](03-hardware-ipmi-redfish.md) |
| 백업 누락·SMART 이상 | `fault db-01 backup-fail`, `smart-fail /dev/sda` | BackupStale, SmartDiskUnhealthy | [01](01-prometheus-node-exporter.md)·[07](07-grafana-alertmanager.md) |
| 5xx 오류 폭증 | `fault api-01 app error` | HighErrorRate + AppErrorLogBurst | [06](06-traces-otel-tempo.md) |
| 모니터링 서버 한 대 장애 | `dc stop prom-a am-1` | 알림은 prom-b·am-2로 계속, Thanos가 공백 메움 | [08](08-long-term-ha.md) |
| 새 서버 입고 | `dc --profile scale up -d web-03` | 자동 수집 시작(알림 없음이 정답) | [04](04-service-discovery.md) |

## 9. 제약사항

| 제약 | 내용 |
| --- | --- |
| 실제 장애와의 차이 | 시뮬레이터는 증상을 깔끔하게 만듭니다. 실제로는 여러 증상이 섞이고, 알림이 늦거나 엉뚱한 곳에서 먼저 옵니다 |
| 혼자 훈련 | 주입 명령을 이미 알고 있으므로 "추적" 단계가 쉬워집니다. 동료가 주입하거나 무작위로 고르는 스크립트를 쓰세요 |
| 측정 해상도 | `wait_alert`는 5초마다 확인하므로 ±5초 오차 |
| 운영 환경 훈련 | 운영에서 하려면 중단 조건·영향 한도·사전 공지가 필요합니다. 처음엔 스테이징이나 이 LAB에서 |
| 사람 쪽 시간 | 이 LAB의 TTD는 기계 시간만입니다. 실제 TTR의 대부분은 사람이 알림을 보고, 판단하고, 권한을 얻는 시간입니다 |

## 10. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| `wait_alert`가 시간 초과 | `alerts`로 pending인지, `amalerts`로 억제·침묵됐는지 | 침묵 해제, 규칙 식을 `pq`로 직접 실행 |
| firing인데 알림 도착이 안 찍힘 | `amalerts`의 `inhibitedBy` | 억제 규칙이 의도대로인지 확인(07 강의) |
| 훈련 후 `lab_check`가 실패 | 출력된 down 대상·알림 | 복구 명령을 빠뜨렸는지 확인. `fault <장비>`로 명령 목록 |
| CRC 알림이 안 사라짐 | `pq 'rate(ifInErrors{job="snmp"}[2m])'` | 2분 창이 지나야 0이 됨. 최대 3~4분 기다림 |
| 디스크 추세 알림이 안 울림 | 남은 공간이 60% 미만인지 | 규칙이 "남은 공간 60% 미만"을 함께 요구 |

## 11. 확인 문제

1. 훈련 1에서 web과 api가 함께 느릴 때 api부터 본 이유는? 반대 순서로 봤다면 무엇을 오해할 수 있었나?
2. 훈련 3에서 첫 경고(warning)를 무시하지 않았다면 새벽 호출을 피할 수 있었다. 이 원칙을 다른 자원(인증서 만료, 백업 용량)에 적용해 보라.
3. 훈련 4처럼 "수집기가 죽어서 로그 알림이 안 울리는" 상황을 Loki 규칙만으로도 잡으려면 어떤 식을 쓰겠는가? (`absent_over_time` 힌트)
4. 이 LAB의 감지 시간을 절반으로 줄이려면 어떤 설정을 바꾸고, 그 대가는 무엇인가?

## 참고 자료

- [Google SRE 책 — 14장 사고 관리](https://sre.google/sre-book/managing-incidents/) · [15장 포스트모템](https://sre.google/sre-book/postmortem-culture/)
- [Google SRE 워크북 — 사고 대응](https://sre.google/workbook/incident-response/) · [SLO 기반 알림](https://sre.google/workbook/alerting-on-slos/)
- [PagerDuty 사고 대응 문서(공개)](https://response.pagerduty.com/) · [Atlassian 포스트모템 양식](https://www.atlassian.com/incident-management/postmortem/templates)
- [Prometheus 알림 모범 사례](https://prometheus.io/docs/practices/alerting/) · [Alertmanager runbook annotation 예](https://github.com/prometheus-operator/runbooks)
- 관련 코스: [eBPF](../../ebpf/README.md)(커널 수준 원인 분석) · [관리형 클라우드 장애 대응](../../../managed-cloud/shared/lessons/07-incident-response.md)
