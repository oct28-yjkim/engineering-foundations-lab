#!/bin/bash
# 역할(첫 번째 인자)에 따라 가상 장비를 시작합니다.
# server: node_exporter + textfile 지표 + (선택) 앱   switch: SNMP 에이전트   bmc: Redfish
# cmdb: 자산 대장(HTTP SD)   notify: 알림 수신기   loadgen: 부하 생성기
set -u
ROLE="${1:-server}"
mkdir -p /run/sim /var/lib/node_exporter/textfile /var/log/app
case "$ROLE" in
  server)
    node_exporter --web.listen-address=:9100 \
      --collector.textfile.directory=/var/lib/node_exporter/textfile \
      --collector.filesystem.mount-points-exclude='^/(dev|proc|sys|etc|run/.+)($|/)' &
    python3 /opt/sim/textfile.py &
    if [ -n "${FAKE_TCP_PORT:-}" ]; then   # DB 포트 흉내(접속만 받고 닫음): blackbox TCP 검사 대상
      python3 -c "import socket;s=socket.create_server(('',${FAKE_TCP_PORT}));[c.close() for c,_ in iter(s.accept,None)]" &
    fi
    syslog-send --rfc5424 --app systemd "Started node_exporter and ${APP_ROLE:-no} app on $(hostname)" || true
    if [ -n "${APP_ROLE:-}" ]; then exec python3 /opt/sim/app.py; fi
    wait ;;
  switch)
    mkdir -p /var/lib/snmpsim/data
    cp "/snmp/${DEVICE}.snmprec" /var/lib/snmpsim/data/public.snmprec
    chown -R nobody:nogroup /var/lib/snmpsim
    syslog-send --rfc3164 --app SYS "%SYS-5-RESTART: System restarted" || true
    # 입력 오류 카운터 증가기: fault crc 가 /run/sim/crc_<ifIndex> 에 초당 개수를 적으면 5초마다 ifInErrors 를 올림
    ( REC=/var/lib/snmpsim/data/public.snmprec
      while sleep 5; do
        for f in /run/sim/crc_*; do
          [ -e "$f" ] || continue
          oid="1.3.6.1.2.1.2.2.1.14.${f##*_}"; cur=$(grep "^$oid|" "$REC" | cut -d'|' -f3)
          sed -i "s#^$oid|[^|]*|.*#$oid|65|$(( (${cur:-0} + $(cat "$f") * 5) % 4294967296 ))#" "$REC"
        done
      done ) &
    exec snmpsim-command-responder --data-dir=/var/lib/snmpsim/data \
      --cache-dir=/var/lib/snmpsim/cache --agent-udpv4-endpoint=0.0.0.0:161 \
      --v3-user=monitor --v3-auth-key=auth-pass-123 --v3-auth-proto=SHA \
      --v3-priv-key=priv-pass-123 --v3-priv-proto=AES \
      --process-user=nobody --process-group=nogroup --log-level=error ;;
  bmc)     exec python3 /opt/sim/bmc_sim.py ;;
  cmdb)    exec python3 /opt/sim/cmdb.py ;;
  notify)  exec python3 /opt/sim/notify_sink.py ;;
  loadgen) exec python3 /opt/sim/loadgen.py ;;
  *) exec "$@" ;;
esac
