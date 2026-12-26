# 07. 운영·장애 대응 — 서비스를 일부러 멈춰 보며 배우기

[← 06 Cinder](06-cinder.md) · [학습 순서](../learning-path.md) · [다음: 심화 01 Kolla 배포 →](../advanced/01-kolla-deployment-observability.md)

[용어 사전](../glossary.md) · [운영 참고표](../operations.md)

새 가상 머신은 만들 수 없는데 이미 실행 중인 가상 머신에는 접속할 수 있습니다. OpenStack에서 자원을 관리하는 서비스와 실제로 가상 머신을 실행하는 구성 요소가 따로 있기 때문입니다. 00~06강에서 배운 서비스를 하나씩 멈춰 보고 같은 요청의 기록을 여러 로그에서 찾습니다.

이 강의를 마치면:

- 요청 ID 하나로 API → conductor → scheduler → compute 로그를 이어서 읽습니다.
- 서비스 상태를 4개 명령으로 한 번에 점검합니다.
- RabbitMQ, nova-compute, ovn-controller, cinder-volume을 멈췄을 때의 증상을 직접 보고 원인을 구분합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Control plane | 관제탑 | API, 스케줄러, DB, 메시지 큐로 새 작업을 처리합니다. 장애가 나면 가상 머신 생성 같은 요청이 실패할 수 있습니다. |
| Data plane | 활주로 위 비행기 | 가상 머신을 실행하고 네트워크와 디스크를 연결합니다. VM 프로세스나 OVS, iSCSI 연결 장애는 실행 중인 서비스에 영향을 줍니다. |
| 요청 ID | 택배 송장 번호 | API 응답의 `x-openstack-request-id`에 담긴 `req-…` 값입니다. 같은 요청을 처리한 여러 서비스의 로그를 찾는 데 씁니다. |
| 생존 신호(heartbeat) | 출근 도장 | 각 서비스가 `report_interval`(기본 10초)마다 DB에 남기는 기록 |
| `down` 판정 | 결근 처리 | 마지막 생존 신호가 `service_down_time`(기본 60초)보다 오래됨 |
| RPC | 사내 메신저 | RabbitMQ를 거쳐 프로세스끼리 일을 넘기는 호출 |
| systemd unit | 직원 명찰 | DevStack 서비스 이름(`devstack@n-cpu` 등). `systemctl`·`journalctl`로 다룸 |
| 장애 훈련 | 소방 훈련 | 예측 → 멈추기 → 관찰 → 복구 → 확인 순서로 일부러 멈춰 보는 연습 |

## 2. 구조

**그림 7-1. 논리 구조: control plane과 data plane**

```mermaid
flowchart TB
    subgraph CP["Control plane: 멈추면 '새 작업'이 안 됨"]
        KS["Keystone"]
        NAPI["nova-api"] --> MQ{{"RabbitMQ"}}
        MQ --> COND["nova-conductor"] --> SCH["nova-scheduler"] --> PL["Placement"]
        QS["neutron-server"] --> NB[("OVN NB/SB")]
        CAPI["cinder-api"] --> MQ
        DB[("MySQL")]
    end
    subgraph DP["Data plane: 멈추면 '이미 있는 것'이 영향받음"]
        NCPU["nova-compute + libvirt/QEMU<br/>VM 프로세스"]
        OVS["ovn-controller + OVS<br/>패킷 처리"]
        CVOL["cinder-volume + LVM/iSCSI<br/>디스크 I/O"]
    end
    MQ --> NCPU
    NB --> OVS
    MQ --> CVOL
```

**그림 7-2. 물리 구조: 운영 환경의 노드 배치 (DevStack은 이 전부가 VM 한 대)**

```mermaid
flowchart TB
    LB["로드 밸런서<br/>API VIP"]
    subgraph CTRLS["Controller 노드 3대"]
        API["API 서비스들<br/>keystone · nova-api · q-svc · c-api"]
        MQC["RabbitMQ 클러스터"]
        DBC[("MySQL Galera")]
        OVNDB[("OVN NB/SB<br/>RAFT 3대")]
    end
    subgraph CMPS["Compute 노드 N대"]
        NC["nova-compute + libvirt"]
        OC["ovn-controller + OVS"]
    end
    subgraph STORS["스토리지 노드"]
        CV["cinder-volume"]
        DISKS[("LVM · Ceph 디스크")]
    end
    LB -->|"HTTPS"| API
    API -->|"SQL"| DBC
    API -.->|"RPC"| MQC
    MQC -.->|"RPC"| NC
    MQC -.->|"RPC"| CV
    OC -.->|"구독"| OVNDB
    CV -->|"볼륨 생성"| DISKS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class API,MQC,NC,OC,CV proc
    class DBC,OVNDB,DISKS store
    class LB ext
```

