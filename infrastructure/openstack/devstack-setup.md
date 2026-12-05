# DevStack 설치 — Windows에서 첫 OpenStack 띄우기

[전체 지도](../../STUDY_GUIDE.md) › [인프라](../README.md) › [OpenStack](README.md) › DevStack 설치

이 문서를 끝내면 **내 PC 안의 Ubuntu VM 한 대에 OpenStack 전체(인증·이미지·Compute·네트워크·볼륨·웹 콘솔)가 떠 있고**, `openstack` 명령으로 VM을 만들 수 있습니다. 이후 모든 강의의 LAB이 이 환경을 씁니다.

| 항목 | 값 |
| --- | --- |
| 걸리는 시간 | VM 준비 30분 + `stack.sh` 15–30분 (인터넷 속도에 따라 다름) |
| 필요한 자원 | VM에 vCPU 4개 이상, RAM 8GiB 이상(16GiB 권장), 디스크 60GiB 이상 |
| 결과물 | Ubuntu 24.04 VM 안의 all-in-one OpenStack, `admin`·`demo` 계정 |

DevStack은 개발·학습용 설치 도구입니다. 재부팅 후 그대로 살아 있도록 만든 구성이 아니므로, VM을 끄기 전에 **스냅샷**을 떠 두면 다시 설치하는 시간을 아낄 수 있습니다.

## 1. 전체 구조

```mermaid
flowchart LR
    subgraph PC["Windows PC"]
        subgraph VM["Ubuntu 24.04 VM (DevStack 호스트)"]
            API["OpenStack 서비스<br/>Keystone · Glance · Nova · Placement<br/>Neutron(OVN) · Cinder · Horizon"]
            INFRA["MySQL · RabbitMQ · memcached"]
            KVM["libvirt / KVM"]
            G1["게스트 VM (cirros)"]
            API --- INFRA
            API --> KVM --> G1
        end
        BROWSER["브라우저 → Horizon"]
    end
    BROWSER --> API
```

게스트 VM은 DevStack VM **안에서** 다시 실행되는 VM입니다(중첩 가상화). 그래서 DevStack VM에 가상화 확장(VT-x/AMD-V)을 넘겨 주는 설정이 중요합니다.

## 2. Ubuntu VM 준비 (Windows)

Hyper-V 기준입니다. VirtualBox·VMware도 같은 원리로 "중첩 가상화 켜기"만 해 주면 됩니다. WSL2는 systemd·네트워크·중첩 KVM 제약 때문에 DevStack 호스트로 권장하지 않습니다.

