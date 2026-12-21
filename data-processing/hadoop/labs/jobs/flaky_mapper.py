#!/usr/bin/env python3
"""첫 번째 시도(attempt _0)에서만 일부러 실패하는 매퍼. 05 강의의 태스크 재시도 LAB용.
Streaming은 작업 설정을 환경 변수로 넘깁니다(점은 밑줄로): mapreduce_task_attempt_id 등."""
import os
import sys

attempt = os.environ.get("mapreduce_task_attempt_id", "")
if attempt.endswith("_0") and attempt.split("_")[-2] == "000000":
    sys.stderr.write(f"일부러 실패: {attempt}\n")
    sys.exit(3)
for line in sys.stdin:
    for word in line.split():
        print(f"{word}\t1")
