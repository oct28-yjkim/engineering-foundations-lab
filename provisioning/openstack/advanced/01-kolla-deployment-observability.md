# 심화 01. 배포의 재현성과 운영 관측

배포가 끝나고 컨테이너가 실행 중이어도 사용자가 서비스에 접속하지 못할 수 있습니다. Kolla에 지정한 노드 역할과 네트워크 설정이 실제 환경에 어떻게 반영됐는지 확인합니다.

[← 기본 07 운영·장애 대응](../lessons/07-operations.md) · [학습 순서](../learning-path.md) · [다음: 심화 02 다중 노드·자동화 →](02-multinode-automation.md)

> 심화 트랙입니다. [기본 트랙 00–07](../learning-path.md)(컴포넌트별 딥다이브)을 마친 뒤 진행합니다.

[과정](../curriculum.md) · [환경](../environment.md) · [운영](../operations.md)

<a id="os09"></a>
## OS09 — Kolla 배포의 입력과 결과

### 핵심 원리

Kolla Ansible은 inventory의 노드 역할, globals/passwords, 서비스별 설정과 container image를 조합해 배포합니다. containerization이 host kernel·network·storage 의존성을 없애는 것은 아닙니다. 관리 IP와 external interface를 잘못 연결하면 컨테이너가 실행되어도 API 또는 guest 외부 통신이 실패할 수 있습니다.

DevStack과 같은 host에서 겹쳐 실행하지 않고 새 환경을 준비합니다. all-in-one의 학습 성공을 운영 topology로 일반화하지 않습니다. secrets, inventory, 서비스 설정, image digest를 서로 다른 원장으로 기록하며 배포 파일의 비밀번호는 Git에 넣지 않습니다. VIP를 사용한다는 사실만으로 모든 의존 서비스의 HA가 완성되는 것도 아닙니다.

### 실험

1. 고정 release의 [Quick Start](https://docs.openstack.org/kolla-ansible/2026.1/user/quickstart.html)에서 OS/Ansible/Python/컨테이너 조건을 대조합니다. 설정 예시의 placeholder를 실제 인터페이스·VIP로 치환하기 전 topology를 검토합니다.
2. bootstrap→prechecks→deploy→post-deploy의 결과와 실패 단계를 기록합니다. precheck 통과를 사용자 기능 검증으로 취급하지 않습니다.
3. Cinder backend 등 선택 서비스를 실제 준비한 범위만 켭니다. 빈 디스크/volume group이 준비되지 않았는데 service enable만 바꾸어 완성됐다고 하지 않습니다.
4. [첫 LAB](../labs/first-cloud.md)을 새로운 UUID로 재수행해 SSH/HTTP/volume 정답을 비교합니다. DevStack의 기존 데이터가 자동 이전된다고 가정하지 않습니다.

확장 과제로 benign 설정 하나의 reconfigure를 고르고 변경 대상 container·생성 설정·재시작·사용자 영향을 관측합니다. [운영 가이드](https://docs.openstack.org/kolla-ansible/2026.1/user/operating-kolla.html)의 절차를 따르고 upgrade는 별도 백업·호환성·복구 과제로 남깁니다. 설정 파일 원복이 DB schema migration의 rollback까지 보장하지 않습니다.

<a id="os10"></a>
## OS10 — 정상 분포와 원인을 가르는 관측

### 핵심 원리

관측은 “모든 로그 모으기”가 아니라 사용자 증상을 가설로 나누는 과정입니다. API latency·오류율, scheduler 후보/실패, compute 상태, MQ backlog, DB 지연, OVN 경로, backend I/O, guest readiness가 서로 다른 층을 설명합니다. DB/MQ가 모든 오류의 원인이라고 가정하지 않습니다.

시간 동기화와 관측 창을 고정합니다. latency의 시작/끝·단위·성공/실패 포함 여부를 적습니다. counter는 reset을 고려한 차이/시간으로 해석하고, gauge는 특정 시점의 값입니다. 서비스 목록의 `up`은 heartbeat 관측이지 VM/HTTP SLO가 아닙니다. [수집기](../labs/observe.py)의 CLI 실행 시간도 API 서버 처리 지연과 다릅니다.

### 진단 실험

| 증상 | 가설 A | 가설 B | 구별 관측 |
| --- | --- | --- | --- |
| VM 생성 실패 | quota/입력 거부 | 배치·Compute 실행 실패 | 요청 오류/생성 UUID·scheduler/compute 이벤트 |
| ACTIVE, HTTP 실패 | 경로·SG 차단 | cloud-init/서비스 실패 | guest loopback·listen·SG·FIP 경로 |
| volume 사용 불가 | attachment 미완료 | filesystem/mount 실패 | Cinder/Nova 연결·guest lsblk/findmnt |
| API 느림 | 인증/endpoint 연결 지연 | 내부 DB/MQ/worker 병목 | client 단계·서버 로그·의존 신호의 동일 시간 창 |

수집기·native CLI로 작은 정상 기준선을 만든 후 사건 한 개를 넣고 같은 입력으로 회복을 검사합니다. host/container logs는 배포 방식에 맞는 위치에서 UUID·시간으로 좁힙니다. 자격 증명이나 user-data가 포함될 수 있는 debug/console 원문을 공개하지 않습니다.

산출물은 [운영 보고서](../../../foundations/templates/incident-report.md) 두 편과 관측 신호별 의미/단위/권한 표입니다. exporter·Prometheus/Grafana는 별도 선택 준비물입니다. dashboard가 없어도 native API/로그로 기본 LAB을 수행할 수 있으며 dashboard가 있다는 것만으로 운영 기준선을 완성한 것은 아닙니다.

---

[← 기본 07 운영·장애 대응](../lessons/07-operations.md) · [학습 순서](../learning-path.md) · [다음: 심화 02 다중 노드·자동화 →](02-multinode-automation.md)
