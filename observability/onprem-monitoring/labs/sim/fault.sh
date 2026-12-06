#!/bin/bash
# 장애 주입 도구. 컨테이너 안에서 실행합니다: docker exec <장비> fault <명령>
#  서버: disk-fill <MB> | disk-clear | app slow|error|ok | backup-fail | backup-ok | smart-fail <disk> | smart-ok
#  스위치: port-down <ifIndex> | port-up <ifIndex> | crc <ifIndex> <개수>
#  BMC:  fan | temp | psu | ok
set -eu
REC=/var/lib/snmpsim/data/public.snmprec
cmd="${1:-}"; shift || true
setoid() {  # setoid <OID> <태그> <값>: snmprec 한 줄 교체(snmpsim은 파일이 바뀌면 색인을 다시 만듭니다)
  sed -i "s#^$1|[^|]*|.*#$1|$2|$3#" "$REC"
}
ifname() { grep "^1.3.6.1.2.1.31.1.1.1.1.$1|" "$REC" | cut -d'|' -f3; }
case "$cmd" in
  disk-fill)  dd if=/dev/zero of=/data/fill.bin bs=1M count="${1:-50}" status=none; df -h /data | tail -1 ;;
  disk-clear) rm -f /data/fill.bin; df -h /data | tail -1 ;;
  app)        echo "${1:-ok}" > /run/sim/app_fault; echo "app fault = ${1:-ok}" ;;
  backup-fail) echo $(( $(date +%s) - 30*3600 )) > /run/sim/backup_ts; echo "마지막 백업 성공을 30시간 전으로 고정" ;;
  backup-ok)  rm -f /run/sim/backup_ts; echo "백업 정상" ;;
  smart-fail) echo "${1:-/dev/sdb}" > /run/sim/smart_bad; echo "SMART 이상: ${1:-/dev/sdb}" ;;
  smart-ok)   rm -f /run/sim/smart_bad; echo "SMART 정상" ;;
  port-down|port-up)
    n="$1"; st=$([ "$cmd" = port-down ] && echo 2 || echo 1)
    setoid "1.3.6.1.2.1.2.2.1.8.$n" 2 "$st"
    word=$([ "$st" = 2 ] && echo down || echo up)
    syslog-send --rfc3164 --app LINK --severity 3 "%LINK-3-UPDOWN: Interface $(ifname "$n"), changed state to $word"
    echo "ifIndex $n ($(ifname "$n")) -> $word" ;;
  crc)   # 카운터는 entry.sh 의 증가기가 5초마다 올림. 0이면 증가 멈춤(카운터 값은 그대로 = 실제 장비와 같음)
    n="$1"; c="${2:-500}"
    if [ "$c" -gt 0 ]; then
      echo "$c" > "/run/sim/crc_$n"
      syslog-send --rfc3164 --app ETH --severity 4 "%ETH-4-CRC: Interface $(ifname "$n"), CRC errors increasing"
    else
      rm -f "/run/sim/crc_$n"
    fi
    echo "ifIndex $n ($(ifname "$n")) 입력 오류 초당 $c 개" ;;
  fan|temp|psu|ok) echo "$cmd" > /run/sim/bmc_fault; echo "BMC 상태 = $cmd" ;;
  *) sed -n '2,5p' "$0"; exit 1 ;;
esac
