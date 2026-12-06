# DevStack 설치 — 첫 OpenStack 띄우기

[전체 지도](../../STUDY_GUIDE.md) › [프로비저닝](../README.md) › [OpenStack](README.md) › DevStack 설치

이 문서를 끝내면 **Ubuntu 24.04 VM 한 대(내 PC 안 또는 클라우드)에 OpenStack 전체(인증·이미지·Compute·네트워크·볼륨·웹 콘솔)가 떠 있고**, `openstack` 명령으로 VM을 만들 수 있습니다. 이후 모든 강의의 LAB이 이 환경을 씁니다.

| 항목 | 값 |
| --- | --- |
| 걸리는 시간 | VM 준비 30분 + `stack.sh` 15–30분 (인터넷 속도에 따라 다름) |
| 필요한 자원 | VM에 vCPU 4개 이상, RAM 8GiB 이상(16GiB 권장), 디스크 60GiB 이상 |
| 결과물 | Ubuntu 24.04 VM 안의 all-in-one OpenStack, `admin`·`demo` 계정 |

DevStack은 개발·학습용 설치 도구입니다. 재부팅 후 그대로 살아 있도록 만든 구성이 아니므로, VM을 끄기 전에 **스냅샷**을 떠 두면 다시 설치하는 시간을 아낄 수 있습니다.

## 1. 전체 구조

**그림 0-1. 물리 구조: PC·DevStack VM 안 서비스와 가상화 계층**

```mermaid
flowchart TB
    subgraph PC["내 PC 또는 클라우드"]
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

## 2. DevStack 호스트 준비 — 세 가지 중 하나

| 경로 | 언제 | 절 |
| --- | --- | --- |
| A. Linux PC(Ubuntu 데스크톱)에서 KVM VM | 리눅스 PC가 있고 RAM 24GiB 이상 | 2-A |
| B. 클라우드 VM(EC2 등) | PC 자원이 부족함, 시간당 비용 감수 | 2-B |
| C. Windows PC에서 Hyper-V VM | Windows PC만 있음 | 2-C |

DevStack이 지원하는 배포판은 Ubuntu 24.04(noble)/26.04, Debian 12/13, RHEL 9/10 계열입니다([stack.sh `SUPPORTED_DISTROS`](https://opendev.org/openstack/devstack/src/branch/master/stack.sh)). **Amazon Linux는 목록에 없으므로** DevStack 호스트는 Ubuntu 24.04로 만듭니다. Amazon Linux는 `openstack` CLI를 쓰는 클라이언트 머신으로만 씁니다.

### 2-A. Linux PC에서 KVM VM 만들기 (bash)

Ubuntu 22.04/24.04 데스크톱 기준입니다. Ubuntu 클라우드 이미지와 cloud-init으로 설치 화면 없이 VM을 만듭니다.

```bash
# 1) KVM·libvirt 설치, 중첩 가상화 확인 (Y 또는 1이면 OK)
sudo apt-get update && sudo apt-get install -y qemu-kvm libvirt-daemon-system virtinst cloud-image-utils
sudo usermod -aG libvirt,kvm "$USER"     # 적용하려면 로그아웃 후 재로그인
cat /sys/module/kvm_intel/parameters/nested 2>/dev/null || cat /sys/module/kvm_amd/parameters/nested

# 2) 이미지와 60GiB 디스크
cd /var/lib/libvirt/images
sudo curl -fLO https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img
sudo qemu-img create -f qcow2 -F qcow2 -b noble-server-cloudimg-amd64.img devstack.qcow2 60G

# 3) 로그인 계정(ubuntu)과 SSH 키를 넣는 cloud-init
[ -f ~/.ssh/id_ed25519.pub ] || ssh-keygen -t ed25519 -N '' -f ~/.ssh/id_ed25519
cat > /tmp/devstack-user-data <<CLOUD
#cloud-config
hostname: devstack
ssh_authorized_keys:
  - $(cat ~/.ssh/id_ed25519.pub)
package_update: true
packages: [git, cpu-checker]
CLOUD
sudo cloud-localds devstack-seed.iso /tmp/devstack-user-data

# 4) VM 생성: vCPU 4, RAM 16GiB, CPU 기능을 그대로 넘김(중첩 가상화)
sudo virt-install --name devstack --vcpus 4 --memory 16384 --cpu host-passthrough \
  --disk path=/var/lib/libvirt/images/devstack.qcow2 \
  --disk path=/var/lib/libvirt/images/devstack-seed.iso,device=cdrom \
  --os-variant ubuntu24.04 --import --network network=default --noautoconsole

