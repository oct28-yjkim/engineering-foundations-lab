#!/usr/bin/env bash
# 관측 대상이 될 부하를 만듭니다. 다른 터미널에서 eBPF 도구를 켜 두고 실행합니다.
# 사용법: bash observability/ebpf/labs/load.sh <exec|files|net|disk|cpu|all> [초]
set -euo pipefail

kind=${1:-all}
secs=${2:-15}
work=$(mktemp -d /tmp/ebpf-load.XXXX)
trap 'rm -rf -- "${work:?}"' EXIT
end=$((SECONDS + secs))

exec_load() {   # 짧게 살다 죽는 프로세스: execsnoop·exitsnoop 관측용
  while [ $SECONDS -lt $end ]; do
    /bin/date >/dev/null; /bin/true; /usr/bin/env >/dev/null
    sleep 0.2
  done
}

files_load() {  # 파일 열기·없는 파일 열기(ENOENT): opensnoop 관측용
  while [ $SECONDS -lt $end ]; do
    cat /etc/hostname >/dev/null
    cat /etc/does-not-exist 2>/dev/null || true
    echo "x" >> "$work/app.log"
    sleep 0.2
  done
}

net_load() {    # 외부·로컬 TCP 연결 시도: tcpconnect·tcplife·tcpretrans 관측용
  while [ $SECONDS -lt $end ]; do
    curl -s -o /dev/null -m 3 https://ebpf.io/ || true
    curl -s -o /dev/null -m 1 http://127.0.0.1:9/ || true   # 열려 있지 않은 포트: 연결 거부
    sleep 1
  done
}

disk_load() {   # 동기 쓰기·읽기: biolatency·biosnoop 관측용
  if command -v fio >/dev/null 2>&1; then
    fio --name=ebpf-lab --directory="$work" --rw=randrw --bs=4k --size=64m \
        --direct=1 --time_based --runtime="$secs" --numjobs=1 --group_reporting >/dev/null
  else
    while [ $SECONDS -lt $end ]; do
      dd if=/dev/zero of="$work/blk" bs=4k count=2000 oflag=direct status=none
      dd if="$work/blk" of=/dev/null bs=4k iflag=direct status=none
    done
  fi
}

cpu_load() {    # CPU 개수의 2배만큼 바쁜 작업: 실행 대기열이 생겨 runqlat·profile에 보임
  local n=$(( $(nproc) * 2 ))
  if command -v stress-ng >/dev/null 2>&1; then
    stress-ng --cpu "$n" --timeout "${secs}s" --quiet
  else
    for _ in $(seq "$n"); do (while [ $SECONDS -lt $end ]; do :; done) & done
    wait
  fi
}

case "$kind" in
  exec)  exec_load ;;
  files) files_load ;;
  net)   net_load ;;
  disk)  disk_load ;;
  cpu)   cpu_load ;;
  all)   exec_load & files_load & net_load & disk_load & wait ;;
  *) echo "사용법: $0 <exec|files|net|disk|cpu|all> [초]" >&2; exit 1 ;;
esac
echo "부하 종료: ${kind} ${secs}초"