| 서비스 | DevStack unit | 로그 보기 |
| --- | --- | --- |
| Keystone | `devstack@keystone` | `sudo journalctl -u devstack@keystone -f` |
| Glance | `devstack@g-api` | `sudo journalctl -u devstack@g-api` |
| Nova | `devstack@n-api`, `n-cond-cell1`, `n-super-cond`, `n-sch`, `n-cpu` | `sudo journalctl -u 'devstack@n-*'` |
| Placement | `devstack@placement-api` | `sudo journalctl -u devstack@placement-api` |
| Neutron | `devstack@q-svc` (+ metadata agent) | `sudo journalctl -u 'devstack@q-*'` |
| OVN/OVS | `ovn-northd`, `ovn-controller`, `openvswitch-switch` 등 (배포판 패키지) | `/var/log/ovn/`, `/var/log/openvswitch/` |
| Cinder | `devstack@c-api`, `c-sch`, `c-vol` | `sudo journalctl -u 'devstack@c-*'` |
| 공통 의존성 | `rabbitmq-server`, `mysql` | `sudo rabbitmqctl status`, `sudo journalctl -u mysql` |

`systemctl list-units 'devstack@*'`와 `systemctl list-units '*ovn*' '*openvswitch*'`로 이 환경의 실제 이름을 먼저 확인합니다. 배포 방식(Kolla, OpenStack-Ansible 등)에 따라 컨테이너 이름과 로그 위치는 다르지만, 서비스의 역할과 진단 순서는 같습니다.

## 3. 동작 흐름

### 3-1. 요청 ID가 서비스 사이를 지나는 길

OpenStack API는 응답마다 `x-openstack-request-id`(`req-...`)를 돌려줍니다. Nova는 이 ID를 RPC 메시지의 context에 실어 내부 서비스로 넘기므로, 하나의 ID로 여러 로그를 이어서 볼 수 있습니다. Neutron·Cinder는 자기 요청 ID를 새로 만들기 때문에 서버 UUID나 포트 ID로 이어 찾습니다.

**그림 7-3a. 동작 흐름: 생성 요청의 ID 확인**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자 CLI
    participant A as nova-api
    U->>A: POST /servers
    A-->>U: 202 + x-openstack-request-id req-A
    Note over A: n-api 로그에 req-A
```

응답에 담긴 요청 ID로 API와 스케줄러 로그를 찾습니다.

**그림 7-3b. 동작 흐름: 같은 ID로 배치 로그 찾기**

```mermaid
sequenceDiagram
    autonumber
    participant A as nova-api
    participant MQ as RabbitMQ
    participant C as nova-conductor
    participant S as nova-scheduler
    A->>MQ: RPC (context.request_id=req-A)
    MQ->>C: schedule_and_build_instances
    C->>S: select_destinations (req-A)
    Note over S: n-sch 로그에 req-A
```

네트워크 서비스에는 별도 요청 ID가 남으므로 서버 UUID를 함께 확인합니다.

**그림 7-3c. 동작 흐름: 서버 UUID로 네트워크 로그 연결**

```mermaid
sequenceDiagram
    autonumber
    participant C as nova-conductor
    participant N as nova-compute
    participant Q as neutron-server
    C->>N: build_and_run_instance (req-A)
    Note over N: n-cpu 로그에 req-A
    N->>Q: 포트 생성·바인딩 (새 요청 ID req-B)
    Note over Q: q-svc 로그는 req-B, 서버 UUID로 연결
