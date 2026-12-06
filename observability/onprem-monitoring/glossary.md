# 온프레미스 모니터링 용어 사전

[코스 개요](README.md) · [00 개요](lessons/00-overview.md)

강의에 나온 용어를 수집·저장·알림 순으로 모았습니다. 강의 칸은 처음 자세히 다룬 강의입니다. 영문이 `—`인 칸은 원래 이름이 영문(제품·설정 이름)인 용어입니다.

## 수집

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 당겨 오기 / 밀어 넣기 | pull / push | Prometheus가 대상의 `/metrics`를 가져가는 방식 / 대상이 수집기로 보내는 방식(syslog, OTLP, Zabbix active agent) | [00](lessons/00-overview.md) |
| exporter | — | Prometheus 형식을 모르는 대상의 값을 `/metrics`로 바꿔 주는 프로그램. node·snmp·blackbox·json·ipmi exporter | [00](lessons/00-overview.md) |
| 수집 / 수집 주기 | scrape / scrape_interval | 한 번 가져오기 / 그 주기. 이 LAB은 15초 | [01](lessons/01-prometheus-node-exporter.md) |
| job / instance | — | 수집 설정 묶음 이름 / 수집 대상 하나. 둘 다 라벨로 붙음 | [01](lessons/01-prometheus-node-exporter.md) |
| `up` | — | 마지막 수집이 성공했으면 1, 실패면 0인 자동 지표 | [01](lessons/01-prometheus-node-exporter.md) |
| textfile collector | — | node_exporter가 디렉터리의 `.prom` 파일을 읽어 지표로 내보내는 기능. 백업 성공 시각·SMART 결과처럼 cron이 만든 값 | [01](lessons/01-prometheus-node-exporter.md) |
| SNMP · OID · MIB | Simple Network Management Protocol · Object Identifier · Management Information Base | 네트워크 장비 관리 프로토콜 · 값 하나의 주소(숫자 경로) · OID에 이름을 붙인 사전 | [02](lessons/02-network-snmp-blackbox.md) |
| SNMPv2c / SNMPv3 | — | community 문자열(사실상 평문 비밀번호) / 사용자 인증(auth)·암호화(priv) 지원. 운영은 v3 authPriv | [02](lessons/02-network-snmp-blackbox.md) |
| ifOperStatus / ifAdminStatus | — | 포트 실제 상태 / 관리자가 켠 상태. "켰는데 내려감"만 장애 | [02](lessons/02-network-snmp-blackbox.md) |
| ifHCInOctets | — | 64비트 수신 바이트 카운터. 10G 이상 포트는 32비트(ifInOctets)가 금방 한 바퀴 돎 | [02](lessons/02-network-snmp-blackbox.md) |
| blackbox probe | — | 밖에서 HTTP·ICMP·TCP·DNS로 찔러 보는 검사. `probe_success`, `probe_duration_seconds` | [02](lessons/02-network-snmp-blackbox.md) |
| `__param_target` 패턴 | multi-target exporter pattern | 수집 대상 주소를 exporter에 URL 파라미터로 넘기고 실제 접속은 exporter로 하는 relabel 방식 | [02](lessons/02-network-snmp-blackbox.md) |
| BMC | Baseboard Management Controller | 서버 전원이 꺼져도 동작하는 관리 칩(iDRAC·iLO·XClarity). 팬·온도·전원 상태 제공 | [03](lessons/03-hardware-ipmi-redfish.md) |
| IPMI / Redfish | — | BMC의 옛 바이너리 프로토콜(UDP 623) / HTTPS + JSON REST 표준(DMTF) | [03](lessons/03-hardware-ipmi-redfish.md) |
| info 지표 패턴 | info metric pattern | 값은 1로 두고 상태 문자열을 라벨로 담는 방식. `redfish_health{state="Critical"} 1` | [03](lessons/03-hardware-ipmi-redfish.md) |
| SMART | Self-Monitoring, Analysis and Reporting Technology | 디스크가 스스로 기록하는 건강 정보. `smartctl`로 읽음 | [03](lessons/03-hardware-ipmi-redfish.md) |
| 서비스 디스커버리 | SD | 수집 대상 목록을 외부(CMDB·파일·DNS·Kubernetes)에서 자동으로 받아 오는 기능 | [04](lessons/04-service-discovery.md) |
| CMDB | Configuration Management Database | 자산 대장. 서버의 랙·역할·스위치 포트가 적힌 시스템 | [04](lessons/04-service-discovery.md) |
| relabel | — | 수집 전에 대상 라벨을 바꾸거나 거르는 규칙. `labelmap`, `replace`, `keep`, `drop` | [04](lessons/04-service-discovery.md) |

