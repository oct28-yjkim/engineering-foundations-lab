# 01. 새 커널을 빌드했는데 왜 버전은 그대로일까

[← 00 Ubuntu 조립](00-hardware.md) · [12주 학습 순서](../README.md) · [용어 사전](../glossary.md) · [02 CPU와 IRQ →](02-cpu.md)

백업 서버의 드라이버를 바꿔 보려고 커널을 컴파일했습니다. 한참 기다린 끝에 빌드가 끝났는데 `uname -r`에는 여전히 원래 버전이 나옵니다. 어디서 잘못된 걸까요?

`uname`이 묻는 대상은 지금 셸을 실행하는 커널입니다. 방금 만든 커널은 아직 디스크 위 파일입니다. 오늘은 **어느 커널이 실제로 부팅됐고 그 안에서 모듈이 장치를 만들었는지**까지 확인합니다. 빌드 VM의 부팅 설정은 유지하고, 파일 두 개를 QEMU에 전달해 그 안에서만 실험합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 커널 설정 | 제작 명세 | 어떤 기능을 포함할지 기록한 `.config` |
| 내장 기능 `y` | 출고 때 장착한 부품 | 커널 이미지에 포함되어 초기 부팅부터 사용할 수 있는 기능 |
| 모듈 `m` | 필요할 때 끼우는 부품 | 커널이 실행되는 동안 필요한 기능을 추가할 수 있도록 따로 만든 `.ko` 파일 |
| QEMU | 가상의 시험 장비 | CPU와 장치를 에뮬레이션하고 지정한 커널로 게스트를 시작하는 프로그램 |
| 직렬 콘솔 | 부팅 순간부터 연결한 표시창 | 커널과 첫 프로그램의 출력을 빌드 VM 터미널로 전달하는 통로 |

## 2. 구조

**그림 1-1. 물리 구조: 빌드용 VM과 RAM에서 끝나는 시험 부팅**

```mermaid
flowchart TB
    B["빌드 VM · Ubuntu 24.04 amd64"] --> D["작업 디스크 · 소스와 결과 파일"]
    B --> Q["QEMU · 가상 CPU와 RAM 2 GiB"]
    D -->|커널과 초기 파일 묶음| Q
    Q -->|직렬 콘솔| T["터미널과 부팅 로그"]
```

