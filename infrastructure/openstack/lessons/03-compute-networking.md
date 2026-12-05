# 03. Compute 배치와 네트워크 객체

[← 이전 강의](02-identity-images.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](04-ovn-storage.md)

[과정](../curriculum.md) · [소스 지도](../source-reading.md)

<a id="os05"></a>
## OS05 — quota, Placement, scheduler, hypervisor

### 핵심 원리

quota는 프로젝트 등의 사용 상한입니다. Placement의 resource provider inventory·allocation과 scheduler의 선택 조건은 실제 배치 가능성을 다룹니다. 한도가 남아 있어도 CPU/RAM/disk·trait·aggregate·AZ·host 상태 등 조건을 만족하는 후보가 없을 수 있습니다. quota를 늘리는 작업과 배치 자원을 늘리는 작업은 다른 해결책입니다.

Nova의 API, conductor, scheduler, compute 역할을 호출 경로로 읽습니다. conductor의 DB/작업 조정과 compute의 hypervisor 실행을 구분하고, API request 접수 후 비동기 실패가 어디에 남는지 확인합니다. `vm_state`, `task_state`, power state는 서로 다른 관측이며 동일하지 않을 수 있습니다. 오류 문자열 하나로 무조건 서비스 전체를 재시작하지 않습니다.

### 실험과 반례

1. 동일 image/network에서 두 flavor의 요구 자원을 비교합니다. 작은 실습의 실제 capacity를 넘는 대규모 요청 대신 운영자가 준비한 제한된 flavor/조건을 사용합니다.
2. [quota 사건](../labs/incidents.md)을 quota 거부의 증거로 남깁니다. 별도 실험에서 충분한 quota지만 충족하지 못하는 배치 조건을 선택해 오류 위치를 비교합니다. 조건이 안전하게 준비되지 않았다면 두 번째는 설계로 남깁니다.
3. server UUID·생성 시간·request ID로 API, scheduler, compute 로그를 연결합니다. 관리자 전용 필드가 일반 사용자에게 보이지 않는 경우 수집 불가라고 기록합니다.
4. 삭제·생성 실패 후 server, port, volume, allocation의 잔존을 조사합니다. 불일치를 발견해도 DB row나 allocation을 임의로 삭제하지 않습니다.

소스에서는 `API.create`, `SchedulerManager.select_destinations`, `ComputeManager.build_and_run_instance`와 `RequestSpec`/`Instance` 사용 지점을 따라갑니다. 조회 API의 eventually consistent 관측과 실제 worker 완료 시점을 구분합니다. 구술: “메모리가 남는데 NoValidHost가 나는 두 가지 가설을 어떤 관측으로 가를 것인가?”

[Nova quota](https://docs.openstack.org/nova/2026.1/admin/quotas.html), [Placement 개요](https://docs.openstack.org/placement/2026.1/)를 읽습니다.

<a id="os06"></a>
## OS06 — network, subnet, port, router와 실제 도달성

### 핵심 원리

network는 L2 연결을 표현하고 subnet은 주소 범위·gateway·DNS 등의 설정을, port는 연결점과 주소·보안 정책 등을 표현합니다. router와 외부 network 연결은 사설망에서 외부로 가는 경로를 구성합니다. provider network는 물리 인프라 매핑을, self-service network는 사용자 주도의 네트워크 구성을 이해하는 출발점입니다. backend와 배포 설정에 따라 실제 구현이 다릅니다.

Floating IP와 fixed IP의 관계, SNAT/DNAT, security group, 게스트 방화벽·listen address를 구별합니다. `0.0.0.0` listen과 외부 ingress 허용은 서로 다른 설정입니다. DNS 실패는 IP로의 TCP 연결 성공과 동시에 존재할 수 있습니다.

### 패킷 경로 실험

종이에 `client → 외부망 → FIP/NAT → 논리 router/network → VM port → guest NIC → socket`을 그리고 실제 backend에서 이 단계가 어디에 구현되는지 붙입니다. 다음 순서로 한 경로씩 검증합니다.

| 질문 | 관측 | 반례 |
| --- | --- | --- |
| IP를 받았는가? | guest address/route, Neutron fixed_ip·port | port 존재만으로 DHCP/metadata 정상 가정 |
| 서비스가 듣는가? | guest `ss -lnt`, loopback curl | SG를 열면 프로세스도 생긴다고 가정 |
| 같은 망에서 도달하는가? | 명시한 peer의 TCP 요청, SG | ping 거부를 TCP 전체 실패로 해석 |
| 외부에서 도달하는가? | FIP association·route·새 TCP flow | FIP 할당을 외부 라우팅 증거로 사용 |
| 이름으로 도달하는가? | DNS 응답과 IP 직접 요청 비교 | DNS와 NAT 장애를 같은 원인으로 처리 |

Neutron backend가 OVN이면 다음 강의로 연결합니다. Linux bridge/ML2 OVS agent 기반 배포의 namespace·agent 진단을 OVN에 그대로 복사하지 않습니다. 산출물은 실제 topology, port/SG UUID, 성공·실패 구간과 두 경쟁 가설입니다. [Neutron 운영 가이드](https://docs.openstack.org/neutron/2026.1/admin/)를 사용합니다.

---

[← 이전 강의](02-identity-images.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](04-ovn-storage.md)
