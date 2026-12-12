#!/usr/bin/env python3
"""edits XML(hdfs oev 출력)에서 경로가 접두어로 시작하는 연산만 세기: edits.py edits.xml /user/hadoop/l03
같은 시간에 다른 클라이언트(로그 모으기 등)가 남긴 연산을 빼고 실험한 연산만 봅니다.
경로가 없는 연산(OP_ALLOCATE_BLOCK_ID, OP_SET_GENSTAMP_V2)은 따로 셉니다."""
import sys
import xml.etree.ElementTree as ET
from collections import Counter

xml_path, prefix = sys.argv[1], sys.argv[2]
mine, pathless = Counter(), Counter()
examples = []
for rec in ET.parse(xml_path).getroot().iter("RECORD"):
    op = rec.findtext("OPCODE")
    data = rec.find("DATA")
    paths = [e.text or "" for e in data.iter() if e.tag in ("PATH", "SRC", "DST")]
    if any(p.startswith(prefix) for p in paths):
        mine[op] += 1
        if op == "OP_RENAME_OLD" and len(examples) < 1:
            examples.append(f"  예: {data.findtext('SRC')} → {data.findtext('DST')}")
    elif not paths and op not in ("OP_START_LOG_SEGMENT", "OP_END_LOG_SEGMENT"):
        pathless[op] += 1
for op in sorted(mine):
    print(f"{mine[op]:>3} {op}")
print(*examples, sep="\n")
print("경로 없는 연산(블록 ID·세대 스탬프 발급): " + ", ".join(f"{k} {v}" for k, v in sorted(pathless.items())))
