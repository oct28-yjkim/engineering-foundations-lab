#!/usr/bin/env python3
"""Hadoop Streaming 리듀서(컴바이너로도 사용): 키로 정렬된 "단어<TAB>수"를 받아 단어별 합계를 출력합니다.
같은 키가 연속으로 온다는 MapReduce의 정렬 보장에 기대어 이전 키와만 비교합니다."""
import sys

current, total = None, 0
for line in sys.stdin:
    word, count = line.rstrip("\n").split("\t")
    if word != current:
        if current is not None:
            print(f"{current}\t{total}")
        current, total = word, 0
    total += int(count)
if current is not None:
    print(f"{current}\t{total}")
