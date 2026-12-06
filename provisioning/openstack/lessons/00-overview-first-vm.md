# 00. OpenStack 한눈에 보기와 첫 VM

[학습 순서](../learning-path.md) · [다음: 01 Keystone →](01-keystone.md)

[과정](../curriculum.md) · [DevStack 설치](../devstack-setup.md) · [용어 사전](../glossary.md)

이 강의를 마치면 다음을 할 수 있습니다.

- OpenStack을 이루는 핵심 서비스 7개가 각각 무엇을 맡는지 설명합니다. 각 서비스는 01~06강에서 하나씩 깊게 다룹니다.
- `openstack server create` 한 번이 어떤 서비스를 어떤 순서로 거쳐 VM이 되는지 그림으로 그립니다.
- DevStack에서 첫 VM을 만들고, 그 요청을 서비스 로그에서 직접 따라갑니다.

준비: [DevStack 설치](../devstack-setup.md)를 끝내 `openstack compute service list`가 모두 `up`인 상태.

<a id="architecture"></a>
## 1부 — OpenStack은 어떤 서비스들로 이루어져 있나

### 1. 한 장으로 보는 구조

OpenStack은 하나의 프로그램이 아니라 **REST API로 서로를 호출하는 서비스 묶음**입니다. 사용자(CLI·Horizon)는 각 서비스의 API를 부르고, 서비스끼리도 API나 메시지 큐(RabbitMQ)로 대화합니다.

**그림 0-1. 논리 구조: 서비스 사이의 호출 관계**

```mermaid
flowchart TB
    USER["사용자<br/>openstack CLI · Horizon"]
    subgraph CP["Control plane (자원을 관리하는 쪽)"]
        KS["Keystone<br/>인증 · 서비스 목록"]
        GL["Glance<br/>이미지"]
        NOVA["Nova<br/>api · conductor · scheduler"]
        PL["Placement<br/>자원 재고 · 할당"]
        NEU["Neutron<br/>네트워크 · 포트"]
        CIN["Cinder<br/>블록 볼륨"]
        DB[("MySQL")]
        MQ{{"RabbitMQ"}}
    end
    subgraph DP["Compute 노드 (VM이 실제로 도는 쪽)"]
        NC["nova-compute"]
        LV["libvirt / KVM"]
        OVN["OVN controller · OVS"]
        VM["게스트 VM"]
    end
    USER --> KS
    USER --> NOVA
    NOVA <--> MQ <--> NC
    NOVA --> PL
    NOVA --- DB
    NC --> GL
    NC --> NEU
    NC --> CIN
    NC --> LV --> VM
    NEU --> OVN --> VM
```

DevStack all-in-one에서는 이 모든 것이 VM 한 대에 함께 떠 있지만, 역할은 위처럼 나뉘어 있습니다. 실제 운영 환경에서는 Control plane이 별도 Controller 노드에, nova-compute·OVN controller가 각 Compute 노드에 설치됩니다.

**그림 0-2. 물리 구조: 이 코스의 DevStack all-in-one 배치**

```mermaid
flowchart TB
    USER["Windows PC<br/>브라우저·SSH"]
    subgraph HV["Hyper-V 등 가상화 (Windows PC 안)"]
        subgraph HOST["DevStack VM: Ubuntu 24.04 (8 vCPU · 16GiB 제안)"]
            UNITS["systemd 유닛 devstack@*<br/>keystone · g-api · n-* · placement-api · q-svc · c-*"]
            DB[("MySQL<br/>서비스별 DB")]
            MQ["RabbitMQ"]
            OVS["OVN · OVS<br/>br-int · br-ex"]
            LVM[("LVM 볼륨 그룹<br/>Cinder 디스크")]
            subgraph KVM["libvirt / QEMU (중첩 가상화)"]
                GUEST["게스트 VM<br/>cirros"]
            end
        end
    end
    USER -->|"SSH · Horizon :80"| UNITS
    UNITS -->|"SQL"| DB
    UNITS -->|"AMQP :5672"| MQ
    UNITS -->|"VM 생성"| GUEST
    OVS -->|"tap 포트 패킷"| GUEST
    LVM -.->|"iSCSI 연결"| GUEST
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class UNITS,MQ,OVS,GUEST proc
    class DB,LVM store
    class USER ext
```

