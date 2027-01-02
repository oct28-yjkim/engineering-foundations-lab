"""MkDocs 화면에 공통 글 서식을 적용한다. 원본과 실습 블록, 절 주소는 유지한다."""
from html import unescape
import json
from pathlib import Path, PurePosixPath
import re


# Markdown이 링크와 제목 주소를 생성한 뒤, 정해진 형태의 본문만 정돈한다.
SECTION_NAMES = {
    "1. 쉬운 말로 먼저": "1. 개념과 용어",
    "1. 쉬운 말 표": "1. 개념과 용어",
    "2. 구조": "2. 구성 요소와 구조",
    "4. 기능 한눈에": "4. 주요 기능과 사용법",
    "3. LAB": "3. 직접 실습하기",
    "4. LAB": "4. 직접 실습하기",
    "5. LAB": "5. 직접 실습하기",
    "5. LAB (복사해 실행)": "5. 직접 실습하기",
}
LAB = re.compile(r'^<h2 [^>]*>(?:\d+\. (?:LAB\b|훈련|실습하기)|V\d+)[^\n]*</h2>', re.M)
LINK = re.compile(r'<a href="[^"]+"[^>]*>.*?</a>')
LINK_ROWS = re.compile(
    r'^<(blockquote|details|ul|ol|pre|table|div)\b[^>]*>.*?</\1>'
    r'|^<p>((?:← )?<a href="[^"\n]+"[^\n]*)</p>$', re.S | re.M)
GOALS = re.compile(
    r'<p>이 (?:강의를|강연을) 마치면(?::| 다음(?: 두 가지를|을) 할 수 있습니다\.)?</p>\s*'
    r'(<ul>\s*(?:<li>[^\n]*</li>\s*)+</ul>)')
TERMS = re.compile(
    r'(<h2 id="1-쉬운-말[^"]*">[^\n]*</h2>)\s*'
    r'(<table>\s*<thead>\s*<tr>\s*<th>용어</th>\s*'
    r'(?:<th>비유</th>\s*<th>실제 뜻</th>|<th>쉬운 말</th>)\s*'
    r'</tr>\s*</thead>\s*<tbody>(.*?)</tbody>\s*</table>)', re.S)
DIRECTORIES = {"STUDY_GUIDE.md", "foundations/catalog.md", "labs.md"}
# 1536 × 1024 원화의 지명 중심과 폭, 작은 화면용 번호 중심. 인쇄된 번호 순서로 관리한다.
MAP_PLACES = json.loads(Path(__file__).with_name("site").joinpath("study-map.json").read_text(encoding="utf-8"))
MODULES = {"advanced", "labs", "basics", "extensions", "service-map", "posts"}
OUTLINE_NUMBER = re.compile(r'^(<h[1-6] id="[^"]+">)\d{1,2}(?:[.-]\d{1,2})*\. +', re.M)
UNIT_NUMBER = re.compile(
    r'^(<h[12] id="[^"]+">)(심화 |RAG |AWS |GCP |Azure )?'
    r'(?:[CEI]-\d{2}|(?:OS|SU|NT|S|K|M|F|X)\d{2}(?:–[A-Z]*\d{2})?|\d{2}(?=\. | — ))'
    r'[.:]? +(?:[·—] +)?', re.M)


def unnumber_headings(html, path):
    """본문 제목의 순서 표시만 뺀다. 목차, 절 주소, 그림과 LAB 식별자는 유지한다."""
    # '3.1 제목'은 '3. 제목' 아래에 쓰는 소제목이다. 독립된 버전 표기는 남긴다.
    parents = set(re.findall(r'^<h2 id="[^"]+">(\d{1,2})\. ', html, re.M))
    if parents:
        html = re.sub(r'^(<h3 id="[^"]+">)(\d{1,2})\.\d{1,2} +',
                      lambda m: m[1] if m[2] in parents else m[0], html, flags=re.M)
    # '01 제목'처럼 구분 기호가 없는 형식은 용어 사전과 서비스 안내에만 쓰인다.
    if path.name == "glossary.md" or path.parent.name == "service-map":
        html = re.sub(r'^(<h[12] id="[^"]+">)\d{2} +', r'\1', html, flags=re.M)
    if path.parent.name in {"lessons", "advanced", "basics", "extensions"} or path.name == "glossary.md":
        # 일반 강의의 E-01, 심화 과정의 M01–M02 등.
        html = UNIT_NUMBER.sub(r'\1\2', html)
    return OUTLINE_NUMBER.sub(r'\1', html)