```

### 3-2. 서비스가 `down`으로 보이기까지

`openstack compute service list`의 `State`는 프로세스를 직접 검사한 값이 아니라 DB에 남은 마지막 생존 신호 시각으로 계산합니다. 그래서 프로세스가 살아 있어도 RabbitMQ나 DB에 연결하지 못하면 `down`으로 보이고, 멈춘 직후에는 최대 60초 동안 `up`으로 남습니다(LAB 7-4에서 `sleep 70`을 넣는 이유).

**그림 7-4a. 상태 변화: 서비스의 마지막 생존 신호**

```mermaid
stateDiagram-v2
    state "up · 신호 수신 중" as UP
    state "down · 신호 끊김" as DOWN
    [*] --> UP: 첫 신호
    UP --> DOWN: 마지막 기록 후 60초 초과
    DOWN --> UP: 신호 수신
```

이 설정은 10초마다 생존 신호를 기록합니다. 신호가 끊기면 새 VM의 배치 후보에서 빠집니다. 이 표시만으로 기존 VM이 멈췄다고 판단할 수는 없습니다.

**그림 7-4b. 상태 변화: 관리자가 새 VM 배치를 막거나 허용할 때**

```mermaid
stateDiagram-v2
    state "enabled · 배치 허용" as ENABLED
    state "disabled · 배치 제외" as DISABLED
    ENABLED --> DISABLED: --disable
    DISABLED --> ENABLED: --enable
```

`openstack compute service set`으로 바꾸는 값입니다. 서비스가 `up`이어도 `disabled`이면 새 VM을 배치하지 않습니다.

기본값은 Nova 설정 `report_interval=10`, `service_down_time=60`입니다([nova/conf/service.py](https://opendev.org/openstack/nova/src/branch/master/nova/conf/service.py)).

## 4. 기능 한눈에

| 점검·대응 기능 | 명령 | 정상 값 |
| --- | --- | --- |
| Nova 프로세스 상태 | `openstack compute service list` | scheduler·conductor·compute 모두 `up` |
| 네트워크 에이전트 상태 | `openstack network agent list` | OVN controller·metadata agent `Alive` = `:-)` |
| Cinder 서비스 상태 | `openstack volume service list` | cinder-scheduler·cinder-volume `up` |
| 서비스 주소록 | `openstack endpoint list` | 서비스마다 public·internal·admin 주소 |
| 서버 요청 기록 | `openstack server event list <서버>` | 요청마다 Request ID |
| 서비스 로그 | `sudo journalctl -u devstack@<unit>` | 요청 ID로 grep |
| 메시지 큐 적체 | `sudo rabbitmqctl list_queues name messages consumers` | messages가 쌓이지 않음 |
| compute 노드 배치 제외 | `openstack compute service set --disable <host> nova-compute` | 점검 중 새 VM이 오지 않음 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　서비스별 상태와 요청 기록 → 첫 실패 지점과 복구 증거

1. **Skydive에 요청** “이 실습에서 ‘서비스별 상태와 요청 기록’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 7-1. 4개 명령으로 상태 점검’입니다.
3. **결과 확인** **첫 실패 지점과 복구 증거**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** RabbitMQ가 멈췄는데 openstack server list는 되는 이유는?

실행기 계획 · 실행 후 직접 확인 12 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 7-1. 4개 명령으로 상태 점검

```bash
source ~/devstack/openrc admin admin
openstack compute service list        # nova-scheduler, nova-conductor, nova-compute: State up?
openstack network agent list          # OVN controller, metadata agent: Alive?
openstack volume service list         # cinder-scheduler, cinder-volume: up?
openstack endpoint list -c "Service Name" -c Interface -c URL   # 카탈로그 정상?
```

`State down`은 "그 서비스가 일정 시간(Nova 기본 60초) 동안 DB에 생존 신호를 남기지 않았다"는 뜻입니다. 프로세스가 살아 있어도 RabbitMQ나 DB에 연결하지 못하면 down으로 보일 수 있습니다.

### LAB 7-2. VM 생성 하나를 4개 서비스 로그에서 찾기

```bash
source ~/devstack/openrc demo demo
IMG=$(openstack image list -f value -c Name | grep -m1 cirros)
openstack --debug server create --image "$IMG" --flavor m1.tiny --network private ops-vm 2>&1 \
  | grep -i -m1 "x-openstack-request-id"
REQ=req-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx       # 위 출력의 값으로 바꿉니다

