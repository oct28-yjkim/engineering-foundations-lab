#!/usr/bin/env python3
"""syslog 한 줄을 보냅니다. 네트워크 장비는 보통 RFC3164(UDP 514), 리눅스 서버는 RFC5424(TCP)를 씁니다.

사용: syslog-send [--rfc3164|--rfc5424] [--app 이름] [--severity 0-7] "메시지"
수신 주소는 SYSLOG_HOST(기본 alloy), 포트는 3164=514/udp, 5424=1514/tcp.
"""
import argparse, datetime, os, socket, sys

p = argparse.ArgumentParser()
p.add_argument("--rfc3164", action="store_true")
p.add_argument("--rfc5424", action="store_true")
p.add_argument("--app", default="sim")
p.add_argument("--severity", type=int, default=5)  # 5=notice
p.add_argument("--facility", type=int, default=23)  # 23=local7 (네트워크 장비 기본값으로 흔함)
p.add_argument("message")
a = p.parse_args()

host = os.environ.get("SYSLOG_NAME", socket.gethostname())
target = os.environ.get("SYSLOG_HOST", "alloy")
pri = a.facility * 8 + a.severity
now = datetime.datetime.now(datetime.timezone.utc)
try:
  if a.rfc5424:
    msg = f"<{pri}>1 {now.isoformat(timespec='milliseconds')} {host} {a.app} {os.getpid()} - - {a.message}"
    with socket.create_connection((target, 1514), timeout=3) as s:
        # RFC6587 octet counting: "<길이> <메시지>"
        data = msg.encode()
        s.sendall(f"{len(data)} ".encode() + data)
  else:
    ts = datetime.datetime.now().strftime("%b %e %H:%M:%S")
    msg = f"<{pri}>{ts} {host} {a.app}: {a.message}"
    socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(msg.encode(), (target, 514))
except OSError as e:
    print(f"syslog 전송 실패({target}): {e}", file=sys.stderr)
