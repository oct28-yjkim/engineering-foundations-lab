"""학습 지도 행, 실습 설정 및 번호 강의를 같은 빌드에서 검색할 수 있게 한다."""
import hashlib
import json
import posixpath
import re
from collections import Counter
from pathlib import Path

from .common import ROOT, courses, load_lab
from .library import annotate, enrich
from .site import COST, LEVEL, MEASURED_LEVELS, PLATFORM, RUNTIME


def read_routes(guide):
    rows = []
    for line in guide.splitlines():
        if not re.match(r"^\|\s*\[", line):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        links = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", line)
        if len(cells) < 3 or len(links) < 2:
            raise ValueError(f"과정명·첫 자료·준비 사항을 확인하세요. {line}")
        (title, entry), (question, first) = links[:2]
        key = posixpath.dirname(entry.split("#")[0])
        code = re.split(r"<br\s*/?>", cells[0], flags=re.I)[1:]
        rows.append(dict(key=key, cat=key.split("/")[0], title=title, code=" ".join(code),
                         entry=entry, first=first, question=question,
                         prep=re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cells[2])))
    return rows


def resolve_lab(key, available):
    parts = key.split("/")
    for candidate, relation in ((key, "자체 실습"), ("/".join(parts[:2]), "상위 과정 실습"),
                                (parts[0] + "/shared", "공동 실습")):
        if candidate in available:
            return candidate, relation
    return "", "별도 안내"


def lab_row(key, lab):
    status = lab["status"]
    evidence = status.get("evidence", "")
    if evidence and not evidence.startswith("https://"):
        evidence = posixpath.normpath(posixpath.join(key, evidence))
        if evidence.startswith("../") or not (ROOT / evidence.split("#")[0]).is_file():
            evidence = ""
    extras = []
    for number, x in lab.get("lessons", {}).items():
        st, cost = x.get("status", {}), x.get("cost", {})
        parts = [LEVEL[st["level"]][0] if "level" in st else "", st.get("verified_at"),
                 COST[cost["tier"]][0] if "tier" in cost else "", cost.get("estimate"),
                 cost.get("notes"), st.get("notes"), x.get("ci")]
        parts.extend(f"{k} {v}" for k, v in x.get("duration", {}).items())
        extras.append(str(number) + "강 · " + " · ".join(filter(None, parts)))
    return dict(key=key, cat=key.split("/")[0], title=lab["title"], life=lab["lifecycle"],
                runtime=RUNTIME[lab["runtime"]], platform=", ".join(PLATFORM[p] for p in lab["platforms"]),
                cost=COST[lab["cost"]["tier"]][0], costNote=lab["cost"].get("notes", ""),
                paid=lab["cost"]["tier"] != "free" or any(
                    x.get("cost", {}).get("tier", "free") != "free" for x in lab.get("lessons", {}).values()),
                ci=lab["ci"], level=LEVEL[status["level"]][0], measured=status["level"] in MEASURED_LEVELS,
                verified=status.get("verified_at", ""), review=status.get("review_by", ""),
                evidence=evidence, notes=status.get("notes", ""), extras=extras)


def inventory(categories):
    routes = read_routes((ROOT / "STUDY_GUIDE.md").read_text(encoding="utf-8"))
    names = {x["key"]: x["title"] for x in routes}
    labs = {}
    for course in courses():
        lab = load_lab(course)
        if not lab or lab["lifecycle"] == "retired":
            continue
        key = Path(course).as_posix()
        labs[key] = lab_row(key, lab)
    lessons = []
    for _, cat in categories:
        folder = "posts" if cat == "job-interview" else "lessons"
        files = sorted((ROOT / cat).rglob(folder + "/[0-9]*.md"))
        plan = ROOT / cat / "coding-test" / "leetcode-top-100"
        if cat == "job-interview":
            files.extend(sorted(plan.glob("*/[0-9]*.md")))
        for path in files:
            course = plan.parent if plan in path.parents else path.parent.parent
            key = course.relative_to(ROOT).as_posix()
            h1 = re.search(r"^# (.+)$", path.read_text(encoding="utf-8"), re.M)
            lessons.append(dict(key=key, cat=cat, file=path.relative_to(ROOT).as_posix(),
                                course=names.get(key, labs.get(key, {}).get("title", key)),
                                title=h1[1].strip() if h1 else path.stem))
    counts = Counter(x["key"] for x in lessons)
    for row in routes:
        key = row["key"]
        row["count"] = counts[key]
        row["lab"], row["relation"] = resolve_lab(key, labs)
    rank = {r["lab"]: i for i, r in enumerate(routes)}
    return dict(cats={path: label for label, path in categories if path in {r["cat"] for r in routes}},
                routes=routes, labs=sorted(labs.values(), key=lambda x: rank.get(x["key"], -1)),
                lessons=lessons)


def write_catalog(out_dir, categories):
    data = enrich(inventory(categories))
    annotate(out_dir, data)
    template = ROOT / "scripts" / "site"
    js = (template / "catalog.js").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    js = js.replace("/*CATALOG_DATA*/null", payload)
    css = (template / "catalog.css").read_text(encoding="utf-8")
    tag = hashlib.sha256((js + css).encode("utf-8")).hexdigest()[:12]
    assets = out_dir / "assets"
    assets.mkdir(exist_ok=True)
    (assets / f"catalog-{tag}.js").write_text(js, encoding="utf-8")
    (assets / f"catalog-{tag}.css").write_text(css, encoding="utf-8")
    page = out_dir / "foundations" / "catalog.md"
    html = (f'<link rel="stylesheet" href="../../assets/catalog-{tag}.css">\n'
            f'<script defer src="../../assets/catalog-{tag}.js"></script>')
    page.write_text(page.read_text(encoding="utf-8").replace("<!-- catalog-assets -->", html), encoding="utf-8")
    return data
