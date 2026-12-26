# 04. Placement 딥다이브 — 자원 재고 장부와 배치 결정

[← 03 Nova](03-nova.md) · [학습 순서](../learning-path.md) · [다음: 05 Neutron →](05-neutron.md)

[용어 사전](../glossary.md#placement-자원-재고) · [공식 문서](https://docs.openstack.org/placement/2026.1/)

가상 머신을 한 대 더 실행하려면 CPU와 메모리, 디스크가 모두 충분한 서버를 찾아야 합니다. **Placement**는 서버별 자원 총량과 이미 할당한 양을 기록합니다. Nova는 이 정보를 바탕으로 후보를 받아 실행할 서버를 고릅니다.

이 강의를 마치면:

- 노드 하나에 VM을 몇 대까지 놓을 수 있는지 재고표로 직접 계산합니다.
- scheduler가 Placement에 묻고, 고르고, 장부에 적는 과정을 설명합니다.
- trait(노드 꼬리표)로 "특정 노드에만 배치"를 만들고 실패·성공을 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Resource provider | 창고 하나 | CPU, 메모리 같은 자원을 제공하는 대상입니다. 보통 가상 머신을 실행할 서버 한 대입니다. |
| Resource class | 물건 종류 | 수량을 따로 관리할 자원의 종류입니다. `VCPU`, `MEMORY_MB`, `DISK_GB` 등이 있습니다. |
| Inventory | 창고 재고표 | 할당 가능한 양을 계산하기 위해 자원별 총량(`total`), 예약분(`reserved`), 할당 배율(`allocation_ratio`)을 기록합니다. |
| Allocation | 출고 장부 | "VM X가 노드 A의 VCPU 1, MEMORY_MB 512를 사용" |
| 소비자(consumer) | 물건을 가져간 사람 | 보통 VM(서버 UUID) |
| Allocation ratio | 초과 판매 배율 | CPU 4.0이면 물리 코어 1개를 vCPU 4개로 판매 |
| Trait | 창고 특징 꼬리표 | `HW_CPU_X86_AVX2`(CPU 기능), `CUSTOM_SSD`(직접 만든 꼬리표) |
| Allocation candidates | 출고 가능 창고 목록 | 요구 조건을 만족하는 노드 후보 |

## 2. 구조와 계산식

| 구성 | 하는 일 | DevStack에서 |
| --- | --- | --- |
| placement-api | 재고·할당·trait REST API (Nova와 별개 프로젝트) | `devstack@placement-api` |
| DB | 재고표·장부 저장 | MySQL `placement` DB |
| 재고 보고자 | nova-compute가 주기적으로(기본 60초) 자기 노드 재고를 보고 | `devstack@n-cpu` |

**그림 4-1. 물리 구조: 재고를 보고하는 쪽과 묻는 쪽**

```mermaid
flowchart TB
    subgraph CTRL["Controller (DevStack에선 같은 VM)"]
        PAPI["devstack@placement-api"]
        PDB[("MySQL placement DB<br/>inventory · allocation · trait")]
        SCH["nova-scheduler"]
    end
    subgraph CMP["Compute 노드"]
        NCPU["nova-compute<br/>60초마다 재고 보고"]
        HW["물리 CPU · RAM · 디스크"]
    end
    NCPU -->|"읽기"| HW
    NCPU -->|"PUT inventories"| PAPI
    SCH -->|"GET allocation_candidates"| PAPI
    SCH -->|"PUT allocations (claim)"| PAPI
    PAPI -->|"SQL"| PDB
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class PAPI,NCPU,SCH proc
    class PDB,HW store
```

노드 하나가 받을 수 있는 양은 다음 식으로 정해집니다.

```text
판매 가능량 = (total - reserved) × allocation_ratio
남은 양     = 판매 가능량 - 이미 할당된 양(usage)
```

예: 물리 코어 8개, 예약 0, CPU 배율 4.0 → vCPU 32개까지 판매. RAM 16384MB, 예약 512MB, 배율 1.0 → 15872MB까지 판매. vCPU 1·RAM 512MB짜리 VM은 RAM 기준으로 31대가 한계입니다. **가장 먼저 바닥나는 자원이 한계를 정합니다.**

**그림 4-2. 논리 구조: 재고표와 장부**

```mermaid
flowchart LR
    RP["Resource provider<br/>compute 노드 1개"] -->|"가짐"| INV["Inventory<br/>VCPU · MEMORY_MB · DISK_GB<br/>total · reserved · allocation_ratio"]
    RP -->|"붙음"| TRAIT["Trait<br/>HW_CPU_X86_AVX2 · CUSTOM_*"]
    RP -->|"묶임"| AGG["Aggregate"]
    CONS["소비자<br/>VM UUID"] -->|"기록"| ALLOC["Allocation<br/>자원별 사용량"]
    ALLOC -->|"차감"| INV
```

기본 배율(Nova 설정의 초기값): CPU 4.0, RAM 1.0, 디스크 1.0. 운영자가 `/etc/nova/nova-cpu.conf`의 `cpu_allocation_ratio` 등으로 바꿀 수 있습니다.

## 3. 동작 흐름: scheduler가 노드를 고르는 법

**그림 4-3. 동작 흐름: scheduler가 노드를 고르는 법**

```mermaid
sequenceDiagram
    autonumber
    participant C as nova-conductor
    participant S as nova-scheduler
    participant P as Placement
    participant N as nova-compute
    N->>P: (주기적) 내 재고: VCPU 8, MEMORY_MB 16384 ...
    C->>S: m1.tiny VM 하나 놓을 곳?
    S->>P: GET /allocation_candidates?resources=VCPU:1,MEMORY_MB:512,DISK_GB:1 (+ 필요한 trait)
    P-->>S: 조건을 만족하는 노드 후보들
    S->>S: 필터(서버 그룹, 이미지 속성, AZ 등)로 거르고 가중치로 정렬
    S->>P: 1등 노드에 할당 기록 (장부에 적기)
    alt 그사이 다른 VM이 자리를 차지해 기록 실패
        S->>P: 다음 후보에 기록 시도
    end
    S-->>C: 선택된 노드
```

- **2단계(재고 묻기)는 Placement, 4단계(세부 거르기)는 Nova scheduler**가 합니다. 숫자로 따질 수 있는 조건은 Placement가 빠르게 거르고, 서버 그룹처럼 Nova만 아는 조건은 scheduler 필터가 거릅니다.
- **5단계에서 장부에 먼저 적고** 나서 VM을 만들기 때문에, 동시에 여러 VM을 만들어도 같은 자리를 두 번 팔지 않습니다.
- `No valid host`는 3단계 후보가 0개이거나, 4단계 필터가 후보를 모두 지웠을 때 납니다.

## 4. 기능 한눈에

| 기능 | 명령 예 (`osc-placement` 플러그인) |
| --- | --- |
| 노드 목록 | `openstack resource provider list` |
| 재고표 | `openstack resource provider inventory list <rp>` |
| 사용량 | `openstack resource provider usage show <rp>` |
| VM 하나의 할당 | `openstack resource provider allocation show <server-uuid>` |
| 후보 미리 보기 | `openstack allocation candidate list --resource VCPU=1 --resource MEMORY_MB=512` |
| trait | `openstack trait list`, `openstack resource provider trait list <rp>` |
| 장부 점검 | `nova-manage placement audit` (주인 없는 할당 찾기) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　자원 요구량과 현재 할당량 → 배치 후보에 남는 호스트

1. **Skydive에 요청** “이 실습에서 ‘자원 요구량과 현재 할당량’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 4-1. 재고표로 VM 수 계산하기’입니다.
3. **결과 확인** **배치 후보에 남는 호스트**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 물리 코어 16개, RAM 64GB(예약 4GB), CPU 배율 4.0, RAM 배율 1.0인 노드에 vCPU 4·RAM 8GB VM은 몇 대까지 놓을 수 있나요?

실행기 계획 · 실행 후 직접 확인 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ~/devstack/openrc admin admin
pip show osc-placement >/dev/null 2>&1 || pip install osc-placement
export OS_PLACEMENT_API_VERSION=1.39     # trait·후보 조회 등 최신 기능 사용
RP=$(openstack resource provider list -f value -c uuid | head -1)
IMG=$(openstack image list -f value -c Name | grep -m1 cirros)
NET=$(openstack network show private -f value -c id)
```

### LAB 4-1. 재고표로 VM 수 계산하기

```bash
openstack resource provider inventory list "$RP"
openstack resource provider usage show "$RP"
nproc; free -m | head -2                 # 실제 노드 자원과 비교
```

출력의 `total`, `reserved`, `allocation_ratio`로 위 계산식을 적용해, m1.tiny(vCPU 1, RAM 512MB, 디스크 1GB)를 **몇 대까지** 만들 수 있는지 계산합니다. 어떤 자원이 먼저 바닥나는지도 적습니다.

### LAB 4-2. VM 하나가 장부에 어떻게 적히나

```bash
openstack server create --image "$IMG" --flavor m1.tiny --network "$NET" --wait p-vm1
SID=$(openstack server show p-vm1 -f value -c id)
openstack resource provider allocation show "$SID"
openstack resource provider usage show "$RP"
```

예상: 할당에 `VCPU: 1, MEMORY_MB: 512, DISK_GB: 1`이 보이고, 사용량이 그만큼 늘어납니다. VM을 지우면 할당도 사라지는지 마지막에 확인합니다.

### LAB 4-3. 후보 미리 보기

```bash
openstack allocation candidate list --resource VCPU=1 --resource MEMORY_MB=512 --resource DISK_GB=1
openstack allocation candidate list --resource VCPU=1 --resource MEMORY_MB=999999
```

두 번째는 결과가 비어 있습니다. 이 상태에서 그 크기의 VM을 만들면 `No valid host`가 납니다. VM을 만들기 전에 Placement에 직접 물어보는 진단 방법입니다.

### LAB 4-4. trait로 "특정 노드에만" 배치하기

```bash
# 1) 꼬리표를 요구하는 flavor
openstack flavor create --vcpus 1 --ram 512 --disk 1 needs-lab
openstack flavor set --property trait:CUSTOM_LAB=required needs-lab

# 2) 아직 노드에 꼬리표가 없으니 실패해야 함
openstack server create --image "$IMG" --flavor needs-lab --network "$NET" --wait p-t1 || true
openstack server show p-t1 -c status -c fault            # ERROR, No valid host

# 3) 꼬리표 만들고 노드에 붙이기 (주의: trait set은 목록 전체를 교체하므로 기존 것을 함께 넘김)
openstack trait create CUSTOM_LAB
EXISTING=$(openstack resource provider trait list "$RP" -f value | sed 's/^/--trait /' | tr '\n' ' ')
openstack resource provider trait set $EXISTING --trait CUSTOM_LAB "$RP"
openstack resource provider trait list "$RP" | grep CUSTOM_LAB

# 4) 다시 시도하면 성공
openstack server create --image "$IMG" --flavor needs-lab --network "$NET" --wait p-t2
openstack server show p-t2 -c status
```

운영에서는 이 방식으로 "GPU 노드에만", "SSD 노드에만" 같은 배치를 만듭니다. `trait:CUSTOM_LAB=forbidden`으로 바꾸면 반대로 "그 꼬리표가 있는 노드는 피하라"가 됩니다.

### LAB 4-5. 예약분을 바꾸면 재고가 바뀐다

호스트 OS를 위해 남겨 두는 RAM(`reserved_host_memory_mb`, 기본 512MB)을 늘려 봅니다.

```bash
source ~/devstack/inc/ini-config
iniset /etc/nova/nova-cpu.conf DEFAULT reserved_host_memory_mb 4096
sudo systemctl restart devstack@n-cpu
sleep 90
openstack resource provider inventory list "$RP" | grep MEMORY_MB    # reserved 4096
```

계산식의 `reserved`가 바뀌어 판매 가능량이 줄어든 것을 확인합니다. 확인 후 원래 값(512)으로 되돌리고 n-cpu를 다시 재시작합니다.

### LAB 4-6. 장부 점검

```bash
nova-manage placement audit --verbose
```

정상이라면 주인 없는 할당이 없다고 나옵니다. VM 생성이 중간에 실패하거나 노드가 갑자기 사라진 환경에서는 여기서 "VM은 없는데 장부엔 남은 할당"이 발견됩니다. 이런 할당은 자원을 잡아먹어 `No valid host`의 숨은 원인이 됩니다.

### 정리

```bash
openstack server delete --wait p-vm1 p-t1 p-t2 2>/dev/null
openstack resource provider allocation show "$SID"   # 비어 있어야 함
openstack resource provider trait set $EXISTING "$RP"   # CUSTOM_LAB 제거
openstack trait delete CUSTOM_LAB
openstack flavor delete needs-lab
iniset /etc/nova/nova-cpu.conf DEFAULT reserved_host_memory_mb 512 && sudo systemctl restart devstack@n-cpu
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 재고는 "판매 기준"이지 실제 사용률이 아님 | CPU 4배로 팔면 장부상 여유가 있어도 실제로는 VM들이 서로 느려짐 | 배율은 워크로드 성격에 맞게. 실사용 모니터링은 별도 |
| 재고 보고는 주기적 | 설정을 바꿔도 최대 수십 초~수 분 뒤 반영 | 변경 후 `inventory list`로 반영 확인 |
| 주인 없는 할당이 남을 수 있음 | 실패·장애 뒤 장부만 남아 자원이 묶임 | `nova-manage placement audit`로 정기 점검 |
| `trait set`은 목록 전체 교체 | 기존 trait를 빼먹으면 지워짐 (CPU 기능 trait 등) | 항상 `trait list` 결과에 더해서 설정 |
| Placement가 멈추면 새 배치 불가 | 새 VM 생성·resize·이동이 실패. 실행 중인 VM은 영향 없음 | 운영에서는 여러 대 + 로드 밸런서 |
| 숫자로 표현 못 하는 조건은 Nova 필터 몫 | 서버 그룹·일부 이미지 조건은 Placement 후보에 반영 안 됨 | `No valid host`면 Placement 후보와 scheduler 로그를 함께 확인 |
| 직접 재고 수정은 덮어쓰여짐 | `inventory set`으로 고쳐도 nova-compute가 다음 보고 때 되돌림 | 배율·예약은 nova 설정으로 변경 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `No valid host`인데 노드가 한가해 보임 | `usage show`(장부상 사용량), `audit`(유령 할당), 배율·예약 설정 |
| 후보는 있는데 실패 | scheduler 필터(`n-sch` 로그): 서버 그룹, AZ, 이미지 속성 |
| 새 노드를 추가했는데 배치가 안 됨 | `resource provider list`에 새 노드가 있는가, cell에 등록됐는가(`nova-manage cell_v2 discover_hosts`) |
| `resource provider` 명령이 없음 | `pip install osc-placement` |

## 8. 소스로 더 보기 (선택)

- Placement 개념과 API: [Placement 사용자 문서](https://docs.openstack.org/placement/2026.1/user/index.html)
- scheduler가 Placement를 쓰는 방식: `nova/scheduler/manager.py`의 `SchedulerManager.select_destinations` ([소스 지도](../source-reading.md))

## 확인 문제

1. 물리 코어 16개, RAM 64GB(예약 4GB), CPU 배율 4.0, RAM 배율 1.0인 노드에 vCPU 4·RAM 8GB VM은 몇 대까지 놓을 수 있나요?
2. 노드가 텅 비어 보이는데 `No valid host`가 납니다. 의심할 것 세 가지는?
3. scheduler가 노드를 고른 뒤 VM을 만들기 **전에** 장부에 먼저 적는 이유는?

<details><summary>답 보기</summary>

1. vCPU: 16 × 4 = 64 → 16대. RAM: 60GB → 7대. RAM이 먼저 바닥나므로 **7대**.
2. 유령 할당(audit), 예약·배율 설정으로 줄어든 판매 가능량, Nova 필터 조건(서버 그룹, AZ, trait 요구).
3. 동시에 여러 요청이 같은 노드를 고르더라도 장부 기록은 하나만 성공하므로, 자원을 두 번 팔지 않기 위해서입니다.

</details>

---

[← 03 Nova](03-nova.md) · [학습 순서](../learning-path.md) · [다음: 05 Neutron →](05-neutron.md)
