#!/usr/bin/env python3
"""HDFS 상태를 사람이 읽기 쉬운 표로 보여 주는 LAB 도구(게이트웨이·워커 컨테이너 안에서 실행).

  hview.py blocks 경로      블록마다 길이와 복제본 위치(노드 이름·랙, 정상이 아니면 [CORRUPT] 등 표시)
  hview.py nodes           DataNode마다 상태·랙·블록 수(NameNode JMX NameNodeInfo)
  hview.py health          fsck 요약 한 줄(정상·복제 부족·손상·유실)
  hview.py ok 경로          모든 블록이 정상 복제본을 복제 계수만큼 가지면 exit 0(손상·과잉 복제본도 없어야 함)

IP 주소는 Docker 내부 DNS로 노드 이름(worker1 등)으로 바꿉니다. 블록 ID·IP처럼 실행마다 바뀌는
값은 출력하지 않습니다.
"""
import json
import re
import socket
import subprocess
import sys
import urllib.request
from collections import Counter

NN_JMX = "http://namenode:9870/jmx?qry=Hadoop:service=NameNode,name=NameNodeInfo"


def name_of(ip):
    try:
        host = socket.gethostbyaddr(ip)[0]
    except OSError:
        return ip
    m = re.search(r"(worker\d+|namenode|client)", host)
    return m.group(1) if m else host


def fsck(path, *opts):
    return subprocess.run(["hdfs", "fsck", path, *opts], capture_output=True, text=True).stdout


def blocks(path):
    out = fsck(path, "-files", "-blocks", "-replicaDetails", "-racks")
    per_node = Counter()
    n = 0
    for line in out.splitlines():
        m = re.match(r"(\d+)\. \S+ len=(\d+) Live_repl=(\d+)\s+\[(.*)\]", line)
        if not m:
            continue
        idx, length, repl, locs = m.groups()
        places = []
        for rack, ip, state in re.findall(r"(/[\w-]+)/([\d.]+):\d+\((\w+)\)", locs):
            node = name_of(ip)
            if state == "LIVE":
                per_node[node] += 1
            places.append((node, rack, "" if state == "LIVE" else f"[{state}]"))
        places.sort()
        print(f"블록 {idx}  {int(length):>8} B  복제 {repl}  " + " ".join(f"{n}({r}){s}" for n, r, s in places))
        n += 1
    print(f"블록 {n}개, 노드별 복제본: " + " ".join(f"{k}={per_node[k]}" for k in sorted(per_node)))


def nodes():
    with urllib.request.urlopen(NN_JMX, timeout=10) as r:
        bean = json.load(r)["beans"][0]
    rows = []
    for kind in ("LiveNodes", "DeadNodes"):
        for key, info in json.loads(bean.get(kind) or "{}").items():
            node = name_of(info["xferaddr"].split(":")[0]) if kind == "LiveNodes" else key.split(":")[0]
            state = info.get("adminState", "") if kind == "LiveNodes" else kind.replace("Nodes", "").lower()
            rows.append((node, kind.replace("Nodes", "").lower(), state, info.get("numBlocks", "-")))
    seen = set()
    for node, kind, state, nblk in sorted(rows):
        if (node, kind) in seen:
            continue
        seen.add((node, kind))
        print(f"{node:<8} {kind:<6} {state:<24} 블록 {nblk}")


def health(path="/"):
    out = fsck(path)
    def num(label):
        m = re.search(label + r":\s+(\d+)", out)
        return int(m.group(1)) if m else 0
    status = re.search(r"Status: (\w+)", out) or re.search(r"is (HEALTHY|CORRUPT)", out)
    print(f"상태 {status.group(1) if status else '?'} | 블록 {num('Total blocks \\(validated\\)')} | "
          f"복제 부족 {num('Under-replicated blocks')} | 복제 과잉 {num('Over-replicated blocks')} | "
          f"손상 {num('Corrupt blocks')} | 유실 {num('Missing blocks')}")


def ok(path):
    """파일마다 replication=N을 읽고, 그 파일의 블록이 모두 정상 복제본 N개(그 외 상태 없음)인지 확인."""
    out = fsck(path, "-files", "-blocks", "-replicaDetails")
    target, bad = None, 0
    for line in out.splitlines():
        m = re.search(r"replication=(\d+)", line)
        if m and not line.startswith(" "):
            target = int(m.group(1))
        b = re.match(r"\d+\. \S+ len=\d+ Live_repl=(\d+)\s+\[(.*)\]", line)
        if b:
            states = re.findall(r"\((\w+)\)", b.group(2))
            if int(b.group(1)) != target or any(st != "LIVE" for st in states) or len(states) != target:
                bad += 1
    print(f"정상이 아닌 블록 {bad}개")
    return bad == 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "health"
    if cmd == "blocks":
        blocks(sys.argv[2])
    elif cmd == "nodes":
        nodes()
    elif cmd == "health":
        health(*sys.argv[2:3])
    elif cmd == "ok":
        sys.exit(0 if ok(sys.argv[2]) else 1)
    else:
        sys.exit(__doc__)