sudo journalctl -u devstack@n-api        --since "10 min ago" | grep "$REQ" | head -3
sudo journalctl -u devstack@n-super-cond --since "10 min ago" | grep "$REQ" | head -3
sudo journalctl -u devstack@n-sch        --since "10 min ago" | grep "$REQ" | head -3
sudo journalctl -u devstack@n-cpu        --since "10 min ago" | grep "$REQ" | head -5
```

예상: 같은 ID가 네 서비스 로그에 모두 나타나고, 시간 순서대로 읽으면 00 강의의 시퀀스 다이어그램(접수 → 배치 → 생성)과 같은 흐름이 보입니다. Neutron·Cinder 로그에는 자기 요청 ID가 따로 찍히므로, VM UUID나 포트 ID로 이어서 찾습니다.

```bash
SID=$(openstack server show ops-vm -f value -c id)
sudo journalctl -u devstack@q-svc --since "10 min ago" | grep "$SID" | head -3
```

### 장애 훈련 준비

각 훈련은 **예측 → 멈추기 → 관찰 → 복구 → 확인** 순서입니다. 멈추기 전에 반드시 예측을 먼저 적습니다. 한 번에 하나만 멈추고, 복구를 확인한 뒤 다음 훈련으로 넘어갑니다.

준비: 이미 실행 중인 VM 하나에 FIP를 붙이고, 다른 터미널에서 계속 ping을 띄워 둡니다. 이 ping이 data plane이 살아 있는지 보여 주는 계기판입니다.

```bash
source ~/devstack/openrc demo demo
openstack security group rule list default --protocol icmp | grep -q icmp || \
  openstack security group rule create --proto icmp default
