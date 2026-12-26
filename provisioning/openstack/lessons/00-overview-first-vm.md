# 00. OpenStack 한눈에 보기와 첫 VM

[학습 순서](../learning-path.md) · [다음: 01 Keystone →](01-keystone.md)

가상 머신을 한 대 만들었습니다. 목록에는 `ACTIVE`라고 뜨는데, 막상 원격으로 접속하려고 하니 응답이 없습니다. 가상 머신이 켜진 걸 확인했는데도 왜 접속이 안 될까요?

OpenStack에서 가상 머신의 실행을 맡는 서비스와 네트워크로 어떤 연결을 받아들일지 정하는 서비스는 따로 있습니다. 가상 머신이 켜져 있어도 접속에 필요한 길이 막혀 있을 수 있죠.

실습에서는 먼저 `vm1`에 접속해 정상일 때의 모습을 확인합니다. 그다음 실습 환경에서 원격 접속을 허용하던 규칙 하나만 바꾸고, 가상 머신 목록과 접속 결과가 각각 어떻게 달라지는지 보겠습니다. 두 결과를 구분하려면 생성 명령 한 번에 어떤 서비스들이 일을 나눠 맡는지부터 살펴보면 좋습니다.

[과정](../curriculum.md) · [DevStack 설치](../devstack-setup.md) · [용어 사전](../glossary.md)

이 강의를 마치면 다음을 할 수 있습니다.

- OpenStack을 이루는 핵심 서비스 7개가 각각 무엇을 맡는지 설명합니다. 각 서비스는 01~06강에서 하나씩 깊게 다룹니다.
- `openstack server create` 한 번이 어떤 서비스를 어떤 순서로 거쳐 VM이 되는지 그림으로 그립니다.
- DevStack에서 첫 VM을 만들고, 그 요청을 서비스 로그에서 직접 따라갑니다.

준비: [DevStack 설치](../devstack-setup.md)를 끝내 `openstack compute service list`가 모두 `up`인 상태.

<a id="architecture"></a>
## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 서비스 | 부서 | 로그인이나 가상 머신 관리처럼 특정 기능을 맡은 프로그램의 묶음입니다. Keystone과 Nova는 각자 API와 DB를 갖습니다. |
| Control plane | 본사 사무실 | API, 스케줄러, DB, 메시지 큐를 이용해 자원 생성 요청을 처리하고 상태를 관리합니다. |
| Compute 노드 | 공장 | 가상 머신이 실제로 실행되는 서버입니다. 여기서 nova-compute, libvirt, OVS가 함께 동작합니다. |
| 서비스 카탈로그 | 사내 전화번호부 | Keystone이 토큰과 함께 주는 서비스별 API 주소 목록 |
| 이미지 | 설치 CD | Glance에 등록된 VM 디스크 원본(예: cirros) |
| Flavor | 메뉴판 사이즈 | vCPU·RAM·디스크 크기 묶음(예: `m1.tiny`) |
| 포트 | 랜선 꽂는 자리 | Neutron이 VM에 붙여 주는 가상 NIC. IP·MAC·보안 그룹이 여기에 붙음 |
| Floating IP | 대표 번호 | 바깥 망(`public`)에서 VM으로 들어오는 주소. 포트에 연결 |
| 요청 ID | 택배 송장 번호 | API 요청마다 붙는 `req-…`. 여러 서비스 로그를 잇는 열쇠 |
| DevStack | 연습용 모형 | 모든 서비스를 VM 한 대에 설치하는 개발·학습용 스크립트 |

## 2. 구조

OpenStack은 하나의 프로그램이 아니라 **REST API로 서로를 호출하는 서비스 묶음**입니다. 사용자(CLI·Horizon)는 각 서비스의 API를 부르고, 서비스끼리도 API나 메시지 큐(RabbitMQ)로 대화합니다.

### 2-1. 한 장으로 보는 구조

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

### 2-2. 서비스별 역할

