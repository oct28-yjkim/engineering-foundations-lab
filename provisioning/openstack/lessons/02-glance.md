# 02. Glance 딥다이브 — VM의 출발점이 되는 디스크 이미지

[← 01 Keystone](01-keystone.md) · [학습 순서](../learning-path.md) · [다음: 03 Nova →](03-nova.md)

[용어 사전](../glossary.md#glance-이미지) · [공식 문서](https://docs.openstack.org/glance/2026.1/)

가상 머신을 새로 만들 때마다 운영체제를 설치하지 않아도 되는 이유는 **이미지**에 초기 디스크 상태를 저장해 두기 때문입니다. Glance가 관리하는 이미지로 새 가상 머신의 디스크가 만들어지는 과정을 살펴봅니다.

이 강의를 마치면:

- 이미지의 형식·공개 범위·속성이 무엇을 결정하는지 설명합니다.
- 이미지가 Glance 저장소 → Compute 노드 캐시 → VM 디스크로 흘러가는 경로를 실제 파일로 확인합니다.
- 이미지 업로드, 스냅샷, 프로젝트 간 공유를 직접 해 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Image | 설치가 끝난 하드디스크 원본 | 이 실습에서는 운영체제가 설치된 가상 머신의 초기 디스크 내용을 저장한 파일입니다. |
| disk_format | 압축 방식 | 디스크 파일의 형식입니다. `qcow2`는 사용량에 따라 파일이 커질 수 있고 `raw`는 디스크 내용을 그대로 담습니다. |
| container_format | 포장 상자 | 이미지를 별도 형식으로 포장했는지를 나타냅니다. `bare`는 포장하지 않은 파일입니다. |
| Visibility | 공개 범위 | `public` 모두 / `private` 우리 프로젝트만 / `shared` 지정 프로젝트 / `community` 누구나 쓰되 목록엔 안 뜸 |
| Property | 이미지에 붙은 메모 | `os_distro=ubuntu`, `hw_disk_bus=scsi` 처럼 Nova가 VM을 만들 때 참고 |
| Store | 창고 | 이미지 파일이 실제로 저장되는 곳 (로컬 디스크, Swift, Ceph RBD 등) |
| Snapshot | 현재 상태 사진 | 실행 중인 VM 디스크를 새 이미지로 저장한 것 |

**그림 2-1. 논리 구조: 이미지 객체와 공개 범위**

```mermaid
flowchart LR
    IMG["Image<br/>id · name · status"] -->|"가짐"| FMT["disk_format · container_format<br/>qcow2 · bare"]
    IMG -->|"가짐"| PROP["Property<br/>os_distro · hw_disk_bus"]
    IMG -->|"공개 범위"| VIS["public · private · shared · community"]
    VIS -->|"shared일 때"| MEM["Member<br/>공유받은 프로젝트"]
    IMG -->|"파일 위치"| LOC[("location<br/>store 안 경로")]
    SNAP["VM 스냅샷"] -->|"새 Image로 저장"| IMG
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class LOC store
```

## 2. 구조

| 구성 | 하는 일 | DevStack에서 |
| --- | --- | --- |
| glance-api | 이미지 등록·조회·업로드·다운로드 API | `devstack@g-api` |
| DB | 이미지 정보(이름, 형식, 크기, 체크섬, 속성, 공개 범위) | MySQL `glance` DB |
| Store backend | 이미지 파일 본체 저장 | 로컬 파일 `/opt/stack/data/glance/images/` |
| (Compute 쪽) 이미지 캐시 | 한 번 받은 이미지를 노드에 보관해 재사용 | `/opt/stack/data/nova/instances/_base/` |

Glance는 **정보(DB)와 파일(store)을 따로** 저장합니다. 그래서 운영 환경에서는 파일을 Ceph나 Swift처럼 여러 노드가 공유하는 저장소에 둡니다.

**그림 2-2. 물리 구조: 이미지 정보와 파일이 놓이는 곳**

```mermaid
flowchart TB
    CLI["openstack image create"]
    subgraph HOST["DevStack VM (운영에선 Controller·Compute 노드가 따로)"]
        GAPI["devstack@g-api<br/>glance-api"]
        GDB[("MySQL glance DB<br/>이름 · 형식 · 체크섬 · 공개 범위")]
        STORE[("/opt/stack/data/glance/images/<br/>이미지 파일 본체")]
        NCPU["devstack@n-cpu<br/>nova-compute"]
        BASE[("/opt/stack/data/nova/instances/_base/<br/>이미지 캐시")]
        DISK[("instances/UUID/disk<br/>VM 디스크 (qcow2 겹침)")]
    end
    CLI -->|"업로드 HTTP"| GAPI
    GAPI -->|"정보 기록"| GDB
    GAPI -->|"파일 저장"| STORE
    NCPU -->|"처음 한 번 다운로드"| GAPI
    NCPU -->|"보관"| BASE
    NCPU -->|"backing file로 연결"| DISK
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class GAPI,NCPU proc
    class GDB,STORE,BASE,DISK store
    class CLI ext
```

## 3. 동작 흐름: 이미지가 VM 디스크가 되기까지

**그림 2-3a. 동작 흐름: 이미지를 업로드하고 상태 확인**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant G as glance-api
    participant S as Store (파일)
    U->>G: image create (정보 등록, status queued)
    U->>G: 파일 업로드
    G->>S: 파일 저장, 체크섬 계산
    G-->>U: status active
```

이미지가 `active`가 된 뒤 VM을 만들면 컴퓨트 노드가 로컬 캐시부터 확인합니다.

**그림 2-3b. 동작 흐름: VM 디스크를 만들 때 캐시 확인**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant G as glance-api
    participant S as Store (파일)
    participant N as nova-compute
    participant B as _base 캐시
    participant D as VM 디스크
    Note over U,N: 나중에 VM 생성 요청
    N->>B: 이 이미지가 캐시에 있나?
    alt 캐시에 없음 (이 노드의 첫 VM)
        N->>G: 이미지 다운로드
        G->>S: 파일 읽기
        G-->>N: 이미지 데이터
        N->>B: 캐시에 저장 (필요하면 raw로 변환)
    end
    N->>D: 캐시를 바탕(backing file)으로 얇은 qcow2 디스크 생성
```

- **첫 VM이 느리고 두 번째부터 빠른 이유:** 6~10단계(다운로드)는 노드마다 처음 한 번만 일어납니다.
- **VM 디스크는 원본의 사본이 아니라 "차이만 기록하는" 얇은 파일**입니다. 원본(`_base`)은 읽기만 하고, VM이 쓴 내용만 VM 디스크에 쌓입니다. 그래서 VM 수십 대가 같은 이미지를 써도 디스크를 적게 씁니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 이미지 목록·상세 | `openstack image list`, `openstack image show <img>` |
| 업로드 | `openstack image create --disk-format qcow2 --container-format bare --file x.img name` |
| 속성 설정 | `openstack image set --property os_distro=ubuntu --min-ram 512 <img>` |
| 보호 (실수 삭제 방지) | `openstack image set --protected <img>` |
| VM 스냅샷 | `openstack server image create --name snap1 <server>` |
| 프로젝트 간 공유 | `openstack image set --shared <img>`, `openstack image add project <img> <project>` |
| 다운로드 | `openstack image save --file out.img <img>` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　이미지 형식과 등록 상태 → 인스턴스에 쓸 수 있는 이미지

1. **Skydive에 요청** “이 실습에서 ‘이미지 형식과 등록 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 2-1. 이미지 정보 읽기’입니다.
3. **결과 확인** **인스턴스에 쓸 수 있는 이미지**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 같은 이미지로 VM 10대를 같은 노드에 만들면 노드 디스크는 이미지 크기의 10배가 필요할까요?

실행기 계획 · 실행 후 직접 확인 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ~/devstack/openrc admin admin
sudo apt install -y qemu-utils   # qemu-img (대부분 이미 설치되어 있음)
```

### LAB 2-1. 이미지 정보 읽기

```bash
openstack image list
IMG=$(openstack image list -f value -c Name | grep -m1 cirros)
openstack image show "$IMG" -c disk_format -c container_format -c size -c visibility \
  -c min_disk -c min_ram -c os_hash_algo -c status
```

`size`는 바이트 단위의 파일 크기, `os_hash_algo`/`os_hash_value`는 무결성 확인용 체크섬입니다.

### LAB 2-2. 직접 업로드하고 저장 위치 확인

```bash
mkdir -p ~/images && cd ~/images
wget -q https://download.cirros-cloud.net/0.6.3/cirros-0.6.3-x86_64-disk.img
qemu-img info cirros-0.6.3-x86_64-disk.img      # file format: qcow2 확인

openstack image create --disk-format qcow2 --container-format bare --public \
  --file cirros-0.6.3-x86_64-disk.img --property os_distro=cirros my-cirros
MY_IMG=$(openstack image show my-cirros -f value -c id)

# Glance 창고에 실제 파일이 생겼는지
sudo ls -l /opt/stack/data/glance/images/ | grep "$MY_IMG"

# 체크섬 비교: 두 값이 같아야 함
openstack image show my-cirros -f value -c os_hash_value
sha512sum cirros-0.6.3-x86_64-disk.img
```

### LAB 2-3. 이미지 → 캐시 → VM 디스크 따라가기

```bash
NET=$(openstack network show private -f value -c id)
openstack server create --image my-cirros --flavor m1.tiny --network "$NET" --wait g-vm1
openstack server create --image my-cirros --flavor m1.tiny --network "$NET" --wait g-vm2

# 캐시: 이미지 하나당 파일 하나 (이름은 이미지 ID의 해시)
sudo ls -lh /opt/stack/data/nova/instances/_base/

# VM 디스크: backing file이 _base 파일을 가리킴
VM1=$(openstack server show g-vm1 -f value -c id)
sudo qemu-img info /opt/stack/data/nova/instances/$VM1/disk
sudo du -h /opt/stack/data/nova/instances/$VM1/disk
```

예상: `qemu-img info` 결과에 `backing file: /opt/stack/data/nova/instances/_base/...` 줄이 있고, VM 디스크 자체는 수 MB에 불과합니다. VM 두 대가 같은 `_base` 파일 하나를 함께 씁니다.

### LAB 2-4. VM 스냅샷으로 새 이미지 만들기

```bash
# 게스트 안에 표시 파일 남기기 (콘솔이나 SSH로 접속해 실행)
#   echo snapshot-test | sudo tee /root/marker.txt
openstack server image create --name g-snap1 --wait g-vm1
openstack image show g-snap1 -c status -c size -c properties
openstack server create --image g-snap1 --flavor m1.tiny --network "$NET" --wait g-vm3
```

g-vm3에 접속해 `/root/marker.txt`가 있으면, 스냅샷이 그 시점의 디스크 내용을 담았다는 뜻입니다. 스냅샷은 Glance 이미지라서 원래 VM을 지워도 남습니다.

### LAB 2-5. 다른 프로젝트와 공유하기

```bash
openstack image create --disk-format qcow2 --container-format bare --private \
  --file ~/images/cirros-0.6.3-x86_64-disk.img private-img
DEMO=$(openstack project show demo -f value -c id)

source ~/devstack/openrc demo demo
openstack image list | grep private-img || echo "demo에게 아직 안 보임"

source ~/devstack/openrc admin admin
openstack image set --shared private-img
openstack image add project private-img "$DEMO"

source ~/devstack/openrc demo demo
openstack image set --accept private-img
openstack image list | grep private-img      # 이제 보임
```

공유는 "제안 → 수락" 2단계입니다. 받는 쪽이 수락하기 전까지 목록에 뜨지 않습니다(ID를 알면 직접 사용은 가능).

### LAB 2-6. 잘못된 형식을 선언하면

```bash
source ~/devstack/openrc admin admin
openstack image create --disk-format raw --container-format bare \
  --file ~/images/cirros-0.6.3-x86_64-disk.img wrong-format
openstack server create --image wrong-format --flavor m1.tiny --network "$NET" --wait g-bad || true
openstack server show g-bad -c status -c fault 2>/dev/null
```

실제 파일은 qcow2인데 raw라고 신고했습니다. 버전에 따라 **업로드 단계에서 거절**되거나, **VM이 ERROR가 되거나 부팅하지 못합니다**. 어느 쪽이었는지 기록하고, `qemu-img info`로 실제 형식을 확인하는 습관이 왜 필요한지 정리합니다.

### LAB 2-7. 사용 중인 이미지를 지우면

```bash
openstack image delete my-cirros
openstack server show g-vm2 -c status         # 여전히 ACTIVE
sudo ls -lh /opt/stack/data/nova/instances/_base/   # 캐시 파일은 남아 있음
```

VM은 계속 돌아갑니다. 노드 캐시에 원본이 있기 때문입니다. 하지만 그 이미지로 **새 VM 만들기, rebuild, 다른 노드로 옮기기**는 실패할 수 있습니다.

### 정리

```bash
source ~/devstack/openrc admin admin
openstack server delete --wait g-vm1 g-vm2 g-vm3 g-bad 2>/dev/null
openstack image delete g-snap1 private-img wrong-format 2>/dev/null
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 노드별 첫 부팅이 느림 | 큰 이미지(수 GB)는 노드마다 처음 한 번 다운로드 | 이미지를 작게 유지, 공유 저장소(Ceph) 사용 시 복사 없이 생성 가능 |
| 형식을 자동으로 바꿔 주지 않음 | 선언한 형식과 실제 파일이 다르면 업로드 거절 또는 부팅 실패 | 업로드 전 `qemu-img info`로 확인 |
| backend마다 맞는 형식이 다름 | Ceph RBD에서 qcow2 이미지는 "복사 없이 즉시 생성" 이점을 못 씀 | Ceph 환경은 raw 이미지 사용 |
| 이미지 삭제는 실행 중인 VM에는 영향 없지만 | rebuild·이동·unshelve가 실패할 수 있음 | 쓰는 이미지는 `--protected`, 바꿀 때는 새 이미지 추가 후 교체 |
| `public` 이미지는 기본적으로 관리자만 만들 수 있음 | 일반 사용자는 private·shared만 | 공용 이미지는 운영자가 관리 |
| 이미지는 cloud-init 등을 미리 갖춰야 함 | 키 주입·호스트 이름 설정 등 초기화가 안 됨 | 클라우드용 이미지(cloud image) 사용 |
| 스냅샷은 디스크만 담음 | 메모리 상태, 붙어 있던 볼륨 내용은 포함 안 됨 | 볼륨은 Cinder 스냅샷·백업으로 따로 |
| 크기 상한 | Glance 설정 `image_size_cap`(기본 1TiB)보다 큰 이미지는 업로드 불가 | 큰 데이터는 볼륨으로 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 이미지가 `queued`에서 안 바뀜 | 파일 업로드가 끝났는가, `g-api` 로그 |
| VM이 `spawning`에서 오래 걸림 | 첫 부팅이면 이미지 다운로드 중일 수 있음. `n-cpu` 로그의 이미지 다운로드 메시지 |
| VM ERROR, fault에 image 관련 메시지 | 이미지 status가 `active`인가, 형식 선언, `min_disk`/`min_ram` 대비 flavor 크기 |
| 다른 프로젝트에서 이미지가 안 보임 | visibility, 공유 멤버 등록과 수락 여부(`openstack image member list <img>`) |

## 8. 소스로 더 보기 (선택)

- 이미지 상태 전이(queued → saving → active 등): [Glance 이미지 상태](https://docs.openstack.org/glance/2026.1/user/statuses.html)
- 이미지 명령 전체: [OpenStackClient image 명령](https://docs.openstack.org/python-openstackclient/2026.1/cli/command-objects/image-v2.html)

## 확인 문제

1. 같은 이미지로 VM 10대를 같은 노드에 만들면 노드 디스크는 이미지 크기의 10배가 필요할까요?
2. 이미지를 지웠는데 기존 VM이 멀쩡한 이유는? 그래도 곤란해지는 작업은?
3. 스냅샷으로 만든 VM에 원래 VM에 붙어 있던 볼륨 데이터가 있을까요?

<details><summary>답 보기</summary>

1. 아닙니다. `_base` 캐시 1개 + VM마다 변경분만 담는 얇은 디스크입니다. VM이 쓰는 만큼만 늘어납니다.
2. 노드의 `_base` 캐시에 원본이 남아 있기 때문입니다. 같은 이미지로 새 VM 만들기, rebuild, 이미지가 없는 다른 노드로 옮기기가 실패할 수 있습니다.
3. 없습니다. 서버 스냅샷은 루트 디스크만 이미지로 만듭니다. 볼륨은 Cinder에서 따로 보존합니다.

</details>

---

[← 01 Keystone](01-keystone.md) · [학습 순서](../learning-path.md) · [다음: 03 Nova →](03-nova.md)
