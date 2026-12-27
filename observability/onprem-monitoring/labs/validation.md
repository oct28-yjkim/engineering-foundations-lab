# 온프레미스 모니터링 LAB 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

## 2026-12-27 · [04강 서버 폐기와 경보](../lessons/04-service-discovery.md)

GitHub Actions의 Ubuntu에서 `python3 scripts/lab_run.py observability/onprem-monitoring 04`를 실행했습니다. 기본 실행 대상 9개와 준비·과정 검사·정리가 모두 통과했습니다. [실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639563)

**LAB 4-6**　수집 대상 네 개가 모두 정상인 것을 확인한 후 web-03을 중지했습니다. Prometheus가 반환한 InstanceDown 경보는 0건이었습니다.

[코스 개요](../README.md) · [LAB 표준](../../../foundations/lab-standard.md)

강의를 작성하면서 **실제로 실행한 것**과 **직접 확인해야 할 것**을 나눠 둡니다. 강의의 출력 칸은 모두 [run_lessons.py](run_lessons.py) `--fill`로 아래 환경에서 실행한 결과입니다.

## 실행 환경 (2026-12-06)

| 항목 | 값 |
| --- | --- |
| OS | Ubuntu 24.04.5 LTS (클라우드 컨테이너, 커널 6.18) |
| Docker | Engine 29.9.3, Compose 5.7.1 |
| 메모리 | 기본 스택 약 1.6GB, Zabbix 프로필 추가 시 약 1.9GB(Zabbix 컨테이너 4개 약 0.2GB)(`docker stats` 합계) |
| 이미지 | [compose.yaml](compose.yaml)의 고정 태그 그대로(Docker Hub). 시뮬레이터는 BuildKit secret으로 사내 CA를 넘겨 빌드 |

## 실제 실행해 결과를 확인한 것

| 강의 | 확인한 것 |
| --- | --- |
| 00 | 전체 스택 기동, 수집 대상 43개 모두 `up`, 시뮬레이터 역할별 응답 |
| 01 | node_exporter 지표·PromQL·기록 규칙, textfile collector(백업 시각·SMART) |
| 02 | SNMPv2c·v3(authPriv) 수집, 잘못된 v3 계정의 실패 메시지, 포트 다운·트래픽, blackbox HTTP·ICMP·TCP·DNS |
| 03 | Redfish(json_exporter) 팬·온도·전원, `fault fan` → `HardwareComponentUnhealthy` |
| 04 | CMDB HTTP SD, file_sd, relabel 결과, `--profile scale`로 web-03 자동 수집 |
| 05 | syslog rfc3164(UDP)·rfc5424(TCP)·파일 로그 수집, LogQL, Loki ruler 알림, Alloy 정지 시 UDP 유실과 파일 로그 따라잡기 |
| 06 | OTel SDK → Collector → Tempo, TraceQL, spanmetrics, exemplar → 트레이스 → 로그, Collector 내부 지표 |
| 07 | Grafana provisioning(API로 확인), 라우팅·묶기·억제·침묵, 억제 경쟁 조건 재현과 `for` 조정, Alertmanager 한 대 정지 후 발송 |
| 08 | Prometheus 한 대 정지 → Thanos 중복 제거로 공백 메움(prom-a 단독 11개 vs Thanos 21개 샘플), store·compactor 동작 |
| 09 | Zabbix 8.0 API로 agent·SNMPv3 호스트 등록, 템플릿 아이템·트리거, LLD, 포트 다운 Problem |
| 10 | 장애 훈련 4종(API 지연, 업링크 CRC, 디스크 추세·임박, Alloy 정지)의 감지·해소 시간 실측, 훈련 전후 `lab_check` |

## 실행하지 않았거나 일부만 확인한 것

| 대상 | 이유 | 직접 확인하려면 |
| --- | --- | --- |
| journald 수집 | 컨테이너에 systemd가 없음. [config.alloy](configs/alloy/config.alloy)의 `loki.source.journal` 블록은 주석으로 꺼 둔 예시(실행 안 함) | 실제 리눅스 서버에 Alloy 설치 후 `journalctl`과 Loki 결과 비교 |
| IPMI(ipmi_exporter) | 실제 BMC가 없음. [ipmi_remote.yml](configs/ipmi/ipmi_remote.yml)·[prometheus-ipmi-job.yml](configs/ipmi/prometheus-ipmi-job.yml)은 설정 예 | 실제 서버 BMC(UDP 623)에 `ipmimonitoring`으로 먼저 접속 확인 |
| 실제 Redfish | BMC 시뮬레이터([bmc_sim.py](sim/bmc_sim.py))는 DMTF 스키마의 일부 필드만 흉내 | iDRAC·iLO의 `/redfish/v1/Chassis/<id>/Thermal`·`Power` 응답으로 [redfish.yml](configs/json-exporter/redfish.yml) 경로 수정 |
| 실제 스위치 SNMP | snmpsim 응답 데이터로 대체. 벤더 MIB(온도·광 모듈 세기)는 없음 | 장비 벤더 MIB로 snmp_exporter `generator` 실행 |
| smartctl_exporter | SMART 값은 textfile collector로 흉내 | 실서버에서 `smartctl --json -a /dev/sda` |
| Grafana 화면 | 컨테이너 안에서 브라우저로 보지 않음. 데이터 소스·대시보드는 API로만 확인 | http://localhost:3000 에서 "DC1 데이터센터 개요" 대시보드 확인 |
| 실제 알림 채널 | Slack·PagerDuty 대신 webhook 수신기([notify_sink.py](sim/notify_sink.py)) | [alertmanager.yml](configs/alertmanager/alertmanager.yml) receiver를 실제 채널로 교체 |
| Thanos 장기 보관 | 객체 저장소는 로컬 파일 시스템([objstore.yml](configs/thanos/objstore.yml)), 다운샘플은 수 시간 데이터라 생성되지 않음 | MinIO·Ceph RGW·S3로 바꾸고 며칠 운영 |
| Mimir·VictoriaMetrics·OpenSearch | 비교 설명만 | 각 강의의 참고 자료 |
| Zabbix ICMP·IPMI 아이템, proxy | LAB 범위 밖 | 09 강의 제약사항 |
| Amazon Linux 2023 | 이 환경에서 실행하지 않음. 스크립트는 bash·curl·jq·python3·Docker만 사용 | AL2023에서 `dnf install docker jq` 후 `lab_up` |

## 실행 중 발견해 강의에 반영한 함정

| 함정 | 반영 |
| --- | --- |
| 억제(inhibit)는 원인 알림이 먼저 firing이어야 함 — SwitchDown보다 InstanceDown이 먼저 발송됨 | SwitchDown `for` 30초, InstanceDown·ProbeFailed `for` 2분(07) |
| OTel Collector 내부 지표 이름에 `_total`이 없고, 실패 지표는 실패가 생겨야 나타남 | 쿼리에 `or vector(0)`(06) |
| Tempo 검색은 짧은 구간에서 start와 end가 같으면 거부 | 300초 창으로 검색(06) |
| Thanos store가 새 블록을 늦게 봄 | `--sync-block-duration=1m`(08) |
| json_exporter 대상의 instance가 exporter 주소가 됨 | bmc 라벨로 instance 다시 쓰기(03) |
| 시뮬레이터 이미지를 다시 만들면 web-01을 공유하는 Zabbix agent의 네트워크가 끊김 | `--force-recreate zabbix-agent-web-01`(09) |
| CRC 알림은 오류가 멈춰도 `rate` 2분 창이 지나야 해소 | 10 강의 문제 해결 표 |
