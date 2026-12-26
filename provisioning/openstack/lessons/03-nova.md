# 03. Nova 딥다이브 — VM의 탄생부터 정리까지

[← 02 Glance](02-glance.md) · [학습 순서](../learning-path.md) · [다음: 04 Placement →](04-placement.md)

[용어 사전](../glossary.md#nova-vm) · [공식 문서](https://docs.openstack.org/nova/2026.1/) · [Nova 아키텍처](https://docs.openstack.org/nova/latest/admin/architecture.html)

가상 머신 생성 요청은 **Nova**가 받습니다. Nova가 실행할 서버를 고르면 그 서버의 하이퍼바이저(KVM)가 가상 머신을 실행합니다. 생성부터 크기 변경, 이동, 삭제까지 두 구성 요소가 맡는 일을 구분합니다.

이 강의를 마치면:

- Nova의 프로세스와 cell 구조를 설명하고, 어떤 작업이 어느 프로세스에서 일어나는지 압니다.
- VM 상태(stop, pause, suspend, shelve 등)마다 자원이 어떻게 되는지 직접 확인합니다.
- VM이 metadata 서비스로 자기 설정을 받아 가는 과정을 게스트 안에서 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Server (instance) | 빌린 컴퓨터 한 대 | Nova가 생성과 종료, 크기 변경, 이동을 관리하는 가상 머신입니다. |
| Flavor | 메뉴판의 사이즈 | 가상 머신의 vCPU 개수, 메모리(MB), 루트 디스크 크기(GB) 등을 정한 사양입니다. |
| Hypervisor | VM 엔진 | 실제 서버에서 가상 머신을 실행합니다. 이 실습에서 Nova는 libvirt를 통해 KVM을 제어합니다. |
| Scheduler | 자리 배정 담당 | VM을 놓을 Compute 노드 선택 |
| Conductor | 현장 감독 | 여러 단계 작업 지휘, Compute 대신 DB 접근 |
| Cell | 지점 | Compute 노드 묶음. 각 cell은 자기 DB와 메시지 큐를 가짐 |
| Metadata service | VM용 안내 데스크 | VM이 `169.254.169.254`로 물어보면 이름·키·user-data를 알려 줌 |
| Server group | 자리 배치 규칙 | "같은 노드에 모아라(affinity)" / "흩어 놓아라(anti-affinity)" |

## 2. 구조

**그림 3-1. 물리 구조: API 레벨과 cell1의 프로세스·DB**

```mermaid
flowchart TB
    subgraph TOP["API 레벨 (전체 공통)"]
        API["nova-api<br/>REST 접수"]
        META["metadata API<br/>VM의 질문에 응답"]
        SCH["nova-scheduler<br/>배치 결정"]
        SC["super conductor<br/>생성 작업 지휘"]
        APIDB[("nova_api DB<br/>flavor, keypair,<br/>어느 cell에 있나")]
        C0[("nova_cell0 DB<br/>배치 실패한 VM")]
    end
    subgraph CELL1["cell1"]
        CC["cell conductor"]
        MQ{{"RabbitMQ"}}
        CDB[("nova_cell1 DB<br/>VM 상세 상태")]
        CPU1["nova-compute<br/>(노드 1)"]
        CPU2["nova-compute<br/>(노드 2)"]
        LV1["libvirt/KVM"]
        LV2["libvirt/KVM"]
    end
    API --> SC --> SCH
    API --- APIDB
    SC --> C0
    SC --> MQ --> CPU1
    MQ --> CPU2
    CPU1 --> LV1
    CPU2 --> LV2
    CPU1 -- "DB 요청은 RPC로" --> CC --- CDB
```

**그림 3-2. 논리 구조: VM 하나를 이루는 객체**

```mermaid
flowchart LR
    INST["Instance (server)<br/>vm_state · task_state"] -->|"크기"| FLV["Flavor<br/>vCPU · RAM · 디스크"]
    INST -->|"루트 디스크 원본"| IMG["Image (Glance)"]
    INST -->|"네트워크"| PORT["Port (Neutron)"]
    INST -->|"추가 디스크"| VOL["Volume attachment (Cinder)"]
    INST -->|"자원 사용 기록"| ALLOC["Allocation (Placement)"]
    MAP["Instance mapping<br/>nova_api DB"] -->|"어느 cell"| CELL["Cell<br/>cell1 DB · MQ 주소"]
    MAP -->|"가리킴"| INST
    HOSTN["Compute host<br/>hypervisor"] -->|"실행"| INST
```

| 프로세스 | 하는 일 | DevStack 유닛 |
| --- | --- | --- |
| nova-api | 요청 접수, 인증 정보 확인, policy·quota 검사, 작업 넘기기 | `devstack@n-api` |
| metadata API | VM이 자기 정보를 물어보는 창구 (OVN 메타데이터 에이전트가 중계) | `devstack@n-api-meta` |
| nova-scheduler | Placement에 후보를 묻고 필터·가중치로 노드 선택 | `devstack@n-sch` |
| super conductor | 생성(build) 작업 지휘, 배치 실패 VM을 cell0에 기록 | `devstack@n-super-cond` |
| cell conductor | cell 안의 작업 조율, compute 대신 DB 읽기·쓰기 | `devstack@n-cond-cell1` |
| nova-compute | 노드에서 이미지 준비·포트 연결·libvirt로 VM 실행, 주기적으로 상태 보고 | `devstack@n-cpu` |

설정은 `/etc/nova/nova.conf`(API·conductor 등)와 `/etc/nova/nova-cpu.conf`(compute)입니다. VM 파일은 Compute 노드의 `/opt/stack/data/nova/instances/<서버 UUID>/`에 있습니다.

**cell을 나누는 이유:** Compute 노드가 수천 대가 되면 DB 하나·메시지 큐 하나로는 감당이 안 됩니다. 그래서 노드를 cell로 묶고 cell마다 DB와 큐를 둡니다. DevStack은 cell1 하나만 씁니다. 스케줄링에 실패한 VM은 어느 cell에도 속하지 못하므로 **cell0**에 기록됩니다.

## 3. 동작 흐름

생성 흐름은 [00 개요의 순서도](00-overview-first-vm.md#3-1-openstack-server-create가-vm이-되기까지)를 다시 봅니다. 여기서는 생성 이후의 **상태 전이**를 봅니다.

**그림 3-3. 상태 변화: VM을 만들었을 때 확인할 상태**

```mermaid
stateDiagram-v2
    [*] --> BUILD: create
    BUILD --> ACTIVE: 성공
    BUILD --> ERROR: 실패
    ACTIVE --> [*]: delete
```

`ACTIVE`가 된 뒤에는 중지 방식에 따라 복귀 명령이 달라집니다.

| 실행한 명령 | 바뀐 상태 | ACTIVE로 돌아가기 |
| --- | --- | --- |
| `stop` | SHUTOFF | `start` |
| `pause` | PAUSED | `unpause` |
| `suspend` | SUSPENDED | `resume` |
| `shelve` 후 오프로드 | SHELVED_OFFLOADED | `unshelve` |
| `resize` | VERIFY_RESIZE | 새 크기는 `confirm`, 이전 크기는 `revert` |

상태마다 **무엇이 남고 무엇이 풀리는지**가 다릅니다. 이 표가 Nova 운영의 핵심입니다.

**메모리와 노드 자원은 남는가**

| 상태 | 게스트 메모리 | 노드 자원(CPU·RAM 예약) |
| --- | --- | --- |
| SHUTOFF (stop) | 사라짐 (전원 끔) | **계속 잡고 있음** |
| PAUSED | RAM에 그대로 | 잡고 있음 |
| SUSPENDED | 디스크에 저장 | 잡고 있음 |
| SHELVED_OFFLOADED | 사라짐 | **반납** |
| 삭제 | 사라짐 | 반납 |

**디스크 위치와 복귀 시간**

| 상태 | 디스크 | 돌아오는 속도 |
| --- | --- | --- |
| SHUTOFF (stop) | 노드에 남음 | 부팅 시간만큼 |
| PAUSED | 노드에 남음 | 즉시 |
| SUSPENDED | 노드에 남음 | 빠름 |
| SHELVED_OFFLOADED | 스냅샷 이미지로 Glance에 보관 | 느림 (다시 배치·이미지 다운로드) |
| 삭제 | 삭제 | — |

"VM을 꺼 두면 자원이 풀린다"는 오해가 많습니다. stop은 자원을 계속 잡고 있어서, 다른 사람이 그 자리에 VM을 만들 수 없습니다. 자원을 돌려주려면 shelve하거나 지워야 합니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 생성 | `openstack server create --image --flavor --network --key-name --user-data` |
| 전원 | `openstack server stop / start / reboot [--hard]` |
| 일시 중지·보관 | `openstack server pause / suspend / shelve` (+ `unpause / resume / unshelve`) |
| 크기 변경 | `openstack server resize --flavor <f> <s>` 후 `openstack server resize confirm <s>` |
| 재설치 | `openstack server rebuild --image <img> <s>` (UUID·IP 유지, 루트 디스크 초기화) |
| 복구 모드 | `openstack server rescue / unrescue` |
| 이동 | `openstack server migrate [--live-migration]` (노드 2대 이상) |
| 콘솔 | `openstack console log show <s>`, `openstack console url show <s>` |
| 배치 규칙 | `openstack server group create --policy anti-affinity <name>` |
| 한도 확인 | `openstack limits show --absolute`, `openstack quota show` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　서버 생성 단계 → 인스턴스 상태와 실패 위치

1. **Skydive에 요청** “이 실습에서 ‘서버 생성 단계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 3-1. 프로세스와 cell 보기’입니다.
3. **결과 확인** **인스턴스 상태와 실패 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 주말 동안 VM 20대를 꺼 두었는데 월요일에 새 VM이 No valid host로 실패합니다. 이유와 해결책은?

실행기 계획 · 실행 후 직접 확인 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ~/devstack/openrc admin admin
IMG=$(openstack image list -f value -c Name | grep -m1 cirros)
NET=$(openstack network show private -f value -c id)
```

### LAB 3-1. 프로세스와 cell 보기

```bash
openstack compute service list
nova-manage cell_v2 list_cells          # cell0, cell1과 각 DB 연결 정보
openstack hypervisor list
openstack hypervisor show "$(openstack hypervisor list -f value -c 'Hypervisor Hostname' | head -1)" \
  -c vcpus -c memory_mb -c local_gb -c running_vms
```

### LAB 3-2. 상태별로 자원이 어떻게 되나

```bash
openstack server create --image "$IMG" --flavor m1.tiny --network "$NET" --wait n-vm1
SID=$(openstack server show n-vm1 -f value -c id)
INST=$(openstack server show n-vm1 -f value -c OS-EXT-SRV-ATTR:instance_name)

check() {
  openstack server show n-vm1 -f value -c status -c OS-EXT-STS:power_state
  sudo virsh list --all | grep "$INST" || echo "(libvirt에 없음)"
  openstack resource provider usage show \
    "$(openstack resource provider list -f value -c uuid | head -1)" 2>/dev/null
}
check                                     # ACTIVE, running
openstack server stop n-vm1;    sleep 10; check   # SHUTOFF, shut off, 사용량 그대로
openstack server start n-vm1;   sleep 15
openstack server pause n-vm1;   sleep 5;  check   # PAUSED, paused
openstack server unpause n-vm1
openstack server suspend n-vm1; sleep 10; check   # SUSPENDED
openstack server resume n-vm1;  sleep 10
openstack server shelve n-vm1;  sleep 30; check   # SHELVED_OFFLOADED, libvirt에 없음, 사용량 감소
openstack image list | grep n-vm1-shelved          # 보관용 스냅샷 이미지
openstack server unshelve n-vm1; sleep 30; check
```

`resource provider usage show`는 [04 Placement](04-placement.md)에서 자세히 다룹니다(명령이 없으면 `pip install osc-placement`). 결과를 위 3장의 표와 비교해 직접 채워 봅니다.

### LAB 3-3. VM 안에서 metadata 보기

```bash
cat > /tmp/userdata.sh <<'EOF'
#!/bin/sh
echo "hello-from-user-data" > /tmp/ud.txt
EOF
openstack server create --image "$IMG" --flavor m1.tiny --network "$NET" \
  --user-data /tmp/userdata.sh --wait n-meta
openstack console log show n-meta | tail -20
```

콘솔(`openstack console url show n-meta`, 사용자 `cirros` / 비밀번호 `gocubsgo`)로 접속해 게스트 안에서 실행합니다.

```sh
curl -s http://169.254.169.254/openstack/latest/meta_data.json   # 이름, UUID, 키 등
curl -s http://169.254.169.254/openstack/latest/user_data         # 위 스크립트 원문
cat /tmp/ud.txt                                                    # hello-from-user-data
```

VM은 부팅할 때 이 주소에 물어서 호스트 이름·SSH 키·user-data를 받아 갑니다. 이 요청은 Neutron(OVN 메타데이터 에이전트)이 받아 Nova의 metadata API로 전달합니다. **user-data에는 비밀번호를 넣지 않습니다.** 그 VM 안의 누구나 읽을 수 있기 때문입니다.

### LAB 3-4. 크기 바꾸기

```bash
openstack server resize --flavor m1.small n-vm1
sleep 30; openstack server show n-vm1 -c status -c flavor     # VERIFY_RESIZE
openstack server resize confirm n-vm1
openstack server show n-vm1 -c status -c flavor               # ACTIVE, m1.small

openstack server resize --flavor m1.tiny n-vm1 || true
sleep 20; openstack server show n-vm1 -c status -c fault
```

작게 줄이는 두 번째 resize는 실패합니다. m1.small(20GB) → m1.tiny(1GB)로 **루트 디스크를 줄일 수 없기** 때문입니다. DevStack은 노드가 한 대라 같은 노드로 resize하도록 설정되어 있습니다. 운영 환경에서는 보통 다른 노드로 옮겨지며 이때 디스크 복사가 일어납니다.

### LAB 3-5. 배치 규칙 실험

```bash
openstack server group create --policy anti-affinity spread
GID=$(openstack server group show spread -f value -c id)
openstack server create --image "$IMG" --flavor m1.tiny --network "$NET" --hint group="$GID" --wait n-a1
openstack server create --image "$IMG" --flavor m1.tiny --network "$NET" --hint group="$GID" --wait n-a2 || true
openstack server show n-a2 -c status -c fault
```

예상: n-a1은 ACTIVE, n-a2는 `ERROR` + `No valid host`. "서로 다른 노드에 놓아라"인데 노드가 한 대뿐이라 놓을 곳이 없습니다. 실패한 n-a2는 cell0에 기록됩니다.

### LAB 3-6. hypervisor 쪽에서 보기

```bash
sudo virsh list --all
sudo virsh dumpxml "$INST" | grep -E "<name>|<memory|<vcpu|source file|interface type" | head
sudo ls -l /opt/stack/data/nova/instances/$SID/
sudo journalctl -u devstack@n-cpu --since "10 min ago" --no-pager | grep -i "took .* seconds" | tail -3
```

Nova의 VM 하나 = libvirt 도메인 하나(`instance-0000000N`) = 노드의 QEMU 프로세스 하나입니다. `dumpxml`에서 vCPU·메모리·디스크 파일·네트워크 인터페이스가 flavor·이미지·포트와 연결되는 것을 확인합니다.

### 정리

```bash
openstack server delete --wait n-vm1 n-meta n-a1 n-a2 2>/dev/null
openstack server group delete spread
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| stop해도 자원은 그대로 | 꺼진 VM이 자리를 차지해 새 VM이 `No valid host` | 오래 안 쓰면 shelve, 필요 없으면 삭제 |
| 루트 디스크는 줄일 수 없음 | 작은 flavor로 resize 실패 | 처음부터 작은 flavor로 시작, 데이터는 볼륨에 |
| live migration 조건이 까다로움 | 노드 2대 이상, CPU 호환, 공유 저장소 또는 block migration, 네트워크 대역 필요 | 운영에서 사전 테스트. DevStack 1대로는 불가 |
| quota는 프로젝트 단위 | 기본값 인스턴스 10, vCPU 20, RAM 51200MB 정도에서 막힘 | `openstack quota show`로 확인, 관리자에게 상향 요청 |
| 초과 할당(overcommit) | 기본 CPU 4배까지 판매. 바쁜 VM이 많으면 서로 느려짐 | 성능이 중요한 워크로드는 전용 flavor·노드 |
| user-data는 비밀이 아님 | VM 안에서 누구나 metadata로 읽음 | 비밀은 Barbican·Vault 등 별도 비밀 저장소 |
| 노드 장애 시 자동 복구 없음 | Compute 노드가 죽으면 그 위 VM도 멈춤 | `openstack server evacuate`(공유 저장소 필요) 또는 앱 레벨 이중화 |
| nova-compute가 멈춰도 VM은 계속 돎 | 대신 그 노드 VM의 관리 작업(stop, delete 등)이 안 됨 | `compute service list`에서 `down` 감시 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `ERROR` + `No valid host` | `n-sch` 로그, [04 Placement](04-placement.md)의 재고·사용량, server group 규칙 |
| `BUILD`에서 오래 멈춤 | `task_state`가 무엇인가 → `n-cpu` 로그에서 해당 단계 |
| `ERROR` + 다른 fault | `openstack server show -c fault`, `openstack server event show <s> <request-id>` |
| 삭제가 안 끝남 (`deleting`) | 해당 노드의 nova-compute가 `up`인가 |
| VM은 ACTIVE인데 부팅 화면이 이상 | `openstack console log show`로 커널·cloud-init 메시지 |

## 8. 소스로 더 보기 (선택)

| 위치 | 함수 | 볼 것 |
| --- | --- | --- |
| `nova/compute/api.py` | `API.create` | 입력 검사·quota·요청 객체 생성 |
| `nova/conductor/manager.py` | `ComputeTaskManager.schedule_and_build_instances` | 배치 요청·cell 선택·실패 시 cell0 기록 |
| `nova/scheduler/manager.py` | `SchedulerManager.select_destinations` | Placement 후보 → 필터 → 할당 |
| `nova/compute/manager.py` | `ComputeManager.build_and_run_instance` | 이미지·네트워크·libvirt 실행과 실패 정리 |

고정 commit과 링크는 [소스 지도](../source-reading.md)에 있습니다.

## 확인 문제

1. 주말 동안 VM 20대를 꺼 두었는데 월요일에 새 VM이 `No valid host`로 실패합니다. 이유와 해결책은?
2. nova-compute를 재시작하는 동안 그 노드의 VM 웹 서비스는 끊길까요?
3. anti-affinity 그룹으로 VM 3대를 만들려면 Compute 노드가 최소 몇 대 필요할까요?

<details><summary>답 보기</summary>

1. stop 상태 VM도 노드 자원을 계속 잡고 있기 때문입니다. 안 쓰는 VM을 shelve하거나 삭제하면 자원이 반납됩니다.
2. 끊기지 않습니다. VM은 QEMU 프로세스로 따로 돌고 있고, nova-compute는 관리만 합니다. 재시작 동안 그 노드의 관리 작업만 지연됩니다.
3. 3대입니다. 각 VM이 서로 다른 노드에 있어야 합니다.

</details>

---

[← 02 Glance](02-glance.md) · [학습 순서](../learning-path.md) · [다음: 04 Placement →](04-placement.md)
