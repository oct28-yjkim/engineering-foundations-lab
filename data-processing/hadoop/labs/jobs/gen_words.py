#!/usr/bin/env python3
"""결정적 단어 말뭉치 생성기: gen_words.py 줄수 [시드] > words.txt
단어 빈도는 지프 분포(앞 단어일수록 많이 나옴)라 실제 텍스트처럼 몇 단어에 몰립니다(스큐)."""
import random
import sys

WORDS = ["hadoop", "spark", "yarn", "hdfs", "block", "node", "map", "reduce", "shuffle", "sort",
         "rack", "replica", "queue", "container", "task", "split", "key", "value", "disk", "network"]
lines = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 42)
weights = [1 / (i + 1) for i in range(len(WORDS))]
out = sys.stdout
for _ in range(lines):
    out.write(" ".join(rng.choices(WORDS, weights, k=8)) + "\n")
