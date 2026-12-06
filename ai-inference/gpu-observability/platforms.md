# 플랫폼·버전·GPU 기능의 지원 범위

[트랙 시작](README.md) · [실행 환경](labs/00-prepare.md) · [공유·분할 실습](labs/06-sharing.md) · [검증 이력](validation.md)

확인일: **2026-12-05 (Asia/Seoul)**. “지원”과 “이 장비에서 성공”은 별개입니다. 아래 native Ubuntu/Amazon Linux는 공식 자료 조사이며 이 장비를 해당 OS로 재설치해 시험한 결과가 아닙니다.

## 1. CUDA와 OS를 나누어 보기

현재 NVIDIA RTX 3050 자체가 CUDA-capable GPU입니다. 별도의 “CUDA 장비”를 구매해야 한다는 뜻이 아닙니다. CUDA는 이 GPU에서 연산하는 플랫폼/API이며 Windows binary와 Linux binary·toolchain·드라이버 경로는 다릅니다. PyTorch/CUDA API의 개념은 같아도 빌드 산출물과 모든 관측 기능이 같지는 않습니다.

| 항목 | Windows native | Windows + WSL2 Ubuntu | Native Ubuntu | Amazon Linux 2023 |
| --- | --- | --- | --- | --- |
| CUDA 실행 | Windows driver + Windows runtime/wheel | Windows driver가 제공하는 GPU + Linux runtime/wheel | Linux driver + Linux runtime | Linux driver + Linux runtime; GPU EC2/장치 필요 |
| CUDA C++ 빌드 | Windows CUDA Toolkit + 지원 MSVC | Linux toolkit/nvcc; Linux display driver 설치 금지 | 지원 GCC/toolkit | 지원 GCC/RPM/toolkit |
| 기존 Linux 실행 파일 | 그대로 실행 불가 | Linux ELF 실행 | Linux ELF 실행 | ABI/glibc/arch 충족해야 실행 |
| PyTorch CUDA | 지원 Windows wheel 선택 | 실제 2.6.0+cu124 연산 성공 | 공식 Linux wheel 경로 | wheel ABI·Python·arch 확인 |
| vLLM | 공식 native Windows 경로 없음 | 0.8.5 V0/V1 실제 요청 성공 | 공식 Linux 경로 | Linux 조건·wheel/빌드 의존성 충족 필요 |
| TEI GPU image | Linux container 경유 필요 | SM86 1.7.4 실제 요청 성공 | 해당 GPU용 image | GPU/driver/container runtime 조건 필요 |
| Linux Docker GPU | Windows native 컨테이너와 다름 | WSL 내부 Engine 또는 Desktop WSL2 backend | NVIDIA Container Toolkit | NVIDIA Container Toolkit + 배포판 패키지 |
| Unified Memory | 전체 기능을 native Linux와 같게 가정 금지 | full UM·CPU/GPU concurrent access 제약 | GPU/driver별 기능 확인 | GPU/driver별 기능 확인 |
| OpenGL-CUDA interop | 지원 조합 별도 확인 | NVIDIA WSL 문서상 미지원 | GPU/display stack 조건 | headless/driver 구성 조건 |