### 2. 서비스별 역할

| 서비스 | 맡은 일 | 관리하는 객체 | 대표 명령 | DevStack 유닛 |
| --- | --- | --- | --- | --- |
| [Keystone](01-keystone.md) | 사용자 인증, 토큰 발급, 서비스 주소록(catalog) 제공 | user, project, role, endpoint | `openstack token issue` | `keystone` |
| [Glance](02-glance.md) | VM 디스크 이미지 등록·보관·전달 | image | `openstack image list` | `g-api` |
| [Nova](03-nova.md) | VM 생성·삭제·재시작 등 수명 관리 | server, flavor, keypair | `openstack server create` | `n-api`, `n-sch`, `n-cond…`, `n-cpu` |
| [Placement](04-placement.md) | 각 호스트의 CPU·RAM·디스크 재고와 할당 기록 | resource provider, allocation | `openstack resource provider list` | `placement-api` |
| [Neutron](05-neutron.md) | 가상 네트워크·서브넷·라우터·포트·보안 그룹 | network, subnet, router, port, security group, floating IP | `openstack network list` | `q-svc` (+ OVN) |
| [Cinder](06-cinder.md) | VM에 붙였다 뗐다 하는 블록 볼륨 | volume, snapshot | `openstack volume create` | `c-api`, `c-sch`, `c-vol` |
| Horizon | 위 API를 쓰는 웹 화면 | (자체 객체 없음) | 브라우저 `/dashboard` | apache |

공통 인프라도 알아 둡니다. **MySQL**에는 각 서비스가 자기 DB를 두고 상태를 저장합니다. **RabbitMQ**는 Nova·Cinder처럼 내부에 여러 프로세스가 있는 서비스가 프로세스끼리 일을 넘길 때(RPC) 씁니다. **memcached**는 토큰 검증 결과 등을 캐시합니다.

### 3. Nova 안쪽: 프로세스 4개 (자세히는 [03 Nova](03-nova.md))

