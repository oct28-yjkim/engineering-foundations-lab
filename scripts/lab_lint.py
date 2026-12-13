#!/usr/bin/env python3
"""LAB 정적 검사 — lab.yaml 스키마, 블록 마커, 이미지 태그, PowerShell 블록, 검토 기한.

사용(저장소 루트):
  python3 scripts/lab_lint.py              # 오류가 있으면 exit 1, 경고는 출력만
  python3 scripts/lab_lint.py --strict     # 전환 기간 경고(옛 마커, 메이저만 태그 등)도 오류로
  python3 scripts/lab_lint.py --overdue    # 검토 기한(review_by)이 지난 코스를 Markdown 목록으로
규격: foundations/lab-standard.md
"""
import argparse
import datetime
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lab.common import ROOT, SKIP_TOP, courses, lab_file, load_lab, load_yaml, parse_blocks  # noqa: E402

SCHEMA = pathlib.Path(__file__).resolve().parent / "lab" / "schema.json"
# Windows 전용 절차라서 PowerShell 블록을 허용하는 문서
POWERSHELL_OK = {
    "ai-mlops/kubeflow/wsl2.md",
    "ai-inference/gpu-observability/labs/00-prepare.md",
    "provisioning/openstack/devstack-setup.md",
}
PAID_HINT = re.compile(r"^\s*export\s+(ANTHROPIC_API_KEY|OPENAI_API_KEY)=", re.M)
IMAGE = re.compile(r"^\s*image:\s*['\"]?([^'\"\s#]+)", re.M)


class Report:
    def __init__(self, strict):
        self.strict, self.errors, self.warnings = strict, [], []

    def error(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def migrate(self, where, msg):
        """전환 기간 경고: --strict면 오류."""
        (self.errors if self.strict else self.warnings).append(f"{where}: {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"{where}: {msg}")


def md_files():
    for p in sorted(ROOT.rglob("*.md")):
        rel = p.relative_to(ROOT)
        if rel.parts[0] in SKIP_TOP:
            continue
        yield p, rel.as_posix()


def image_tag(ref):
    ref = re.sub(r"\$\{[^:}]+:-([^}]+)\}", r"\1", ref)  # ${VAR:-기본값} → 기본값
    last = ref.rsplit("/", 1)[-1]
    if "@sha256:" in ref:
        return last.split("@")[0], "digest"
    if ":" not in last:
        return last, None
    name, tag = last.split(":", 1)
    return name, tag


def check_schema(rep):
    try:
        import jsonschema
    except ImportError:
        rep.warn("scripts", "jsonschema 미설치 — pip install -r requirements-lab.txt (스키마 검사 생략)")
        return
    validator = jsonschema.Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))
    today = datetime.date.today().isoformat()
    for c in courses():
        path = lab_file(c)
        where = f"{c}/labs/lab.yaml"
        if not path.exists():
            rep.error(c, "labs/lab.yaml 없음 (python3 scripts/lab_init.py " + c + " --write)")
            continue
        try:
            data = load_yaml(path)
        except Exception as exc:  # noqa: BLE001
            rep.error(where, f"YAML 오류: {exc}")
            continue
        for e in sorted(validator.iter_errors(data), key=lambda e: list(e.path)):
            loc = "/".join(str(x) for x in e.path) or "(최상위)"
            rep.error(where, f"{loc}: {e.message}")
        st = data.get("status", {}) if isinstance(data, dict) else {}
        if not isinstance(data, dict):
            continue
        if st.get("level") not in (None, "design") and not st.get("verified_at"):
            rep.error(where, "status.level이 design보다 높으면 verified_at이 필요합니다")
        if st.get("review_by") and st["review_by"] < today:
            rep.warn(where, f"검토 기한 지남({st['review_by']})")
        if data.get("ci") == "smoke" and not all(data.get("entry", {}).get(k) for k in ("up", "check")):
            rep.error(where, "ci: smoke에는 entry.up·entry.check가 필요합니다")
        if data.get("lifecycle") in ("deprecated", "retired") and not data.get("replaced_by"):
            rep.warn(where, "deprecated·retired면 replaced_by(대체 코스)를 적어 주세요")
        if data.get("lifecycle") == "stable" and st.get("level") in ("design", "record-analysis"):
            rep.error(where, "stable은 status.level이 normal-verified 이상이어야 합니다")
        if data.get("runtime") in ("docker", "compose", "kind") and not data.get("entry", {}).get("down"):
            rep.migrate(where, "Docker·kind 코스는 entry.down(lab_down)이 필요합니다")
        # versions와 compose 이미지 중복
        names = {image_tag(m.group(1))[0] for f in (ROOT / c).rglob("compose*.y*ml")
                 for m in IMAGE.finditer(f.read_text(encoding="utf-8"))}
        for key in (data.get("versions") or {}):
            if key in names:
                rep.error(where, f"versions.{key}는 compose 이미지 태그에서 자동으로 읽으므로 지웁니다")


