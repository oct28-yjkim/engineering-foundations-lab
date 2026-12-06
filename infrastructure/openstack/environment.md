# OpenStack 실습 환경과 버전 계약

[시작](README.md) · [첫 LAB](labs/first-cloud.md) · [검증 상태](labs/validation.md)

## 세 가지 실행 경로

| 경로 | 준비 | 학습 범위·한계 |
| --- | --- | --- |
| 기존 학습 클라우드 | 전용 프로젝트, 일반 사용자, 관리자가 제공한 image/flavor/external network | 사용자 API·VM·네트워크·볼륨. 호스트 로그·quota 변경은 별도 운영자 필요 |
| DevStack | 새 전용 Linux VM 또는 서버, sudo 가능한 비-root 사용자 | 첫 기능·개발·소스 실험. 운영 배포·재부팅 내구성·HA를 보장하는 구성 아님 |
| Kolla Ansible | DevStack과 다른 새 Linux 환경, Ansible·컨테이너 기초, 관리/외부 인터페이스 | OS09 이후 배포·설정·운영. all-in-one은 단일 실패 지점이며 HA 아님 |

기본 제안은 Ubuntu 24.04, 학습 노드에 8 vCPU·RAM 16GiB·디스크 100GiB 정도입니다. 이는 작은 게스트를 위한 **예산 제안**이며 공식 최소 사양이나 성능 보장이 아닙니다. 호스트 OS의 자원은 별도로 남깁니다. Windows에서는 전용 Linux VM에 하드웨어 가상화 확장을 노출할 수 있는지 확인합니다. `/dev/kvm`, CPU virtualization flag, hypervisor 설정을 함께 확인하고, KVM 미지원 상태의 QEMU 에뮬레이션 결과를 KVM 성능으로 제출하지 않습니다.

