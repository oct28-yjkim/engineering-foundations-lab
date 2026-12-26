# NUMA LAB 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../preparation.md#skydive)

</details>

2026-12-12에 Ubuntu 24.04.2 LTS WSL2에서 실행했습니다. Linux 커널은 `5.15.167.4-microsoft-standard-WSL2`입니다.

| 경로 | 확인 결과 |
| --- | --- |
| 공통 러너 | smoke와 자동 강의 블록 3개 통과 |
| CPU 고정 | 논리 CPU 12개가 보였고, CPU 0으로 실행한 프로세스의 `Cpus_allowed_list`가 `0`으로 표시됨 |
| C 예제 | 8 MiB와 64 MiB의 첫 쓰기·4회 순차 읽기·체크섬 검산 성공. 범위를 초과한 257 MiB 입력 거부 |
| OS·하드웨어 상태 확인 | Ubuntu WSL2에서 CPU·HugeTLB 상태와 PCI 장치의 드라이버를 조회. 가상 PCI 장치의 MSI IRQ에서 요청 CPU 범위 `0-11`과 실효 CPU `1` 또는 `2`를 구분해 출력. 잘못된 PCI 주소 입력을 거부함 |
| 두 노드의 페이지 위치와 대역폭 | 검증 대기. WSL2의 `NODE`는 `-`, `numa_maps`는 노출되지 않음 |
| Ubuntu 설치와 부팅 | 2026-12-13, Autoinstall 설치 및 가상 디스크 단독 부팅·로그인 확인. 아래 기록 참조 |
| 하드웨어 제어 확장 | 커널 패키지 빌드, 노드별 HugeTLB 예약, SR-IOV VF 생성·DPDK 바인딩 실측 대기 |
| 서비스 경로 | cgroup v2가 설정된 다중 노드 Ubuntu Server에서 실행 대기 |
| Kubernetes | 공식 문서 기반 배치 판단 연습. 실제 파드 배치·패킷 성능을 측정하는 과정은 별도 장비에서 수행 |

## Ubuntu Server 24.04 가상 디스크 검증

[빌드 절차](../platform-build.md) · [실행 스크립트](https://github.com/oct28-yjkim/engineering-foundations-lab/blob/main/foundations/numa/labs/ubuntu-image.sh)

2026년 12월 13일, Ubuntu 24.04.2 WSL2 위에서 QEMU 8.2.2의 TCG 모드로 실행했습니다. vCPU 2개, 메모리 4 GiB, 가상 디스크 24 GiB를 사용했고 게스트 네트워크 카드는 연결하지 않았습니다.

| 확인 지점 | 관측 결과 |
| --- | --- |
| 원본 | `ubuntu-24.04.5-live-server-amd64.iso` |
| SHA-256 | `97f3d7ffb032c3eb3b23d2c8be9cc76e60c2c1f2c0146ba5ba9fe01cafae0fd8` |
| 설치 입력 | Ubuntu 배포 목록 서명과 ISO 체크섬 일치. 설치 커널·initrd 추출, NoCloud 설정 ISO 생성 |
| 자동 설치 | 가상 디스크에 파티션 구성, 시스템 복사, 커널과 GRUB 설치 후 전원 종료. 약 17분 소요 |
| 종료 로그 | 설치 CD를 분리하는 도중 경고가 나왔고, 전원이 꺼진 뒤 `qemu-img check`는 `No errors were found on the image.` 출력 |
| 단독 부팅 | 두 CD와 외부 커널·initrd를 모두 뺀 상태에서 `-snapshot`으로 실행. 네트워크 대기를 거쳐 약 4분 뒤 `lab` 계정으로 로그인 |

게스트 안에서 배포판, 커널, 루트 장치와 CPU 배치를 확인한 결과입니다. `lsblk`에서 가상 디스크에 해당하는 행만 발췌했습니다.

```text
ubuntu 24.04
6.8.0-139-generic
/dev/vda2 ext4

NAME    SIZE TYPE MOUNTPOINTS
vda      24G disk
├─vda1    1M part
└─vda2   24G part /

CPU NODE
  0    0
  1    0
```

로그인 후 게스트에서 `sudo poweroff`로 종료했습니다. 가상 CPU 두 개가 같은 노드에 있어 다중 NUMA 메모리 성능은 측정하지 않았습니다. 소스에서 커널 패키지를 만드는 선택 실습도 이번 실행 범위에서 제외했습니다.
