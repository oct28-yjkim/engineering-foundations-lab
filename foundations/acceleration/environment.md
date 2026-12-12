# 실습 환경 — 오늘 가진 장비로 어디까지 해 볼까

[12주 학습 순서](README.md) · [첫 비교 실습](labs/README.md) · [1주 시작](lessons/00-hardware.md)

빈 가상 디스크부터 시작하려면 [Ubuntu Server 설치와 단독 부팅](../numa/platform-build.md)을 따라가세요.

Ubuntu라고 적힌 터미널 하나로 모든 장치가 보이지는 않습니다. 먼저 이 터미널이 보는 커널과 CPU를 확인해 보세요. Windows의 WSL2에서 `uname -r`에 `microsoft`가 보이면 Linux 커널은 WSL이 준비한 것입니다. 새로 만든 커널의 부팅 결과는 별도 가상 머신의 콘솔에서 확인합니다.

```bash
uname -m
uname -r
cat /etc/os-release
lscpu -e=CPU,CORE,SOCKET,NODE
grep -E 'Cpus_allowed_list|Mems_allowed_list' /proc/self/status
```

## 1. 기본 환경 선택

| 지금 있는 환경 | 바로 해 볼 일 | 결과에 붙일 조건 |
| --- | --- | --- |
| Python 3가 있는 PC | [저장된 측정값 분석](labs/README.md), 5~7주 예제 계산 | 제공된 실측과 연습용 가상 자료를 구분 |
| Ubuntu 24.04 LTS 또는 WSL2 | CPU 고정, [체크섬 비교](lessons/09-accelerators.md), [일반 파일 읽기 비교](lessons/07-io.md) | VM에서는 게스트에 노출된 명령·스토리지 경로를 측정 |
| 별도 Ubuntu Server 24.04 LTS x86-64 빌드 VM | [Ubuntu 사용자 공간](lessons/00-hardware.md)과 [커널](lessons/01-kernel.md)을 만들어 QEMU에서 부팅 | 권장 4 vCPU·RAM 8GiB·여유 30GiB 이상. 기존 NUMA용 소형 VM은 공간부터 점검 |
| 전용 물리 서버·클러스터 | NUMA·HugeTLB, NIC 제어, SR-IOV, NVMe·가속 카드, GPU 통신 | 장치 소유권과 복구 콘솔을 확보한 실습 장비에 한해 설정 변경 |
| 이미 운영 중인 클라우드의 관측 자료 | [12주 한도 분석](lessons/11-cloud.md) | 기존 자료만 읽어도 됨. 계정 생성·인스턴스 실행은 필요 없음 |

빌드 VM은 패키지와 소스를 받는 작업 공간입니다. QEMU로 부팅하는 게스트는 내가 만든 커널과 사용자 공간을 시험하는 대상입니다. 벤치마크는 부하가 없는 기준 환경에서 별도로 실행합니다. 빌드 도중의 CPU 경합을 수치에 섞지 마세요.

## 2. 첫 비교를 위한 준비

예제 명령은 저장소 루트에서 Bash로 실행합니다. 강의 원본과 스크립트가 함께 있어야 합니다. 앞에서 사용한 저장소라면 `pwd`로 작업 위치를 확인합니다.

```bash
test -f foundations/acceleration/labs/compare.py
command -v python3 cc lscpu
```

도구가 없는 Ubuntu 실습 환경에서는 아래 패키지를 설치합니다. [1주](lessons/00-hardware.md)와 [2주](lessons/01-kernel.md)의 이미지 빌드 전용 패키지는 해당 장의 목록을 따릅니다.

```bash
sudo apt-get update
sudo apt-get install build-essential python3 python3-venv util-linux
```

[공통 러너](../lab-standard.md)는 선택 사항입니다. 새 가상 환경에서 설치하면 시스템 Python 패키지와 분리됩니다.

```bash
python3 -m venv "$HOME/efl-accel-venv"
source "$HOME/efl-accel-venv/bin/activate"
python3 -m pip install -r requirements-lab.txt
python3 scripts/lab_run.py foundations/acceleration --list
```

## 3. 실험 전에 기준선 남기기

```bash
run_dir=$(mktemp -d "$HOME/accel-run.XXXXXXXX")
bash foundations/numa/labs/platform-check.sh > "$run_dir/platform.txt"
uname -a > "$run_dir/kernel.txt"
cc --version > "$run_dir/compiler.txt"
printf '%s\n' "$run_dir"
```

실험마다 새 폴더를 사용합니다. 공유할 때는 호스트 이름, 사내 주소, 계정 식별자를 확인합니다. [NUMA의 설치 기준선](../numa/platform-build.md)과 연결해 설치 이미지와 패키지 버전도 보관하세요.

## 4. 측정과 복구 경계

- 전용 NIC 실험은 관리망과 분리된 두 시스템에서만 수행합니다. 기본 경로·SSH 접속 장치·가동 중인 볼륨을 전환하지 않습니다.
- 외부 장비가 없는 주에는 강의에 제공한 경로 판별 문제를 풉니다. 보이지 않는 장치나 실패한 가속 경로의 성능을 0으로 채우지 않습니다.
- 설정을 바꾸기 전에 원래 값과 확인 명령을 한 줄씩 적습니다. 측정이 끝나면 같은 명령으로 원복을 확인하고 기준 조건을 다시 실행합니다.
- 비용이 발생할 수 있는 클라우드·GPU 확장은 자동 실행하지 않습니다. 공통 러너는 로컬 관찰·예제 계산·체크섬 검사 범위입니다.

[학습 순서](README.md) · [실습 검증 범위](labs/validation.md)