근거: [CUDA WSL](https://docs.nvidia.com/cuda/wsl-user-guide/index.html), [CUDA Linux 설치](https://docs.nvidia.com/cuda/cuda-installation-guide-linux/index.html), [vLLM 0.8.5 설치](https://docs.vllm.ai/en/v0.8.5/getting_started/installation/gpu.html), [Docker Desktop GPU](https://docs.docker.com/desktop/features/gpu/), [TEI hardware](https://huggingface.co/docs/text-embeddings-inference/supported_models). Windows native의 기능을 WSL Linux 지원 결과로 대신 인증하지 않습니다.

## 2. 관측 항목별 차이

| 항목 | Windows native | 현재 WSL2 + RTX 3050 | Native Ubuntu / AL2023 |
| --- | --- | --- | --- |
| 전체 GPU activity·VRAM·온도·전력 | nvidia-smi/NVML에서 장치 지원 필드 | 실제 기본 필드 수집 성공 | 드라이버/장치 지원 필드 수집 경로 |
| 프로세스 PID·VRAM | WDDM에서는 프로세스 VRAM N/A 가능 | 두 CUDA PID 확인; 이름/VRAM 제한·N/A | 지원 장치/권한/namespace에서 확인; 항상 완전한 귀속은 아님 |
| dmon/pmon | 명령별 실제 필드 확인 | pmon 세부 값 미제공; 단순 명령 성공으로 인증 불가 | 지원 필드·MIG 제약 별도 확인 |
| DCGM native daemon | Linux 배포 경로와 다름 | 공식 full-passthrough 지원 경로 밖; **기본 exporter 필드는 실제 성공** | DCGM 공식 지원 배포판에 Ubuntu·AL2023 포함 |
| DCGM profiling counters | 기본 Linux DCGM 경로 아님 | 현재 GPU에서 profiling 미지원 로그 | 지원 datacenter GPU·권한·DCGM 조건 필요; GeForce라고 모두 지원 아님 |
| ECC·NVLink·NVSwitch·메모리 온도 | 하드웨어·driver 지원 필요 | 해당 기능 없음/미지원. 0을 유효 측정으로 해석 금지 | 배포판만 바꿔도 없는 하드웨어 기능이 생기지 않음 |
| PyTorch allocated/reserved | 프로세스 allocator에서 수집 | 실제 수집 성공 | 같은 API; 외부 allocator 사용량은 포함하지 않음 |
| 서버 요청·queue·TTFT·embedding 지표 | 해당 서버가 실행되는 곳에서 수집 | vLLM/TEI raw metrics 실제 성공 | 서버 버전의 metric 계약이 우선 |
| Prometheus/Grafana | 원격/WSL endpoint 시각화 가능 | Linux Engine의 loopback lab 구성 제공 | 같은 HTTP 수집; 주소·권한·버전 조건 확인 |
| PyTorch GPU kernel trace | CUPTI/tool/권한 조건 | 현재 kernel 0; CPU·CUDA runtime trace만 확인 | 도구·driver·CUPTI·권한별 검증 필요 |
| Nsight Systems GPU timeline | 지원 driver·GPU·권한 필요 | report 생성, GPU kernel table 없음 | 공식 지원 플랫폼/버전 확인 |
| Nsight Compute counter | Windows counter 권한 등 필요 | 2024.3.2 장치 오류; 원인 미확정 | supported GPU/tool·counter 권한 필요 |
| power limit/clock/reset/compute mode 변경 | GPU·WDDM/TCC·권한에 따라 제한 | 일반 Linux 관리 기능과 동일하지 않음 | GPU/driver/권한·작업 상태별 지원; 기본 LAB에서 변경 안 함 |

metric의 **뜻**(장치 VRAM, 완료 token 수 등)은 OS에 따라 임의로 바뀌지 않습니다. 달라지는 것은 수집 가능 여부·범위·정밀도·권한·동일 이름의 버전별 계약입니다. [NVIDIA SMI](https://docs.nvidia.com/deploy/nvidia-smi/index.html), [DCGM 지원](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/getting-started.html), [DCGM 기능](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/feature-overview.html), [profiling 실측 해석](labs/07-profiling.md).

## 3. 현재 WSL 조합을 정확히 적기

| 계층 | 확인한 값 |
| --- | --- |
| Host | Windows 10 Home 22H2, build 19045.6466 |
| WSL / guest | WSL 2.4.11.0, kernel 5.15.167.4, Ubuntu 24.04.2 |
| GPU / host driver | RTX 3050 6GB, compute capability 8.6, Windows 560.94 |
| CUDA | driver 표시 12.6; nvcc 12.6.85; PyTorch wheel runtime 12.4 |
| Python / 모델 runtime | Python 3.12.3, torch 2.6.0+cu124, Transformers 4.51.3, SentenceTransformers 3.4.1 |
| Server | vLLM 0.8.5 V0/V1, TEI 86-1.7.4 |
| Container | Docker Engine 28.0.1, NVIDIA Container Toolkit 1.20.2 |
| Profiler | Nsight Systems 2024.5.1, Nsight Compute 2024.3.2 |

최소 요구와 실제 설치 버전을 혼동하지 않습니다. WSL CUDA는 WSL2 및 지원 Windows NVIDIA driver가 필요합니다. Nsight의 WSL 지원에는 도구별 Windows build·driver·GPU·권한 조건이 추가됩니다. 예를 들어 Nsight Compute의 Windows 10 WSL 지원 조건은 build 19044 이상·driver 545 이상 등의 요구를 포함하지만, 이를 넘었다고 모든 counter가 수집된다는 보장은 아닙니다. 최신 profiler가 더 새 CUDA/driver를 요구할 수 있습니다. [Nsight Compute 릴리스/지원](https://docs.nvidia.com/nsight-compute/ReleaseNotes/index.html), [Nsight Systems 설치](https://docs.nvidia.com/nsight-systems/InstallationGuide/index.html).

`nvidia-smi`의 CUDA 12.6 표시만 보고 CUDA 12.9/13.x 기반 최신 wheel을 무조건 선택하지 않습니다. GPU architecture·driver 최소치·CUDA compatibility·toolchain·framework wheel을 하나의 조합으로 확인합니다. 이 LAB의 과거 조합을 다른 버전 전체의 검증으로 확대하지 않습니다.

## 4. Ubuntu와 Amazon Linux는 무엇이 다른가?

CUDA의 연산 모델이나 GPU_UTIL 의미보다 **설치·ABI·지원 조합**이 다릅니다.

| 확인점 | Ubuntu | Amazon Linux |
| --- | --- | --- |
| 패키지 | apt / deb, Ubuntu 버전별 NVIDIA repository | AL2023은 dnf / RPM, 해당 repo와 package branch |
| kernel/driver | 커널·헤더·DKMS·Secure Boot와 driver 조합 | AMI 기본 driver·kernel·header·업데이트 정책 확인 |
| C/C++/Python | 해당 Ubuntu의 GCC·glibc·Python | AL2023의 GCC·glibc·Python; 다른 배포판 wheel/source build 조건 |
| Container | host driver + image user-space CUDA | 동일 구조. Ubuntu 기반 CUDA image를 AL2023 host에서 사용할 수 있으나 host driver 호환성 필요 |
| 장치 모니터링 | nvidia-smi/DCGM 지원 범위 | 같은 도구; CloudWatch로 자동 모든 GPU 지표가 전송되는 것은 아님 |
| 검증 범위 | 이 LAB은 WSL Ubuntu 실측 | native AL2023은 조사 상태; 실제 GPU EC2는 생성하지 않음 |

AL2와 AL2023은 별도 배포판입니다. AL2023 지원을 AL2에 그대로 적용하지 않습니다. CUDA 설치 안내의 **선택한 Toolkit 버전** 지원표에서 OS point release·kernel·GCC·glibc·architecture를 확인하고, DCGM 지원표를 별도로 확인합니다. [CUDA Linux 설치/지원표](https://docs.nvidia.com/cuda/cuda-installation-guide-linux/index.html), [DCGM 지원 Linux](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/getting-started.html).

## 5. GPU 분할과 Vagrant의 경계

**일반 공유**는 지금 장비에서 [06](labs/06-sharing.md)로 실행합니다. **MIG hardware 분할**은 RTX 3050이 지원하지 않습니다. **MPS**는 Linux/QNX 지원 기능이며 Windows native용이 아닙니다. 현재 WSL 조합에서는 control daemon은 떴지만 GPU server는 종료되어 실패했습니다. MPS를 켜지 않은 일반 CUDA 실행 성공을 MPS 성공으로 기록하지 않습니다. `EXCLUSIVE_PROCESS`는 권장 설정이지 모든 MPS 사용의 절대 필수 조건으로 단정할 조건이 아닙니다. [MPS 공식 조건](https://docs.nvidia.com/deploy/mps/595/when-to-use-mps.html).

Vagrant는 VM provider를 구성하는 도구이지 GPU passthrough 자체의 구현이 아닙니다. VirtualBox의 가상 3D 가속을 CUDA 장치 passthrough로 간주하지 않습니다. Linux KVM/VFIO·지원 VMware/Hyper-V DDA/GPU-P·NVIDIA vGPU 등은 각각 host edition·IOMMU·GPU·driver·라이선스·guest 지원이 다른 별도 설계입니다. 현재 Windows Home+RTX 3050의 실행 경로는 이미 검증한 WSL2 GPU 경로이며, Vagrantfile 옵션 하나로 MIG·vGPU를 생성할 수 없습니다. [Vagrant provider](https://developer.hashicorp.com/vagrant/docs/providers), [Hyper-V DDA 요구](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/plan/plan-for-deploying-devices-using-discrete-device-assignment), [NVIDIA vGPU 지원 GPU](https://docs.nvidia.com/vgpu/gpus-supported-by-vgpu.html).

다른 장비에서 MIG/vGPU를 선택할 때는 [공유·분할 비교](labs/06-sharing.md)와 [분산 관측](distributed.md)의 entity·귀속·격리 기준으로 별도 실험합니다.
