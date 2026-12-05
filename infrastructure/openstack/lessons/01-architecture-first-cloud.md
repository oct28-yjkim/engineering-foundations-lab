# 01. IaaS 구조와 첫 사용자 기능

[학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](02-identity-images.md)

[과정](../curriculum.md) · [첫 LAB](../labs/first-cloud.md)

<a id="os01"></a>
## OS01 — API로 자원을 요청하는 일과 실제 실행하는 일

### 핵심 원리

OpenStack은 하나의 거대한 hypervisor가 아니라 API로 연결된 서비스 집합입니다. Keystone은 신원·scope·서비스 위치를, Glance는 이미지의 등록·조회·전달을, Nova는 인스턴스 수명과 Compute 작업을, Placement는 자원 inventory·allocation 정보를, Neutron은 네트워크 객체와 연결을, Cinder는 block volume 수명을 담당합니다. Horizon과 CLI는 이 API의 클라이언트입니다.

사용자가 VM을 요청하면 인증·인가, 입력/한도 확인, 배치 후보 탐색과 자원 할당, Compute의 hypervisor 작업, 네트워크 port·이미지·볼륨 준비 등이 연결됩니다. 이것을 하나의 원자적 transaction으로 생각하면 부분 실패를 설명할 수 없습니다. 정확한 호출 순서는 부팅 방식과 버전에 따라 달라지므로 [설치 구조](https://docs.openstack.org/install-guide/overview.html)를 출발점으로 실제 소스·로그를 대조합니다.

**Control plane**은 자원을 선언·배치·관리하는 경로이고, **data plane**은 게스트의 패킷·disk I/O가 흐르는 경로입니다. API 장애가 나도 기존 VM이 계속 응답할 수 있고, API가 정상이어도 게스트의 패킷이 막힐 수 있습니다. SQL DB는 각 서비스의 상태를, MQ는 서비스 간 비동기 작업을 지원하지만 모든 서비스가 동일한 DB나 동일한 메시지 경로를 사용하는 것은 아닙니다. OVN DB와 Nova DB도 다른 역할입니다.

### 실험과 반례

1. Controller/Compute에 무엇이 실행되는지 서비스·프로세스·컨테이너 목록으로 확인합니다. AIO에서 같은 host에 있다는 것과 같은 서비스라는 것을 구분합니다.
2. VM 생성에 필요한 image/flavor/network/key/SG와 각 객체를 관리하는 API를 표로 연결합니다.
3. “Horizon 접속 성공”, “Compute service up”, “VM ACTIVE”, “HTTP marker 수신”을 서로 다른 증거로 분류합니다.
4. 실제 배포 버전·backend·네트워크 그림을 [환경 원장](../environment.md)에 적습니다. 준비가 안 됐으면 예상 그림과 실행 결과 칸을 분리합니다.

산출물은 요청·제어·데이터 경로 그림과 관측 위치 6개입니다. 구술: “Horizon을 재시작하면 VM의 웹 서비스도 반드시 중단되는가?” 서비스 의존성과 경로로 답합니다.

<a id="os02"></a>
## OS02 — 생성 성공에서 업무 성공으로

### 핵심 원리

비동기 API의 접수와 최종 상태, guest OS의 부팅, cloud-init 완료, 애플리케이션 readiness는 서로 다릅니다. ACTIVE는 Nova가 보고하는 인스턴스 상태이며 애플리케이션 검증을 대신하지 않습니다. polling에는 제한 시간을 두고 ERROR·권한 실패·timeout을 구분합니다. timeout 후 같은 create를 다시 보내면 앞선 요청이 이미 만든 객체가 남을 수 있습니다.

image는 소프트웨어 초기 상태, flavor는 가상 하드웨어 선택, key pair는 SSH 공개키 전달에 쓰이는 입력입니다. security group은 네트워크 정책이며 Linux 사용자 인증을 대신하지 않습니다. Floating IP도 인터넷 전체에서 도달 가능함을 보장하는 장치가 아닙니다.

### 단계별 실험

| 단계 | 독립 정답 | 실패하면 먼저 볼 것 |
| --- | --- | --- |
| 생성 | 요청 UUID와 실제 project/객체 일치 | API 오류·quota·입력 존재 여부 |
| 부팅 | ACTIVE와 console의 OS 진행 | Nova task/fault·Compute·이미지 |
| 초기화 | cloud-init 완료와 service 실행 | metadata·DNS·패키지 저장소·로그 |
| 접속 | SSH key 인증과 HTTP marker | 경로·SG·게스트 listen·서비스 |
| 저장 | 올바른 mount의 checksum | attachment·장치 식별·파일시스템 |

[첫 LAB](../labs/first-cloud.md)을 수행한 뒤 [SG·quota 사건](../labs/incidents.md)을 각각 한 변인으로 적용합니다. 정상 상태를 저장하지 않고 장애를 만든 경우는 baseline부터 다시 작성합니다. 원래 workload와 동일한 입력으로 회복을 검증하며 재시작 명령의 exit 0으로 끝내지 않습니다.

산출물은 생성/관측/회복/정리 UUID 원장과 두 사건 보고서입니다. 구술: “이미 ACTIVE인 VM에 추가 create를 반복하는 대신 어떤 증거를 모을 것인가?”

---

[학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](02-identity-images.md)