# 5) IP 확인 후 접속 (부팅에 1~2분)
sudo virsh domifaddr devstack
DEVSTACK_IP=$(sudo virsh domifaddr devstack | awk '/ipv4/ {print $4}' | cut -d/ -f1)
ssh ubuntu@"$DEVSTACK_IP"
```

`--os-variant ubuntu24.04`가 없다는 오류가 나면 `--os-variant ubuntu22.04`로 바꿉니다. 스냅샷은 `sudo virsh snapshot-create-as devstack after-stack`으로 만듭니다. 접속한 뒤 아래 2-D로 갑니다.

### 2-B. 클라우드 VM (EC2)

- AMI: **Ubuntu Server 24.04 LTS** (Amazon Linux 아님), 루트 볼륨 gp3 60GiB 이상.
- 인스턴스: vCPU 4 · RAM 16GiB급(예: `m7i.xlarge`, `m6i.xlarge`). 일반 인스턴스는 KVM이 없으므로 `local.conf`에 `LIBVIRT_TYPE=qemu`를 넣습니다. cirros 실습에는 충분합니다.
- 보안 그룹: 22(SSH)만 내 IP로 엽니다. Horizon은 SSH 터널(`ssh -L 8080:localhost:80 ubuntu@<공인 IP>` 후 `http://localhost:8080/dashboard`)로 봅니다.
- 비용: 온디맨드 시간당 과금이고 정지 중에도 EBS 요금은 나옵니다. 실습이 끝나면 **stop**, 다시 안 쓰면 **terminate**합니다. 리전별 정확한 단가는 [EC2 온디맨드 요금](https://aws.amazon.com/ec2/pricing/on-demand/)에서 확인합니다.

접속(`ssh -i <키.pem> ubuntu@<공인 IP>`)한 뒤 아래 2-D로 갑니다.

### 2-C. Windows PC에서 Hyper-V VM

Hyper-V 기준입니다. VirtualBox·VMware도 같은 원리로 "중첩 가상화 켜기"만 해 주면 됩니다. WSL2는 systemd·네트워크·중첩 KVM 제약 때문에 DevStack 호스트로 권장하지 않습니다.

1. [Ubuntu 24.04 Server ISO](https://ubuntu.com/download/server)로 VM을 만듭니다. 이름은 `devstack`으로 가정합니다. 위 표의 vCPU·RAM·디스크를 할당하고, 동적 메모리는 끕니다.
2. VM을 **끈 상태에서** 관리자 PowerShell로 중첩 가상화를 켭니다. Hyper-V 설정이라 이 한 줄만 Windows 명령입니다.

   ```powershell
   Set-VMProcessor -VMName devstack -ExposeVirtualizationExtensions $true
   ```

3. VM을 켜고 Ubuntu를 설치합니다. OpenSSH 서버를 함께 설치하면 Windows 터미널(또는 WSL2)에서 `ssh`로 접속할 수 있습니다. 접속한 뒤 아래 2-D로 갑니다.

### 2-D. 공통 확인 (VM 안 bash)

어느 경로든 DevStack VM에 SSH로 들어와서 실행합니다.

```bash
sudo apt-get update && sudo apt-get install -y cpu-checker git
kvm-ok
ip -4 addr show scope global
```

예상 출력(앞부분):

```text
INFO: /dev/kvm exists
KVM acceleration can be used
```

`KVM acceleration can NOT be used`가 나오면 중첩 가상화 설정(2-A의 `nested`, 2-C의 2번)을 다시 확인합니다. 그래도 안 되거나 EC2 일반 인스턴스라면 아래 `local.conf`에 `LIBVIRT_TYPE=qemu`를 넣고 진행합니다. 소프트웨어 에뮬레이션이라 느리지만 cirros 같은 작은 이미지는 동작합니다. 마지막 명령의 IP(`inet` 뒤 주소)는 `local.conf`의 `HOST_IP`에 씁니다.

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

`/opt/stack/devstack/local.conf`를 만듭니다. 비밀번호는 영문·숫자만 씁니다(특수문자는 일부 서비스가 처리하지 못합니다). `HOST_IP`는 2-D에서 확인한 주소입니다.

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

[00강: OpenStack 한눈에 보기와 첫 VM](lessons/00-overview-first-vm.md)으로 이동합니다.
