"""사이트용 LAB 목록 페이지와 코스 README 배지를 만듭니다(prepare_site.py가 호출)."""
import datetime
from html import escape
import json
import pathlib
import re

from .common import ROOT, courses, lesson_files, load_lab, parse_blocks

MEASURED_LEVELS = {"normal-verified", "incident-reproduced", "recovery-verified"}

RUNTIME = {"none": "문서", "cli": "로컬 CLI", "python": "Python", "docker": "Docker", "compose": "Docker Compose",
           "kind": "kind(Kubernetes)", "vm": "VM", "cloud": "클라우드 계정"}
COST = {"free": ("무료", "ok"), "api": ("API 비용", "warn"), "cloud": ("클라우드 비용", "warn"), "gpu": ("GPU 필요", "warn")}
LEVEL = {"design": ("미검증", "warn"), "record-analysis": ("기록 분석", "warn"),
         "normal-verified": ("정상 기능 실측", "ok"), "incident-reproduced": ("사건 재현 실측", "ok"),
         "recovery-verified": ("회복 검증", "ok")}
LIFE = {"draft": ("초안", "warn"), "beta": ("beta", "info"), "stable": ("stable", "ok"),
        "deprecated": ("폐기 예정", "bad"), "retired": ("보관", "bad")}
PLATFORM = {"ubuntu-24.04": "Ubuntu 24.04", "ubuntu-22.04": "Ubuntu 22.04", "al2023": "Amazon Linux 2023",
            "macos": "macOS", "windows-wsl2": "Windows WSL2", "any": "무관"}
STATUS_FILE = ROOT / ".lab-status" / "lab-status.json"


def badge(text, kind=""):
    cls = "lab-badge" + (f" lab-badge--{kind}" if kind else "")
    return f'<span class="{cls}">{text}</span>'


def load_ci():
    if not STATUS_FILE.exists():
        return {}
    try:
        data = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
    except ValueError:
        return {}
    items = data if isinstance(data, list) else [data]
    return {r["course"]: r for r in items if isinstance(r, dict) and "course" in r}


def badges_for(course, lab, ci, today):
    st = lab.get("status", {})
    out = [badge(*LIFE[lab["lifecycle"]]), badge(RUNTIME.get(lab["runtime"], lab["runtime"]))]
    out.append(badge(*COST[lab["cost"]["tier"]]))
    lvl, kind = LEVEL[st["level"]]
    if st.get("verified_at"):
        lvl += f" {st['verified_at']}"
    out.append(badge(lvl, kind))
    r = ci.get(course)
    if r and r.get("result") in ("pass", "fail"):
        day = (r.get("finished") or "")[:10]
        out.append(badge(f"CI {'통과' if r['result'] == 'pass' else '실패'} {day}".strip(),
                         "ok" if r["result"] == "pass" else "bad"))
    if st.get("review_by") and st["review_by"] < today:
        out.append(badge("검토 기한 지남", "bad"))
    return out


def course_readme(course):
    for cand in (ROOT / course / "README.md", ROOT / course / "labs" / "README.md"):
        if cand.exists():
            return cand
    return None


def setup_guide(course):
    """실행 환경에서 해당 과정의 설치 안내로 바로 이동합니다."""
    if course in {"databases/postgresql", "databases/clickhouse"}:
        return ROOT / "databases/shared/environment.md"
    for name in ("environment.md", "labs/local-lab.md", "labs/README.md"):
        path = ROOT / course / name
        if path.is_file():
            return path
    return course_readme(course)


def inject_badges(out_dir, course, html, guide=None):
    readme = course_readme(course)
    if not readme:
        return
    target = out_dir / readme.relative_to(ROOT)
    if not target.exists():
        return
    text = target.read_text(encoding="utf-8")
    line = (f'<div class="lab-badges" markdown>{" ".join(html)} '
            f'[LAB 목록]({rel_link(target, out_dir / "labs.md")}){{ .lab-badge }}</div>')
    if guide:
        link = rel_link(target, guide)
        line = line.replace("</div>", f' [세부 실습]({link}){{ .lab-badge }}</div>')
    text, n = re.subn(r"^(# .+)$", lambda m: m.group(1) + "\n\n" + line, text, count=1, flags=re.M)
    if n:
        target.write_text(text, encoding="utf-8")


def rel_link(src, dst):
    import os
    return os.path.relpath(dst, src.parent).replace(os.sep, "/")


