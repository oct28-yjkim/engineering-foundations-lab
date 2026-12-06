#!/usr/bin/env python3
"""web-01·web-02에 번갈아 초당 약 4건 요청을 보냅니다(사용자 트래픽 역할)."""
import http.client, itertools, os, time

targets = os.environ.get("TARGETS", "web-01:8080,web-02:8080").split(",")
for t in itertools.cycle(targets):
    try:
        c = http.client.HTTPConnection(t, timeout=5)
        c.request("GET", "/")
        c.getresponse().read()
    except OSError:
        pass
    time.sleep(0.25)
