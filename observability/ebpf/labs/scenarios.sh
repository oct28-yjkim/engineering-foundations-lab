#!/usr/bin/env bash
# 03 강의 모니터링 시나리오: 원인을 숨긴 "문제 있는 앱"을 실행합니다.
# 사용법: bash observability/ebpf/labs/scenarios.sh <shortlived|missingconf|refused|syncwrite|noisy> [초]
# 각 앱은 bash 사본에 다른 이름을 붙여 실행하므로 eBPF 도구에 그 이름(comm)으로 보입니다.
set -euo pipefail

name=${1:-}
secs=${2:-30}
work=$(mktemp -d /tmp/ebpf-scenario.XXXX)
trap 'jobs -p | xargs -r kill 2>/dev/null || true; rm -rf -- "${work:?}"' EXIT

as() {  # as <이름> <bash 코드> : bash를 <이름>으로 복사해 실행
  cp /bin/bash "$work/$1"
  "$work/$1" -c "$2" &
}

case "$name" in
  shortlived)
    # 증상: CPU 사용률이 오르지만 top에 범인이 안 보임
    # 원인: 매초 수백 개의 아주 짧은 프로세스를 띄우는 "모니터링 스크립트"
    as health-check "end=\$((SECONDS+$secs)); while [ \$SECONDS -lt \$end ]; do
        for i in \$(seq 100); do /bin/true; /usr/bin/id -u >/dev/null; done; done"
    ;;
  missingconf)
    # 증상: 앱이 "기본값으로 실행합니다"만 출력하고 설정이 적용되지 않음
    # 원인: 설정 파일 경로 오타(/etc/myapp/conf.yaml ↔ config.yaml)
    sudo mkdir -p /etc/myapp && echo "port: 8080" | sudo tee /etc/myapp/config.yaml >/dev/null
    as myapp "end=\$((SECONDS+$secs)); while [ \$SECONDS -lt \$end ]; do
        if ! { : < /etc/myapp/conf.yaml; } 2>/dev/null; then echo '[myapp] 설정 없음, 기본값으로 실행합니다'; fi
        sleep 2; done"
    ;;
  refused)
    # 증상: 앱 응답이 느리고 가끔 "cache unavailable" 로그
    # 원인: 존재하지 않는 캐시 서버(127.0.0.1:6379)에 매 요청마다 연결 시도
    as api-server "end=\$((SECONDS+$secs)); while [ \$SECONDS -lt \$end ]; do
        (exec 3<>/dev/tcp/127.0.0.1/6379) 2>/dev/null || echo '[api-server] cache unavailable'
        sleep 0.5; done"
    ;;
  syncwrite)
    # 증상: 디스크 사용률은 높지 않은데 앱 쓰기가 느림, 다른 앱의 I/O 지연도 늘어남
    # 원인: 한 줄 쓸 때마다 동기 쓰기(O_SYNC)를 하는 로그 기록기
    as log-writer "end=\$((SECONDS+$secs)); while [ \$SECONDS -lt \$end ]; do
        dd if=/dev/zero of=$work/audit.log bs=4k count=200 oflag=sync conv=notrunc status=none; done"
    ;;
  noisy)
    # 증상: 웹 앱의 10ms 주기 작업이 들쭉날쭉 늦어짐(지연 경고)
    # 원인: 같은 머신의 배치 작업이 CPU 개수의 2배만큼 스레드를 돌림
    n=$(( $(nproc) * 2 ))
    as batch-job "for i in \$(seq $n); do (end=\$((SECONDS+$secs)); while [ \$SECONDS -lt \$end ]; do :; done) & done; wait"
    as web-app "end=\$((SECONDS+$secs)); while [ \$SECONDS -lt \$end ]; do
        s=\$(date +%s%N); sleep 0.01; d=\$(( (\$(date +%s%N) - s) / 1000000 ))
        [ \$d -gt 20 ] && echo \"[web-app] tick 지연 \${d}ms\"; done"
    ;;
  *)
    echo "사용법: $0 <shortlived|missingconf|refused|syncwrite|noisy> [초]" >&2
    exit 1
    ;;
esac

echo "시나리오 '${name}' 실행 중 (${secs}초). 다른 터미널에서 eBPF 도구로 원인을 찾아보세요."
wait
echo "시나리오 '${name}' 종료"
