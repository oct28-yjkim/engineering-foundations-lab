"""강의 LAB 공통 도우미 — 강의 본문의 `spy <<'PY' ... PY` 블록이 import 합니다.

- session(): local[2] SparkSession. 학습자의 SPARK_HOME·conf·클러스터 설정을 읽지 않고
  모든 파일을 lab-workspaces/spark/ 아래에만 만듭니다.
- show(): 행을 정렬해 한 줄씩 출력(실행마다 순서가 바뀌는 출력을 비교 가능하게).
- plan(): 물리 계획에서 연산자 이름만 뽑아 한 줄씩(노드 번호·식 ID 제거).
- stage_rows(): 끝난 스테이지의 task 수·셔플·spill 지표를 상태 REST API에서 읽음(ui=True일 때).
- sql_metrics(): 마지막 SQL 실행의 연산자 지표(읽은 파일 수 등)를 REST API에서 읽음(ui=True일 때).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
WORK = Path(os.environ.get("SPARK_RUNS", REPO / "lab-workspaces" / "spark"))
CONF_DIR = WORK / "conf-empty"


def workdir(name: str, fresh: bool = True) -> Path:
    """lab-workspaces/spark/<name> 폴더. fresh=True면 비우고 새로 만듭니다."""
    path = WORK / name
    if fresh and path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def session(app: str = "lab", ui: bool = False, conf: dict | None = None, master: str | None = None):
    for name in ("SPARK_REMOTE", "SPARK_HOME", "PYSPARK_SUBMIT_ARGS"):
        os.environ.pop(name, None)
    CONF_DIR.mkdir(parents=True, exist_ok=True)
    os.environ["SPARK_CONF_DIR"] = str(CONF_DIR)
    # executor의 Python worker도 같은 venv 파이썬을 쓰게 합니다(기본값 python3는 시스템 파이썬).
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    tmp = WORK / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    from pyspark.sql import SparkSession

    builder = (SparkSession.builder.master(master or os.environ.get("LAB_MASTER", "local[2]"))
               .appName(app)
               .config("spark.driver.host", "127.0.0.1")
               .config("spark.driver.bindAddress", "127.0.0.1")
               .config("spark.ui.enabled", "true" if ui else "false")
               .config("spark.ui.port", os.environ.get("LAB_UI_PORT", "4040"))
               .config("spark.ui.showConsoleProgress", "false")
               .config("spark.sql.warehouse.dir", (WORK / "warehouse").as_uri())
               .config("spark.local.dir", str(tmp))
               .config("spark.driver.extraJavaOptions", f"-Djava.io.tmpdir={tmp}"))
    for key, value in (conf or {}).items():
        builder = builder.config(key, str(value))
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def show(df) -> None:
    """collect() 한 행을 정렬해 공백으로 구분해 출력합니다(작은 결과에만 씁니다)."""
    rows = [tuple(r) for r in df.collect()]
    for row in sorted(rows, key=lambda r: tuple((v is None, str(v)) for v in r)):
        print(" ".join("NULL" if v is None else str(v) for v in row))


_TREE = re.compile(r"^([\s:+\-*|]*)(.*)$")


def plan(df, width: int = 90) -> None:
    """물리 계획을 들여쓰기 트리로 출력합니다. 식 ID(#12)와 노드 번호는 지워 실행마다 같게 만듭니다.
    맨 앞 `* `는 whole-stage codegen으로 묶인 연산자입니다(explain의 `*(N)`)."""
    text = df._sc._jvm.PythonSQLUtils.explainString(df._jdf.queryExecution(), "simple")
    for line in text.splitlines():
        if line.startswith("==") or not line.strip():
            continue
        codegen = bool(re.search(r"\*\(\d+\) ", line))
        line = re.sub(r"\*?\(\d+\) ", "", line, count=1)
        lead, body = _TREE.match(line).groups()
        body = ("* " if codegen else "") + body
        body = re.sub(r"#\d+L?", "", body)
        body = re.sub(r"\[plan_id=\d+\]", "", body)
        body = re.sub(r"Scan ExistingRDD\[.*", "Scan ExistingRDD", body)
        body = re.sub(r"^(FileScan \w+ \[[^\]]*\]).*", r"\1", body)
        body = re.sub(r"^(BroadcastExchange) .*", r"\1", body)
        body = re.sub(r", ENSURE_REQUIREMENTS.*|, REPARTITION_BY\w*.*", "", body)
        depth = len(lead) // 3
        out = "  " * depth + body.strip()
        print(out if len(out) <= width else out[: width - 3] + "...")


def plan_text(df, mode: str = "formatted") -> str:
    return df._sc._jvm.PythonSQLUtils.explainString(df._jdf.queryExecution(), mode)


def _rest(spark, path: str):
    url = spark.sparkContext.uiWebUrl
    if not url:
        raise RuntimeError("session(ui=True)로 시작해야 REST API를 읽을 수 있습니다")
    app = spark.sparkContext.applicationId
    req = urllib.request.Request(f"{url}/api/v1/applications/{app}{path}")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=10) as resp:
        return json.load(resp)


def stage_rows(spark):
    """끝난 스테이지 목록(오래된 것부터): id, task 수, 셔플 쓰기/읽기 바이트, spill."""
    rows = []
    for s in sorted(_rest(spark, "/stages?status=complete"), key=lambda s: s["stageId"]):
        rows.append({
            "stage": s["stageId"], "tasks": s["numTasks"],
            "input_bytes": s.get("inputBytes", 0),
            "shuffle_write": s.get("shuffleWriteBytes", 0),
            "shuffle_read": s.get("shuffleReadBytes", 0),
            "spill_mem": s.get("memoryBytesSpilled", 0),
            "spill_disk": s.get("diskBytesSpilled", 0),
        })
    return rows


def sql_metrics(spark, names: tuple[str, ...], ops: tuple[str, ...] = ()):
    """마지막 SQL 실행의 연산자 지표 중 names에 든 것만 [(연산자, {지표: 값})] 순서대로.
    ops를 주면 그 이름의 연산자만 남깁니다."""
    execs = _rest(spark, "/sql?details=true&planDescription=false")
    last = max(execs, key=lambda e: e["id"])
    out = []
    for node in sorted(last.get("nodes", []), key=lambda n: n["nodeId"]):
        if ops and node["nodeName"] not in ops:
            continue
        found = {m["name"]: m["value"] for m in node.get("metrics", []) if m["name"] in names}
        if found:
            out.append((node["nodeName"], found))
    return out