Kolla 2026.1 문서는 2개 네트워크 인터페이스·RAM 8GB·디스크 40GB를 최소 조건으로 안내합니다. 실제 VM에 할당할 메모리·스토리지를 추가 계산합니다. [Quick Start](https://docs.openstack.org/kolla-ansible/2026.1/user/quickstart.html), [지원 OS](https://docs.openstack.org/kolla-ansible/2026.1/user/support-matrix.html)

## 버전 원장

교재 기준 release는 2026.1입니다. `latest` 명령과 stable 설정을 섞지 않습니다. branch 이름만으로 완전한 재현성을 주장하지 말고 아래를 기록합니다.

```text
OpenStack release / 서비스별 package version 또는 container digest
DevStack 또는 Kolla commit / constraints URL와 실제 해시
OS release / kernel / hypervisor / Python / OpenStackClient
OVS·OVN / Neutron mechanism driver / Cinder backend
cloud image URL·checksum·image UUID / flavor UUID·실제 사양
network CIDR·MTU / region / project UUID / role
source-reading snapshot / 실제 설치 source revision / 차이
```

수집기는 Python 3.10+ 표준 라이브러리만 사용하지만 실제 API 조회에는 `openstack` CLI와 인증 설정이 별도로 필요합니다. CLI를 새로 준비한다면 전용 venv에서 해당 release constraints를 사용한 뒤 설치된 정확 버전을 기록합니다. 예를 들어 2026.1 문서의 설치 경로는 다음과 같습니다. 네트워크·패키지 다운로드를 수행하는 수동 준비 명령입니다.

```bash
python3 -m venv "$HOME/openstack-lab-client"
source "$HOME/openstack-lab-client/bin/activate"
python3 -m pip install python-openstackclient -c https://releases.openstack.org/constraints/upper/2026.1
openstack --version
```

## DevStack 준비

**처음 설치한다면 [DevStack 설치 단계별 안내](devstack-setup.md)를 따르세요.** Windows에서 Ubuntu VM 준비부터 설치 확인까지 순서대로 정리했습니다. 아래는 특정 commit으로 고정해 재현하고 싶을 때의 참고입니다.

[공식 시작 안내](https://docs.openstack.org/devstack/latest/)를 읽고 **폐기 가능한 전용 OS**에서 실행합니다. 업무용 호스트나 기존 Kolla 노드에 설치하지 않습니다. 다음 checkout은 문서 작성 시 확인한 stable/2026.1 snapshot입니다. 다른 서비스와 pip/system package까지 모두 같은 commit으로 고정하는 것은 아닙니다.

```bash
git clone --branch stable/2026.1 https://opendev.org/openstack/devstack
cd devstack
git checkout da2f4d73f5ad74fc8ecfbe15bd7e20f6b0982dbb
git rev-parse HEAD
```

[local.conf 예시](labs/config/devstack.local.conf.example)를 읽고 실제 관리 IP·새로운 실습용 비밀번호로 바꿔 이 checkout의 `local.conf`로 저장합니다. 예시 문자열 그대로는 사용하지 않습니다. 사용자·sudo·네트워크 조건을 확인한 뒤 `./stack.sh`를 수동 실행합니다. 설치가 끝나면 실제 활성 서비스·Neutron backend·Cinder backend를 기록합니다. 이 교재는 설치 스크립트를 자동 실행하지 않습니다.

처음에는 DevStack이 만든 개발용 자원을 관찰할 수 있으나, 이후 LAB에는 전용 프로젝트와 이름 접두사·UUID 원장을 사용합니다. 기본 provider network가 호스트에서만 접근 가능한지, 물리 LAN에서 접근 가능한지는 설정에 따라 다릅니다. Floating IP가 있다는 이유로 인터넷이나 Windows 호스트에서 접근 가능하다고 가정하지 않습니다.

## Kolla 준비

[2026.1 Quick Start](https://docs.openstack.org/kolla-ansible/2026.1/user/quickstart.html)의 venv·의존성·inventory·password 생성 절차를 따릅니다. [globals 예시](labs/config/kolla.globals.yml.example)는 학습할 항목만 보여 주며 완성 배포 파일이 아닙니다. 실제 release 예제와 병합한 뒤 설정·이미지 태그·digest를 기록합니다.

관리 인터페이스와 Neutron external 인터페이스를 구분하고, external 인터페이스에 관리 SSH 주소를 잘못 두지 않습니다. 내부 VIP는 관리망의 미사용 주소입니다. all-in-one inventory로 `bootstrap-servers`, `prechecks`, `deploy`, `post-deploy`를 순서대로 실행하고 사용자 LAB을 재수행합니다. `prechecks`는 읽기 전용 검사라는 보장이 없으므로 전용 배포 호스트에서 수행합니다. Cinder LVM 선택 시 전용 backing storage가 별도로 필요합니다. 기존 디스크를 자동 초기화하는 명령은 제공하지 않습니다.

## 인증·네트워크·자원 준비 체크

- [clouds 예시](labs/config/clouds.yaml.example)를 저장소 밖의 `~/.config/openstack/clouds.yaml`로 복사하고 자기 endpoint·project·사용자로 채웁니다. 실제 파일은 소유자만 읽도록 설정합니다. TLS 환경은 CA 검증을 유지합니다. 격리 DevStack의 HTTP 사용 여부는 별도 기록합니다.
- 일반 LAB은 member 등 허용된 일반 역할로 수행합니다. admin 인증은 프로젝트/역할/quota 준비에만 별도로 사용하며 A/B 격리 검증에 재사용하지 않습니다.
- Ubuntu cloud image·적절한 flavor·외부 network·DNS·키 쌍 공개키를 준비합니다. 이미지 UUID와 checksum을 확인하고 cloud-init/SSH 기본 사용자 이름을 확인합니다.
- 실습 CIDR이 호스트/VPN/관리망과 겹치지 않아야 합니다. 허용 접속 원본 CIDR은 실제 패킷의 NAT 이후 source에 맞춥니다.
- 기본 예산: VM 1대(저장 복구 시 대체 VM 1대), 사설 network/subnet/router/SG 각 1개, FIP 1개, 1GiB 볼륨 1개. 실제 quota와 backing storage 여유를 확인합니다.
- 실습 생성물은 저장소 루트의 무시된 `lab-workspaces/openstack/` 또는 저장소 밖에 둡니다. 개인키·clouds.yaml·원시 로그·state·backup bytes는 커밋하지 않습니다.

환경이 준비되지 않으면 수집기의 기본 plan 출력과 강의·설계까지 수행하고 CLOUD-LAB은 미실행으로 남깁니다.
