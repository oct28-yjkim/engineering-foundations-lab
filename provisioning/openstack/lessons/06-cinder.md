# 06. Cinder 딥다이브 — VM에 꽂는 외장 디스크

[← 05 Neutron](05-neutron.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·장애 대응 →](07-operations.md)

[용어 사전](../glossary.md#cinder-볼륨) · [공식 문서](https://docs.openstack.org/cinder/2026.1/)

가상 머신을 교체한 뒤에도 데이터를 쓰려면 디스크를 따로 관리할 수 있습니다. **Cinder**가 만든 디스크를 볼륨이라고 합니다. 볼륨에 데이터를 기록한 뒤 첫 가상 머신에서 분리하고 다른 가상 머신에 연결해 같은 파일을 읽어 봅니다.

이 강의를 마치면:

- 볼륨이 만들어지고 VM에 `/dev/vdb`로 보이기까지 거치는 서비스와 장치를 순서대로 설명합니다.
- 볼륨에 쓴 데이터가 VM을 바꿔도 살아남는 것을 직접 확인합니다.
- 볼륨 상태(`available`, `in-use`, `error_deleting` 등)를 보고 다음 행동을 고릅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Volume | USB 외장 하드 | 가상 머신에 연결해 디스크처럼 쓰는 블록 장치입니다. 파일 시스템은 가상 머신 안에서 만듭니다. |
| Ephemeral disk | 노트북 내장 디스크 | 가상 머신에 딸린 임시 디스크입니다. 가상 머신을 삭제하면 여기에 저장한 데이터도 사라집니다. |
| Backend | 외장 하드를 만드는 공장 | 볼륨의 데이터가 실제로 저장되는 시스템입니다. LVM, Ceph RBD, NFS 등을 사용합니다. |
| Volume type | 제품 등급 | "빠른 SSD", "큰 HDD"처럼 어느 backend·옵션으로 만들지 정하는 이름 |
| Attachment | "이 하드가 어느 PC에 꽂혀 있다"는 기록 | 볼륨 ↔ VM 연결 정보 |
| iSCSI | 네트워크로 연결한 USB 케이블 | 원격 디스크를 로컬 디스크처럼 쓰는 프로토콜. DevStack LVM 기본 방식 |
| os-brick | 케이블을 꽂아 주는 기사 | Compute 노드에서 iSCSI 등에 실제로 접속하는 라이브러리 |
| Snapshot | 그 순간의 사진 | 같은 backend 안에 남는 시점 사본. 원본 볼륨이 있어야 의미가 있음 |
| Backup | 다른 건물에 둔 사본 | 다른 저장소(Swift, NFS 등)에 복사. 원본 backend가 망가져도 복구 가능 |
| Boot from volume | 외장 하드로 부팅 | 루트 디스크를 볼륨으로 만들어 VM을 지워도 OS 디스크가 남게 함 |

## 2. 구조: 누가 무엇을 하나

**그림 6-1. 논리 구조: 볼륨 요청이 처리되는 경로**

```mermaid
flowchart LR
    U["사용자 / nova-compute"] --> API["cinder-api<br/>(c-api)<br/>접수·상태 기록"]
    API --> DB[("cinder DB<br/>volume, attachment,<br/>snapshot")]
    API -- "RPC" --> SCH["cinder-scheduler<br/>(c-sch)<br/>어느 backend에 만들까"]
    SCH -- "RPC" --> VOL["cinder-volume<br/>(c-vol)<br/>backend 드라이버 실행"]
    VOL --> LVM[("LVM 볼륨 그룹<br/>stack-volumes-lvmdriver-1")]
    VOL --> TGT["iSCSI target<br/>(LIO)"]
    TGT -. "iSCSI 연결" .-> BRICK["os-brick<br/>(Compute 노드)"]
    BRICK --> VIRT["libvirt<br/>VM에 /dev/vdb로 연결"]
```

**그림 6-2. 물리 구조: Controller·스토리지·Compute 노드 배치**

```mermaid
flowchart TB
    subgraph CTRL["Controller 노드"]
        CAPI["cinder-api (c-api)"]
        CSCH["cinder-scheduler (c-sch)"]
        CDB[("MySQL cinder DB")]
    end
    subgraph STOR["스토리지 노드 (DevStack에선 같은 VM)"]
        CVOL["cinder-volume (c-vol)"]
        VG[("LVM VG<br/>stack-volumes-lvmdriver-1")]
        LIO["LIO iSCSI target<br/>:3260"]
    end
    subgraph CMP["Compute 노드"]
        NCPU["nova-compute + os-brick"]
        VM["게스트 VM<br/>/dev/vdb"]
    end
    CAPI -->|"SQL"| CDB
    CAPI -.->|"RPC (RabbitMQ)"| CSCH
    CSCH -.->|"RPC (RabbitMQ)"| CVOL
    CVOL -->|"lvcreate"| VG
    CVOL -->|"target 설정"| LIO
    NCPU -->|"iSCSI 로그인"| LIO
    NCPU -->|"libvirt로 연결"| VM
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CAPI,CSCH,CVOL,LIO,NCPU,VM proc
    class CDB,VG store
```

| 구성 | 하는 일 | DevStack에서 확인 |
| --- | --- | --- |
| cinder-api | REST 접수, 권한 확인, DB 기록 | `systemctl status devstack@c-api` |
| cinder-scheduler | 용량·volume type 조건으로 backend 선택 | `devstack@c-sch` |
| cinder-volume | 드라이버로 실제 디스크 생성·삭제·연결 정보 생성 | `devstack@c-vol`, `openstack volume service list` |
| LVM backend | 볼륨 = 논리 볼륨(LV) 하나 | `sudo vgs`, `sudo lvs` |
| iSCSI target | LV를 네트워크 디스크로 내보냄 | `sudo targetcli ls` |
| os-brick + libvirt | Compute 노드에서 iSCSI 접속 후 VM에 디스크 추가 | `sudo iscsiadm -m session`, `sudo virsh domblklist <instance>` |

DevStack의 LVM 볼륨 그룹은 **실제 디스크가 아니라 `/opt/stack/data` 아래의 큰 파일(loop 장치)** 위에 만들어집니다. 학습에는 충분하지만, DevStack VM을 재부팅하면 loop 장치가 다시 붙지 않아 볼륨이 사라진 것처럼 보일 수 있습니다(7절 참고).

## 3. 동작 흐름

### 3-1. 볼륨 상태 변화

**그림 6-3. 상태 변화: 볼륨 상태**

```mermaid
stateDiagram-v2
    [*] --> creating: volume create
    creating --> available: backend에 생성 완료
    creating --> error: backend 실패·용량 부족
    available --> reserved: attach 요청 접수
    reserved --> attaching
    attaching --> in_use: VM에 연결 완료
    in_use --> detaching: detach 요청
    detaching --> available
    available --> extending: volume set --size
    extending --> available
    available --> deleting: volume delete
    deleting --> [*]
    deleting --> error_deleting: backend 삭제 실패
```

| 상태 | 뜻 | 할 수 있는 것 |
| --- | --- | --- |
| `available` | 어디에도 안 꽂힘 | attach, 삭제, 크기 확장, 스냅샷, 이미지로 업로드 |
| `in-use` | VM에 꽂힘 | detach, 스냅샷(환경에 따라 `--force` 필요) |
| `error` | 생성 실패 | 원인 확인 후 삭제 |
| `error_deleting` | backend에서 지우다 실패 | 관리자가 backend 확인 후 `volume set --state` 로 정리 |
| `attaching`/`detaching`에 멈춤 | Nova·os-brick·iSCSI 중간 실패 | 7절 문제 해결 순서 |

### 3-2. 볼륨을 VM에 꽂기까지

**그림 6-4. 동작 흐름: 볼륨을 VM에 연결하기**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant N as nova-api / nova-compute
    participant C as cinder-api
    participant V as cinder-volume
    participant B as os-brick (Compute)
    U->>N: server add volume vm vol
    N->>C: attachment 생성 (볼륨 reserved)
    N->>C: 이 Compute 노드 정보(iSCSI initiator 이름 등) 전달
    C->>V: 연결 정보 만들어 줘
    V->>V: iSCSI target에 LV 내보내기 + 접근 허용
    V-->>N: target 주소, IQN, LUN
    N->>B: 이 target에 접속
    B->>B: iscsiadm login → 호스트에 /dev/sdX 생김
    N->>N: libvirt로 VM에 디스크 추가 (게스트에서 /dev/vdb)
    N->>C: attachment 완료 (볼륨 in-use)
```

볼륨 연결은 **Nova(VM 쪽)와 Cinder(디스크 쪽)가 주고받는 대화**입니다. 그래서 attach 문제는 양쪽 로그(`n-cpu`, `c-vol`)를 함께 봐야 원인이 보입니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 빈 볼륨 | `openstack volume create --size 1 v1` |
| 이미지로 볼륨 | `openstack volume create --image cirros... --size 1 v-boot` |
| 연결·해제 | `openstack server add volume VM v1`, `openstack server remove volume VM v1` |
| 크기 확장 (축소 불가, 분리 상태에서) | `openstack volume set --size 2 v1` |
| 스냅샷 | `openstack volume snapshot create --volume v1 s1` |
| 스냅샷으로 새 볼륨 | `openstack volume create --snapshot s1 --size 1 v1-copy` |
| 볼륨으로 부팅 | `openstack server create --image IMG --boot-from-volume 1 ...` |
| volume type | `openstack volume type list`, `volume type show` |
| 서비스 상태 (관리자) | `openstack volume service list` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　볼륨 연결과 분리 → 인스턴스와 별개로 남은 데이터

1. **Skydive에 요청** “이 실습에서 ‘볼륨 연결과 분리’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 6-1. backend 둘러보기’입니다.
3. **결과 확인** **인스턴스와 별개로 남은 데이터**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** VM을 지웠더니 데이터도 사라졌습니다. 데이터는 어디에 있었을까요? 사라지지 않게 하려면?

실행기 계획 · 실행 후 직접 확인 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

전제: [05 강의](05-neutron.md)를 정리했고, 00 강의의 `lab-key`가 있습니다.

```bash
source ~/devstack/openrc demo demo
IMG=$(openstack image list -f value -c Name | grep -m1 cirros)
openstack security group rule list default --protocol tcp | grep -q 22 || \
  openstack security group rule create --proto tcp --dst-port 22 default
for n in 1 2; do
  openstack server create --image "$IMG" --flavor m1.tiny --network private \
    --key-name lab-key --wait vol-vm$n
done
FIP=$(openstack floating ip create public -f value -c floating_ip_address)
openstack server add floating ip vol-vm1 "$FIP"
FIP2=$(openstack floating ip create public -f value -c floating_ip_address)
openstack server add floating ip vol-vm2 "$FIP2"
SSH="ssh -i $HOME/.ssh/lab-key -o StrictHostKeyChecking=no"
```

### LAB 6-1. backend 둘러보기

```bash
openstack volume type list                 # lvmdriver-1, __DEFAULT__
source ~/devstack/openrc admin admin
openstack volume service list              # cinder-scheduler, cinder-volume 이 up 인가
source ~/devstack/openrc demo demo
sudo vgs                                   # stack-volumes-lvmdriver-1 의 VSize, VFree
sudo losetup -a | grep stack-volumes       # 볼륨 그룹이 올라간 파일
```

`VFree`가 이 DevStack에서 만들 수 있는 볼륨 총량의 상한입니다. 할당량(quota)이 남아 있어도 여기가 바닥나면 볼륨 생성이 `error`가 됩니다.

### LAB 6-2. 볼륨 하나를 끝까지 따라가기

```bash
openstack volume create --size 1 data1
openstack volume show data1 -c status -c id -c type
VID=$(openstack volume show data1 -f value -c id)
sudo lvs | grep "$VID"                     # volume-<VID> 라는 LV 하나가 생김

openstack server add volume vol-vm1 data1
openstack volume show data1 -c status -c attachments
sudo targetcli ls | grep -A3 "$VID"        # iSCSI target으로 내보내짐
sudo iscsiadm -m session                   # 호스트(=Compute)가 그 target에 접속
INST=$(source ~/devstack/openrc admin admin >/dev/null; openstack server show vol-vm1 -f value -c OS-EXT-SRV-ATTR:instance_name)
sudo virsh domblklist "$INST"              # vda(루트) + vdb(볼륨)
$SSH cirros@"$FIP" "lsblk"                 # 게스트에서 vdb 1G
```

같은 볼륨이 **LV → iSCSI target → 호스트 iSCSI 세션 → libvirt → 게스트 vdb**로 이어지는 것을 각 층에서 한 번씩 확인했습니다. `sudo targetcli ls`가 없다고 나오면 `grep CINDER_TARGET_HELPER ~/devstack/local.conf`로 다른 target 도구(`tgtadm`)를 쓰는지 확인하고 `sudo tgtadm --lld iscsi --mode target --op show`를 사용합니다.

### LAB 6-3. 데이터가 VM을 옮겨 다니는지 확인

cirros에는 파일 시스템 도구가 적어서, 디스크 첫 블록에 직접 글자를 써서 확인합니다.

```bash
$SSH cirros@"$FIP" "echo 'hello-cinder' | sudo dd of=/dev/vdb bs=512 count=1 conv=sync && sync"
openstack server remove volume vol-vm1 data1
openstack volume show data1 -c status        # available

openstack server add volume vol-vm2 data1
$SSH cirros@"$FIP2" "sudo dd if=/dev/vdb bs=512 count=1 2>/dev/null | head -c 12; echo"   # hello-cinder

openstack server delete --wait vol-vm2
openstack volume show data1 -c status        # VM이 사라져도 available 로 남음
```

VM은 사라졌지만 볼륨과 데이터는 남았습니다. 이것이 ephemeral 디스크와 볼륨의 가장 큰 차이입니다.

### LAB 6-4. 꽂혀 있는 볼륨은 지울 수 없고, 크기는 늘리기만 된다

```bash
openstack server add volume vol-vm1 data1
openstack volume delete data1 || true        # 실패: in-use
openstack server remove volume vol-vm1 data1

openstack volume set --size 1 data1 || true  # 실패: 같은 크기·축소는 불가
openstack volume set --size 2 data1          # 확장
openstack volume show data1 -c size -c status
openstack server add volume vol-vm1 data1
$SSH cirros@"$FIP" "lsblk /dev/vdb"          # 2G로 보임
openstack server remove volume vol-vm1 data1
```

OpenStack CLI는 확장할 때 볼륨이 `available`이기를 요구합니다. 꽂힌 채 확장(온라인 확장)은 Cinder API 3.42 이상과 드라이버 지원이 필요하며, 이때도 게스트 안의 파티션·파일 시스템은 직접 늘려야 합니다.

### LAB 6-5. 스냅샷과 복제

```bash
openstack volume snapshot create --volume data1 snap1
openstack volume snapshot show snap1 -c status
openstack volume create --snapshot snap1 --size 2 data1-copy
openstack server add volume vol-vm1 data1-copy
$SSH cirros@"$FIP" "sudo dd if=/dev/vdb bs=512 count=1 2>/dev/null | head -c 12; echo"   # hello-cinder
openstack server remove volume vol-vm1 data1-copy

openstack volume delete data1 || true        # 실패: 스냅샷이 있는 볼륨은 삭제 불가
sudo lvs | grep -E "volume-|snapshot-"        # 스냅샷도 같은 볼륨 그룹 안에 있음
```

스냅샷이 **같은 볼륨 그룹(같은 backend)** 안에 있다는 점이 중요합니다. backend 자체가 망가지면 스냅샷도 함께 사라지므로 백업을 대신하지 못합니다.

### LAB 6-6. 볼륨으로 부팅하고 VM 지우기

```bash
openstack server create --image "$IMG" --flavor m1.tiny --network private \
  --boot-from-volume 1 --key-name lab-key --wait bfv-vm
openstack server show bfv-vm -c image -c volumes_attached     # image 칸이 비고 볼륨이 붙음
BOOT_VOL=$(openstack server show bfv-vm -f json -c volumes_attached | python3 -c 'import json,sys; print(json.load(sys.stdin)["volumes_attached"][0]["id"])')
openstack server delete --wait bfv-vm
openstack volume show "$BOOT_VOL" -c status -c bootable
```

이 환경에서 VM을 지운 뒤 루트 볼륨이 남았는지(`available`, `bootable=true`) 지워졌는지 확인하고 기록합니다. 남는 경우 그 볼륨으로 VM을 다시 켤 수 있습니다.

```bash
openstack server create --volume "$BOOT_VOL" --flavor m1.tiny --network private --key-name lab-key --wait bfv-vm2
```

남은 볼륨은 할당량과 디스크를 계속 차지하므로, 볼륨으로 부팅하는 운영 환경에서는 "VM 삭제 시 볼륨도 삭제할지"를 미리 정해 두어야 합니다.

### 정리

```bash
openstack server delete --wait vol-vm1 bfv-vm2 2>/dev/null
openstack floating ip delete "$FIP" "$FIP2"
openstack volume delete data1-copy
openstack volume snapshot delete snap1
sleep 5; openstack volume delete data1 "$BOOT_VOL" 2>/dev/null
openstack volume list                      # 비어 있어야 함
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 볼륨 하나는 VM 하나에만 | 두 번째 VM에 붙이면 거부 | 공유가 필요하면 multiattach 지원 type + 클러스터 파일 시스템, 또는 NFS·Manila |
| 크기는 늘릴 수만 있음 | 축소 요청은 거부 | 작게 만들고 필요할 때 확장. 게스트 안에서 파티션·파일 시스템도 직접 확장해야 함 |
| in-use, 스냅샷 보유 볼륨은 삭제 불가 | 409/400 에러 | detach → 스냅샷 삭제 → 볼륨 삭제 순서 |
| 스냅샷은 백업이 아님 | backend 장애 시 원본과 함께 사라짐 | `cinder-backup` 서비스로 다른 저장소에 백업 (DevStack 기본 구성에는 꺼져 있음) |
| backend 용량과 quota는 별개 | quota가 남아도 backend가 차면 `error` | `sudo vgs`(DevStack), 운영에서는 backend 용량 모니터링 |
| 볼륨 성능 = 네트워크 + backend | iSCSI·Ceph는 로컬 디스크보다 지연이 큼 | 지연이 중요한 DB는 volume type(SSD backend)·QoS 설계 |
| 데이터 일관성은 게스트 책임 | 쓰는 중 스냅샷은 파일 시스템이 깨진 상태로 찍힐 수 있음 | 스냅샷 전 앱 정지·`sync`·`fsfreeze` |
| detach 전에 게스트에서 umount | 마운트된 채 떼면 게스트 쪽 I/O 에러·데이터 손실 | 게스트 `umount` 후 `server remove volume` |
| DevStack LVM은 loop 파일 위 | DevStack VM 재부팅 후 볼륨 그룹이 안 보일 수 있음 | 학습 후 VM 스냅샷 대신 재설치, 또는 `losetup`으로 다시 연결 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 볼륨이 `error` | `openstack volume show -c status`(사유가 짧음) → `sudo journalctl -u devstack@c-vol` / `c-sch` (용량 부족, 드라이버 에러) |
| `attaching`에서 멈춤 | `n-cpu` 로그의 os-brick 에러, `sudo iscsiadm -m session`, `sudo targetcli ls` |
| `detaching`에서 멈춤 | 게스트가 장치를 쓰고 있는지, `n-cpu` 로그. 관리자는 원인을 해결한 뒤 `openstack volume set --state available` (DB 상태만 바꾸므로 실제 연결이 끊긴 것을 확인한 뒤에만) |
| `error_deleting` | `c-vol` 로그, `sudo lvs`에 LV가 남았는지 |
| 재부팅 후 볼륨 전부 이상 | `sudo vgs`에 볼륨 그룹이 있는지, `sudo losetup -a`, `devstack@c-vol` 재시작 |
| `No valid backend` | `openstack volume service list`(c-vol down), volume type 조건, backend 남은 용량 |

## 8. 소스로 더 보기 (선택)

- attach 흐름의 Nova 쪽: `nova/virt/block_device.py`의 `DriverVolumeBlockDevice.attach`
- Cinder 쪽 연결 정보 생성: `cinder/volume/manager.py`의 `attachment_update`
- 개념: [Cinder 관리자 가이드](https://docs.openstack.org/cinder/2026.1/admin/index.html), [OSC volume 명령](https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/volume.html)

## 확인 문제

1. VM을 지웠더니 데이터도 사라졌습니다. 데이터는 어디에 있었을까요? 사라지지 않게 하려면?
2. 볼륨 상태가 `in-use`인데 게스트에서 `lsblk`에 디스크가 보이지 않습니다. 어느 층부터 확인해야 하나요?
3. 스냅샷을 매일 찍고 있으니 백업은 필요 없다는 주장의 문제는?
4. quota에 50GB가 남았는데 1GB 볼륨이 `error`가 됩니다. 의심할 것은?

<details><summary>답 보기</summary>

1. flavor의 ephemeral(루트) 디스크. 볼륨을 붙여 데이터를 그쪽에 두거나, 볼륨으로 부팅합니다.
2. Cinder DB 상태는 "기록"일 뿐입니다. 호스트의 iSCSI 세션(`iscsiadm -m session`) → `virsh domblklist` → 게스트 순서로 실제 연결을 확인합니다.
3. 스냅샷은 같은 backend 안에 있어서, backend 장애·삭제 실수에 원본과 함께 사라집니다. 다른 저장소에 복사하는 백업이 별도로 필요합니다.
4. backend 실제 용량 부족(`sudo vgs`), cinder-volume 서비스 down, volume type이 가리키는 backend 문제.

</details>

---

[← 05 Neutron](05-neutron.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·장애 대응 →](07-operations.md)