1. [Ubuntu 24.04 Server ISO](https://ubuntu.com/download/server)로 VM을 만듭니다. 이름은 `devstack`으로 가정합니다. 위 표의 vCPU·RAM·디스크를 할당하고, 동적 메모리는 끕니다.
2. VM을 **끈 상태에서** 관리자 PowerShell로 중첩 가상화를 켭니다.

   ```powershell
   Set-VMProcessor -VMName devstack -ExposeVirtualizationExtensions $true
   ```

3. VM을 켜고 Ubuntu를 설치합니다. OpenSSH 서버를 함께 설치하면 Windows 터미널에서 접속할 수 있습니다.
4. Ubuntu 안에서 KVM을 쓸 수 있는지 확인합니다.

   ```bash
   sudo apt update && sudo apt install -y cpu-checker git
   kvm-ok
   ```

   예상 출력:

   ```text
   INFO: /dev/kvm exists
   KVM acceleration can be used
   ```

   `KVM acceleration can NOT be used`가 나오면 2번 설정을 다시 확인합니다. 그래도 안 되면 아래 `local.conf`에 `LIBVIRT_TYPE=qemu`를 넣고 진행합니다. 소프트웨어 에뮬레이션이라 느리지만 cirros 같은 작은 이미지는 동작합니다.

5. VM의 IP를 확인해 둡니다. `local.conf`의 `HOST_IP`에 씁니다.

   ```bash
   ip -4 addr show scope global
   ```

## 3. DevStack 설치

[DevStack 공식 Quick Start](https://docs.openstack.org/devstack/latest/)의 절차를 그대로 따릅니다.

```bash
# 1) 전용 사용자 만들기
sudo useradd -s /bin/bash -d /opt/stack -m stack
sudo chmod +x /opt/stack
echo "stack ALL=(ALL) NOPASSWD: ALL" | sudo tee /etc/sudoers.d/stack
sudo -u stack -i

# 2) 이 저장소가 기준으로 삼는 2026.1 브랜치 받기
git clone --branch stable/2026.1 https://opendev.org/openstack/devstack
cd devstack
```

`/opt/stack/devstack/local.conf`를 만듭니다. 비밀번호는 영문·숫자만 씁니다(특수문자는 일부 서비스가 처리하지 못합니다). `HOST_IP`는 2-5에서 확인한 주소입니다.

```ini
[[local|localrc]]
HOST_IP=192.168.0.50
ADMIN_PASSWORD=labsecret
DATABASE_PASSWORD=$ADMIN_PASSWORD
RABBIT_PASSWORD=$ADMIN_PASSWORD
SERVICE_PASSWORD=$ADMIN_PASSWORD
LOGFILE=$DEST/logs/stack.sh.log
# KVM을 쓸 수 없을 때만 주석 해제
#LIBVIRT_TYPE=qemu
```

설치를 시작합니다.

```bash
./stack.sh
```

성공하면 마지막에 다음과 비슷한 요약이 나옵니다.

```text
This is your host IP address: 192.168.0.50
Horizon is now available at http://192.168.0.50/dashboard
Keystone is serving at http://192.168.0.50/identity/
The default users are: admin and demo
The password: labsecret
```

실패하면 `/opt/stack/logs/stack.sh.log`의 마지막 부분에서 처음 나온 `ERROR`를 찾습니다. 같은 VM에서 다시 시도할 때는 `./unstack.sh` 후 `./stack.sh`를 실행합니다. 꼬였다고 느껴지면 VM 스냅샷으로 돌아가는 편이 빠릅니다.

## 4. 동작 확인

```bash
source ~/devstack/openrc admin admin
openstack service list
openstack compute service list
openstack network agent list
openstack volume service list
```

예상 결과(일부):

```text
+----------------------------------+-------------+----------------+
| ID                               | Name        | Type           |
+----------------------------------+-------------+----------------+
| ...                              | keystone    | identity       |
| ...                              | glance      | image          |
| ...                              | nova        | compute        |
| ...                              | placement   | placement      |
| ...                              | neutron     | network        |
+----------------------------------+-------------+----------------+
```

Cinder는 릴리스에 따라 `cinderv3`(volumev3) 또는 `cinder`(block-storage) 이름으로 보입니다. `compute service list`에서 `nova-scheduler`, `nova-conductor`, `nova-compute`가 모두 `enabled` / `up`이면 정상입니다. 브라우저에서 `http://<HOST_IP>/dashboard`에 `admin` / 설정한 비밀번호로 로그인해 봅니다.

DevStack은 처음부터 다음 자원을 만들어 둡니다. 1강 LAB에서 그대로 사용합니다.

| 자원 | 이름 | 용도 |
| --- | --- | --- |
| 프로젝트·사용자 | `admin`, `demo` | 관리자 / 일반 사용자 |
| 이미지 | `cirros-…-x86_64-disk` | 수십 MB짜리 테스트용 Linux |
| flavor | `m1.tiny`, `m1.small`, … | VM 크기 |
| 네트워크 | `private`, `public` | 사설망 / Floating IP를 할당하는 외부망 |

## 5. 서비스는 어떻게 떠 있나

DevStack의 OpenStack 서비스는 `devstack@<서비스 약칭>` 이름의 systemd 유닛으로 실행됩니다([DevStack systemd 안내](https://docs.openstack.org/devstack/latest/systemd.html)).

```bash
sudo systemctl list-units 'devstack@*'
sudo systemctl status 'devstack@n-*'          # Nova 관련 유닛 전체
sudo journalctl -f -u devstack@n-cpu         # nova-compute 로그 실시간 보기
sudo systemctl restart devstack@n-cpu        # nova-compute 재시작
```

| 약칭 | 서비스 |
| --- | --- |
| `keystone` | Keystone (인증) |
| `g-api` | Glance API (이미지) |
| `n-api`, `n-sch`, `n-cpu`, `n-cond…`, `n-super-cond` | Nova API · scheduler · compute · conductor |
| `placement-api` | Placement |
| `q-svc` | Neutron 서버 |
| `c-api`, `c-sch`, `c-vol` | Cinder API · scheduler · volume |

실제 목록은 설치 옵션에 따라 조금씩 다르므로 `list-units` 결과를 기준으로 삼습니다. OVN 관련 프로세스는 `sudo systemctl list-units | grep -i ovn`으로 확인합니다.

## 다음 단계

[1강: OpenStack 구조와 첫 VM](lessons/01-architecture-first-cloud.md)으로 이동합니다.