def step_target(heading):
    """명시한 절 주소를 우선하고, 나머지는 MkDocs와 같은 방식으로 만든다."""
    label = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", heading)
    explicit = re.search(r" \{ *#([\w-]+) *\}$", label)
    if explicit:
        return label[:explicit.start()], explicit[1]
    from pymdownx.slugs import slugify
    return label, slugify(case="lower")(label.replace("`", ""), "-")


def lesson_index(out_dir, course, lab):
    """Build deep links on the site copy only. Keep the source lesson URLs intact."""
    guide = out_dir / course / "labs/basics.md"
    if not guide.is_file():
        return None
    body = guide.read_text(encoding="utf-8")
    examples = set(re.findall(r'<a id="local-([\w-]+)">', body))
    sections = ['<a id="steps"></a>', "", "## 강의별 실습 단계", ""]
    for src in lesson_files(ROOT / course, lab, []):
        page = out_dir / src.relative_to(ROOT)
        if not page.is_file():
            continue
        text = page.read_text(encoding="utf-8")
        first = re.search(r"^# (.+)$", text, re.M)
        if not first:
            continue
        title = first[1]
        target = rel_link(guide, page)
        rows = []
        skip = {i for block in parse_blocks(text) for i in range(block.open_line, block.close_line+1)}
        lines = text.split("\n")
        headings = [line.lstrip("#").strip() for i, line in enumerate(lines)
                    if i not in skip and re.match(r"^#{2,5} ", line)]
        steps = [h for h in headings if re.match(r"(?:LAB|실습)\s*\d", h, re.I)]
        if not steps:
            steps = [h for h in headings if re.match(r"(?:\d+\.\s*LAB\b|V\d+)", h)
                     or re.search(r" \{ *#\d+-lab *\}$", h)]
        for heading in steps:
            label, anchor = step_target(heading)
            rows.append(f"- [{label}]({target}#{anchor})")
        key = src.stem.split("-")[0].lower()
        back = rel_link(page, guide)
        shortcut = f"[과정별 실습 단계]({back}#steps)"
        if key in examples:
            shortcut = f"[로컬 예제와 예상 출력]({back}#local-{key}) · " + shortcut
        # 실습 링크 위치를 지정하지 않은 기존 강의는 제목 아래에 둔다.
        marker = next((i for i, line in enumerate(lines)
                       if i not in skip and line == "<!-- lab-links -->"), None)
        if marker is None:
            text = text[:first.end()] + "\n\n" + shortcut + text[first.end():]
        else:
            lines[marker] = shortcut
            text = "\n".join(lines)
        page.write_text(text, encoding="utf-8")
        label = re.sub(r"[\[\]`]", "", title)
        if len(rows) == 1 and re.match(r"\d+\.\s*LAB\b", steps[0]):
            sections += [f"- [{label}]({target}#{anchor})"]
        elif rows:
            sections += ['<details markdown="1">', f"<summary>{escape(label)}</summary>", "",
                         f"[강의 처음부터 읽기]({target})", "", *rows, "", "</details>", ""]
        else:
            sections += [f"- [{label}]({target})"]
    intro, nav, rest = body.split("\n\n", 2)
    requirements = ", ".join(f"`{name}`" for name in lab.get("requires", []))
    cost = lab.get("cost", {})
    setup = f"본 실습 준비 도구는 {requirements}입니다." if requirements else ""
    caution = {"cloud": "클라우드 자원을 만들면 비용이 발생할 수 있습니다.",
               "api": "유료 API를 호출하면 비용이 발생할 수 있습니다.",
               "gpu": "GPU가 필요합니다. 대여한 장비는 사용료를 확인하세요."}
    if cost.get("tier") in caution:
        setup += " " + caution[cost["tier"]]
    nav += " · [로컬 예제 바로가기](#examples)"
    guide.write_text("\n\n".join([intro, nav, setup.strip(), "\n".join(sections).strip(),
                                  '<a id="examples"></a>', rest]), encoding="utf-8")
    return guide


