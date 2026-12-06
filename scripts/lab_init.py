#!/usr/bin/env python3
"""코스 파일을 훑어 labs/lab.yaml 초안을 만듭니다. 결과는 반드시 사람이 검토합니다.

사용(저장소 루트):
  python3 scripts/lab_init.py databases/duckdb            # 초안을 화면에 출력
  python3 scripts/lab_init.py databases/duckdb --write    # labs/lab.yaml로 저장(이미 있으면 거부)

추정하는 것: runtime, requires, cost.tier, entry(lab_up/lab_down/lab_check가 env.sh에 있을 때),
checks.unit(test_*.py가 있을 때). status는 항상 design으로 시작합니다(실행해 본 뒤 올림).
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lab.common import ROOT, lab_file  # noqa: E402

try:
    from prepare_site import NAME_TITLES
except Exception:  # noqa: BLE001
    NAME_TITLES = {}

ENTRY_FUNCS = {"up": "lab_up", "down": "lab_down", "check": "lab_check"}


def read_all(paths):
    out = []
    for p in paths:
        try:
            out.append(p.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, OSError):
            pass
    return "\n".join(out)


def infer(course):
    d = ROOT / course
    files = [p for p in d.rglob("*") if p.is_file()]
    md = read_all([p for p in files if p.suffix == ".md"])
    labs = d / "labs"
    env = labs / "env.sh"
    env_text = env.read_text(encoding="utf-8") if env.exists() else ""
    names = {p.name for p in files}

    if course.startswith("managed-cloud/") or any(n in names for n in ("aws-lab.sh", "eksctl-cluster.yaml")):
        runtime = "cloud"
    elif any(re.match(r"compose.*\.ya?ml$", n) for n in names):
        runtime = "compose"
    elif any(n.startswith("kind") and n.endswith((".yaml", ".yml")) for n in names):
        runtime = "kind"
    elif "devstack" in md.lower() and "openstack" in course:
        runtime = "vm"
    elif re.search(r"^\s*docker run\b", md, re.M):
        runtime = "docker"
    elif any(p.suffix == ".py" for p in labs.rglob("*.py")):
        runtime = "python"
    else:
        runtime = "none"

    requires = ["bash"]
    for tool, pat in [("docker", r"\bdocker (compose|run|exec)\b"), ("python3", r"\bpython3\b"),
                      ("curl", r"\bcurl\b"), ("jq", r"\|\s*jq\b"), ("kind", r"\bkind create\b"),
                      ("kubectl", r"\bkubectl\b"), ("aws", r"^\s*aws \w", ), ("gcloud", r"\bgcloud\b"),
                      ("az", r"^\s*az \w")]:
        if re.search(pat, md + env_text, re.M):
            requires.append(tool)

    tier = {"cloud": "cloud"}.get(runtime, "free")
    if tier == "free" and re.search(r"ANTHROPIC_API_KEY=|OPENAI_API_KEY=|lab: paid|run: skip \(.*비용", md):
        tier = "api"
    entry = {k: v for k, v in ENTRY_FUNCS.items() if re.search(rf"^\s*{v}\s*\(\)", env_text, re.M)}
    tests = sorted({str(p.parent.relative_to(d)) for p in files if re.match(r"test_.*\.py$", p.name)})
    title = NAME_TITLES.get(d.name) or d.name
    m = re.search(r"^#\s+(.+)$", (d / "README.md").read_text(encoding="utf-8"), re.M) if (d / "README.md").exists() else None
    if d.name not in NAME_TITLES and m:
        title = m.group(1).strip()
    return {"title": title, "runtime": runtime, "requires": requires, "tier": tier, "entry": entry,
            "unit": [f"python3 -B -m unittest discover -s {t} -p 'test_*.py'" for t in tests]}


def q(v):
    return '"' + str(v).replace('"', '\\"') + '"'


def render(course, info, overrides=None):
    o = {**info, **(overrides or {})}
    L = [f"# {course} LAB 메타데이터 — 규격: foundations/lab-standard.md", "schema: 1",
         f"title: {q(o['title'])}",
         f"lifecycle: {o.get('lifecycle', 'beta')}           # draft | beta | stable | deprecated | retired",
         f"runtime: {o['runtime']}            # none | cli | python | docker | compose | kind | vm | cloud",
         f"platforms: [{', '.join(o.get('platforms', ['ubuntu-24.04', 'al2023']))}]",
         f"requires: [{', '.join(o['requires'])}]"]
    if o.get("versions"):
        L.append("versions:                 # compose 밖 도구만 (compose 이미지 태그는 자동으로 읽음)")
        L += [f"  {k}: {q(v)}" for k, v in o["versions"].items()]
    L.append("cost:")
    L.append(f"  tier: {o['tier']}               # free | api | cloud | gpu")
    L.append(f"  estimate: {q(o.get('estimate', '$0' if o['tier'] == 'free' else '확인 필요'))}")
    if o.get("cost_notes"):
        L.append(f"  notes: {q(o['cost_notes'])}")
    if o.get("duration"):
        L.append("duration: {" + ", ".join(f"{k}: {v}" for k, v in o["duration"].items()) + "}")
    if o.get("entry"):
        L.append("entry:")
        L += [f"  {k}: {q(v)}" for k, v in o["entry"].items()]
    if o.get("runner"):
        L.append("runner:")
        for k, v in o["runner"].items():
            if isinstance(v, dict):
                L.append(f"  {k}:")
                L += [f"    {kk}: {q(vv)}" for kk, vv in v.items()]
            elif isinstance(v, list):
                L.append(f"  {k}: [{', '.join(q(x) for x in v)}]")
            elif isinstance(v, int):
                L.append(f"  {k}: {v}")
            else:
                L.append(f"  {k}: {q(v)}")
    if o.get("unit") or o.get("setup"):
        L.append("checks:")
        if o.get("setup"):
            L.append("  setup:")
            L += [f"    - {q(c)}" for c in o["setup"]]
        if o.get("unit"):
            L.append("  unit:")
            L += [f"    - {q(c)}" for c in o["unit"]]
    L.append(f"ci: {o.get('ci', 'none')}                 # none | smoke | full | manual")
    st = o.get("status", {"level": "design"})
    L.append("status:")
    L.append(f"  level: {st['level']}      # design | record-analysis | normal-verified | incident-reproduced | recovery-verified")
    for k in ("verified_at", "verified_on", "verified_by", "review_by", "evidence", "notes"):
        if st.get(k):
            L.append(f"  {k}: {st[k] if k in ('verified_at', 'review_by', 'verified_by') else q(st[k])}")
    if o.get("lessons"):
        L.append("lessons:")
        for num, conf in o["lessons"].items():
            parts = []
            for k, v in conf.items():
                parts.append(f"{k}: {{" + ", ".join(f"{kk}: {vv}" for kk, vv in v.items()) + "}" if isinstance(v, dict) else f"{k}: {v}")
            L.append(f"  {q(num)}: {{" + ", ".join(parts) + "}")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("course")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    course = a.course.rstrip("/")
    text = render(course, infer(course))
    if not a.write:
        print(text, end="")
        return
    path = lab_file(course)
    if path.exists():
        sys.exit(f"{path.relative_to(ROOT)}이 이미 있습니다")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"작성: {path.relative_to(ROOT)} — status·cost·platforms를 검토하세요")


if __name__ == "__main__":
    main()