| 서비스 | 맡은 일 | 관리하는 객체 | DevStack 유닛 |
| --- | --- | --- | --- |
| [Keystone](01-keystone.md) | 사용자 인증, 토큰 발급, 서비스 주소록(catalog) 제공 | user, project, role, endpoint | `keystone` |
| [Glance](02-glance.md) | VM 디스크 이미지 등록·보관·전달 | image | `g-api` |
| [Nova](03-nova.md) | VM 생성·삭제·재시작 등 수명 관리 | server, flavor, keypair | `n-api`, `n-sch`, `n-cond…`, `n-cpu` |
| [Placement](04-placement.md) | 각 호스트의 CPU·RAM·디스크 재고와 할당 기록 | resource provider, allocation | `placement-api` |
| [Neutron](05-neutron.md) | 가상 네트워크·서브넷·라우터·포트·보안 그룹 | network, subnet, router, port, security group, floating IP | `q-svc` (+ OVN) |
| [Cinder](06-cinder.md) | VM에 붙였다 뗐다 하는 블록 볼륨 | volume, snapshot | `c-api`, `c-sch`, `c-vol` |
| Horizon | 위 API를 쓰는 웹 화면 | (자체 객체 없음) | apache |

공통 인프라도 알아 둡니다. **MySQL**에는 각 서비스가 자기 DB를 두고 상태를 저장합니다. **RabbitMQ**는 Nova·Cinder처럼 내부에 여러 프로세스가 있는 서비스가 프로세스끼리 일을 넘길 때(RPC) 씁니다. **memcached**는 토큰 검증 결과 등을 캐시합니다.

### 2-3. Nova 안쪽: 프로세스 4개 (자세히는 [03 Nova](03-nova.md))

