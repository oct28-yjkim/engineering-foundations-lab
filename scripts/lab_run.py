#!/usr/bin/env python3
"""강의 LAB 공통 러너 — 강의 Markdown의 명령 블록을 순서대로 실행하고 예상 출력과 비교합니다.

규격: foundations/lab-standard.md. 코스 설정은 <코스>/labs/lab.yaml의 entry·runner·checks.

사용(저장소 루트):
  python3 scripts/lab_run.py databases/duckdb              # 전체 강의(full)
  python3 scripts/lab_run.py databases/duckdb 03 05        # 일부 강의만
  python3 scripts/lab_run.py databases/postgresql --mode smoke   # lab_up → lab_check → lab_down
  python3 scripts/lab_run.py databases/duckdb --fill 03    # 예상 출력 블록을 실측값으로 다시 채움
  python3 scripts/lab_run.py --all --mode unit             # 모든 코스의 checks.unit
  python3 scripts/lab_run.py databases/duckdb --list       # 실행 계획만 보기

블록 마커(블록 바로 위 HTML 주석, 사이트에는 안 보임):
  <!-- lab: skip reason="다른 터미널" -->   건너뜀
  <!-- lab: allow-fail -->                  실행하되 종료 코드는 보지 않음
  <!-- lab: expect-fail -->                 실패해야 통과
  <!-- lab: paid tier=api -->               비용 발생: --include-paid일 때만 실행
  <!-- lab: expect match=contains -->       이 ```text 블록을 바로 앞 명령 출력과 비교
                                            (contains|exact|regex|lines, 줄 하나가 ...이면 아무 줄)
"""
import argparse
import contextlib
import fcntl
import getpass
import json
import os
import pathlib
import re
import shutil
import subprocess
import signal
import socket
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lab.common import RUN_LANGS, ROOT, courses, load_lab, parse_blocks  # noqa: E402

