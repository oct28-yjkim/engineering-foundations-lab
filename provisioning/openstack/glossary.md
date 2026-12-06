# OpenStack 용어 사전 — 쉬운 말로

[전체 지도](../../STUDY_GUIDE.md) › [프로비저닝](../README.md) › [OpenStack](README.md) › 용어 사전

강의를 읽다 막히는 용어를 여기서 찾습니다. "쉬운 말" 칸은 정확한 정의를 대신하지 않고, 처음 감을 잡기 위한 비유입니다. 자세한 설명은 오른쪽 강의 링크로 이동합니다.

## 전체 구조

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 클라우드 / IaaS | cloud / Infrastructure as a Service | 서버·네트워크·디스크를 API로 빌려 주는 시스템 | [00](lessons/00-overview-first-vm.md) |
| 컨트롤 플레인 | control plane | 자원을 "관리"하는 쪽. API 서버, 스케줄러, DB, 메시지 큐 | [00](lessons/00-overview-first-vm.md) |
| 데이터 플레인 | data plane | 실제 일을 "하는" 쪽. VM이 돌고 패킷과 디스크 I/O가 흐르는 곳 | [00](lessons/00-overview-first-vm.md) |
| 컨트롤러 노드 | controller node | Control plane 서비스들이 설치된 서버 | [00](lessons/00-overview-first-vm.md) |
| 컴퓨트 노드 | compute node | VM이 실제로 실행되는 서버 (hypervisor가 깔린 서버) | [03](lessons/03-nova.md) |
| API 엔드포인트 | API endpoint | 서비스의 접수 창구 URL | [01](lessons/01-keystone.md) |
| RPC / 메시지 큐 | Remote Procedure Call / message queue | 서비스 내부 프로세스끼리 일을 넘기는 사내 메신저. OpenStack에서는 RabbitMQ | [03](lessons/03-nova.md) |
| DevStack | DevStack | 학습·개발용으로 OpenStack을 한 번에 설치하는 스크립트 | [설치](devstack-setup.md) |

## Keystone (인증)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 도메인 | domain | 회사. 사용자와 프로젝트를 묶는 가장 큰 단위 | [01](lessons/01-keystone.md) |
| 프로젝트 | project | 팀 계정. 자원(VM, 네트워크 등)은 항상 어느 프로젝트에 속함 | [01](lessons/01-keystone.md) |
| 사용자 | user | 로그인하는 사람 또는 프로그램 | [01](lessons/01-keystone.md) |
| 역할 | role | 권한 등급. `reader`(보기), `member`(만들기), `admin`(관리) | [01](lessons/01-keystone.md) |
| 역할 배정 | role assignment | "누가, 어느 프로젝트에서, 어떤 등급인가"의 기록 | [01](lessons/01-keystone.md) |
| 토큰 | token | 출입증. 로그인하면 받고, 모든 API 요청에 붙임 | [01](lessons/01-keystone.md) |
| 범위 | scope | 출입증이 유효한 범위 (어느 프로젝트용인가) | [01](lessons/01-keystone.md) |
| 서비스 카탈로그 | service catalog | 서비스 주소록. 토큰과 함께 받음 | [01](lessons/01-keystone.md) |
| 정책 | policy | 서비스별 "이 API는 어떤 등급이 쓸 수 있나" 규칙표 | [01](lessons/01-keystone.md) |
| 애플리케이션 자격 증명 | application credential | 사람 비밀번호 대신 프로그램에 주는 전용 열쇠 | [01](lessons/01-keystone.md) |

## Glance (이미지)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 이미지 | image | VM을 만들 때 복사해 쓰는 디스크 원본 (설치 CD가 아니라 이미 설치된 디스크) | [02](lessons/02-glance.md) |
| 디스크 형식 | disk_format | 이미지 파일 형식. `qcow2`(필요한 만큼만 차지), `raw`(통째로) | [02](lessons/02-glance.md) |
| 공개 범위 | visibility | 이미지를 누가 볼 수 있나. `public`, `private`, `shared`, `community` | [02](lessons/02-glance.md) |
| 저장소 / 백엔드 | store / backend | 이미지 파일을 실제로 보관하는 곳. 로컬 디스크, Swift, Ceph 등 | [02](lessons/02-glance.md) |
| 서버 | Snapshot | 실행 중인 VM 디스크를 새 이미지로 떠 놓은 것 | [02](lessons/02-glance.md) |
| cloud-init | cloud-init | VM이 처음 켜질 때 설정을 받아 적용하는 게스트 안의 프로그램 | [02](lessons/02-glance.md) |

## Nova (VM)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 서버 / 인스턴스 | server / instance | VM 한 대 | [03](lessons/03-nova.md) |
| 플레이버 | flavor | VM 크기 메뉴판 (vCPU, RAM, 디스크) | [03](lessons/03-nova.md) |
| 키 페어 | keypair | VM에 미리 넣어 줄 SSH 공개키 | [03](lessons/03-nova.md) |
| 하이퍼바이저 | hypervisor | VM을 실제로 돌리는 소프트웨어. 보통 KVM, libvirt가 조종 | [03](lessons/03-nova.md) |
| 스케줄러 | scheduler | VM을 어느 Compute 노드에 놓을지 고르는 배치 담당 | [03](lessons/03-nova.md) |
| 컨덕터 | conductor | 여러 단계 작업을 지휘하고 DB 접근을 대신하는 중간 관리자 | [03](lessons/03-nova.md) |
| 셀 | cell | Compute 노드를 묶는 단위. 규모가 커질 때 DB·큐를 나누기 위함 | [03](lessons/03-nova.md) |
| 메타데이터 서비스 | metadata service | VM이 "나는 누구지?"를 물어보는 내부 안내 데스크 (`169.254.169.254`) | [03](lessons/03-nova.md) |
| 크기 변경 / 마이그레이션 | resize / migrate | 크기 바꾸기 / 다른 노드로 옮기기 | [03](lessons/03-nova.md) |
| 보관(shelve) | shelve | VM을 내려서 창고에 보관 (자원 반납, 디스크는 이미지로 보존) | [03](lessons/03-nova.md) |