# 두 자리가 곧 패치 버전인 제품(PostgreSQL 10+는 MAJOR.MINOR, 18.7 = 18의 7번째 패치)
TWO_PART_VERSIONS = {"postgres"}


def check_images(rep):
    for f in sorted(ROOT.rglob("compose*.y*ml")):
        rel = f.relative_to(ROOT).as_posix()
        if rel.split("/")[0] in SKIP_TOP:
            continue
        for m in IMAGE.finditer(f.read_text(encoding="utf-8")):
            name, tag = image_tag(m.group(1))
            if tag in (None, "latest"):
                rep.error(rel, f"{m.group(1)}: 태그를 패치 버전까지 고정하세요(latest·태그 없음 금지)")
            elif tag != "digest" and re.fullmatch(r"v?\d+", tag):
                rep.migrate(rel, f"{m.group(1)}: 메이저만 고정 — 패치 버전까지 고정하세요")
            elif tag != "digest" and re.fullmatch(r"v?\d+\.\d+(?:-[\w.]+)?", tag) \
                    and name.rsplit("/", 1)[-1] not in TWO_PART_VERSIONS:
                rep.warn(rel, f"{m.group(1)}: 마이너까지만 고정")


def check_markdown(rep):
    legacy = {}
    for p, rel in md_files():
        text = p.read_text(encoding="utf-8")
        errs = []
        blocks = parse_blocks(text, errs)
        for line, msg in errs:
            rep.error(f"{rel}:{line}", f"마커 오류 — {msg}")
        for b in blocks:
            if b.legacy:
                legacy[rel] = legacy.get(rel, 0) + 1
            if b.lang in ("powershell", "ps1", "pwsh") and rel not in POWERSHELL_OK:
                rep.error(f"{rel}:{b.open_line + 1}", "PowerShell 블록 — bash로 바꾸거나 Windows 전용이면 POWERSHELL_OK에 등록")
            if b.lang in ("bash", "sh", "shell") and PAID_HINT.search(b.code) and not b.markers.get("paid"):
                rep.migrate(f"{rel}:{b.open_line + 1}", "API 키를 쓰는 블록에 <!-- lab: paid tier=api --> 마커가 없습니다")
            if "expect" in b.markers and not b.is_expect:
                rep.error(f"{rel}:{b.open_line + 1}", f"expect 마커는 text 블록 위에만 씁니다(지금: {b.lang or '언어 없음'})")
    for rel, n in sorted(legacy.items()):
        rep.migrate(rel, f"옛 마커(check:/run:) {n}개 — <!-- lab: ... -->로 바꾸세요")


def overdue():
    today = datetime.date.today().isoformat()
    rows = []
    for c in courses():
        lab = load_lab(c) or {}
        rb = lab.get("status", {}).get("review_by")
        if rb and rb < today:
            rows.append(f"- [ ] `{c}` — 검토 기한 {rb}, 상태 {lab['status'].get('level')}, lifecycle {lab.get('lifecycle')}")
    print("\n".join(rows) if rows else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--overdue", action="store_true")
    a = ap.parse_args()
    if a.overdue:
        overdue()
        return
    rep = Report(a.strict)
    check_schema(rep)
    check_images(rep)
    check_markdown(rep)
    for w in rep.warnings:
        print("경고", w)
    for e in rep.errors:
        print("오류", e)
    print(f"코스 {len(courses())}개 · 오류 {len(rep.errors)} · 경고 {len(rep.warnings)}")
    sys.exit(1 if rep.errors else 0)


if __name__ == "__main__":
    main()