게스트에 디스크와 외부 네트워크를 연결하지 않습니다. 실물 NIC 대신 Linux의 [dummy 드라이버](https://github.com/torvalds/linux/blob/v6.12/drivers/net/dummy.c)를 씁니다. 이 가상 장치는 패킷을 외부로 내보내지 않아서 장치 생성 여부만 시험할 수 있습니다.

**그림 1-2. 논리 구조: 빌드 결과가 들어가는 두 곳**

```mermaid
flowchart LR
    C["소스와 .config"] --> K["bzImage · 커널"]
    C --> M["dummy.ko · 모듈"]
    M --> I["게스트용 initramfs"]
    U["지난 주 rootfs.cpio.gz"] --> I
    K --> G["QEMU 부팅"]
    I --> G
```

커널 안에서 초기 파일 묶음을 풀어야 하므로 그 기능을 `y`로 켭니다. 가상 NIC는 첫 프로그램이 나중에 읽을 수 있게 `m`으로 설정합니다. [Linux 커널 빌드 문서](https://docs.kernel.org/admin-guide/quickly-build-trimmed-linux.html)

## 3. 동작 흐름

**그림 1-3. 동작 흐름: 같은 커널에 모듈 제공 여부만 바꿔 보기**

```mermaid
sequenceDiagram
    participant Q as QEMU
    participant K as 게스트 커널
    participant I as 첫 프로그램
    Q->>K: 같은 bzImage와 선택한 initramfs
    K->>I: 압축 해제 후 /init 실행
    I->>K: dummy.ko 적재 요청
    alt 모듈 파일 없음
        I-->>Q: probe=failed
    else 모듈과 커널 일치
        K-->>I: dummy0 생성
        I-->>Q: probe=ok
    end
    I->>Q: 게스트 종료
```

첫 실행에서는 의도적으로 모듈을 빼고, 두 번째 실행에서는 같은 커널에 모듈 파일을 전달합니다. 두 실행의 커널 이름과 배포판은 그대로여야 합니다. 이 실험에서 검증할 결과는 장치의 등장입니다. 두 부팅 시간으로 백업 속도를 추정할 수는 없습니다.

## 4. 기능 한눈에

| 확인할 것 | 수단 |
| --- | --- |
| 소스를 받은 뒤의 무결성과 배포자 | 압축을 해제한 tar에 `gpg --verify` 수행, 공개된 키 지문 대조 |
| 설정이 의존성 해석 후에도 남았는가 | `make olddefconfig` 뒤 `.config` 확인 |
| 모듈을 어느 커널에 맞춰 빌드했는가 | `make -s kernelrelease`, `modinfo -F vermagic` |
| 게스트에서 모듈이 동작했는가 | `guest_kernel=`, `dummy0`, `probe=ok` 세 줄 대조 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　커널 빌드 설정과 부팅 대상 → 현재 실행 버전과 활성 기능

1. **Skydive에 요청** “이 실습에서 ‘커널 빌드 설정과 부팅 대상’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 절차에서 필요한 도구와 터미널을 확인하세요. 전용 실습 환경에서 한 단계씩 직접 수행하고 단계별 상태를 적으세요. 첫 실습은 ‘LAB 1-1. 빌드 재료 확인하기’입니다.
3. **결과 확인** **현재 실행 버전과 활성 기능**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 빌드가 끝난 직후 빌드 VM에서 uname -r이 그대로인 이유는 무엇일까요?

실행기 계획 · 기본 제외 3 · [Skydive 사용법](../../preparation.md#skydive)

</details>

### LAB 1-1. 빌드 재료 확인하기

[지난 주](00-hardware.md)의 전용 VM에서 실행합니다. 여기서는 재현용으로 [Linux 6.12.30 소스](https://cdn.kernel.org/pub/linux/kernel/v6.x/)를 고정했습니다. Ubuntu가 배포하는 패치와 기본 설정을 유지해야 할 때는 [Canonical의 Ubuntu 커널 패키지 빌드 절차](https://ubuntu.com/kernel/docs/how-to/develop-customise/build-kernel/)를 사용하세요.

<!-- lab: skip reason="빌드 전용 VM의 패키지 설치와 커널 소스 다운로드" -->
```bash
(
    set -euo pipefail
    cd "$HOME/accel-lab"
    sha256sum -c rootfs.sha256
    uname -r > builder-kernel.txt
    sudo apt-get update
    sudo apt-get install -y build-essential bc bison flex libelf-dev libssl-dev \
        kmod cpio curl xz-utils gnupg dirmngr qemu-system-x86
    base=https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.12.30.tar
    curl -fSLo linux.tar.xz "$base.xz"
    curl -fSLo linux.tar.sign "$base.sign"
    gpg --locate-keys gregkh@kernel.org sashal@kernel.org
    xz -dc linux.tar.xz | gpg --status-fd 1 --verify linux.tar.sign - | tee signature.txt
)
```

서명은 **압축을 푼 tar**에 대한 것입니다. `VALIDSIG`의 기본 키 지문을 [kernel.org 공개 지문](https://www.kernel.org/signature.html)과 대조합니다. 서명 검증에 실패하거나 발행자를 확인할 수 없으면 여기서 멈추고 파일과 키를 다시 확인하세요.

### LAB 1-2. 설정을 바꾸고 이미지와 모듈 빌드하기

이제 일반 사용자로 진행합니다. 두 개 작업만 병렬로 돌려 메모리 압박을 줄입니다. VM에 따라 컴파일에 오래 걸릴 수 있습니다.

<!-- lab: skip reason="검증한 소스에서 x86_64 커널과 모듈 컴파일" -->
```bash
(
    set -euo pipefail
    cd "$HOME/accel-lab"
    sha256sum linux.tar.xz > source.sha256
    tar -xf linux.tar.xz
    cd linux-6.12.30
    make x86_64_defconfig
    cp .config ../config.before
    scripts/config --set-str LOCALVERSION "-accel" -d LOCALVERSION_AUTO \
        -e MODULES -e NET -e NETDEVICES -e NET_CORE -m DUMMY \
        -e BLK_DEV_INITRD -e RD_GZIP -e DEVTMPFS \
        -e SERIAL_8250 -e SERIAL_8250_CONSOLE
    make olddefconfig
    for key in MODULES BLK_DEV_INITRD RD_GZIP DEVTMPFS SERIAL_8250_CONSOLE; do
        grep -Fx "CONFIG_$key=y" .config
    done
    grep -Fx 'CONFIG_DUMMY=m' .config
    make -j2 bzImage modules
    cp .config ../config.after
    cp arch/x86/boot/bzImage drivers/net/dummy.ko ..
    make -s kernelrelease > ../release.txt
    cd ..
    modinfo -F vermagic ./dummy.ko
    test "$(modinfo -F vermagic ./dummy.ko | cut -d' ' -f1)" = "$(cat release.txt)"
    printf 'dummy.ko\0' | cpio --null -o -H newc | gzip -n -1 > module.cpio.gz
    cat rootfs.cpio.gz module.cpio.gz > guest.cpio.gz
    sha256sum config.after bzImage dummy.ko guest.cpio.gz > guest.sha256
)
```

`CONFIG_DUMMY=m`과 `vermagic`의 첫 단어가 각각 의도한 모듈 설정과 `release.txt`의 커널 이름인지 봅니다. 초기 파일 묶음 뒤에 모듈만 담은 묶음을 이어 붙였습니다. Linux는 [여러 개의 압축된 cpio 묶음](https://docs.kernel.org/driver-api/early-userspace/buffer-format.html)을 차례로 풀 수 있으므로 첫 주 결과물을 보존할 수 있습니다.

### LAB 1-3. 모듈이 없는 상태와 있는 상태를 비교 부팅하기

빌드 VM에 커널을 설치하는 단계는 없습니다. QEMU의 [직접 부팅 옵션](https://www.qemu.org/docs/master/system/linuxboot.html)으로 커널과 초기 파일 묶음을 지정하고, 가상화 확장을 쓸 수 없는 VM도 고려해 CPU 에뮬레이션을 선택했습니다.

<!-- lab: skip reason="QEMU에서 가상 장치 미생성과 복구를 순서대로 확인" -->
```bash
(
    set -euo pipefail
    cd "$HOME/accel-lab"
    sha256sum -c rootfs.sha256
    sha256sum -c guest.sha256
    for image in rootfs guest; do
        timeout 180 qemu-system-x86_64 -machine pc,accel=tcg -m 2048 \
            -nodefaults -display none -serial stdio -nic none -no-reboot \
            -kernel bzImage -initrd "$image.cpio.gz" \
            -append 'console=ttyS0 rdinit=/init panic=1' \
            | tr -d '\r' | tee "$image.log"
        grep -F "guest_kernel=$(cat release.txt)" "$image.log"
        grep -F 'guest_os=Ubuntu 24.04' "$image.log"
    done
    grep -Fx 'probe=failed' rootfs.log
    grep -F 'dummy0:' guest.log
    grep -Fx 'probe=ok' guest.log
    test "$(uname -r)" = "$(cat builder-kernel.txt)"
)
```

`rootfs.log`에는 `/dummy.ko` 파일이 없어 실패한 흔적과 `probe=failed`가 남아야 합니다. `guest.log`에는 `dummy0`와 `probe=ok`가 나옵니다. 첫 로그에 `guest_kernel=`조차 없다면 모듈 실패를 재현한 것이 아니므로 먼저 부팅을 점검합니다.

**복구와 인계** — 실험을 다시 시작할 때는 `rootfs.cpio.gz`를 지정하면 됩니다. 게스트 종료 후에도 빌드 VM의 `uname -r`이 같음을 기록하세요. 빌드 전에 만든 VM 스냅샷으로 돌아가기 전에는 설정 두 개와 해시, 버전, 로그를 따로 보관합니다. VM을 준비하기 어렵다면 현재 Ubuntu에서 `uname -r`과 `modinfo dummy`를 대조하고, 적재 가능 여부와 실제 사용 여부를 나눠 적습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 고정한 과거 소스와 기본 설정 | 현재 운영 배포판의 보안 패치와 장치 구성이 다름 | 네트워크를 분리한 시험 부팅으로 한정 |
| 게스트 RAM 2 GiB, 실행당 제한 180초 | 압축 해제와 소프트웨어 에뮬레이션이 메모리와 시간을 사용 | 종료 코드 124면 마지막 로그와 VM 자원을 확인 |
| 가상 NIC 한 개 | 실물의 DMA, IRQ 처리량과 드라이버 경로를 검증할 수 없음 | 다음 주에는 측정 대상 Ubuntu로 돌아가 CPU 배치를 비교 |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인과 복구 |
| --- | --- | --- |
| `dummy.ko`가 없음 | 설정이 내장 또는 비활성으로 바뀜 | `grep CONFIG_DUMMY .config`와 `CONFIG_NETDEVICES`를 확인하고 설정 단계부터 재빌드 |
| `No working init found` | `/init` 실행 권한이나 셸 누락 | 빌드 VM에서 `sudo ls -l rootfs/init rootfs/bin/sh`로 확인하고 첫 주 묶음을 재생성 |
| `Invalid module format` | 다른 빌드의 모듈이 섞임 | `modinfo -F vermagic ./dummy.ko`와 `guest_kernel=`을 대조한 뒤 같은 빌드 결과로 재조립 |

## 확인 문제

1. 빌드가 끝난 직후 빌드 VM에서 `uname -r`이 그대로인 이유는 무엇일까요?
2. `CONFIG_DUMMY=y`로 바꾸면 모듈 유무 비교가 왜 달라질까요?
3. 가상 NIC가 생성됐다는 사실로 실제 서버의 성능 향상을 말할 수 있을까요?

<details>
<summary>해설 보기</summary>

1. 빌드 VM은 기존 커널로 실행 중이며 새 이미지는 QEMU에서만 부팅됩니다.
2. 내장 설정이면 별도 모듈 파일 없이도 드라이버가 초기화될 수 있어 이번 대조 조건이 사라집니다.
3. 확인한 것은 장치 생성까지입니다. 실제 서비스 부하와 장비에서 처리량과 CPU 사용량을 측정해야 합니다.

</details>

이제 실제 서버로 돌아갑니다. [다음 주에는](02-cpu.md) 백업이 진행될 때 유독 한 CPU만 바쁜 이유를 두 작업으로 재현합니다.
