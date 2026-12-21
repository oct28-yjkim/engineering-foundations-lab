"""Databricks 코스 LAB 클라이언트 — 로컬 Spark Connect 서버(= SQL 웨어하우스 역할)에 SQL을 보냅니다.

  dbx.py sql [--as EMAIL] [--param k=v ...] [--cols a,b] ["SQL; SQL" | < file]   SQL 실행, 결과를 표로 출력
  dbx.py token EMAIL                                              UC 접근 토큰 발급(LAB 전용)
  dbx.py log TABLE_DIR [VERSION]                                  _delta_log 커밋 파일을 버전별 동작 목록으로 요약
  dbx.py profile                                                  마지막 쿼리의 스캔 지표(읽은 파일 수·크기·행 수) — 쿼리 프로필 자리

Databricks의 노트북·SQL 편집기·Databricks Connect가 하는 일(SQL을 원격 컴퓨트에 보내고 결과를
받기)과 같은 경로입니다. Databricks Connect도 Spark Connect 프로토콜을 씁니다.
- 문장은 줄 끝의 `;`로 나눕니다. 오류가 나면 `ERROR [조건] 첫 줄`을 출력하고 다음 문장을 계속 실행한 뒤
  종료 코드 1로 끝납니다.
- `--cols a,b`는 결과에 그 열이 있으면 그 열만 보여 줍니다(DESCRIBE HISTORY처럼 열이 많은 결과용).
- `--as EMAIL`은 이 세션에서 Unity Catalog 카탈로그 `main`에 그 사용자의 토큰으로 접속합니다.
- 표 출력은 열을 ` | `로 구분하고 NULL은 NULL로 씁니다. 결과가 없는 문장은 아무것도 출력하지 않습니다.
"""
import base64
import json
import os
import re
import sys
import time
import uuid

REMOTE = os.environ.get("DBX_REMOTE", "sc://127.0.0.1:15002")
UC_KEYS = os.environ.get("DBX_UC_KEYS", "")


def uc_token(email):
    """Unity Catalog OSS 서버가 발급하는 것과 같은 형식의 접근 토큰을 서버 서명 키로 만듭니다.

    실제 흐름은 '신원 공급자(IdP) 로그인 → ID 토큰 → UC 토큰 교환 API'입니다. UC 0.4.0의 토큰 교환 API는
    외부 IdP 공개키를 이벤트 루프 스레드에서 동기 대기로 받아 오다 멈추는 일이 있어(LAB에서 재현),
    교환 결과와 같은 토큰(iss=internal, type=ACCESS, sub=이메일)을 직접 서명합니다.
    """
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding

    with open(os.path.join(UC_KEYS, "private_key.der"), "rb") as f:
        key = serialization.load_der_private_key(f.read(), password=None)
    with open(os.path.join(UC_KEYS, "key_id.txt")) as f:
        kid = f.read().strip()

    def b64(data):
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    head = {"kid": kid, "alg": "RS512", "typ": "JWT"}
    body = {"sub": email, "iss": "internal", "iat": int(time.time()), "jti": str(uuid.uuid4()), "type": "ACCESS"}
    signing = f"{b64(json.dumps(head).encode())}.{b64(json.dumps(body).encode())}"
    return signing + "." + b64(key.sign(signing.encode(), padding.PKCS1v15(), hashes.SHA512()))


def split_sql(text):
    """`;`로 문장을 나눕니다. 따옴표·백틱 안의 `;`와 `--` 주석은 건너뜁니다."""
    stmts, cur, quote, i = [], [], None, 0
    while i < len(text):
        ch = text[i]
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
        elif ch in "'\"`":
            quote = ch
            cur.append(ch)
        elif ch == "-" and text[i:i + 2] == "--":
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        elif ch == ";":
            stmt = "".join(cur).strip()
            if stmt:
                stmts.append(stmt)
            cur = []
        else:
            cur.append(ch)
        i += 1
    rest = "".join(cur).strip()
    if rest:
        stmts.append(rest)
    return stmts