BEGIN, END = "@@LAB:BEGIN:", "@@LAB:END:"
DEFAULT_FAIL = [r"Traceback \(most recent call last\)", r"command not found", r"syntax error near"]
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
# (이름, 정규식, 표식). 코스는 runner.builtin_masks로 일부만 켜거나(false면 전부 끔) 할 수 있습니다.
# 콜론 16진수(인증서 serial 12:ab:..)와 이름-숫자(retry-1 ms=3)는 시각·시간 값으로 보지 않습니다.
MASKS = [
    ("TIME", r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?", "<TIME>"),
    ("TIME", r"(?<![0-9A-Fa-f]:)\b\d{2}:\d{2}:\d{2}(?:[.,]\d+)?\b(?!:[0-9A-Fa-f])", "<TIME>"),
    ("DATE", r"\b\d{4}-\d{2}-\d{2}\b", "<DATE>"),
    ("UUID", r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b", "<UUID>"),
    ("HEX", r"\b[0-9a-fA-F]{16,}\b", "<HEX>"),
    ("DUR", r"(?<![\w.-])\d+(?:\.\d+)?\s?(?:ns|µs|us|ms|s|sec|secs|seconds)\b(?![=:])", "<DUR>"),
]
MASK_NAMES = sorted({m[0] for m in MASKS})


def builtin_masks(runner):
    """runner.builtin_masks: 생략·true = 전부, false = 끔, [이름...] = 그 이름만."""
    sel = runner.get("builtin_masks", True)
    if sel is True:
        return [(p, r) for _, p, r in MASKS]
    if not sel:
        return []
    return [(p, r) for n, p, r in MASKS if n in sel]


# ------------------------------------------------------------------ 비교

def env_masks(tmp=None):
    """실행 환경마다 다른 값(경로·사용자@호스트)을 표식으로. --fill과 비교에 함께 씁니다.
    긴 경로부터 바꿔야 HOME이 REPO 일부를 먼저 먹지 않습니다."""
    paths = [(str(tmp), "<TMP>")] if tmp else []
    paths += [(str(ROOT), "<REPO>"), (os.path.expanduser("~"), "<HOME>")]
    out = [(re.escape(v), r) for v, r in
           sorted(paths, key=lambda x: -len(x[0])) if v not in ("", "/")]
    try:
        user, host = getpass.getuser(), socket.gethostname()
        if user and host:
            out.append((re.escape(f"{user}@{host}") + r"\b", "<USER>@<HOST>"))
    except Exception:  # noqa: BLE001 - 사용자명을 못 읽는 환경이면 건너뜀
        pass
    return out


def apply_env_masks(text, tmp=None):
    for pat, rep in env_masks(tmp):
        text = re.sub(pat, lambda _m, r=rep: r, text)
    return text


def normalize(text, extra_masks, builtin=None):
    text = ANSI.sub("", text).replace("\r", "")
    base = [(p, r) for _, p, r in MASKS] if builtin is None else builtin
    for pat, rep in base + extra_masks:
        text = re.sub(pat, rep, text)
    return [l.rstrip() for l in text.strip("\n").split("\n")]


def squash(line):
    return re.sub(r"\s+", " ", line.strip())


def compare(expected, actual, mode, extra_masks, builtin=None):
    exp, act = normalize(expected, extra_masks, builtin), normalize(actual, extra_masks, builtin)
    if mode == "exact":
        return exp == act, None if exp == act else "전체 출력이 다릅니다"
    if mode == "lines":
        a, b = sorted(squash(l) for l in exp if l.strip()), sorted(squash(l) for l in act if l.strip())
        return a == b, None if a == b else "줄 집합이 다릅니다"
    pos = 0
    for line in exp:
        if not line.strip() or line.strip() == "...":
            continue
        want = line.strip() if mode == "regex" else squash(line)
        while pos < len(act):
            got = act[pos]
            pos += 1
            if (re.search(want, got) if mode == "regex" else want in squash(got)):
                break
        else:
            return False, f"못 찾은 줄: {line.strip()[:120]}"
    return True, None


# ------------------------------------------------------------------ 실행

class Step:
    def __init__(self, idx, block, kind):
        self.idx, self.block, self.kind = idx, block, kind  # kind: bash | lang:<이름>
        self.expects = []
        self.status, self.rc, self.output, self.detail = "pending", None, "", ""

    def to_json(self):
        return {"block": self.idx, "line": self.block.open_line + 1, "lang": self.block.lang,
                "status": self.status, "rc": self.rc, "detail": self.detail,
                "expects": [e["status"] for e in self.expects]}


def plan_lesson(text, runner, include_paid):
    langs = runner.get("langs", {})
    only = set(runner.get("only", []))
    steps, last = [], None
    for block in parse_blocks(text):
        if block.is_expect:
            if last is not None:
                last.expects.append({"block": block, "status": "pending", "detail": ""})
            continue
        if block.lang in RUN_LANGS:
            kind = "bash"
        elif block.lang in langs:
            kind = "lang:" + block.lang
        else:
            last = None  # 실행하지 않는 블록 뒤의 예상 출력은 앞 명령에 붙이지 않음
            continue
        if only and block.lang not in only and not (kind == "bash" and only & {"bash", "sh", "shell"}):
            last = None
            continue
        step = Step(len(steps) + 1, block, kind)
        m = block.markers
        if m.get("skip"):
            step.status, step.detail = "skip", m.get("reason", "skip 마커")
        elif m.get("paid") and not include_paid:
            step.status, step.detail = "skip", f"비용 발생({m.get('tier', 'api')}) — --include-paid"
        steps.append(step)
        last = step
    return steps


def shell_prelude(course_dir, lab, workdir):
    runner = lab.get("runner", {})
    env_rel = runner.get("env", "labs/env.sh")
    env_file = course_dir / env_rel
    lines = ["set +e", "exec 2>&1", f"cd {sh(str(workdir))}",
             f"export REPO={sh(str(ROOT))} COURSE={sh(str(course_dir))} LAB_TMP={sh(str(workdir))}"]
    for k, v in version_env(lab).items():
        lines.append(f"export {k}={sh(v)}")
    if env_file.exists():
        lines.append(f"source {sh(str(env_file))}")
    return lines


def sh(value):
    return "'" + value.replace("'", "'\"'\"'") + "'"


def run_script(lines, timeout, log_path):
    """bash 하나로 실행. 출력은 파이프가 아니라 로그 파일로 받습니다.
    블록이 띄운 백그라운드 프로세스가 stdout을 쥐고 있어도 bash가 끝나면 바로 돌아오기 위해서입니다.
    시간 초과면 새 세션(프로세스 그룹) 전체를 정리합니다. 정상 종료 때는 그대로 둡니다
    (lab_up이 띄운 서버를 다음 단계가 써야 하므로)."""
    timed_out = False
    with open(log_path, "wb") as log:
        proc = subprocess.Popen(["bash", "-c", "\n".join(lines)], stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT, cwd=ROOT, start_new_session=True)
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            for sig, wait in ((signal.SIGTERM, 5), (signal.SIGKILL, 5)):
                try:
                    os.killpg(proc.pid, sig)
                except ProcessLookupError:
                    break
                try:
                    proc.wait(timeout=wait)
                    break
                except subprocess.TimeoutExpired:
                    continue
    out = pathlib.Path(log_path).read_bytes().decode("utf-8", "replace")
    return out, timed_out


def split_output(out):
    """BEGIN/END 표식으로 블록별 출력과 종료 코드를 나눕니다(표식이 줄 중간에 붙어도 찾음)."""
    result = {}
    pat = re.compile(re.escape(BEGIN) + r"([\w-]+)@@\n?(.*?)(?:" + re.escape(END) + r"\1:(-?\d+)@@|\Z)", re.S)
    for m in pat.finditer(out):
        result[m.group(1)] = (m.group(2), int(m.group(3)) if m.group(3) is not None else None)
    return result


def judge(step, out, rc, fail_patterns, masks, builtin=None):
    step.output, step.rc = out, rc
    bad = next((p for p in fail_patterns if re.search(p, out)), None)
    failed = rc is None or rc != 0 or bad is not None
    m = step.block.markers
    if rc is None:
        step.status, step.detail = "fail", "끝나지 않음(시간 초과 또는 셸 종료)"
    elif m.get("expect-fail"):
        step.status = "ok" if failed else "fail"
        step.detail = "" if failed else "실패해야 하는데 성공함"
    elif m.get("allow-fail"):
        step.status = "ok"
    else:
        step.status = "fail" if failed else "ok"
        step.detail = (f"종료 코드 {rc}" if rc else f"출력에 '{bad}'") if failed else ""
    for exp in step.expects:
        mode = exp["block"].markers.get("match", "contains")
        ok, why = compare(exp["block"].code, out, mode, masks, builtin)
        exp["status"], exp["detail"] = ("ok" if ok else "mismatch"), (why or "")
        if not ok and step.status == "ok":
            step.status, step.detail = "mismatch", why


def run_lesson(course_dir, lab, md, include_paid, logdir):
    runner = lab.get("runner", {})
    text = md.read_text(encoding="utf-8")
    steps = plan_lesson(text, runner, include_paid)
    todo = [s for s in steps if s.status == "pending"]
    if not todo:
        return steps
    cwd_mode = runner.get("cwd", "repo")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lab-"))
    workdir = {"repo": ROOT, "course": course_dir, "tmp": tmp}[cwd_mode]
    lines = shell_prelude(course_dir, lab, workdir)
    if runner.get("before_lesson"):
        lines.append(runner["before_lesson"])
    for s in todo:
        f = tmp / f"block{s.idx}"
        f.write_text(s.block.code + "\n", encoding="utf-8")
        if s.kind == "bash":
            body = f"source {sh(str(f))}"
        else:
            body = f"{runner['langs'][s.kind[5:]]} < {sh(str(f))}"
        lines += [f"echo '{BEGIN}{s.idx}@@'", body, f"echo \"{END}{s.idx}:$?@@\""]
    out, timed_out = run_script(lines, runner.get("timeout", 900), logdir / f"{md.stem}.log")
    parts = split_output(out)
    patterns = runner.get("fail_patterns", []) + DEFAULT_FAIL
    # 순서: 기본 MASKS → 코스 masks(원래 경로를 보고 판단) → 환경 표식(남은 경로·사용자@호스트)
    masks = [(m["pattern"], m["replace"]) for m in runner.get("masks", [])] + env_masks(tmp)
    for s in todo:
        o, rc = parts.get(str(s.idx), ("", None))
        judge(s, o, rc, patterns, masks, builtin_masks(runner))
        s.output = apply_env_masks(s.output, tmp)   # 보고서와 --fill에는 절대경로를 남기지 않음
    shutil.rmtree(tmp, ignore_errors=True)
    if timed_out:
        print(f"   ! 시간 초과({runner.get('timeout', 900)}초)")
    return steps


def fill_lesson(md, steps):
    """expect 블록 안을 실측 출력으로 바꿉니다."""
    lines = md.read_text(encoding="utf-8").split("\n")
    edits = []
    for s in steps:
        if s.status in ("skip", "pending") or s.rc is None:
            continue
        clean = "\n".join(l.rstrip() for l in ANSI.sub("", s.output).strip("\n").split("\n"))
        for e in s.expects:
            b = e["block"]
            body = [b.indent + l if l else l for l in (clean or "(출력 없음)").split("\n")]
            edits.append((b.open_line, b.close_line, body))
    for open_line, close_line, body in sorted(edits, reverse=True):
        lines[open_line + 1:close_line] = body
    md.write_text("\n".join(lines), encoding="utf-8")
    return len(edits)


def run_entry(course_dir, lab, names, logdir, label):
    """entry의 up/check/down을 한 셸에서 실행. 결과: {이름: (상태, rc, 출력)}
    앞 명령이 실패하면 뒤 명령은 실행하지 않고 skip으로 남깁니다(up 실패 뒤 check 무의미)."""
    entry = lab.get("entry", {})
    cmds = [(n, entry[n]) for n in names if entry.get(n)]
    if not cmds:
        return {}
    lines = shell_prelude(course_dir, lab, ROOT)
    for n, c in cmds:
        lines += [f"echo '{BEGIN}{n}@@'", c, "__lab_rc=$?", f"echo \"{END}{n}:$__lab_rc@@\"",
                  '[ "$__lab_rc" -eq 0 ] || exit "$__lab_rc"']
    out, _ = run_script(lines, lab.get("runner", {}).get("timeout", 900), logdir / f"_{label}.log")
    parts = split_output(out)
    res = {}
    for n, _ in cmds:
        if n not in parts and res and any(v[0] == "fail" for v in res.values()):
            res[n] = ("skip", None, "")
            print(f"  SKIP entry.{n} (앞 단계 실패)")
            continue
        o, rc = parts.get(n, ("", None))
        res[n] = ("ok" if rc == 0 else "fail", rc, o[-2000:])
        print(f"  {'OK  ' if rc == 0 else 'FAIL'} entry.{n} (rc={rc})")
        if rc != 0:
            print("     " + "\n     ".join(o.strip().split("\n")[-8:]))
    return res


def version_env(lab):
    """versions를 VERSION_<이름> 환경 변수로: duckdb-cli → VERSION_DUCKDB_CLI"""
    return {"VERSION_" + re.sub(r"[^A-Za-z0-9]", "_", k).upper(): str(v)
            for k, v in (lab.get("versions") or {}).items()}


def run_setup(course_dir, lab, logdir):
    """checks.setup 명령(도구 설치 등). 실패하면 False."""
    env = {**os.environ, **version_env(lab)}
    for cmd in lab.get("checks", {}).get("setup", []):
        p = subprocess.run(["bash", "-c", cmd], cwd=course_dir, stdin=subprocess.DEVNULL, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=1800)
        out = p.stdout.decode("utf-8", "replace")
        (logdir / "_setup.log").open("a", encoding="utf-8").write(f"$ {cmd}\n{out}\n")
        print(f"  {'OK  ' if p.returncode == 0 else 'FAIL'} setup: {cmd}")
        if p.returncode:
            print("     " + "\n     ".join(out.strip().split("\n")[-10:]))
            return False
    return True


def run_unit(course_dir, lab, logdir):
    res = []
    for cmd in lab.get("checks", {}).get("unit", []):
        t = time.time()
        p = subprocess.run(["bash", "-c", cmd], cwd=course_dir, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=1800)
        out = p.stdout.decode("utf-8", "replace")
        (logdir / "_unit.log").open("a", encoding="utf-8").write(f"$ {cmd}\n{out}\n")
        ok = p.returncode == 0
        print(f"  {'OK  ' if ok else 'FAIL'} unit: {cmd} ({time.time() - t:.1f}s)")
        if not ok:
            print("     " + "\n     ".join(out.strip().split("\n")[-10:]))
        res.append({"command": cmd, "status": "ok" if ok else "fail", "rc": p.returncode})
    return res


def lesson_files(course_dir, lab, picks):
    pattern = lab.get("runner", {}).get("lessons", "lessons/[0-9]*.md")
    files = sorted(course_dir.glob(pattern))
    if picks:
        files = [f for f in files if any(f.name.startswith(p) for p in picks)]
    return files


@contextlib.contextmanager
def course_lock(course):
    """같은 코스를 동시에 두 번 돌리면 컨테이너 이름·포트가 겹쳐 서로 깨집니다. 코스별 파일 잠금으로 줄 세웁니다."""
    lock_dir = pathlib.Path(tempfile.gettempdir()) / "lab-locks"
    lock_dir.mkdir(exist_ok=True)
    with open(lock_dir / (course.replace("/", "__") + ".lock"), "w") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(f"[{course}] 같은 코스가 다른 곳에서 실행 중입니다. 끝날 때까지 기다립니다.", flush=True)
            fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def run_course(course, args):
    if args.list:
        return _run_course(course, args)
    with course_lock(course):
        return _run_course(course, args)


def _run_course(course, args):
    course_dir = ROOT / course
    lab = load_lab(course)
    if lab is None:
        print(f"[{course}] labs/lab.yaml 없음")
        return {"course": course, "result": "error", "detail": "lab.yaml 없음"}
    logdir = pathlib.Path(args.logdir) / course.replace("/", "__")
    logdir.mkdir(parents=True, exist_ok=True)
    report = {"course": course, "mode": args.mode, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "entry": {}, "lessons": [], "unit": []}
    print(f"[{course}] mode={args.mode} 로그={logdir}")
    if args.setup and not args.list and not run_setup(course_dir, lab, logdir):
        report.update(result="fail", detail="checks.setup 실패")
        return report
    if args.mode == "unit":
        report["unit"] = run_unit(course_dir, lab, logdir)
    elif args.mode == "smoke":
        try:
            report["entry"].update(run_entry(course_dir, lab, ["up", "check"], logdir, "smoke"))
        finally:
            if not args.no_down:
                report["entry"].update(run_entry(course_dir, lab, ["down"], logdir, "down"))
    else:
        files = lesson_files(course_dir, lab, args.lessons)
        if args.list:
            for md in files:
                print(f"  {md.relative_to(ROOT)}")
                for s in plan_lesson(md.read_text(encoding="utf-8"), lab.get("runner", {}), args.include_paid):
                    tag = "skip" if s.status == "skip" else "run "
                    print(f"    {tag} 블록 {s.idx:>2} ({s.block.lang}, {s.block.open_line + 1}행)"
                          f"{' 예상출력 ' + str(len(s.expects)) if s.expects else ''} {s.detail}")
            return {"course": course, "result": "listed"}
        try:
            if not args.no_up:
                report["entry"].update(run_entry(course_dir, lab, ["up"], logdir, "up"))
            up_failed = report["entry"].get("up", ("ok",))[0] == "fail"
            if up_failed:
                print("  entry.up 실패로 강의·check 실행을 건너뜁니다")
                files = []
            for md in files:
                steps = run_lesson(course_dir, lab, md, args.include_paid, logdir)
                counts = {k: sum(1 for s in steps if s.status == k) for k in ("ok", "fail", "mismatch", "skip")}
                print(f"  {md.name}: 통과 {counts['ok']} · 실패 {counts['fail']} · 출력 불일치 "
                      f"{counts['mismatch']} · 건너뜀 {counts['skip']}")
                for s in steps:
                    if s.status in ("fail", "mismatch"):
                        tail = "\n       ".join(s.output.strip().split("\n")[-6:])
                        print(f"     {s.status.upper()} 블록 {s.idx} ({s.block.open_line + 1}행): {s.detail}\n       {tail}")
                if args.fill:
                    n = fill_lesson(md, steps)
                    if n:
                        print(f"     → 예상 출력 {n}곳 갱신")
                report["lessons"].append({"file": str(md.relative_to(ROOT)), **counts,
                                          "blocks": [s.to_json() for s in steps]})
            if not up_failed:
                report["entry"].update(run_entry(course_dir, lab, ["check"], logdir, "check"))
        finally:
            if not args.no_down:
                report["entry"].update(run_entry(course_dir, lab, ["down"], logdir, "down"))
    bad = any(v[0] == "fail" for v in report["entry"].values()) \
        or any(l["fail"] or l["mismatch"] for l in report["lessons"]) \
        or any(u["status"] != "ok" for u in report["unit"])
    report["result"] = "fail" if bad else "pass"
    report["entry"] = {k: {"status": v[0], "rc": v[1]} for k, v in report["entry"].items()}
    report["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    print(f"[{course}] {'통과' if not bad else '실패'}")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("course", nargs="?", help="예: databases/duckdb")
    ap.add_argument("lessons", nargs="*", help="강의 번호 접두어(예: 03 05)")
    ap.add_argument("--all", action="store_true", help="lab.yaml이 있는 모든 코스")
    ap.add_argument("--mode", choices=["full", "smoke", "unit"], default="full")
    ap.add_argument("--fill", action="store_true", help="예상 출력 블록을 실측 출력으로 갱신")
    ap.add_argument("--list", action="store_true", help="실행하지 않고 계획만 출력")
    ap.add_argument("--include-paid", action="store_true", help="paid 마커 블록도 실행")
    ap.add_argument("--setup", action="store_true", help="실행 전에 checks.setup 명령을 돌림(CI용)")
    ap.add_argument("--no-up", action="store_true")
    ap.add_argument("--no-down", action="store_true")
    ap.add_argument("--json", help="결과 JSON 경로")
    ap.add_argument("--logdir", default=os.path.join(tempfile.gettempdir(), "lab-run"))
    args = ap.parse_args(argv)
    targets = courses() if args.all else [args.course.rstrip("/")] if args.course else []
    if not targets:
        ap.error("코스 경로나 --all이 필요합니다")
    if args.all and args.mode == "unit":
        targets = [c for c in targets if (load_lab(c) or {}).get("checks", {}).get("unit")]
    reports = [run_course(c, args) for c in targets]
    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(reports if len(reports) > 1 else reports[0],
                                                      ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(1 if any(r.get("result") in ("fail", "error") for r in reports) else 0)


if __name__ == "__main__":
    main()