def map_location(path):
    """학습 분야와 별개인 공통 문서는 전체 지도로 연결한다."""
    category = path.parts[0]
    if category not in MAP_PLACES or (category == "foundations" and (
            len(path.parts) < 3 or path.parts[1] not in {"operating-systems", "posix-linux", "numa", "acceleration"})):
        return None
    x, y = MAP_PLACES[category][:2]
    return dict(x=round(x / 1536 * 100, 2), y=round(y / 1024 * 100, 2),
                key=path.parent.as_posix())


def context(page, files, path, number):
    """주제와 과정명은 탐색 메뉴에서 읽고 강의가 지정한 이름은 존중한다."""
    meta = page.meta
    meta.setdefault("template", "reading.html")
    meta["reading_wide"] = path.as_posix() in DIRECTORIES
    if path.as_posix() == "STUDY_GUIDE.md":
        meta["map_places"] = list(MAP_PLACES.items())
    elif location := map_location(path):
        meta["map_location"] = location
    if meta["reading_wide"] or page.is_homepage:
        return
    parents = [item.title for item in reversed(list(page.ancestors))]
    group = path.parent
    if group.name in MODULES or group.name == "lessons":
        group = group.parent
        parents = parents[:-1]
    if parents:
        meta.setdefault("series", " · ".join(parents))
    if not group.parts or not parents:
        return
    course = parents[-1]
    if number:
        meta.setdefault("lesson", f"{course} {number}강")
    indexes = [group / "learning-path.md", group / "README.md"]
    if number:
        indexes.append(group.parent / "README.md")
    for index in indexes:
        target = files.get_file_from_path(index.as_posix())
        if target and target.src_uri != page.file.src_uri:
            meta["course_url"] = target.url
            meta.setdefault("lesson", course)
            break


def introduction(html, *, lesson):
    """실습 링크는 실습 시작점으로, 중복된 길 안내와 출처는 글 끝으로 보낸다."""
    head, sep, rest = html.partition("</h1>")
    if not sep:
        return html
    intro, tag, body = rest.partition("<h2 ")
    resources, navigation, lab = [], [], []

    def collect(match):
        row = match[0]
        label = match[2]
        if not label or not LINK.search(label):
            return row
        plain = LINK.sub("", label).strip(" ·←→")
        if "과정별 실습 단계</a>" in label and not plain:
            lab.append(row)
        elif not plain or (lesson and (">용어 사전</a>" in label or "먼저 볼 강의:" in label)):
            if any(t in label for t in ("학습 순서", "이전", "다음", "←", "→", "코스", "과정 안내")):
                navigation.append(row)
            else:
                resources.append(row)
        else:
            return row
        return ""

    # 서두의 독립적인 한 줄 링크만 이동한다. 인용문, 목록, 경고, 명령은 건드리지 않는다.
    if lesson:
        intro = intro.replace("<p><strong>한 줄 요약:</strong> ", "<p>", 1)
        intro = GOALS.sub(r'<details class="reading-goals"><summary>이 강의의 학습 목표</summary>\1</details>', intro, count=1)
    intro = LINK_ROWS.sub(collect, intro)
    content = intro.strip() + "\n" + tag + body
    if lab:
        section = LAB.search(content) or re.search(r"^<h2 [^\n]+</h2>", content, re.M)
        if section:
            content = content[:section.end()] + "\n" + "\n".join(lab) + content[section.end():]
        else:
            resources = lab + resources
    rows = list(dict.fromkeys(row for row in resources + navigation if row not in content))
    if rows:
        links = '<div class="reading-links">\n' + "\n".join(rows) + '\n</div>'
        before, rule, after = content.rpartition("<hr />")
        if rule and after.strip() in navigation:
            content = before + links + "\n" + rule + after
        else:
            content += "\n" + links
    return head + sep + "\n" + content