def bind(stmt, params):
    """`:이름` 매개변수를 SQL 문자열 리터럴로 바꿉니다(따옴표 안은 건드리지 않음).
    Spark Connect 4.1에서 명령문(CREATE·MERGE 등)에 args를 넘기면 바인딩이 빠지는 일이 있어
    Databricks SQL 편집기의 매개변수 입력처럼 클라이언트에서 값을 넣습니다."""
    out, quote, i = [], None, 0
    while i < len(stmt):
        ch = stmt[i]
        if quote:
            out.append(ch)
            if ch == quote:
                quote = None
        elif ch in "'\"`":
            quote = ch
            out.append(ch)
        elif ch == ":" and (m := re.match(r":([A-Za-z_]\w*)", stmt[i:])) and m.group(1) in params:
            out.append("'" + params[m.group(1)].replace("'", "''") + "'")
            i += len(m.group(0))
            continue
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def fmt(value):
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return repr(value)
    if hasattr(value, "asDict"):
        return "{" + ", ".join(f"{k}: {fmt(v)}" for k, v in value.asDict().items()) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(fmt(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k} -> {fmt(v)}" for k, v in value.items()) + "}"
    return str(value)


def show(df, keep=None):
    if keep:
        df = df.select(*[c for c in keep if c in df.columns]) if any(c in df.columns for c in keep) else df
    rows = df.collect()
    cols = df.columns
    if not cols:
        return
    print(" | ".join(cols))
    for r in rows:
        print(" | ".join(fmt(v) for v in r))


def error_line(e):
    cond = ""
    for attr in ("getCondition", "getErrorClass"):
        if hasattr(e, attr):
            try:
                cond = getattr(e, attr)() or ""
            except Exception:  # noqa: BLE001
                cond = ""
            if cond:
                break
    msg = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
    msg = re.sub(r"^\([\w.$]+\)\s*", "", msg)       # (io.delta.exceptions.X) 접두어
    msg = re.sub(r"^\[[A-Z_.]+\]\s*", "", msg)
    # UC 클라이언트 오류는 HTTP 본문 JSON에서 message만 보여 줍니다
    m = re.search(r'(\d{3}) - (\{.*\})', msg)
    if m:
        try:
            body = json.loads(m.group(2))
            msg = f"HTTP {m.group(1)} {body.get('error_code')}: {body.get('message')}"
        except ValueError:
            pass
    return f"ERROR [{cond or type(e).__name__}] {msg[:300]}"


def cmd_sql(argv):
    import logging
    import warnings
    logging.disable(logging.CRITICAL)
    warnings.filterwarnings("ignore")  # 클라이언트가 stderr에 쓰는 긴 JVM 스택 JSON을 끕니다
    from pyspark.errors import PySparkException
    from pyspark.sql import SparkSession

    as_user, params, texts, keep = None, {}, [], None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--as":
            as_user, i = argv[i + 1], i + 2
        elif a == "--cols":
            keep, i = argv[i + 1].split(","), i + 2
        elif a == "--param":
            k, _, v = argv[i + 1].partition("=")
            params[k], i = v, i + 2
        else:
            texts.append(a)
            i += 1
    text = "\n".join(texts) if texts else sys.stdin.read()
    spark = SparkSession.builder.remote(REMOTE).getOrCreate()
    if as_user:
        spark.conf.set("spark.sql.catalog.main.token", uc_token(as_user))
    failed = False
    for stmt in split_sql(text):
        try:
            df = spark.sql(bind(stmt, params)) if params else spark.sql(stmt)
            show(df, keep)
        except (PySparkException, Exception) as e:  # noqa: BLE001
            print(error_line(e))
            failed = True
    sys.stdout.flush()
    return 1 if failed else 0