## Placement (자원 재고)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 리소스 공급자 | resource provider | 자원을 내놓는 주체. 보통 Compute 노드 한 대 | [04](lessons/04-placement.md) |
| 리소스 클래스 | resource class | 자원 종류. `VCPU`, `MEMORY_MB`, `DISK_GB` 등 | [04](lessons/04-placement.md) |
| 재고 | inventory | 재고표. 총량, 예약분, 초과 할당 비율 | [04](lessons/04-placement.md) |
| 할당 | allocation | 어느 VM이 어느 노드의 자원을 얼마나 쓰는지 적은 장부 | [04](lessons/04-placement.md) |
| 할당 배율 | allocation ratio | 초과 할당 배율. CPU 4.0이면 물리 코어 1개에 vCPU 4개까지 판매 | [04](lessons/04-placement.md) |
| 특성(trait) | trait | 노드의 특징 꼬리표. `HW_CPU_X86_AVX2`, `CUSTOM_GPU` 등 | [04](lessons/04-placement.md) |
| 할당 후보 | allocation candidates | "이 요구를 받아 줄 수 있는 노드 후보 목록" | [04](lessons/04-placement.md) |

## Neutron (네트워크)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 네트워크 | network | 가상 스위치 하나 (같은 L2 구역) | [05](lessons/05-neutron.md) |
| 서브넷 | subnet | 그 스위치에서 쓸 IP 대역과 게이트웨이·DNS 설정 | [05](lessons/05-neutron.md) |
| 포트 | port | 스위치의 꽂는 구멍. VM의 NIC 하나 = 포트 하나 | [05](lessons/05-neutron.md) |
| 라우터 | router | 서로 다른 네트워크를 이어 주고 외부로 나가게 해 주는 가상 공유기 | [05](lessons/05-neutron.md) |
| 유동 IP | floating IP | 외부에서 VM을 찾아올 수 있게 붙이는 공인(외부망) 주소. 내부 IP로 변환(NAT)됨 | [05](lessons/05-neutron.md) |
| 보안 그룹 | security group | 포트마다 붙는 방화벽 규칙 묶음 | [05](lessons/05-neutron.md) |
| 공급자 네트워크 | provider network | 실제 물리망에 바로 연결된 네트워크 (관리자가 만듦) | [05](lessons/05-neutron.md) |
| 셀프 서비스 네트워크 | self-service network | 사용자가 직접 만드는 사설 네트워크 | [05](lessons/05-neutron.md) |
| ML2 / 메커니즘 드라이버 | Modular Layer 2 / mechanism driver | Neutron이 실제 네트워크 장비·소프트웨어를 조종하는 플러그인 구조 | [05](lessons/05-neutron.md) |
| OVN / OVS | Open Virtual Network / Open vSwitch | 가상 스위치(OVS)와 그것을 중앙에서 설정하는 컨트롤러(OVN) | [05](lessons/05-neutron.md) |
| Geneve | Generic Network Virtualization Encapsulation | 노드 사이에 가상 네트워크 패킷을 실어 나르는 터널 방식 | [05](lessons/05-neutron.md) |
| MTU | Maximum Transmission Unit | 한 번에 보낼 수 있는 패킷 최대 크기. 터널 헤더만큼 줄어듦 | [05](lessons/05-neutron.md) |

## Cinder (볼륨)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 볼륨 | volume | VM에 꽂았다 뺐다 하는 외장 디스크 | [06](lessons/06-cinder.md) |
| 볼륨 유형 | volume type | 디스크 등급 (빠른 SSD, 큰 HDD 등). 어떤 backend에 만들지 결정 | [06](lessons/06-cinder.md) |
| 백엔드 | backend | 볼륨을 실제로 만드는 저장 장치. DevStack은 LVM | [06](lessons/06-cinder.md) |
| 연결(attachment) | attachment | 볼륨이 어느 VM에 꽂혀 있는지의 기록 | [06](lessons/06-cinder.md) |
| iSCSI | Internet Small Computer Systems Interface | 네트워크를 통해 디스크를 꽂은 것처럼 쓰는 방식 | [06](lessons/06-cinder.md) |
| 볼륨 스냅샷 | volume snapshot | 특정 시점의 볼륨 사진. 같은 backend 안에 남음 | [06](lessons/06-cinder.md) |
| 백업 | backup | 볼륨을 다른 저장소로 복사해 둔 것 | [06](lessons/06-cinder.md) |
| 볼륨에서 부팅 | boot from volume | 이미지 대신 볼륨을 루트 디스크로 VM을 켜는 방식 | [06](lessons/06-cinder.md) |
| 임시 디스크 | ephemeral disk | VM과 수명을 같이하는 디스크. VM을 지우면 같이 사라짐 | [06](lessons/06-cinder.md) |