FIP=$(openstack floating ip create public -f value -c floating_ip_address)
openstack server add floating ip ops-vm "$FIP"
echo "FIP=$FIP"
```

다른 터미널을 열어 ping을 계속 띄워 둡니다.

<!-- lab: skip reason="다른 터미널에서 계속 실행하는 ping" -->
```bash
ping "$FIP"
```

### LAB 7-3. RabbitMQ 멈추기 — "메신저가 끊기면"

**예측해 보기:** 기존 VM의 ping은? `openstack server list`는? 새 VM 생성은?

```bash
sudo systemctl stop rabbitmq-server
openstack server list                                      # DB만 읽으므로 대체로 동작
timeout 60 openstack server create --image "$IMG" --flavor m1.tiny --network private ops-mq || echo "응답 없음/실패"
openstack server list                                      # ops-mq 가 BUILD 에 멈춰 있을 수 있음
sudo journalctl -u devstack@n-api --since "3 min ago" | grep -iE "amqp|rabbit|messaging" | tail -5
```

**관찰:** ping은 계속됩니다. 조회(API → DB)는 되지만, 서비스 사이에 일을 넘겨야 하는 작업(생성, 삭제, 재시작)은 멈춥니다.

```bash
sudo systemctl start rabbitmq-server
sleep 30; openstack compute service list                   # 모두 up 으로 돌아오는지
openstack server list                                      # ops-mq 상태 확인 후 정리
openstack server delete ops-mq 2>/dev/null
```

### LAB 7-4. nova-compute 멈추기 — "노드 관리인이 자리를 비우면"

**예측해 보기:** 이 노드에서 돌던 VM은? 새 VM은 어떤 에러가 나나?

```bash
sudo systemctl stop devstack@n-cpu
sleep 70
source ~/devstack/openrc admin admin
openstack compute service list --service nova-compute      # State down
sudo virsh list                                            # VM 프로세스는 그대로 실행 중
source ~/devstack/openrc demo demo
openstack server create --image "$IMG" --flavor m1.tiny --network private --wait ops-nc || true
openstack server show ops-nc -c status -c fault            # ERROR, No valid host
openstack server stop ops-vm; sleep 20; openstack server show ops-vm -c status   # 요청이 처리되지 않음
```

**관찰:** VM은 libvirt/QEMU 프로세스라 nova-compute 없이도 계속 돕니다(ping 유지). 하지만 그 노드에 대한 새 배치·정지·재시작 같은 명령은 처리되지 않고, scheduler는 down인 노드를 후보에서 뺍니다.

```bash
sudo systemctl start devstack@n-cpu
sleep 70; openstack server show ops-vm -c status          # 쌓인 요청이 처리되는지 확인
openstack server start ops-vm 2>/dev/null
openstack server delete ops-nc
```

### LAB 7-5. ovn-controller 멈추기 — "스위치 설정 담당이 자리를 비우면"

**예측해 보기:** 기존 ping은? 새 포트는?

```bash
OVNC=$(systemctl list-units --type=service --no-legend '*ovn-controller*' | awk '{print $1}' | head -1)
echo "$OVNC"
sudo systemctl stop "$OVNC"
openstack port create --network private ops-port
sleep 10; openstack port show ops-port -c status           # DOWN
sudo ovs-ofctl dump-flows br-int | wc -l                   # 이미 설치된 흐름은 남아 있음
```

**관찰:** OVS에 이미 설치된 흐름으로 기존 트래픽(ping)은 계속 흐릅니다. 하지만 새 포트, 바뀐 보안 그룹 규칙은 노드에 반영되지 않습니다. 이 상태에서 VM을 만들면 Nova가 "포트 준비 완료" 신호를 기다리다 시간 초과(기본 300초)로 ERROR가 됩니다.

```bash
sudo systemctl start "$OVNC"
openstack port delete ops-port
```

### LAB 7-6. cinder-volume 멈추기 — "공장이 문을 닫으면"

```bash
sudo systemctl stop devstack@c-vol
sleep 70
source ~/devstack/openrc admin admin
openstack volume service list                             # cinder-volume down
source ~/devstack/openrc demo demo
openstack volume create --size 1 ops-vol; sleep 10
openstack volume show ops-vol -c status                   # error
sudo journalctl -u devstack@c-sch --since "3 min ago" | grep -iE "no valid|backend" | tail -3
sudo systemctl start devstack@c-vol
openstack volume delete ops-vol
```

**관찰:** scheduler가 보낼 backend가 없어 `No valid backend`로 `error`가 됩니다. 이미 VM에 붙어 있던 볼륨은 iSCSI 연결이 유지되므로 I/O가 계속됩니다(cinder-volume은 연결을 "만드는" 쪽이지 데이터가 지나가는 길이 아님).

#### 훈련 결과 정리표 (직접 채우기)

| 멈춘 것 | 기존 VM ping | 조회 API | 새 VM/포트/볼륨 | 에러 메시지·위치 |
| --- | --- | --- | --- | --- |
| RabbitMQ | | | | |
| nova-compute | | | | |
| ovn-controller | | | | |
| cinder-volume | | | | |

### LAB 7-7. 정리

```bash
openstack floating ip delete "$FIP"
openstack server delete --wait ops-vm
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 서비스 하나를 멈추면 그 기능 전체가 정지 | DevStack은 1대에 control·compute·network·storage 전부, 고가용성 없음 | 훈련은 한 번에 하나만. 운영은 API 여러 대 + 로드 밸런서, MySQL Galera, RabbitMQ 클러스터, OVN RAFT(그림 7-2) |
| 멈춘 직후 `State`가 계속 `up` | `service_down_time` 기본 60초 동안은 마지막 생존 신호가 유효 | 관찰 전에 70초 기다리기 |
| ovn-controller가 멈춘 동안 새 VM은 약 5분 뒤 `ERROR` | Nova가 포트 연결 이벤트를 `vif_plugging_timeout`(기본 300초)까지 기다림 | 훈련 중 VM을 만들었다면 복구 후 삭제하고 다시 생성 |
| 요청 ID가 Neutron·Cinder 로그로 이어지지 않음 | 두 서비스는 자기 요청 ID를 새로 발급 | 서버 UUID·포트 ID·시간대로 이어 찾기 |
| 재부팅하면 `br-ex` IP(172.24.4.1)·LVM loop 장치가 사라질 수 있음 | DevStack은 재부팅 후 상태를 보장하는 설정 관리가 없음 | 훈련 전 VM 스냅샷, 깨지면 `./unstack.sh` 후 `./stack.sh`. 운영은 설정 관리 도구가 보장 |
| 업그레이드는 지우고 다시 설치 | DevStack은 릴리스 간 데이터 이전을 하지 않음 | 운영은 릴리스별 업그레이드 절차, 롤링 업그레이드 |
| 쉬운 비밀번호, HTTP | 학습 편의를 위한 기본값 | 운영은 TLS, 비밀 관리, 정책 강화 |
| 로그가 노드마다 journald에 흩어짐 | 중앙 수집 구성이 없음 | 운영은 중앙 로그 수집·검색, 지표·알림([심화 01](../advanced/01-kolla-deployment-observability.md)) |