## 저장·쿼리

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 시계열 | time series | 지표 이름 + 라벨 조합 하나의 값 흐름. 라벨 값이 바뀌면 다른 시계열 | [01](lessons/01-prometheus-node-exporter.md) |
| 카디널리티 | cardinality | 시계열 개수. 사용자 ID·요청 ID 같은 값을 라벨에 넣으면 폭발 | [01](lessons/01-prometheus-node-exporter.md) |
| 카운터 / 게이지 / 히스토그램 | counter / gauge / histogram | 늘기만 하는 값(`rate`로 봄) / 오르내리는 값 / 구간별 개수(`histogram_quantile`로 백분위) | [01](lessons/01-prometheus-node-exporter.md) |
| PromQL | — | Prometheus 쿼리 언어. `rate()`, `sum by ()`, `predict_linear()` | [01](lessons/01-prometheus-node-exporter.md) |
| 기록 규칙 | recording rule | 자주 쓰는 식을 미리 계산해 새 지표로 저장. 이름 관례 `level:metric:operation` | [01](lessons/01-prometheus-node-exporter.md) |
| LogQL | — | Loki 쿼리 언어. 스트림 선택(`{source="app"}`) 뒤에 줄 필터·`json` 파서·`count_over_time()`을 이어 붙임 | [05](lessons/05-logs-loki-alloy.md) |
| 스트림 / 라벨 / structured metadata | stream / label / structured metadata | Loki 저장 단위(라벨 조합) / 인덱싱되는 값(적게) / 인덱싱하지 않지만 줄에 붙는 값(trace_id 등) | [05](lessons/05-logs-loki-alloy.md) |
| TraceQL | — | Tempo 쿼리 언어. `{ resource.service.name = "x" && duration > 1s }` | [06](lessons/06-traces-otel-tempo.md) |
| span / trace | — | 작업 구간 하나 / 요청 하나를 이루는 span 트리 | [06](lessons/06-traces-otel-tempo.md) |
| spanmetrics | — | Collector가 span에서 요청 수·오류·지연(RED) 지표를 만드는 커넥터 | [06](lessons/06-traces-otel-tempo.md) |
| exemplar | — | 지표 점에 붙은 대표 trace_id. 그래프에서 트레이스로 건너가는 고리 | [06](lessons/06-traces-otel-tempo.md) |
| Thanos sidecar / store / query / compactor | — | Prometheus 블록을 객체 저장소에 올림 / 올린 블록을 쿼리 / 여러 소스 합쳐 중복 제거 / 압축·다운샘플·보존 | [08](lessons/08-long-term-ha.md) |
| 중복 제거 | deduplication | HA 두 대가 같은 대상을 수집한 결과를 replica 라벨 기준으로 하나로 합침 | [08](lessons/08-long-term-ha.md) |
| 다운샘플링 | downsampling | 오래된 데이터를 5분·1시간 해상도로 줄여 장기 쿼리를 빠르게 | [08](lessons/08-long-term-ha.md) |

## 알림·운영

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 알림 규칙 / 지속 시간 | alerting rule / `for` | 식이 참인 동안 알림 / 그 상태가 이만큼 지속돼야 firing | [07](lessons/07-grafana-alertmanager.md) |
| inactive · pending · firing | — | 조건 거짓 · 조건 참이지만 `for` 대기 · 발송 | [07](lessons/07-grafana-alertmanager.md) |
| 라우팅 트리 / 수신자 | routing tree / receiver | 라벨로 받는 곳을 고르는 Alertmanager 설정 / 받는 곳(Slack·PagerDuty·메일·webhook) | [07](lessons/07-grafana-alertmanager.md) |
| group_by · group_wait · group_interval · repeat_interval | — | 묶는 기준 · 첫 발송 전 모으는 시간 · 묶음 갱신 간격 · 계속 울리는 알림 재발송 간격 | [07](lessons/07-grafana-alertmanager.md) |
| inhibit | — | 원인 알림이 울리는 동안 결과 알림을 보내지 않음. 원인 알림이 **먼저** firing이어야 함 | [07](lessons/07-grafana-alertmanager.md) |
| silence | — | 계획 작업 중 조건에 맞는 알림을 잠재움 | [07](lessons/07-grafana-alertmanager.md) |
| Watchdog / dead man's switch | — | 항상 울리는 알림. 외부 서비스가 이게 끊기면 "알림 경로 고장"으로 판단 | [07](lessons/07-grafana-alertmanager.md) |
| gossip | — | Alertmanager 여러 대가 침묵·발송 기록을 공유하는 방식(중복 발송 방지) | [07](lessons/07-grafana-alertmanager.md) |
| 알림 피로 | alert fatigue | 쓸모없는 알림이 많아 진짜를 놓치는 상태 | [07](lessons/07-grafana-alertmanager.md) |
| 템플릿 / 저수준 발견 | template / LLD(Low-Level Discovery) | Zabbix에서 아이템·트리거·그래프 묶음 / 포트·디스크 같은 하위 항목 자동 발견 | [09](lessons/09-zabbix-alternatives.md) |
| NVPS | New Values Per Second | Zabbix의 초당 새 값 수. 서버·DB 규모 산정 기준 | [09](lessons/09-zabbix-alternatives.md) |
| TTD / TTR | — | 감지까지 시간 / 해결까지 시간 | [10](lessons/10-incident-drills.md) |
| 런북 | runbook | 알림마다 확인·완화·해결 절차를 적은 문서. 알림 annotation `runbook_url`로 연결 | [10](lessons/10-incident-drills.md) |
| 포스트모템 | postmortem | 비난 없이 원인·시간표·개선 항목을 적는 사후 문서 | [10](lessons/10-incident-drills.md) |
| OOB 관리망 | Out-of-Band management network | 서비스망과 분리된 관리 전용 네트워크. 서비스망이 죽어도 장비에 접근 가능 | [00](lessons/00-overview.md) |