Nova는 VM 생성을 여러 프로세스로 나눠 처리합니다([Nova 아키텍처](https://docs.openstack.org/nova/latest/admin/architecture.html)).

| 프로세스 | 하는 일 |
| --- | --- |
| nova-api | HTTP 요청을 받고 인증·권한·quota를 확인한 뒤 작업을 큐에 넘김 |
| nova-scheduler | VM을 놓을 호스트를 고름. Placement에 "이 크기를 받을 수 있는 호스트"를 묻고 필터로 거름 |
| nova-conductor | 생성·이동 같은 여러 단계 작업을 조율하고, compute 노드 대신 DB에 접근 |
| nova-compute | 각 hypervisor 호스트에서 실행. 이미지 받기, 포트 연결, libvirt로 VM 시작 |

nova-compute가 DB에 직접 접근하지 않고 conductor를 거치는 이유는 보안(Compute 노드가 털려도 DB 자격증명이 없음)과 업그레이드 호환성 때문입니다.

### 4. `openstack server create`가 VM이 되기까지

**그림 0-3. 동작 흐름: `openstack server create`가 VM이 되기까지**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자 CLI
    participant K as Keystone
    participant A as nova-api
    participant C as nova-conductor
    participant S as nova-scheduler
    participant P as Placement
    participant N as nova-compute
    participant G as Glance
    participant Q as Neutron (OVN)
    participant L as libvirt
    U->>K: 토큰 요청 (user / password / project)
    K-->>U: 토큰 + 서비스 주소록
    U->>A: POST /servers (image, flavor, network)
    A-->>U: 202 Accepted, server id, status BUILD
    A->>C: (RPC) 생성 작업 전달
    C->>S: (RPC) 놓을 호스트 선택 요청
    S->>P: 이 flavor를 받을 수 있는 후보?
    P-->>S: 후보 호스트 목록
    S->>P: 선택한 호스트에 자원 할당 기록
    S-->>C: 호스트 결정
    C->>N: (RPC) build_and_run_instance
    N->>G: 이미지 다운로드 (호스트에 캐시)
    N->>Q: 포트 생성 · 호스트에 바인딩
    N->>L: VM 정의 · 시작
    Q-->>N: 포트 연결 완료 이벤트
    N-->>U: (조회 시) status ACTIVE
```

읽는 포인트:

- **2~4단계:** 사용자는 202 응답을 받는 순간 돌아갑니다. 이때 VM은 아직 없습니다. CLI가 `BUILD`를 보여 주는 이유입니다.
- **7~10단계:** `NoValidHost` 오류는 여기서 납니다. 후보가 없다는 뜻이고, nova-scheduler 로그에서 어떤 필터가 후보를 다 지웠는지 보입니다.
- **12~15단계:** 이미지·네트워크·hypervisor 문제는 nova-compute 로그에 남습니다. 서버가 `ERROR`가 되면 `openstack server show`의 `fault` 필드에 요약이 들어갑니다.
- **ACTIVE의 의미:** Nova가 VM을 켰다는 뜻입니다. 게스트 OS가 다 부팅됐는지, SSH가 되는지는 별개라서 2부에서 직접 확인합니다.

### 5. 상태값 세 가지

`openstack server show`에는 상태가 여러 개 나옵니다.

| 필드 | 뜻 | 예 |
| --- | --- | --- |
| `status` | 사용자용 요약 | `BUILD` → `ACTIVE`, 실패 시 `ERROR` |
| `OS-EXT-STS:task_state` | 지금 진행 중인 작업 | `scheduling`, `networking`, `spawning`, 끝나면 비어 있음 |
| `OS-EXT-STS:power_state` | hypervisor가 본 전원 상태 | `Running`, `Shutdown` |

`task_state`가 어디서 멈췄는지 보면 위 순서도의 몇 번째 단계에서 막혔는지 바로 좁힐 수 있습니다.

### LAB 1-1. 설치된 서비스 둘러보기

DevStack VM에서 `stack` 사용자로 실행합니다.

```bash
source ~/devstack/openrc admin admin

# Keystone이 알려 주는 서비스 주소록
openstack catalog list

# Nova 프로세스 상태 (scheduler · conductor · compute)
openstack compute service list

# Placement가 아는 이 호스트의 재고
# (명령이 없다는 오류가 나면: pip install osc-placement)
openstack resource provider list
openstack resource provider inventory list "$(openstack resource provider list -f value -c uuid | head -1)"

# 리눅스 프로세스로는 어떻게 보이나
sudo systemctl list-units 'devstack@*' --no-pager
```

예상 결과:

```text
$ openstack compute service list -c Binary -c Host -c State
+----------------+----------+-------+
| Binary         | Host     | State |
+----------------+----------+-------+
| nova-scheduler | devstack | up    |
| nova-conductor | devstack | up    |
| nova-compute   | devstack | up    |
+----------------+----------+-------+
```

`inventory list`에서 `VCPU`, `MEMORY_MB`, `DISK_GB`의 `total`이 DevStack VM에 준 자원과 비슷한지 비교해 봅니다. 이 숫자가 scheduler가 쓰는 "재고"입니다.

확인 질문:

1. `catalog list`에 나온 주소 중 Nova의 것은 무엇이며, CLI는 이 주소를 어떻게 알게 되나요?
2. `devstack@n-cpu`를 멈추면 `compute service list`의 어느 줄이 바뀔까요? 실제로 `sudo systemctl stop devstack@n-cpu` 후 1분 뒤 확인하고, `start`로 되돌립니다.

<a id="first-vm"></a>
## 2부 — 첫 VM을 만들고 요청을 따라가기

### LAB 1-2. VM 생성과 접속

일반 사용자 `demo`로 진행합니다. 관리자 권한 없이도 VM을 만들 수 있다는 것을 확인하는 단계입니다.

```bash
source ~/devstack/openrc demo demo

# 1) 재료 확인: 이미지 · 크기 · 네트워크
openstack image list
openstack flavor list
openstack network list

# 2) 접속을 허용하는 보안 그룹 규칙 (기본 그룹은 들어오는 트래픽을 막음)
openstack security group rule create --proto icmp default
openstack security group rule create --proto tcp --dst-port 22 default

# 3) SSH 키 등록
ssh-keygen -t ed25519 -N '' -f ~/.ssh/lab-key
openstack keypair create --public-key ~/.ssh/lab-key.pub lab-key

# 4) VM 생성
IMAGE=$(openstack image list -f value -c Name | grep -m1 cirros)
openstack server create --image "$IMAGE" --flavor m1.tiny \
  --network private --key-name lab-key vm1

# 5) 상태가 ACTIVE가 될 때까지 몇 번 확인 (보통 1분 이내)
openstack server show vm1 -c status -c OS-EXT-STS:task_state -c addresses
```

`task_state`가 `scheduling` → `networking` → `spawning` → 빈 값으로 바뀌는 모습을 볼 수 있으면, 위 순서도의 단계를 실제로 본 것입니다.

외부에서 접속하려면 `public` 망의 Floating IP를 붙입니다.

```bash
FIP=$(openstack floating ip create public -f value -c floating_ip_address)
openstack server add floating ip vm1 "$FIP"
ping -c 3 "$FIP"
```

VM 안으로 들어가 봅니다. 게스트 안에서 `hostname`, `ip addr`를 실행하고 `exit`로 나옵니다.

<!-- lab: skip reason="VM 안으로 들어가는 대화형 SSH" -->
```bash
ssh -i ~/.ssh/lab-key cirros@"$FIP"
```

예상: ping 응답 3개, SSH 접속 후 프롬프트가 `$`로 바뀜. cirros는 키 없이도 사용자 `cirros` / 비밀번호 `gocubsgo`로 콘솔 로그인할 수 있습니다(`openstack console url show vm1`).

### LAB 1-3. 방금 요청을 로그에서 따라가기

모든 API 요청에는 `req-`로 시작하는 요청 ID가 붙고, Nova는 이 ID를 내부 RPC까지 넘깁니다. 그래서 ID 하나로 여러 프로세스의 로그를 이을 수 있습니다.

```bash
# vm1을 만든 요청의 ID
openstack server event list vm1
REQ=$(openstack server event list vm1 -f value -c "Request ID" | tail -1)

# 같은 ID가 남은 로그를 서비스별로 보기
sudo journalctl -u devstack@n-api   --since "30 min ago" --no-pager | grep "$REQ" | head -5
sudo journalctl -u devstack@n-sch   --since "30 min ago" --no-pager | grep "$REQ" | head -5
sudo journalctl -u devstack@n-cpu   --since "30 min ago" --no-pager | grep "$REQ" | head -20
```

`n-sch` 로그에서는 호스트를 고른 기록(`Selected host` 류의 메시지)을, `n-cpu` 로그에서는 이미지·네트워크 준비와 `Took N seconds to build instance` 메시지를 찾아봅니다. 찾은 줄을 순서도의 단계 번호와 짝지어 적으면 1부의 그림이 실제 로그로 확인됩니다.

### LAB 1-4. 일부러 실패시켜 보기

배운 순서도로 실패 위치를 예측하고 확인합니다.

먼저 관리자로 실험용 flavor 두 개를 만듭니다. `demo` 프로젝트의 기본 RAM quota는 보통 51200MB이고, DevStack VM의 RAM은 그보다 훨씬 작다는 점을 이용합니다.

```bash
source ~/devstack/openrc admin admin
openstack flavor create --ram 999999 --disk 1 --vcpus 1 over-quota   # quota보다 큼
openstack flavor create --ram 40000  --disk 1 --vcpus 1 over-host    # quota 안, 호스트 재고보다 큼
source ~/devstack/openrc demo demo
openstack quota show -c ram -c cores    # 내 프로젝트의 한도 확인
```

| 실험 | 명령 | 예상 결과 | 어디서 확인 |
| --- | --- | --- | --- |
| 없는 이미지 | `openstack server create --image no-such --flavor m1.tiny --network private bad1` | 즉시 오류, Nova에 요청이 가지 않음 | CLI가 Glance에서 이름을 찾지 못함 |
| quota 초과 | `... --flavor over-quota ... bad2` | 즉시 `Quota exceeded` 오류, 서버가 만들어지지 않음 | nova-api 단계(순서도 3) |
| 호스트 재고 부족 | `... --flavor over-host ... bad3` | 서버가 만들어진 뒤 `ERROR`, fault에 `No valid host` | `openstack server show bad3 -c fault`, `n-sch` 로그(순서도 7~10) |
| SSH 규칙 삭제 | `openstack security group rule list default` 로 22번 규칙 ID 확인 후 `openstack security group rule delete <ID>` | ping은 되고 SSH는 timeout | Neutron 보안 그룹. VM은 계속 ACTIVE |

두 번째와 세 번째 실험은 둘 다 "VM이 안 만들어졌다"로 보이지만 거절되는 위치가 다릅니다. quota는 프로젝트에 정한 한도라서 API가 바로 막고, `No valid host`는 실제로 놓을 곳을 찾다가 실패한 것입니다. 해결책도 다릅니다(quota 상향 vs 호스트 자원 추가).

마지막 실험에서 VM 상태는 그대로 `ACTIVE`인데 접속만 안 됩니다. "ACTIVE ≠ 서비스 정상"을 직접 확인하는 실험입니다. 규칙을 다시 추가해 SSH가 돌아오는지 확인합니다.

더 실제에 가까운 웹 서버 VM, 볼륨, 정상 기준선 기록은 [첫 클라우드 LAB](../labs/first-cloud.md)에서 이어집니다. 장애를 하나씩 넣고 회복하는 연습은 [사건 두 개](../labs/incidents.md)에서 합니다.

### 정리

```bash
openstack server delete vm1 bad3 --wait
openstack floating ip delete "$FIP"
source ~/devstack/openrc admin admin && openstack flavor delete over-quota over-host
```

### 확인 문제

1. Horizon(웹 화면) 프로세스를 재시작하면 이미 실행 중인 vm1의 SSH 접속도 끊길까요? 위 구조도의 어느 경로를 근거로 답하나요?
2. `NoValidHost`와 quota 초과 오류는 순서도의 어느 단계에서 각각 발생하나요?
3. VM이 `ACTIVE`인데 ping이 안 될 때, 먼저 확인할 것 세 가지를 순서대로 적어 보세요.

<details><summary>답 보기</summary>

1. 끊기지 않습니다. Horizon은 API를 부르는 클라이언트일 뿐이고, VM의 패킷은 OVN·OVS를 거쳐 게스트로 직접 갑니다(Control plane과 data plane은 분리).
2. quota 초과는 nova-api가 요청을 받을 때(3단계) 바로 거절합니다. `NoValidHost`는 scheduler가 Placement 후보를 걸렀는데 남은 호스트가 없을 때(7~10단계) 나며, 서버는 만들어진 뒤 `ERROR`가 됩니다.
3. 예: 보안 그룹에 ICMP 허용 규칙이 있는가 → Floating IP가 서버 포트에 연결됐는가 → 게스트가 IP를 받았는가(콘솔 로그 `openstack console log show vm1`).

</details>

---

[학습 순서](../learning-path.md) · [다음: 01 Keystone →](01-keystone.md)