Nova는 VM 생성을 여러 프로세스로 나눠 처리합니다([Nova 아키텍처](https://docs.openstack.org/nova/latest/admin/architecture.html)).

| 프로세스 | 하는 일 |
| --- | --- |
| nova-api | HTTP 요청을 받고 인증·권한·quota를 확인한 뒤 작업을 큐에 넘김 |
| nova-scheduler | VM을 놓을 호스트를 고름. Placement에 "이 크기를 받을 수 있는 호스트"를 묻고 필터로 거름 |
| nova-conductor | 생성·이동 같은 여러 단계 작업을 조율하고, compute 노드 대신 DB에 접근 |
| nova-compute | 각 hypervisor 호스트에서 실행. 이미지 받기, 포트 연결, libvirt로 VM 시작 |

nova-compute가 DB에 직접 접근하지 않고 conductor를 거치는 이유는 보안(Compute 노드가 털려도 DB 자격증명이 없음)과 업그레이드 호환성 때문입니다.

## 3. 동작 흐름

### 3-1. `openstack server create`가 VM이 되기까지

**그림 0-3a. 동작 흐름: VM 생성 요청 접수**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자 CLI
    participant K as Keystone
    participant A as nova-api
    U->>K: 토큰 요청 (user / password / project)
    K-->>U: 토큰 + 서비스 주소록
    U->>A: POST /servers (image, flavor, network)
    A-->>U: 202 Accepted, server id, status BUILD
```

`202 Accepted`는 요청을 접수했다는 뜻입니다. VM은 아직 `BUILD` 상태입니다.

**그림 0-3b. 동작 흐름: 호스트 선택과 자원 예약**

```mermaid
sequenceDiagram
    autonumber
    participant A as nova-api
    participant C as nova-conductor
    participant S as nova-scheduler
    participant P as Placement
    A->>C: (RPC) 생성 작업 전달
    C->>S: (RPC) 놓을 호스트 선택 요청
    S->>P: 이 flavor를 받을 수 있는 후보?
    P-->>S: 후보 호스트 목록
    S->>P: 선택한 호스트에 자원 할당 기록
    S-->>C: 호스트 결정
```

호스트가 정해지면 해당 호스트의 nova-compute가 VM을 시작합니다.

**그림 0-3c. 동작 흐름: 선택한 호스트에서 VM 시작**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자 CLI
    participant C as nova-conductor
    participant N as nova-compute
    participant G as Glance
    participant Q as Neutron (OVN)
    participant L as libvirt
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
- **ACTIVE의 의미:** Nova가 VM을 켰다는 뜻입니다. 게스트 OS가 다 부팅됐는지, SSH가 되는지는 별개라서 LAB 0-2에서 직접 확인합니다.

### 3-2. 상태값 세 가지

`openstack server show`에는 상태가 여러 개 나옵니다.

| 필드 | 뜻 | 예 |
| --- | --- | --- |
| `status` | 사용자용 요약 | `BUILD` → `ACTIVE`, 실패 시 `ERROR` |
| `OS-EXT-STS:task_state` | 지금 진행 중인 작업 | `scheduling` → `networking` → `block_device_mapping` → `spawning`, 끝나면 비어 있음 |
| `OS-EXT-STS:power_state` | hypervisor가 본 전원 상태 | `Running`, `Shutdown` |

**그림 0-4. 상태 변화: 서버 생성 중 status와 task_state**

```mermaid
stateDiagram-v2
    [*] --> BUILD: POST /servers 접수
    state BUILD {
        [*] --> scheduling
        scheduling --> networking: 호스트 결정, 포트 할당 시작
        networking --> block_device_mapping: 루트·볼륨 디스크 준비
        block_device_mapping --> spawning: 이미지·포트 준비 끝
        spawning --> [*]: libvirt가 VM 시작
    }
    BUILD --> ACTIVE: task_state 비움
    BUILD --> ERROR: NoValidHost·포트 연결 시간 초과
    ACTIVE --> SHUTOFF: server stop
    SHUTOFF --> ACTIVE: server start
    ERROR --> [*]: server delete
    ACTIVE --> [*]: server delete
```

`scheduling`은 nova-api가 요청을 접수할 때, 나머지는 nova-compute의 `_build_and_run_instance`가 차례로 기록합니다([nova/compute/manager.py](https://opendev.org/openstack/nova/src/branch/master/nova/compute/manager.py)). 볼륨이 없는 VM도 `block_device_mapping`을 잠깐 거칩니다. `task_state`가 어디서 멈췄는지 보면 위 순서도의 몇 번째 단계에서 막혔는지 바로 좁힐 수 있습니다.

## 4. 기능 한눈에

| 기능 | 담당 서비스 | 대표 명령 |
| --- | --- | --- |
| 로그인·토큰·주소록 | Keystone | `openstack token issue`, `openstack catalog list` |
| VM 이미지 등록·조회 | Glance | `openstack image list`, `openstack image create` |
| VM 생성·정지·삭제 | Nova | `openstack server create`, `openstack server stop`, `openstack server delete` |
| VM 크기 정의 | Nova | `openstack flavor list`, `openstack flavor create` |
| 호스트 재고·할당 조회 | Placement | `openstack resource provider list`, `openstack allocation candidate list` |
| 네트워크·보안 그룹·Floating IP | Neutron | `openstack network list`, `openstack security group rule create`, `openstack floating ip create` |
| 블록 볼륨 | Cinder | `openstack volume create`, `openstack server add volume` |
| 요청 기록 보기 | Nova | `openstack server event list`, `openstack server show -c fault` |
| 웹 화면 | Horizon | 브라우저 `http://<HOST_IP>/dashboard` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　서버 생성 요청 → 요청에 참여한 서비스와 생성된 자원

1. **Skydive에 요청** “이 실습에서 ‘서버 생성 요청’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 0-1. 설치된 서비스 둘러보기’입니다.
3. **결과 확인** **요청에 참여한 서비스와 생성된 자원**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** Horizon(웹 화면) 프로세스를 재시작하면 이미 실행 중인 vm1의 SSH 접속도 끊길까요? 위 구조도의 어느 경로를 근거로 답하나요?

실행기 계획 · 실행 후 직접 확인 6 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 0-1. 설치된 서비스 둘러보기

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
### LAB 0-2. VM 생성과 접속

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

`task_state`가 `scheduling` → `networking` → `block_device_mapping` → `spawning` → 빈 값으로 바뀌는 모습을(그림 0-4) 볼 수 있으면, 위 순서도의 단계를 실제로 본 것입니다.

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

### LAB 0-3. 방금 요청을 로그에서 따라가기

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

`n-sch` 로그에서는 호스트를 고른 기록(`Selected host` 류의 메시지)을, `n-cpu` 로그에서는 이미지·네트워크 준비와 `Took N seconds to build instance` 메시지를 찾아봅니다. 찾은 줄을 그림 0-3의 단계 번호와 짝지어 적으면 동작 흐름이 실제 로그로 확인됩니다.

### LAB 0-4. 일부러 실패시켜 보기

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

### LAB 0-5. 정리

```bash
openstack server delete vm1 bad3 --wait
openstack floating ip delete "$FIP"
source ~/devstack/openrc admin admin && openstack flavor delete over-quota over-host
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 모든 서비스가 VM 한 대에 있음 | DevStack all-in-one은 학습용 배치. HA·노드 분리가 없음 | 구조는 그림 0-1의 역할로 나눠 읽기. 노드 분리는 [07 운영](07-operations.md) 그림 7-2와 [멀티노드 LAB](../labs/multinode.md) |
| 게스트 VM은 중첩 가상화로 실행 | DevStack VM 안에서 다시 KVM을 띄움 | VT-x/AMD-V를 넘겨 주는 설정 확인([DevStack 설치](../devstack-setup.md)). 안 되면 `LIBVIRT_TYPE=qemu`(느림) |
| 재부팅 후 그대로 살아난다는 보장 없음 | 재부팅 내구성을 위한 구성이 아님 | 끄기 전에 VM 스냅샷. 깨지면 `./unstack.sh` 후 `./stack.sh` |
| Floating IP는 DevStack 호스트 안에서만 닿음 | 기본 `public` 망(172.24.4.0/24)이 `br-ex`에만 연결됨 | ping·SSH는 DevStack VM에서 실행 |
| 프로젝트 quota | Nova 기본 한도: 인스턴스 10, vCPU 20, RAM 51200MB | `openstack quota show`로 확인, 관리자가 `openstack quota set`으로 조정 |
| 호스트 재고는 VM에 준 자원만큼 | Placement 재고 = DevStack VM의 vCPU·RAM·디스크(초과 할당 비율 적용) | 작은 flavor(`m1.tiny`)와 cirros 이미지 사용, 안 쓰는 서버는 삭제 |
| `ACTIVE` ≠ 접속 가능 | Nova는 VM을 켰다는 것만 보장. 네트워크·게스트 부팅은 별개 | 보안 그룹·Floating IP·콘솔 로그를 차례로 확인(LAB 0-4) |
| 기본 보안 그룹은 들어오는 트래픽 차단 | 같은 그룹끼리만 허용하는 기본 규칙 | ICMP·22번 규칙을 직접 추가(LAB 0-2) |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `Quota exceeded` 즉시 오류 | 프로젝트 한도 초과. nova-api가 접수 단계(그림 0-3의 3)에서 거절 | `openstack quota show`, `openstack limits show --absolute` |
| `ERROR` + `No valid host` | 후보 호스트 없음(재고 부족, nova-compute `down`) | `openstack server show <서버> -c fault`, `openstack compute service list`, `journalctl -u devstack@n-sch` |
| `BUILD`에서 오래 멈춤 | `task_state`가 멈춘 단계의 서비스 문제 | `openstack server show <서버> -c OS-EXT-STS:task_state`, `journalctl -u devstack@n-cpu` |
| `ACTIVE`인데 ping 안 됨 | 보안 그룹 규칙 없음, Floating IP 미연결, 게스트가 IP를 못 받음 | `openstack security group rule list default`, `openstack server show <서버> -c addresses`, `openstack console log show <서버>` |
| 이미지 이름을 못 찾음 | Glance에 없는 이름. Nova까지 요청이 가지 않음 | `openstack image list` |
| `openstack` 명령이 401 | openrc를 안 읽었거나 토큰 만료 | `source ~/devstack/openrc demo demo`, `openstack token issue` |

## 확인 문제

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
