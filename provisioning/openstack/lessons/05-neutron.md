# 05. Neutron·OVN 딥다이브 — 가상 스위치, 공유기, 방화벽

[← 04 Placement](04-placement.md) · [학습 순서](../learning-path.md) · [다음: 06 Cinder →](06-cinder.md)

[용어 사전](../glossary.md#neutron-네트워크) · [공식 문서](https://docs.openstack.org/neutron/2026.1/)

가상 머신 두 대가 서로 통신하려면 각각 네트워크에 연결되고 IP 주소를 받아야 합니다. **Neutron**에서 네트워크와 주소 대역을 정하면 OVN이 필요한 규칙을 구성하고 각 서버의 가상 스위치(OVS)가 실제 패킷을 전달합니다.

이 강의를 마치면:

- network·subnet·port·router·floating IP·security group이 각각 무엇을 하는지 집 공유기에 빗대어 설명합니다.
- `openstack` 명령으로 만든 것이 OVN 데이터베이스와 OVS에 어떻게 나타나는지 직접 따라갑니다.
- "ping이 안 된다"를 보안 그룹 → 라우터 → floating IP → MTU 순서로 좁혀 갑니다.

## 1. 쉬운 말로 먼저: 집 네트워크에 빗대기

| OpenStack 용어 | 집에 비유하면 | 실제 뜻 |
| --- | --- | --- |
| Network | 스위칭 허브 하나 | 같은 네트워크에 연결된 포트끼리 MAC 주소로 통신할 수 있는 범위입니다. |
| Subnet | 그 허브에서 쓸 주소 규칙 | `10.10.0.0/24`, 게이트웨이, DNS, DHCP 여부 |
| Port | 허브의 랜 포트 하나 | VM NIC·라우터 인터페이스·DHCP 등 모든 연결점. MAC·IP를 가짐 |
| Router | 공유기 | 네트워크 사이를 잇고(L3), 외부로 나갈 때 주소 변환(SNAT) |
| External(provider) network | 인터넷 회선 | 관리자가 만든, 실제 물리망과 이어진 네트워크. DevStack에선 `public` |
| Floating IP | 공유기의 포트 포워딩 | 외부 주소 하나를 VM 내부 IP에 1:1로 연결(DNAT) |
| Security group | 각 랜 포트에 붙은 개인 방화벽 | 포트 단위 허용 규칙 목록. 규칙에 없으면 차단 |
| OVS (Open vSwitch) | 각 노드에 깔린 소프트웨어 스위치 | 각 서버에서 규칙에 맞게 패킷을 전달하는 가상 스위치입니다. |
| OVN | 모든 OVS를 한꺼번에 설정하는 중앙 관리자 | 논리 스위치와 라우터 설정을 각 서버의 OVS가 사용할 규칙으로 바꿉니다. |

핵심은 **Neutron은 "무엇을 원하는지" 기록하고, OVN이 "어떻게 할지" 번역하고, OVS가 "실제로" 패킷을 처리**한다는 3단 구조입니다.

## 2. 구조: 누가 무엇을 하나

**그림 5-1. 논리 구조: 네트워크 설정이 OVN 규칙으로 번역되는 경로**

```mermaid
flowchart LR
    U["사용자<br/>openstack network create"] --> QS["neutron-server<br/>(q-svc)<br/>API + DB 기록"]
    QS --> DB[("neutron DB")]
    QS -- "ML2/OVN 드라이버" --> NB[("OVN Northbound DB<br/>논리 스위치·라우터·ACL")]
    NB --> NORTHD["ovn-northd<br/>번역기"]
    NORTHD --> SB[("OVN Southbound DB<br/>논리 흐름(logical flow)<br/>포트가 어느 노드에 있나")]
    SB --> OC1["ovn-controller<br/>(Compute 노드마다)"]
    OC1 --> OVS1["OVS br-int<br/>실제 OpenFlow 규칙"]
    OVS1 --- VM1["VM tap 포트"]
    OVS1 --- BREX["br-ex<br/>외부망 연결"]
    SB --> META["OVN metadata agent<br/>169.254.169.254 응답"]
```

**그림 5-2. 물리 구조: Controller와 Compute 노드에 놓이는 것**

```mermaid
flowchart TB
    subgraph CTRL["Controller 노드 (DevStack에선 같은 VM)"]
        QS["neutron-server<br/>devstack@q-svc"]
        NB[("OVN NB DB<br/>ovsdb-server :6641")]
        NORTHD["ovn-northd"]
        SB[("OVN SB DB<br/>ovsdb-server :6642")]
    end
    subgraph CMP["Compute 노드"]
        OC["ovn-controller"]
        subgraph OVSD["Open vSwitch"]
            BRINT["br-int"]
            BREX["br-ex"]
        end
        TAP["tapXXXX<br/>VM 가상 NIC"]
    end
    EXT["외부망<br/>floating IP"]
    QS -->|"OVSDB 쓰기"| NB
    NORTHD -->|"읽기"| NB
    NORTHD -->|"logical flow 쓰기"| SB
    OC -.->|"구독 :6642"| SB
    OC -->|"OpenFlow 설치"| BRINT
    TAP -->|"패킷"| BRINT
    BRINT -->|"패치 포트"| BREX
    BREX -->|"NAT"| EXT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class QS,NORTHD,OC,BRINT,BREX,TAP proc
    class NB,SB store
    class EXT ext
```

| 구성 | 하는 일 | DevStack에서 확인 |
| --- | --- | --- |
| neutron-server | API 접수, neutron DB 저장, ML2 드라이버 호출 | `systemctl status devstack@q-svc` |
| ML2 / OVN mechanism driver | Neutron 자원을 OVN Northbound DB 항목으로 변환 | `/etc/neutron/plugins/ml2/ml2_conf.ini`의 `mechanism_drivers = ovn` |
| OVN NB DB | "원하는 상태": 논리 스위치, 논리 라우터, ACL(보안 그룹), NAT | `sudo ovn-nbctl show` |
| ovn-northd | NB의 논리 구성을 SB의 논리 흐름(logical flow)으로 번역 | `systemctl list-units '*ovn*'` |
| OVN SB DB | 번역된 흐름 + 어떤 포트가 어느 노드(chassis)에 붙었는지 | `sudo ovn-sbctl show` |
| ovn-controller | 자기 노드에 필요한 흐름만 골라 OVS에 OpenFlow로 설치 | 각 Compute 노드 |
| OVS | br-int(VM들이 붙는 통합 스위치), br-ex(외부망) | `sudo ovs-vsctl show` |
| OVN metadata agent | VM이 `169.254.169.254`로 묻는 메타데이터를 Nova에 대신 물어 응답 | `systemctl list-units 'devstack@q-*'` |

예전 방식(ML2/OVS + L3·DHCP agent)과 달리 OVN은 **DHCP와 라우팅을 각 노드의 OVS 흐름으로 직접 처리**합니다. 그래서 `qrouter-`, `qdhcp-` 네임스페이스가 없고, 메타데이터용 `ovnmeta-<network-id>` 네임스페이스만 보입니다.

## 3. 동작 흐름

### 3-1. VM에 NIC가 붙기까지

**그림 5-3. 동작 흐름: 포트를 만들고 VM이 통신하기까지**

```mermaid
sequenceDiagram
    autonumber
    participant N as nova-compute
    participant Q as neutron-server
    participant NB as OVN NB DB
    participant SB as OVN SB DB
    participant C as ovn-controller
    N->>Q: 포트 만들어 줘 (network, security group)
    Q->>Q: MAC·IP 할당, neutron DB 저장
    Q->>NB: Logical_Switch_Port 추가 + ACL(보안 그룹) 반영
    N->>N: libvirt로 VM 생성, tap 장치를 br-int에 연결
    C->>SB: 이 포트가 내 노드에 왔다 (Port_Binding 갱신)
    SB-->>C: 이 포트에 필요한 흐름
    C->>C: OVS에 OpenFlow 규칙 설치
    Q-->>N: network-vif-plugged 이벤트 (포트 준비 완료)
    N->>N: VM 부팅 계속
```

Nova는 8단계 "포트 준비 완료" 신호를 기다렸다가 VM을 켭니다. 이 신호가 오지 않으면 일정 시간 뒤 VM이 `ERROR`(`VirtualInterfaceCreateException`)가 됩니다. **VM 생성 실패의 상당수가 사실은 네트워크 포트 준비 실패**인 이유입니다.

### 3-2. 패킷이 지나가는 길

| 상황 | 경로 |
| --- | --- |
| 같은 network의 VM끼리 | VM1 → br-int → (다른 노드면 Geneve 터널) → br-int → VM2 |
| 다른 network의 VM끼리 (같은 router) | VM1 → 논리 라우터(각 노드 OVS 안에서 분산 처리) → VM2 |
| VM → 외부 (floating IP 없음) | VM → 논리 라우터 → **SNAT**(라우터의 외부 IP로 변환) → br-ex → 외부 |
| 외부 → VM (floating IP) | 외부 → br-ex → **DNAT**(FIP → VM 내부 IP) → 논리 라우터 → VM |

모든 경로에서 VM 포트를 드나들 때 **보안 그룹 규칙(OVN ACL)** 을 통과해야 합니다.

## 4. 기능 한눈에

| 기능 | 명령 예 | 누가 |
| --- | --- | --- |
| 네트워크·서브넷 | `openstack network create`, `openstack subnet create --network N --subnet-range CIDR` | 일반 사용자 |
| 라우터 | `openstack router create`, `router set --external-gateway public`, `router add subnet` | 일반 사용자 |
| Floating IP | `openstack floating ip create public`, `server add floating ip` | 일반 사용자 |
| 보안 그룹 | `openstack security group create`, `security group rule create` | 일반 사용자 |
| 포트 직접 만들기 | `openstack port create --network N --fixed-ip ip-address=...` | 일반 사용자 |
| Provider network | `openstack network create --provider-network-type flat --external` | 관리자 |
| 할당량 | `openstack quota show` | 조회는 누구나, 변경은 관리자 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　포트와 네트워크 연결 → 패킷이 지나는 논리 경로

1. **Skydive에 요청** “이 실습에서 ‘포트와 네트워크 연결’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 5-1. DevStack이 미리 만든 네트워크 둘러보기’입니다.
3. **결과 확인** **패킷이 지나는 논리 경로**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 다른 네트워크에 있는 두 VM이 서로 ping이 안 됩니다. 두 VM 모두 보안 그룹에 ICMP가 열려 있습니다. 무엇을 확인해야 하나요?

실행기 계획 · 실행 후 직접 확인 12 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

전제: [00 강의](00-overview-first-vm.md)에서 만든 `lab-key` 키페어가 있습니다. 없으면 00 강의의 LAB 1-3을 먼저 따라 합니다.

```bash
source ~/devstack/openrc demo demo
IMG=$(openstack image list -f value -c Name | grep -m1 cirros)
```

### LAB 5-1. DevStack이 미리 만든 네트워크 둘러보기

```bash
openstack network list
openstack subnet list
openstack router list
openstack router show router1 -c external_gateway_info -c interfaces_info
ip addr show br-ex | grep inet           # 호스트가 public 망(172.24.4.0/24)의 게이트웨이 역할
```

확인할 것: `private`(사설, 사용자용)과 `public`(외부, 관리자가 만든 것) 두 네트워크가 있고, `router1`이 둘을 잇고 있습니다. 집 구조로 그려 보면 "내 방 허브(private) — 공유기(router1) — 인터넷(public)"입니다.

같은 내용을 OVN 쪽에서 봅니다.

```bash
sudo ovn-nbctl show | head -40     # switch neutron-<network-id>, router neutron-<router-id>
sudo ovn-sbctl show                 # Chassis(노드)와 그 노드에 붙은 포트
sudo ovs-vsctl show                 # br-int, br-ex, VM의 tap 포트
```

`openstack network list`의 ID와 `ovn-nbctl show`의 `neutron-<ID>`가 같은지 맞춰 봅니다. **Neutron 자원 하나 = OVN 논리 자원 하나**로 대응됩니다.

### LAB 5-2. 나만의 네트워크 처음부터 만들기

```bash
openstack network create lab-net
openstack subnet create --network lab-net --subnet-range 10.10.0.0/24 \
  --dns-nameserver 8.8.8.8 lab-subnet
openstack router create lab-router
openstack router set --external-gateway public lab-router
openstack router add subnet lab-router lab-subnet

openstack router show lab-router -c external_gateway_info
sudo ovn-nbctl lr-list                      # 논리 라우터가 하나 늘었다
sudo ovn-nbctl lr-nat-list "neutron-$(openstack router show lab-router -f value -c id)"   # SNAT 규칙
```

`lr-nat-list`에 `snat 172.24.4.x → 10.10.0.0/24` 같은 줄이 보입니다. 이것이 "공유기가 내부 주소를 외부 주소로 바꿔 내보내는" 규칙입니다.

### LAB 5-3. 보안 그룹을 만들고 VM 두 대 연결

```bash
openstack security group create lab-sg
openstack security group rule create --proto tcp --dst-port 22 lab-sg
openstack security group rule create --proto icmp lab-sg
openstack security group rule list lab-sg     # 기본으로 들어 있는 egress 규칙 2개도 확인

for n in 1 2; do
  openstack server create --image "$IMG" --flavor m1.tiny --network lab-net \
    --security-group lab-sg --key-name lab-key --wait net-vm$n
done
openstack server list -c Name -c Networks

FIP=$(openstack floating ip create public -f value -c floating_ip_address)
openstack server add floating ip net-vm1 "$FIP"
VM2_IP=$(openstack server show net-vm2 -f json -c addresses | python3 -c 'import json,sys; print(list(json.load(sys.stdin)["addresses"].values())[0][0])')

ssh -i ~/.ssh/lab-key -o StrictHostKeyChecking=no cirros@"$FIP" "ping -c 3 $VM2_IP; ping -c 3 8.8.8.8"
```

예상: 호스트 → FIP(DNAT) → net-vm1로 SSH가 되고, net-vm1 → net-vm2(같은 네트워크) ping이 됩니다. 외부 ping(8.8.8.8)은 DevStack VM이 인터넷에 나갈 수 있고 호스트에서 NAT가 설정돼 있을 때만 성공합니다.

FIP가 OVN에서 어떻게 보이는지 확인합니다.

```bash
sudo ovn-nbctl lr-nat-list "neutron-$(openstack router show lab-router -f value -c id)"   # dnat_and_snat 줄 추가
```

### LAB 5-4. 보안 그룹 실험: 무엇이 막히고 무엇이 살아남나

```bash
ICMP_RULE=$(openstack security group rule list lab-sg --protocol icmp -f value -c ID)
openstack security group rule delete "$ICMP_RULE"
ping -c 3 -W 2 "$FIP"                                           # 실패: 들어오는 ICMP 차단
ssh -i ~/.ssh/lab-key cirros@"$FIP" "ping -c 3 $VM2_IP"         # 실패: vm2도 같은 lab-sg라 ICMP 차단
ssh -i ~/.ssh/lab-key cirros@"$FIP" "ping -c 3 172.24.4.1"      # 성공: 나가는 방향은 허용, 응답은 자동 허용
```

세 결과에서 두 가지를 확인합니다.

- 보안 그룹은 **허용 목록**입니다. 규칙에 없는 들어오는 트래픽은 모두 버립니다.
- 보안 그룹은 **상태 기반(stateful)** 입니다. 내가 먼저 보낸 요청의 응답은 들어오는 규칙이 없어도 통과합니다.

같은 그룹끼리만 허용하는 규칙도 만들어 봅니다.

```bash
openstack security group rule create --proto icmp --remote-group lab-sg lab-sg
ping -c 3 -W 2 "$FIP"                                           # 여전히 실패 (호스트는 lab-sg가 아님)
ssh -i ~/.ssh/lab-key cirros@"$FIP" "ping -c 3 $VM2_IP"         # 성공 (vm2는 lab-sg 소속)
sudo ovn-nbctl acl-list "pg_$(openstack security group show lab-sg -f value -c id | tr '-' '_')" | grep icmp
```

마지막 명령은 보안 그룹이 OVN의 **포트 그룹 + ACL**로 번역된 모습입니다.

### LAB 5-5. 패킷 경로를 시뮬레이션하기 (ovn-trace)

실제 패킷을 보내지 않고 "이 패킷이 어떤 규칙을 거쳐 어디로 가는지"를 OVN에게 물어봅니다.

```bash
NET_ID=$(openstack network show lab-net -f value -c id)
P1=$(openstack port list --server net-vm1 -f value -c ID)
P2=$(openstack port list --server net-vm2 -f value -c ID)
MAC1=$(openstack port show "$P1" -f value -c mac_address); MAC2=$(openstack port show "$P2" -f value -c mac_address)
IP1=$(openstack port show "$P1" -f json -c fixed_ips | python3 -c 'import json,sys; print(json.load(sys.stdin)["fixed_ips"][0]["ip_address"])')

sudo ovn-trace --summary "neutron-$NET_ID" \
  "inport==\"$P1\" && eth.src==$MAC1 && eth.dst==$MAC2 && ip4.src==$IP1 && ip4.dst==$VM2_IP && ip.ttl==64 && icmp4.type==8"
```

출력에서 `ls_in_acl`(보내는 쪽 보안 그룹), `ls_out_acl`(받는 쪽 보안 그룹), 마지막 `output("<P2>")`를 찾습니다. LAB 5-4에서 만든 ICMP 규칙을 지우고 다시 실행하면 `drop`으로 끝나는 지점이 바뀝니다. 실제 장애에서 "어디서 막히는지"를 찾는 가장 빠른 방법입니다.

### LAB 5-6. MTU와 메타데이터 경로 확인

```bash
openstack network show lab-net -c mtu              # 1442 (1500 - Geneve 터널 헤더 58)
ssh -i ~/.ssh/lab-key cirros@"$FIP" "ip link show eth0 | grep mtu"   # VM도 DHCP로 1442를 받음
ssh -i ~/.ssh/lab-key cirros@"$FIP" "curl -s http://169.254.169.254/openstack/latest/meta_data.json | head -c 300"
sudo ip netns | grep ovnmeta                        # 메타데이터 응답용 네임스페이스
```

- MTU가 1500이 아닌 이유: 노드 사이를 오갈 때 Geneve 터널 헤더가 붙기 때문에, 그만큼 VM이 보낼 수 있는 크기를 줄여 둡니다. VM 안에서 MTU를 1500으로 강제로 올리면 큰 패킷(SSH 로그인 후 멈춤, HTTPS 응답 끊김 등)만 사라지는 증상이 납니다.
- VM이 `169.254.169.254`에 물으면 그 네트워크의 `ovnmeta-` 네임스페이스에 있는 metadata agent가 받아 Nova에 대신 묻고 답합니다. cloud-init이 키와 user-data를 가져오는 길입니다.

### LAB 5-7. 지우는 순서 제약 체험하기

```bash
openstack router delete lab-router || true          # 실패: 아직 서브넷이 연결됨
openstack network delete lab-net || true            # 실패: 아직 포트(VM·라우터)가 있음
openstack subnet set --subnet-range 10.20.0.0/24 lab-subnet || true   # 실패: CIDR은 만든 뒤 못 바꿈
```

에러 메시지를 읽고, 아래 정리 순서가 왜 이렇게 되는지 설명해 봅니다.

### 정리

```bash
openstack server delete --wait net-vm1 net-vm2
openstack floating ip delete "$FIP"
openstack router remove subnet lab-router lab-subnet
openstack router unset --external-gateway lab-router
openstack router delete lab-router
openstack network delete lab-net          # 서브넷도 함께 삭제됨
openstack security group delete lab-sg
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 보안 그룹은 허용 목록 + 상태 기반 | 기본 그룹은 나가는 것만 허용, 들어오는 것은 같은 그룹끼리만 | VM을 만들면 먼저 필요한 들어오는 규칙(22, 80 등)을 추가 |
| Floating IP는 라우터가 있어야 함 | 서브넷이 외부 게이트웨이가 있는 라우터에 연결되지 않으면 FIP 연결 실패 (`External network ... is not reachable`) | 네트워크 → 서브넷 → 라우터 → 외부 게이트웨이 → 서브넷 연결 순서 |
| 터널 때문에 MTU가 1442 | VM 안에서 MTU를 올리거나 외부 장비가 단편화를 막으면 큰 패킷만 유실 | 네트워크 MTU를 그대로 두고, 물리망 MTU를 9000으로 키우는 것이 근본 해결 |
| Subnet CIDR은 바꿀 수 없음 | 대역이 부족하면 새 서브넷을 추가하거나 다시 만들어야 함 | 처음에 충분히 큰 대역 선택. allocation pool·DNS·게이트웨이는 변경 가능 |
| 지우는 순서 고정 | 포트가 남은 network, 인터페이스가 남은 router는 삭제 불가 (409 Conflict) | VM → FIP → 라우터 인터페이스 → 게이트웨이 → 라우터 → 네트워크 |
| 한 라우터에 겹치는 대역 연결 불가 | 서로 다른 네트워크는 같은 CIDR을 써도 되지만, 같은 라우터에는 못 붙임 | 프로젝트별 대역 계획 |
| 포트 보안이 낯선 IP·MAC을 막음 | VM 안에서 IP를 수동 변경하거나 VIP(keepalived)를 쓰면 트래픽 차단 | `openstack port set --allowed-address ip-address=...` |
| Floating IP 수 = 외부 대역 크기 | 외부망 IP가 바닥나면 FIP 생성 실패. 할당량(quota)에도 걸림 | `openstack floating ip list`로 사용하지 않는 FIP 회수 |
| OVN NB/SB DB가 핵심 의존성 | NB/SB가 멈추면 새 포트·규칙 반영이 멈춤. 이미 설치된 흐름으로 기존 트래픽은 대부분 계속 흐름 | 운영에서는 NB/SB를 RAFT 클러스터(3대)로 구성 |
| Provider network는 관리자만 | 일반 사용자는 외부망·VLAN 네트워크를 만들 수 없음 | 관리자에게 요청, 사용자는 self-service 네트워크 사용 |

## 7. 문제 해결: ping이 안 될 때 확인 순서

| 순서 | 확인 | 명령 |
| --- | --- | --- |
| 1 | VM이 ACTIVE이고 IP를 받았나 | `openstack server show VM -c status -c addresses`, `openstack console log show VM \| grep -i dhcp` |
| 2 | 포트가 ACTIVE인가 (OVS에 연결됐나) | `openstack port list --server VM -c Status` |
| 3 | 보안 그룹이 허용하나 | `openstack security group rule list <sg>` |
| 4 | 서브넷이 외부 게이트웨이 있는 라우터에 붙었나 | `openstack router show R -c interfaces_info -c external_gateway_info` |
| 5 | FIP가 올바른 포트에 연결됐나 | `openstack floating ip list` |
| 6 | 어디서 버려지나 | `ovn-trace` (LAB 5-5) |
| 7 | 큰 패킷만 안 되나 | MTU 확인 (LAB 5-6) |

로그: `sudo journalctl -u devstack@q-svc -f`, OVN 쪽은 `/var/log/ovn/` 아래 `ovn-northd.log`, `ovn-controller.log`.

## 8. 소스로 더 보기 (선택)

- OVN 드라이버의 Neutron → NB 변환: `neutron/plugins/ml2/drivers/ovn/mech_driver/ovsdb/ovn_client.py` ([소스 지도](../source-reading.md))
- OVN 구조 설명: [Neutron OVN 아키텍처](https://docs.openstack.org/neutron/2026.1/admin/ovn/index.html)
- 명령 레퍼런스: [OSC network 명령](https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/network.html)

## 확인 문제

1. 다른 네트워크에 있는 두 VM이 서로 ping이 안 됩니다. 두 VM 모두 보안 그룹에 ICMP가 열려 있습니다. 무엇을 확인해야 하나요?
2. 호스트에서 FIP로 SSH는 되는데, VM 안에서 `curl`로 큰 웹 페이지를 받으면 멈춥니다. 의심할 것은?
3. 보안 그룹에 들어오는 규칙이 하나도 없는데 VM 안에서 `apt update`(외부로 나가는 요청)는 성공합니다. 왜인가요?
4. `openstack network create`를 한 직후 `ovn-nbctl show`에 무엇이 새로 보이나요? ovn-controller는 이 정보를 어디서 받나요?

<details><summary>답 보기</summary>

1. 두 서브넷이 같은 라우터에 연결됐는지(`router show ... interfaces_info`). 라우터가 없으면 L3 경로 자체가 없습니다.
2. MTU. 네트워크 MTU(1442)보다 큰 패킷이 경로 어딘가에서 버려지는 상황입니다.
3. 기본 egress 규칙이 나가는 트래픽을 허용하고, 보안 그룹이 상태 기반이라 그 응답은 자동 허용되기 때문입니다.
4. `switch neutron-<network-id>`(논리 스위치). ovn-controller는 NB를 직접 보지 않고, ovn-northd가 번역해 둔 **SB DB**에서 자기 노드에 필요한 흐름을 받습니다.

</details>

---

[← 04 Placement](04-placement.md) · [학습 순서](../learning-path.md) · [다음: 06 Cinder →](06-cinder.md)