def short(path):
    """part-00001-<UUID>-c000.snappy.parquet → part-00001 (태스크 번호만 남김)"""
    m = re.match(r"(?:.*/)?(part-\d{5})-", path)
    if m:
        return m.group(1) + ("(dv)" if "deletion_vector" in path else "")
    return path if len(path) <= 32 else path[:20] + "…" + path[-8:]


def cmd_log(argv):
    """Delta 트랜잭션 로그(JSON 줄)를 사람이 읽는 한 줄 요약으로 바꿉니다. Spark 없이 파일만 읽습니다."""
    table_dir = argv[0]
    only = int(argv[1]) if len(argv) > 1 else None
    log_dir = os.path.join(table_dir, "_delta_log")
    files = sorted(f for f in os.listdir(log_dir) if re.fullmatch(r"\d{20}\.json", f))
    for f in files:
        version = int(f[:20])
        if only is not None and version != only:
            continue
        parts = []
        with open(os.path.join(log_dir, f)) as fh:
            for line in fh:
                action = json.loads(line)
                kind, val = next(iter(action.items()))
                if kind == "commitInfo":
                    parts.insert(0, f"op={val.get('operation')}")
                elif kind == "add":
                    stats = json.loads(val.get("stats") or "{}")
                    parts.append(f"add {short(val['path'])} rows={stats.get('numRecords')}")
                elif kind == "remove":
                    parts.append(f"remove {short(val['path'])}")
                elif kind == "metaData":
                    cols = [c["name"] for c in json.loads(val["schemaString"])["fields"]]
                    parts.append(f"metaData cols={','.join(cols)}")
                elif kind == "protocol":
                    parts.append(f"protocol r{val.get('minReaderVersion')}/w{val.get('minWriterVersion')}")
                elif kind == "cdc":
                    parts.append(f"cdc {short(val['path'])}")
                elif kind == "txn":
                    parts.append(f"txn app={val.get('appId')} v={val.get('version')}")
                else:
                    parts.append(kind)
        print(f"v{version}: " + " ; ".join(parts))
    return 0


def cmd_profile(argv):
    """Spark UI REST API(/api/v1/applications/<id>/sql)에서 가장 최근 스캔 지표를 읽습니다.
    Databricks 쿼리 프로필의 'files read·bytes read·rows'와 같은 값입니다."""
    import urllib.request

    ui = os.environ.get("DBX_UI", "http://127.0.0.1:4040")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    apps = json.load(opener.open(f"{ui}/api/v1/applications"))
    execs = json.load(opener.open(f"{ui}/api/v1/applications/{apps[0]['id']}/sql?details=true&offset=0&length=1000"))
    want = ("number of files read", "size of files read", "number of output rows",
            "number of partitions read", "metadata time")
    for ex in sorted(execs, key=lambda e: e["id"], reverse=True):
        # Delta 로그 상태를 읽는 스캔(Scan ExistingRDD ...)은 빼고 테이블 데이터 스캔만 봅니다.
        scans = [n for n in ex.get("nodes", []) if n["nodeName"].startswith("Scan parquet ")]
        if not scans:
            continue
        for n in scans:
            ms = {m["name"]: m["value"] for m in n.get("metrics", [])}
            vals = [f"{k.replace('number of ', '').replace(' ', '_')}={ms[k]}" for k in want if k in ms]
            print(f"{n['nodeName'].replace('Scan parquet ', 'scan ')}: " + " ".join(vals))
        return 0
    print("스캔 지표 없음")
    return 1


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    if sys.argv[1] == "sql":
        return cmd_sql(sys.argv[2:])
    if sys.argv[1] == "profile":
        return cmd_profile(sys.argv[2:])
    if sys.argv[1] == "log" and len(sys.argv) >= 3:
        return cmd_log(sys.argv[2:])
    if sys.argv[1] == "token" and len(sys.argv) == 3:
        print(uc_token(sys.argv[2]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
