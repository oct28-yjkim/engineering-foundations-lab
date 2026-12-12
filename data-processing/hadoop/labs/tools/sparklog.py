#!/usr/bin/env python3
"""Spark 이벤트 로그(JSON 줄) 요약: sparklog.py 이벤트로그경로(HDFS 또는 로컬)
스테이지별 태스크 수와 데이터 지역성(PROCESS_LOCAL·NODE_LOCAL·RACK_LOCAL·ANY), 실행기 배치 호스트를 출력합니다.
이벤트 로그는 spark.eventLog.compress=false 로 써야 이 도구가 읽을 수 있습니다."""
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict

path = sys.argv[1]  # 롤링 이벤트 로그(Spark 4 기본 eventlog_v2_* 폴더)면 안의 events_* 파일을 순서대로 읽음
text = subprocess.run(["hdfs", "dfs", "-cat", path.rstrip("/") + "/events_*" if "eventlog_v2_" in path else path],
                      capture_output=True, text=True).stdout
loc = defaultdict(Counter)
execs = {}
for line in text.splitlines():
    ev = json.loads(line)
    kind = ev.get("Event")
    if kind == "SparkListenerTaskEnd":
        loc[ev["Stage ID"]][ev["Task Info"]["Locality"]] += 1
    elif kind == "SparkListenerExecutorAdded":
        host = ev["Executor Info"]["Host"]
        execs[ev["Executor ID"]] = re.sub(r"\..*", "", host)
    elif kind == "SparkListenerApplicationStart":
        print("앱:", ev.get("App Name"), "| 사용자:", ev.get("User"))
print("실행기:", " ".join(f"{k}@{v}" for k, v in sorted(execs.items())))
for sid in sorted(loc):
    print(f"스테이지 {sid}: 태스크 {sum(loc[sid].values())} | " + " ".join(f"{k}={v}" for k, v in sorted(loc[sid].items())))
