#!/usr/bin/env python3
"""Hadoop Streaming 매퍼: 줄마다 단어를 잘라 "단어<TAB>1"을 출력합니다."""
import sys

for line in sys.stdin:
    for word in line.split():
        print(f"{word}\t1")
