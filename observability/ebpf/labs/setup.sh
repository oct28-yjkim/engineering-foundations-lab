#!/usr/bin/env bash
# eBPF LAB 도구 설치: Ubuntu 22.04/24.04, Amazon Linux 2023 공용
# 사용법: sudo bash observability/ebpf/labs/setup.sh
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "root 권한이 필요합니다: sudo bash $0" >&2
  exit 1
fi

. /etc/os-release
KREL=$(uname -r)
echo "배포판: ${PRETTY_NAME}  커널: ${KREL}"

missing=()

case "${ID}" in
  ubuntu|debian)
    apt-get update -qq
    # 필수: bpftrace, BCC 도구(이름 끝에 -bpfcc가 붙음)
    DEBIAN_FRONTEND=noninteractive apt-get install -y bpftrace bpfcc-tools
    # 커널 헤더(BCC가 런타임에 C 코드를 컴파일할 때 사용)와 bpftool(linux-tools에 포함)
    # libbpf-tools: 컴파일 없이 BTF만으로 도는 CO-RE 버전(env.sh의 bcc 함수가 먼저 사용)
    for p in libbpf-tools "linux-headers-${KREL}" linux-tools-common "linux-tools-${KREL}"; do
      DEBIAN_FRONTEND=noninteractive apt-get install -y "$p" || missing+=("$p")
    done
    ;;
  amzn)
    if [ "${VERSION_ID}" != "2023" ]; then
      echo "Amazon Linux ${VERSION_ID}는 이 LAB 대상이 아닙니다. Amazon Linux 2023을 사용하세요." >&2
      exit 1
    fi
    # 필수: bpftrace, BCC 도구(/usr/share/bcc/tools/ 아래에 설치)
    dnf install -y bpftrace bcc-tools
    for p in libbpf-tools bpftool "kernel-devel-${KREL}"; do
      dnf install -y "$p" || missing+=("$p")
    done
    ;;
  *)
    echo "지원하지 않는 배포판입니다: ${ID}. Ubuntu 또는 Amazon Linux 2023에서 실행하세요." >&2
    exit 1
    ;;
esac

# 측정용 보조 도구 (부하 생성·확인)
case "${ID}" in
  ubuntu|debian) DEBIAN_FRONTEND=noninteractive apt-get install -y curl stress-ng fio || missing+=("stress-ng/fio") ;;
  amzn) dnf install -y stress-ng fio || missing+=("stress-ng/fio") ;;
esac

echo
echo "설치 완료. 다음 명령으로 환경을 점검합니다: bash observability/ebpf/labs/check.sh"
if [ ${#missing[@]} -gt 0 ]; then
  echo "설치하지 못한 선택 패키지: ${missing[*]}"
  echo "  - linux-headers/kernel-devel이 없으면 BCC 도구가 실패할 수 있습니다(environment.md 문제 해결 참고)."
  echo "  - bpftool이 없어도 bpftrace·BCC LAB은 진행할 수 있습니다."
fi
