# 04. OVN의 전달 경로와 Cinder의 데이터 수명

[← 이전 강의](03-compute-networking.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](05-deployment-operations.md)

[과정](../curriculum.md) · [스토리지 LAB](../labs/storage-recovery.md)

<a id="os07"></a>
## OS07 — 논리 구성과 실제 packet forwarding

### 핵심 원리

이 모듈은 **ML2/OVN을 실제 선택한 환경**에서 수행합니다. Neutron API 객체가 mechanism driver를 거쳐 OVN의 논리 구성으로 반영되고, Northbound/Southbound 정보와 controller가 host의 OVS 데이터 경로에 연결됩니다. 논리 switch/router/port와 물리 chassis·interface를 연결해야 “port가 있는데 통신이 안 된다”를 조사할 수 있습니다.

OVN의 DHCP·routing·security group 구현은 기존 Neutron agent 기반 구성과 같지 않습니다. `ip netns`에 기대한 qrouter/qdhcp가 없다는 사실만으로 OVN 장애라고 단정하지 않습니다. 노드 역할·배포 방식·backend에 맞춰 `ovn-nbctl`, `ovn-sbctl`, `ovs-vsctl`, packet capture를 읽기 전용으로 사용합니다. 관리자 권한과 실제 DB 연결 방법은 환경별로 준비합니다.

### 실험

1. CLI의 network/port UUID를 논리 switch/port와 연결하고, 어느 chassis에 게스트가 있는지 확인합니다. 이름·주소를 추측하지 말고 실제 외부 ID/연결 정보를 기록합니다.
2. [SG 사건](../labs/incidents.md)의 새 TCP 연결을 선택하여 논리 정책과 실제 패킷 관측을 대조합니다. trace 도구의 계산 결과는 실제 패킷 capture와 구분합니다.
3. overlay의 encapsulation overhead와 physical MTU, tenant MTU를 비교합니다. Geneve/VXLAN이라는 이름만으로 유효 MTU를 고정 숫자로 외우지 않습니다.
4. 폐기 테스트 VM의 MTU 또는 별도 시험 경로 하나만 제한해 작은 요청과 큰 전송을 비교합니다. 변경 전 MTU를 기록하고 즉시 원복할 방법을 확보합니다. ICMP 차단·PMTUD·MSS 영향도 경쟁 가설에 둡니다. host 관리 인터페이스를 임의로 변경하지 않습니다.

산출물은 Neutron port→OVN logical port→chassis/OVS→guest 경로와 패킷 크기별 결과입니다. 구술: “작은 curl은 되는데 파일 전송이 멈춘 경우 웹 프로세스를 재시작하기 전에 무엇을 볼 것인가?” [OVN 운영·진단](https://docs.openstack.org/neutron/2026.1/admin/ovn/index.html)을 참고합니다.

<a id="os08"></a>
## OS08 — attach 성공, mount 성공, 데이터 보존

### 핵심 원리

Nova의 ephemeral root와 별도 Cinder volume은 수명 계약이 다릅니다. Cinder API·scheduler·volume service와 실제 backend, Nova의 attachment 연결, 게스트의 block device·filesystem은 서로 다른 층입니다. 볼륨 status를 강제로 바꾸는 작업이 실제 hypervisor 연결이나 게스트 mount를 정리해 주지는 않습니다.

처음에는 단순한 backend로 기능을 익히고 Ceph RBD는 선택 확장으로 다룹니다. Ceph는 OpenStack 자체와 같은 제품이 아니며 별도 quorum·replication·capacity·복구 조건이 있습니다. Cinder multiattach도 지원 backend·volume type·guest의 동시 쓰기 파일시스템을 확인해야 하며, 일반 ext4를 여러 VM에 동시 쓰기 mount하는 예제로 시작하지 않습니다.

### 데이터 수명 실험

[스토리지 LAB](../labs/storage-recovery.md)에서 장치를 식별하고 파일을 쓴 후 외부 원장에 checksum·filesystem UUID를 남깁니다. 게스트 sync/unmount→attachment 해제→VM 교체→새 VM에 연결→기존 filesystem mount 순서로 검증합니다. 디스크 이름이 바뀌어도 같은 볼륨이라는 증거를 제시합니다.

| 객체/행동 | 보장 범위를 확인할 질문 |
| --- | --- |
| image snapshot | 어떤 root disk를 담으며 별도 data volume도 포함하는가? |
| volume snapshot | 같은 storage backend의 장애에 독립적인가? |
| backup | 저장 위치·암호키·metadata·복원 서비스까지 남아 있는가? |
| VM 삭제 | data/boot volume의 delete-on-termination·실제 attachment는? |
| DB 복구 | crash-consistent storage와 application-consistent backup의 차이는? |

필수 반례는 “in-use지만 mount하지 않은 볼륨”, “다른 경로/root filesystem에 쓴 파일”, “snapshot 이후 추가된 데이터” 중 하나입니다. 운영 데이터 없이 합성 파일로 확인합니다. 구술: “같은 volume UUID를 다시 연결했다는 사실만으로 DB 복구가 완료됐는가?” [Cinder 운영](https://docs.openstack.org/cinder/2026.1/admin/index.html)을 연결합니다.

---

[← 이전 강의](03-compute-networking.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](05-deployment-operations.md)