def key_terms(html):
    """서두에 등장한 용어부터 실제 뜻을 보여 주고 원래 표는 그대로 펼쳐 볼 수 있게 한다."""
    match = TERMS.search(html)
    if not match:
        return html
    heading, table, body = match.groups()
    if " id=" in table:
        return html
    terms = []
    lead = html[:match.start()].partition('<details class="reading-goals">')[0]
    intro = unescape(re.sub(r"<[^>]+>", "", lead)).casefold()
    for row in re.findall(r"<tr>(.*?)</tr>", body, re.S):
        cells = re.findall(r"<td>(.*?)</td>", row, re.S)
        if len(cells) not in (2, 3):
            return html
        term, meaning = cells[0], cells[-1]
        label = unescape(re.sub(r"<[^>]+>", "", term)).split("(")[0].strip()
        pos = intro.find(label.casefold()) if label else -1
        terms.append((pos if pos >= 0 else len(intro), term, meaning))
    if len(terms) < 4:
        return html
    terms.sort(key=lambda item: item[0])
    items = "".join(f"<dt>{term}</dt><dd>{meaning}</dd>" for _, term, meaning in terms[:3])
    summary = f"용어 {len(terms)}개 전체 보기"
    group = (f'{heading}\n<dl class="reading-terms">{items}</dl>\n'
             f'<details class="reading-glossary"><summary>{summary}</summary>{table}</details>')
    return html[:match.start()] + group + html[match.end():]


DIAGRAM = re.compile(r'(<pre class="mermaid"><code>)(.*?)(</code></pre>)', re.S)


def readable_diagram(match):
    """SVG를 원래 크기로 그린 뒤 화면에 맞춘다. 개별 설정이 있는 그림은 존중한다."""
    opening, source, closing = match.groups()
    if source.lstrip().startswith(("%%{", "---")):
        return match[0]
    kind = next(iter(source.split(maxsplit=1)), "")
    settings = {
        "flowchart": '"flowchart":{"useMaxWidth":false}',
        "sequenceDiagram": '"sequence":{"useMaxWidth":false,"mirrorActors":false,"height":44,"width":104,"actorMargin":30,"diagramMarginX":10}',
        "stateDiagram-v2": '"state":{"useMaxWidth":false}',
    }
    if kind not in settings:
        return match[0]
    directive = "%%{init: {" + settings[kind] + "}}%%\n"
    return ('<div class="reading-figure">' + opening + directive + source
            + closing + '</div>')


def format_story(html):
    """Keep the print and GitHub text intact and mark English paragraphs for screen readers."""
    head, sep, rest = html.partition("<!-- reading:start -->")
    if not sep:
        return html
    story, _, tail = rest.partition("<!-- reading:end -->")
    story = story.replace('<p><a id="read"></a></p>', '<section class="study-story" id="read">')
    for anchor in ("practice", "exercise"):
        story = story.replace(f'<p><a id="{anchor}"></a></p>', f'<div class="study-task" id="{anchor}">')
    def language(match):
        if re.search(r"[가-힣]", match[1]):
            return match[0]
        return '<p lang="en">' + match[1] + '</p>'
    story = re.sub(r"<p>(.*?)</p>", language, story, flags=re.S)
    for label in ("해설 / Reading", "선택 과제 / Optional exercise"):
        story = story.replace("<p><strong>" + label, '<p class="study-label"><strong>' + label)
    return head + story + "</div></section>" + tail


def on_page_content(html, *, page, config, files):
    path = PurePosixPath(page.file.src_uri)
    number = re.match(r"\d+", path.stem) if path.parent.name == "lessons" else None
    context(page, files, path, number[0] if number else None)
    if number:
        html = introduction(html, lesson=True)
        html = key_terms(html)
        # 원문에서 생성된 주소는 그대로 두고 본문과 목차의 표시 이름만 함께 바꾼다.
        for top in page.toc:
            for section in top.children:
                if section.title in SECTION_NAMES:
                    new = SECTION_NAMES[section.title]
                    start = f'<h2 id="{section.id}">'
                    html = html.replace(start + section.title + "<a ", start + new + "<a ", 1)
                    section.title = new
        html = re.sub(r'^(<h1 [^>]+>)(?:AWS |GCP |Azure )?\d+\. ', r"\1", html, count=1)
        html = re.sub(r'^(<h1 [^>]+>[^\n<]*) 딥다이브(?= — |<a )', r"\1", html, count=1)
    elif (path.name == "learning-path.md"
          or (path.parent.name in MODULES and path.stem[0].isdigit())
          or "과정별 실습 단계</a>" in html):
        html = introduction(html, lesson=False)
    return DIAGRAM.sub(readable_diagram, unnumber_headings(format_story(html), path))
