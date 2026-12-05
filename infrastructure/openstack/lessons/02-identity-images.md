# 02. 신원·권한·이미지와 부팅 초기화

[← 이전 강의](01-architecture-first-cloud.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](03-compute-networking.md)

[과정](../curriculum.md) · [관측](../operations.md)

<a id="os03"></a>
## OS03 — 인증된 사용자도 모든 프로젝트를 관리하지 못한다

### 핵심 원리

Keystone의 user·domain·project·role을 분리합니다. 인증은 principal을 확인하고, scope와 역할 부여 및 각 서비스의 policy가 허용 작업을 결정합니다. project-scoped token과 system/domain scope를 같은 것으로 취급하지 않습니다. service catalog의 endpoint/interface/region은 실제 어느 서비스로 요청할지를 결정하므로 cloud 이름 하나만 기록해서는 재현할 수 없습니다.

“member”, “reader”, “admin”의 이름만으로 모든 API 허용 여부를 단정하지 않습니다. service policy·release·배포 override와 scope 조건을 대조합니다. project는 자원/권한의 중요한 경계이지만 network 통신 격리와 동일 개념은 아닙니다. 공유 이미지·공유 network·RBAC 공유 정책은 별도로 확인합니다. [Keystone 운영](https://docs.openstack.org/keystone/2026.1/admin/index.html)을 참고합니다.

### 실험

운영자가 전용 project A/B와 일반 사용자 A/B를 준비합니다. 두 credential을 별도 clouds entry에 두고 token project_id를 확인합니다. A에서 만든 server/volume UUID에 대해 B가 show·변경을 시도하는 기대 결과를 먼저 적습니다. 오류가 403 또는 존재를 숨기는 404인지 실제 policy에 맞춰 기록하고, 관리자 관측으로 객체가 원래 존재함을 별도로 확인합니다. 고의로 거부된 요청은 정상적인 격리 증거일 수 있습니다.

| 요청 | 기대 결과의 이유 |
| --- | --- |
| A가 A의 VM 조회 | 허용된 role·project 범위 |
| B가 A의 VM 관리 | 공유/관리 policy가 없는 일반 사용자에게 거부 |
| A가 공유 image 조회 | Glance visibility/member 정책에 따라 허용 가능 |
| token이 만료된 요청 | 인증 실패; 객체가 없는 것과 구분 |

토큰 값 자체를 보고서에 남기지 않습니다. application credential은 자동화용으로 검토하되 만료·역할·회수·허용 범위를 실제 배포에서 확인합니다. credential 교체/회수가 이미 발급된 token에 미치는 영향도 조사 없이 즉시 전역 적용된다고 단정하지 않습니다.

산출물은 허용·거부 행렬과 실제 응답·객체 상태입니다. 구술: “admin credential로 A/B 자원을 모두 볼 수 있었다는 테스트가 사용자 격리를 증명하는가?”

<a id="os04"></a>
## OS04 — 이미지와 cloud-init은 서로 다른 단계다

### 핵심 원리

Glance의 이미지 데이터·형식·속성과 Nova가 선택한 flavor·hypervisor 호환성을 구분합니다. 다운로드 checksum, 등록한 image UUID, visibility, min RAM/disk를 기록합니다. cloud image는 부팅 후 metadata 또는 config drive 등 데이터 소스를 통해 키·user-data를 적용할 수 있으며, 그 동작은 이미지에 들어 있는 cloud-init 구성에도 의존합니다.

제공 [cloud-init](../labs/config/cloud-init.yaml)은 Python HTTP marker 서비스를 만들지만 패키지 설치에 DNS·egress가 필요합니다. ACTIVE인데 패키지 설치가 실패하면 image 문제라고 단정할 수 없습니다. 반대로 SG를 열어도 이미지의 SSH 사용자·키 주입·sshd 설정이 틀리면 접속이 안 됩니다.

### 작은 실험

1. 같은 image/flavor로 두 VM을 생성하고 UUID·host key·초기화 로그·HTTP marker를 비교합니다. 이미지가 같아도 identity가 같아야 하는 것은 아닙니다.
2. 폐기 VM의 user-data에 잘못된 패키지 이름 하나를 넣어 부팅과 초기화 실패를 분리합니다. 원래 VM은 유지하며 새 실험 VM만 대상으로 합니다.
3. `cloud-init status`, `/var/log/cloud-init.log`, `/var/log/cloud-init-output.log`, service journal을 읽고 마지막으로 성공한 단계를 찾습니다. 로그에는 민감 값이 포함될 수 있어 정제합니다.
4. snapshot의 포함 범위를 조사합니다. ephemeral root, 별도 Cinder volume, 실행 중 DB의 상태를 하나의 image snapshot이 모두 일관되게 담는다고 가정하지 않습니다.

산출물은 부팅→metadata→초기화→service→HTTP의 단계별 정답과 실패 위치입니다. user-data에는 합성 설정만 넣고 비밀번호를 이미지나 snapshot에 굳히지 않습니다. [Glance 문서](https://docs.openstack.org/glance/2026.1/), [cloud-init 데이터 소스](https://cloudinit.readthedocs.io/en/latest/reference/datasources/openstack.html)를 실제 이미지 버전과 대조합니다.

---

[← 이전 강의](01-architecture-first-cloud.md) · [학습 순서·지원 범위](../learning-path.md) · [다음 강의 →](03-compute-networking.md)