def write_labs_page(out_dir, category_titles, course_titles):
    today = datetime.date.today().isoformat()
    ci = load_ci()
    rows_by_cat, totals = {}, {"courses": 0, "verified": 0, "free": 0, "ci": 0}
    # 실습별 설명과 비용은 lab.yaml에 두고 같은 카테고리 안에서는 메뉴 순서를 따릅니다.
    rank = {f"{cat}/{name}": i for cat, names in course_titles.items()
            for i, name in enumerate(names, start=1)}
    paths = (pathlib.Path(course).as_posix() for course in courses())
    for c in sorted(paths, key=lambda path: (rank.get(path, 0), path)):
        lab = load_lab(c)
        if not lab or lab.get("lifecycle") == "retired":
            continue
        html = badges_for(c, lab, ci, today)
        guide = lesson_index(out_dir, c, lab)
        inject_badges(out_dir, c, html, guide)
        st = lab["status"]
        totals["courses"] += 1
        totals["verified"] += st["level"] in MEASURED_LEVELS
        totals["free"] += lab["cost"]["tier"] == "free"
        totals["ci"] += lab.get("ci") in ("smoke", "full")
        readme = course_readme(c)
        link = rel_link(out_dir / "labs.md", out_dir / readme.relative_to(ROOT)) if readme else ""
        name = f"[{lab['title']}]({link})" if link else lab["title"]
        if guide:
            name += f'<br>[세부 실습]({rel_link(out_dir / "labs.md", guide)})'
        setup = setup_guide(c)
        runtime = RUNTIME.get(lab["runtime"], lab["runtime"])
        if setup:
            target = rel_link(out_dir / "labs.md", out_dir / setup.relative_to(ROOT))
            runtime = f"[{runtime}]({target})"
        cost = COST[lab["cost"]["tier"]][0]
        if lab["cost"].get("estimate") and lab["cost"]["tier"] != "free":
            cost += f"<br><small>{lab['cost']['estimate']}</small>"
        dur = lab.get("duration", {})
        dur_text = " / ".join(f"{k} {v}" for k, v in (("준비", dur.get("setup")), ("강의당", dur.get("lesson"))) if v) or "—"
        plat = ", ".join(PLATFORM.get(p, p) for p in lab["platforms"])
        rows_by_cat.setdefault(c.split("/")[0], []).append(
            f"| {name} | {runtime} | {plat} | {cost} | {dur_text} | {' '.join(html[3:])} | {html[0]} |")
    lines = ["# 실습 환경과 비용", "",
             "[전체 학습 지도](STUDY_GUIDE.md) · [실습 준비](foundations/preparation.md) · "
             "[Compose 파일 찾기](foundations/preparation.md#제품별-compose-파일)", "",
             "**세부 실습**에서 강의별 실행 단계와 로컬 예제를 볼 수 있습니다. **실행 환경**은 설치 안내로 연결됩니다. "
             "무료로 시작해도 선택한 클라우드 실습에는 요금이 생길 수 있습니다. "
             "소요 시간은 실습 기준이며, 글을 읽고 문제를 푸는 시간은 별도입니다.", "",
             "[학습자료 목록](foundations/catalog.md#labs)에서 검증 상태, 근거 문서와 강의별 예외를 검색할 수 있습니다.", "",
             "[전체 학습 지도](STUDY_GUIDE.md)는 배우는 경로를 세고, 이 표는 준비할 실습 환경을 셉니다. "
             "OpenBao와 Vault는 실습 하나를 공유하고, 두 GPT-2 확장 과정은 상위 과정에 포함됩니다. "
             "인프라 자동화와 관리형 클라우드의 공통 실습은 각각 한 줄로 표시합니다.", "",
             f"실습 {totals['courses']}개 · 실측 검증 {totals['verified']}개 · 무료 {totals['free']}개 · CI 자동 실행 {totals['ci']}개. "
             "각 코스의 `labs/lab.yaml`에서 자동으로 만든 표입니다. 배지 뜻과 운영 방침은 "
             "[LAB 표준](foundations/lab-standard.md)과 [LAB 운영 방침](foundations/lab-operations.md)에 있습니다.", ""]
    order = [d for _, d in category_titles] + sorted(set(rows_by_cat) - {d for _, d in category_titles})
    titles = {d: t for t, d in category_titles}
    for cat in order:
        if cat not in rows_by_cat:
            continue
        lines += [f"## {titles.get(cat, cat)}", "",
                  "| 코스 | 실행 환경 | 플랫폼 | 비용 | 소요 | 검증 | 상태 |",
                  "| --- | --- | --- | --- | --- | --- | --- |", *rows_by_cat[cat], ""]
    (out_dir / "labs.md").write_text("\n".join(lines), encoding="utf-8")
    return totals