## 7. 문제 해결

**VM `ERROR` + `No valid host`**

배치에 필요한 자원이 부족하거나 nova-compute가 `down`인지 확인합니다.

1. `openstack compute service list`
2. `openstack allocation candidate list --resource VCPU=1 --resource MEMORY_MB=512`
3. `journalctl -u devstack@n-sch`

**VM `BUILD`에서 멈춤**

가능한 원인은 RabbitMQ 적체·끊김, nova-compute 응답 없음, 포트 대기입니다.

1. `rabbitmqctl list_queues name messages consumers` (쌓인 큐)
2. `journalctl -u devstack@n-cpu`
3. `openstack port list --server VM` (포트 DOWN?)

**VM `ERROR` + `VirtualInterfaceCreateException`**

포트 연결을 300초 넘게 기다렸다면 ovn-controller의 상태를 확인합니다.

1. `openstack network agent list`
2. `ovn-controller` 상태
3. `journalctl -u devstack@q-svc`

**401 / 403**

토큰이 만료됐거나 openrc가 적용되지 않았을 수 있습니다. 사용자에게 필요한 역할이 있는지도 확인합니다.

1. 토큰·openrc 확인 (01 강의)
2. `openstack role assignment list --user U --names`
3. `journalctl -u devstack@keystone`

**모든 명령이 느림**

가능한 원인은 RabbitMQ 메시지 적체, DB 연결 부족입니다.

1. `rabbitmqctl list_queues`(쌓인 메시지)
2. DB 연결 수
3. API 로그의 처리 시간

**볼륨 `error`**

가능한 원인은 cinder-volume `down`, LVM 볼륨 그룹 공간 부족입니다.

1. `openstack volume service list`
2. `sudo vgs`
3. `journalctl -u devstack@c-vol`

중앙 로그 수집과 검색, 지표와 알림은 [온프레미스 모니터링](../../../observability/onprem-monitoring/README.md) 코스에서 직접 구성합니다. 이 강의의 4개 점검 명령을 blackbox·textfile 지표로 상시화하고, 서비스 로그를 Alloy로 Loki에 모아 요청 ID로 검색하며, [10 장애 훈련](../../../observability/onprem-monitoring/lessons/10-incident-drills.md) 방식으로 감지 시간을 잴 수 있습니다.

DevStack은 **구조와 흐름을 배우는 도구**입니다. 운영을 위한 설치 도구는 Kolla-Ansible, OpenStack-Ansible 등이 있으며 [멀티노드 LAB](../labs/multinode.md)과 [자동화 LAB](../labs/automation.md)에서 다룹니다.

## 확인 문제

1. RabbitMQ가 멈췄는데 `openstack server list`는 되는 이유는?
2. nova-compute가 down인데 그 노드의 VM에 ping이 되는 이유는? 이 상태에서 하면 안 되는 판단은?
3. 새 VM이 5분쯤 뒤 `VirtualInterfaceCreateException`으로 ERROR가 됐습니다. 어느 서비스부터 보나요?
4. 요청 ID로 Nova 로그는 이어지는데 Neutron 로그에서는 같은 ID가 안 보입니다. 무엇으로 이어서 찾나요?

<details><summary>답 보기</summary>

1. 목록 조회는 nova-api가 DB를 직접 읽어 처리합니다. 서비스 사이의 메시지 전달이 필요 없습니다.
2. VM은 QEMU 프로세스로 hypervisor에서 독립적으로 실행되기 때문입니다. "VM이 살아 있으니 노드는 정상"이라고 판단하면 안 됩니다. 새 배치·조작이 모두 막혀 있습니다.
3. Nova가 Neutron의 "포트 준비 완료" 신호를 못 받은 것이므로, `openstack network agent list`와 해당 노드의 ovn-controller, `q-svc` 로그를 봅니다.
4. VM UUID, 포트 ID, 시간대로 이어서 찾습니다.

</details>

---

[← 06 Cinder](06-cinder.md) · [학습 순서](../learning-path.md) · [다음: 심화 01 Kolla 배포 →](../advanced/01-kolla-deployment-observability.md)
