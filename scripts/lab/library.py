"""Publish existing readings, exercises and reference links without creating extra pages."""
from html import escape
import posixpath
import re

import yaml

from .common import ROOT

LEVELS = ["", "입문 / Intro", "기초 / Basic", "응용 / Applied", "심화 / Advanced"]


def article(source):
    """The two short bilingual sections in the original Markdown are the source of truth."""
    md = (ROOT / source).read_text(encoding="utf-8")
    opening = "<!-- reading:start -->"
    closing = "<!-- reading:end -->"
    if md.count(opening) != 1 or md.count(closing) != 1:
        raise ValueError(f"Expected one reading in {source}")
    blocks = [b.strip() for b in md.split(opening)[1].split(closing)[0].strip().split("\n\n")]
    # Bedrock already had a public #practice link to its eight labs.
    exercise = "exercise" if '<a id="exercise"></a>' in blocks else "practice"
    cut = blocks.index(f'<a id="{exercise}"></a>')
    if (blocks[0] != '<a id="read"></a>' or not blocks[1].startswith("## ")
            or not blocks[2].startswith("**") or cut < 8 or cut % 2 or len(blocks) != cut + 5):
        raise ValueError(f"Check the bilingual reading in {source}")

    def grade(value):
        return LEVELS.index(value.rsplit("**", 1)[1].strip())

    link = re.search(r"\[과제 자료 / Exercise material\]\(([^)]+)\)", blocks[-1])
    if not link:
        raise ValueError(f"Missing exercise in {source}")
    path, sep, anchor = link[1].partition("#")
    file = posixpath.normpath(posixpath.join(posixpath.dirname(source), path)) if path else source
    if not (ROOT / file).is_file():
        raise ValueError(f"Unknown exercise {file}")
    return dict(read=source + "#read", task=source + "#" + exercise, target=file + sep + anchor,
                headline=[blocks[1][3:], blocks[2].strip("*")], goal=blocks[cut+2:cut+4],
                reading=grade(blocks[3]), practice=grade(blocks[cut+1]))


def enrich(data):
    cfg = yaml.safe_load((ROOT / "scripts/site/library.yml").read_text(encoding="utf-8"))
    routes = {r["key"]: r for r in data["routes"]}
    if set(routes) != set(cfg["courses"]) or set(data["cats"]) != set(cfg["fields"]):
        raise ValueError("Update library.yml to match the study guide")
    for key, meta in cfg["courses"].items():
        routes[key].update(english=meta["english"], **article(meta["read"]))
    seen = set()
    for topic in cfg["topics"]:
        for key in topic["courses"]:
            if key not in routes or key in seen:
                raise ValueError(f"Unknown or repeated course {key}")
            seen.add(key)
    materials = cfg["materials"]
    known = {row["file"] for row in data["lessons"]}
    for lesson in data["lessons"]:
        lesson["difficulty"] = materials[lesson["file"]]
    extra = []
    for file, difficulty in materials.items():
        if difficulty not in range(1, 5) or not (ROOT / file).is_file():
            raise ValueError(f"Invalid material {file}")
        if file in known:
            continue
        key = max((k for k in routes if file.startswith(k + "/")), key=len, default="")
        text = (ROOT / file).read_text(encoding="utf-8")
        title = re.search(r"^# (.+)", text, re.M)[1]
        cat = file.split("/")[0]
        extra.append(dict(file=file, difficulty=difficulty, title=title, key=key,
                          course=routes[key]["title"] if key else "공통 / Shared", cat=cat))
    projects = [dict(file=f, title=ko, english=en, difficulty=level,
                     cat=f.split("/")[0]) for f, (ko, en, level) in cfg["projects"].items()]
    data.update(extra=extra, fields=cfg["fields"], topics=cfg["topics"], levels=LEVELS, projects=projects)
    return data


def annotate(out, data):
    """Add labels on the build copy only. Keep the original title, URLs and lab blocks intact."""
    routes = {r["key"]: r for r in data["routes"]}
    for item in data["lessons"] + data["extra"] + data["projects"]:
        file = item["file"]
        page = out / file
        body = page.read_text(encoding="utf-8")
        links = []
        route = routes.get(item.get("key"))
        if route:
            dest = posixpath.relpath(route["read"], posixpath.dirname(file))
            links.append(f"[해설 / Read]({dest})")
        catalog = posixpath.relpath("foundations/catalog.md", posixpath.dirname(file))
        links.append(f"[자료 찾기 / Browse]({catalog})")
        label = escape(LEVELS[item["difficulty"]])
        bar = f'<div class="study-meta" markdown="1">\n\n**{label}**　' + ' · '.join(links) + '\n\n</div>'
        h1 = re.search(r"^# .+$", body, flags=re.M)
        if not h1:
            raise ValueError(f"Missing title in {file}")
        page.write_text(body[:h1.end()] + "\n\n" + bar + "\n" + body[h1.end():], encoding="utf-8")
