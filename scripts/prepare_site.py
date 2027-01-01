#!/usr/bin/env python3
"""GitHub Pages 사이트 빌드용 원본 디렉터리(.site-src/)를 준비합니다.

MkDocs는 저장소 루트를 docs_dir로 직접 쓸 수 없으므로(mkdocs.yml이 docs_dir 안에 있으면 안 됨),
문서와 링크 대상 파일(SQL·YAML·스크립트 등)을 .site-src/로 복사한 뒤 사이드바 순서를 정하는
.pages 파일(mkdocs-awesome-pages-plugin)을 생성합니다. 저장소 원본 파일은 수정하지 않습니다.

사용법: python3 scripts/prepare_site.py && mkdocs build --strict
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, ".site-src")

# 사이트 원본에서 제외할 경로(저장소 루트 기준 첫 구성 요소)와 이름
SKIP_TOP = {".git", ".github", ".site-src", "site", ".venv", "venv", "lab-workspaces", ".lab-status",
            "overrides", "knowledge", "dist"}
SKIP_NAMES = {"__pycache__", ".terraform", ".terragrunt-cache", ".DS_Store", "mkdocs.yml"}

# 코스 디렉터리 안에서 앞쪽에 둘 항목. 나머지는 이름순.
# 카테고리 안에서는 학습 지도의 과정 순서를 따릅니다.
# 코스 안에서는 오늘 읽을 순서와 실습을 장기 계획보다 먼저 보여 줍니다.
PRIORITY = [
    "README.md", "systems-foundations.md", "experiment-method.md", "lab-contract.md",
    "ai-overview.md", "roadmap.md", "shared", "common", "learning-path.md",
    "environment-choice.md", "environment.md",
    # 서비스 네트워킹: 공통 기초 → 제품 순서 → 확장 → 마무리
    "basics", "envoy", "cilium-gateway", "istio", "extensions",
    "lessons", "labs", "glossary.md", "curriculum.md", "assessment.md", "operations.md",
    "source-reading.md", "project", "reference", "advanced",
]

# 기술 분야와 같은 깊이에 있지만 전체 학습 지도에서 연결하는 자료입니다.
GUIDE_FOLDERS = {"operations", "capstones"}

# 학습 지도에 없는 공통 폴더만 경로별로 이름을 지정합니다.
DIR_TITLES = {
    "job-interview/coding-test/leetcode-top-100": "LeetCode Top 100 Liked",
    "job-interview/coding-test/leetcode-top-100/01-hash": "해시",
    "job-interview/coding-test/leetcode-top-100/02-pointers": "두 포인터",
    "job-interview/coding-test/leetcode-top-100/03-window": "슬라이딩 윈도우",
    "job-interview/coding-test/leetcode-top-100/04-subarray": "연속 구간",
    "job-interview/coding-test/leetcode-top-100/05-array": "배열",
    "job-interview/coding-test/leetcode-top-100/06-matrix": "행렬",
    "job-interview/coding-test/leetcode-top-100/07-list": "연결 리스트",
    "job-interview/coding-test/leetcode-top-100/08-tree": "이진 트리",
    "job-interview/coding-test/leetcode-top-100/09-graph": "그래프",
    "job-interview/coding-test/leetcode-top-100/10-backtracking": "백트래킹",
    "job-interview/coding-test/leetcode-top-100/11-binary-search": "이분 탐색",
    "job-interview/coding-test/leetcode-top-100/12-stack": "스택",
    "job-interview/coding-test/leetcode-top-100/13-heap": "힙",
    "job-interview/coding-test/leetcode-top-100/14-greedy": "그리디",
    "job-interview/coding-test/leetcode-top-100/15-dp": "동적 계획법",
    "job-interview/coding-test/leetcode-top-100/16-grid-dp": "다차원 동적 계획법",
    "job-interview/coding-test/leetcode-top-100/17-tricks": "자료구조와 수학",
    "job-interview/coding-test/cording-test": "12주 과정과 원본 자료",
    "capstones": "실전 프로젝트",
    "secrets-management/shared": "공통 강의",
    "databases/shared": "실습 환경",
    "provisioning/shared": "실습 환경·모듈",
    "managed-cloud/shared": "공통 강의",
    "managed-cloud/shared/service-map": "리소스 대응표",
    "service-network/basics": "공통 기초",
    "service-network/envoy/lessons": "딥다이브 강의",
    "service-network/cilium-gateway/lessons": "딥다이브 강의",
    "service-network/istio/lessons": "딥다이브 강의",
    "service-network/extensions": "프록시 확장",
    "service-network/project": "운영·평가·프로젝트",
    "service-network/reference": "참고 자료",
    "ai-models/shared": "논문 실험 준비",
    "ai-inference/common": "서빙 실습 준비",
}
NAME_TITLES = {
    "posts": "면접 연습",
    "benchmarks": "벤치마크",
    # 코스 안의 공통 폴더
    "lessons": "강의", "labs": "실습", "advanced": "심화", "shared": "공통",
    "common": "공통", "templates": "양식", "examples": "예제", "references": "참고 자료",
    "validation": "검증 기록", "gpt2": "GPT-2", "llm": "LLM 파이프라인",
}

# 전체 학습 지도의 소제목과 표를 메뉴에도 사용합니다.
CATEGORY_ROW = re.compile(r"^### \[([^\]]+)\]\(([\w.-]+)/(?:operating-systems/)?README\.md\)")
# 첫 열에서 코스 바로 아래의 문서만 읽습니다. vLLM/gpt2 등 확장 과정은
# 상위 코스의 이름과 순서를 결정하지 않습니다.
COURSE_ROW = re.compile(r"^\|\s*\[([^\]]+)\]\(([\w.-]+)/([\w.-]+)/[\w.-]+\.md\)")
PROJECT_ROW = re.compile(r"^\|\s*\[([^\]]+)\]\(([\w.-]+\.md)\)")
PAGE_TITLES = {
    "job-interview/coding-test/cording-test/templates/review.md": "오답 기록 양식",
    "ai-models/ai-overview.md": "AI 학습 지도",
    "ai-models/roadmap.md": "논문 학습 순서",
    "managed-cloud/learning-path.md": "업무별 학습 순서",
    "service-network/learning-path.md": "학습 순서",
    "service-network/environment.md": "실습 환경",
    "service-network/curriculum.md": "주차별 학습 계획",
}


def project_links():
    """실전 프로젝트 소개 표에 있는 짧은 제목과 순서를 메뉴에도 사용합니다."""
    with open(os.path.join(ROOT, "capstones", "README.md"), encoding="utf-8") as fh:
        return {m[2]: m[1] for line in fh if (m := PROJECT_ROW.match(line))}


def menu_label(title):
    # 콜론, 따옴표 등이 들어가도 YAML 문자열 하나로 읽히게 합니다.
    return json.dumps(title, ensure_ascii=False)


def copy_tree():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        if rel == ".":
            dirnames[:] = [d for d in dirnames if d not in SKIP_TOP and d not in SKIP_NAMES]
        elif rel == "scripts":
            dirnames[:] = [d for d in dirnames if d not in SKIP_NAMES and d != "knowledge"]
        else:
            dirnames[:] = [d for d in dirnames if d not in SKIP_NAMES]
        target = os.path.join(OUT, rel)
        os.makedirs(target, exist_ok=True)
        for name in filenames:
            if name in SKIP_NAMES or name.endswith(".pyc"):
                continue
            shutil.copy2(os.path.join(dirpath, name), os.path.join(target, name))


def read_guide():
    cats, courses = [], {}
    with open(os.path.join(ROOT, "STUDY_GUIDE.md"), encoding="utf-8") as fh:
        for line in fh:
            m = CATEGORY_ROW.match(line)
            if m:
                name, folder = m.groups()
                if folder in courses:
                    sys.exit(f"중복된 카테고리: {folder}")
                cats.append((name, folder))
                courses[folder] = {}
            m = COURSE_ROW.match(line)
            if m:
                label, folder, course = m.groups()
                if not cats or folder != cats[-1][1]:
                    sys.exit(f"학습 지도에서 과정의 카테고리를 확인하세요: {line.strip()}")
                if course in courses[folder]:
                    sys.exit(f"중복된 과정: {folder}/{course}")
                courses[folder][course] = label
    return cats, courses


def navigation():
    cats, courses = read_guide()
    expected = {d for d in os.listdir(ROOT) if d not in SKIP_TOP and d not in GUIDE_FOLDERS
                and os.path.isfile(os.path.join(ROOT, d, "README.md"))}
    if expected != set(courses):
        sys.exit(f"학습 지도와 카테고리 폴더 불일치: {sorted(expected ^ set(courses))}")
    return cats, courses


def write_pages(directory, lines):
    with open(os.path.join(directory, ".pages"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def order_key(name):
    return (PRIORITY.index(name) if name in PRIORITY else len(PRIORITY), name)


def has_markdown(directory):
    return any(f.endswith(".md") for _, _, files in os.walk(directory) for f in files)


def write_order_files(cats, courses):
    # mkdocs.yml에 지정한 상단 메뉴 뒤에 과정별 목차를 붙입니다.
    root_nav = ["nav:", "  - ..."]
    root_nav += [f"  - {d}" for _, d in cats]
    root_nav.extend(["  - references.md", "  - learning-links.md"])
    write_pages(OUT, root_nav)
    titles = {d: t for t, d in cats}
    for category, labels in courses.items():
        titles.update({f"{category}/{course}": label for course, label in labels.items()})
    projects = project_links()
    pages = {**PAGE_TITLES, **{f"capstones/{k}": v for k, v in projects.items()}}
    for dirpath, dirnames, filenames in os.walk(OUT):
        if dirpath == OUT:
            continue
        rel = os.path.relpath(dirpath, OUT).replace(os.sep, "/")
        dirs = [d for d in dirnames if has_markdown(os.path.join(dirpath, d))]
        entries = sorted(dirs + [f for f in filenames if f.endswith(".md")], key=order_key)
        if rel == "foundations":
            # 같은 폴더의 공통 문서는 mkdocs.yml에서 별도로 구성합니다.
            entries = ["operating-systems", *courses[rel], "..."]
        elif rel == "capstones":
            aliases = {"multi-cluster-gitops.md", "enterprise-ai-gateway.md"}
            if set(entries) != {"README.md", *projects, *aliases}:
                sys.exit("실전 프로젝트 목록과 capstones 폴더의 문서를 확인하세요.")
            entries = ["README.md", *projects]
        elif rel in courses:
            # 공통 준비와 기초는 맨 앞, 벤치마크·참고 자료 등은 과정 뒤에 둡니다.
            before = ["README.md", "ai-overview.md", "roadmap.md", "learning-path.md",
                      "curriculum.md", "environment.md", "basics", "shared", "common"]
            first = before + list(courses[rel])
            entries.sort(key=lambda e: first.index(e) if e in first else len(first))
        if not entries:
            continue
        lines = []
        if rel in {"job-interview/coding-test/cording-test/notes",
                   "job-interview/coding-test/cording-test/solutions"}:
            lines.append("hide: true")
            stub = Path(dirpath) / "README.md"
            stub.write_text("---\nsearch:\n  exclude: true\n---\n\n" + stub.read_text(encoding="utf-8"),
                            encoding="utf-8")
        if rel == "foundations/operating-systems":
            # 소개 페이지를 상위 메뉴에 연결해 운영체제가 두 번 표시되지 않게 합니다.
            lines.append("collapse: true")
        title = titles.get(rel) or DIR_TITLES.get(rel) or NAME_TITLES.get(os.path.basename(rel))
        if title:
            lines.append(f"title: {menu_label(title)}")
        lines.append("nav:")
        for entry in entries:
            label = pages.get(f"{rel}/{entry}")
            lines.append(f"  - {menu_label(label)}: {entry}" if label else f"  - {entry}")
        write_pages(dirpath, lines)


def add_solution_previews(root):
    """원본 파일을 복제해서 관리하지 않고, 배포용 목차에만 코드 보기를 붙인다."""
    folder = root / "job-interview" / "coding-test"
    page = folder / "archive.md"

    def preview(match):
        path = folder / match[1]
        language = {".go": "go", ".py": "python"}[path.suffix]
        code = path.read_text(encoding="utf-8").rstrip()
        return (f'<details markdown="1">\n<summary>원본 코드 보기</summary>\n\n'
                f'{match[0]}\n\n```{language}\n{code}\n```\n\n</details>')

    body = page.read_text(encoding="utf-8")
    body = re.sub(r"^\[원본 파일\]\((cording-test/[\w/-]+\.(?:go|py))\)$", preview, body, flags=re.M)
    page.write_text(body, encoding="utf-8")


def live_exercise(solution, helpers, tests):
    """Keep public signatures, imports and class structure for practice."""
    import ast

    class Exercise(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            node.body = [ast.Pass()]
            return node

    start = ast.unparse(Exercise().visit(ast.parse(solution)))
    return json.dumps(dict(start=start + "\n", solution=solution.strip() + "\n",
                           setup=helpers, tests=tests.strip()),
                      ensure_ascii=False).replace("<", "\\u003c")


def live_frame(url):
    return ('<iframe title="Python 라이브 에디터" loading="lazy" '
            'sandbox="allow-scripts" style="width:100%;height:555px;border:0;border-radius:10px" '
            f'src="{url}"></iframe>')


def add_leetcode_previews(root):
    """각 문제의 실행 파일에서 제출 코드와 로컬 테스트를 분리해 게재합니다."""
    folder = root / "job-interview/coding-test/leetcode-top-100"
    template = (Path(ROOT) / "scripts/site/python-editor.txt").read_text(encoding="utf-8")
    target = folder.parent / "live"
    target.mkdir(exist_ok=True)
    for page in folder.glob("*/*.md"):
        source = page.with_suffix(".py").read_text(encoding="utf-8")
        setup, code = source.split("# 제출 코드\n")
        solution, tests = code.split("# 로컬 검증\n")
        helpers = setup.partition("\n")[2].strip()
        body = page.read_text(encoding="utf-8")
        payload = live_exercise(solution, helpers, tests)
        filename = page.stem + ".html"
        (target / filename).write_text(template.replace("/*EXERCISE*/null", payload), encoding="utf-8")
        # MkDocs serves each article at a directory URL one level below its source.
        frame = live_frame("../../../live/" + filename)
        lab = ("## 직접 풀어보기\n\n"
               "함수의 `pass`를 바꾸고 테스트를 실행하세요. 풀이 예시를 열어 비교할 수도 있습니다. "
               "브라우저에서 실행하며 새로고침하면 작성 내용이 사라집니다.\n\n"
               + frame + "\n\n")
        anchor = "## 풀어볼 문제"
        section = body.find("\n## ", body.find(anchor) + len(anchor)) if anchor in body else -1
        if section < 0:
            section = body.index("<!-- lc:solution -->")
        body = body[:section] + "\n" + lab + body[section:]
        check = "### 테스트로 확인하기\n\n"
        if helpers:
            check += ('<details markdown="1">\n<summary>로컬 노드 정의 보기</summary>\n\n'
                      f'```python\n{helpers}\n```\n\n</details>\n\n')
        check += f"```python\n{tests.strip()}\n```"
        body = body.replace("<!-- lc:solution -->", f"```python\n{solution.rstrip()}\n```")
        page.write_text(body.replace("<!-- lc:checks -->", check), encoding="utf-8")


def add_intro_editor(root):
    intro = root / "job-interview/coding-test/posts/01-two-sum.md"
    article = intro.read_text(encoding="utf-8")
    article = article.replace("## 답변 예시 / Sample answer",
                              "## 직접 풀어보기 / Try it\n\n"
                              + live_frame("../../live/001-two-sum.html")
                              + "\n\n## 답변 예시 / Sample answer")
    intro.write_text(article, encoding="utf-8")


def write_bookstore_assets(out):
    """Embed real CLI outcomes in a static script. No Python runtime on Pages."""
    examples = subprocess.check_output(
        [sys.executable, "-B", os.path.join(ROOT, "capstones", "flow.py"), "examples"],
        encoding="utf-8",
    )
    template = Path(ROOT) / "scripts" / "site"
    source = (template / "bookstore-flow.js").read_text(encoding="utf-8")
    (out / "assets" / "bookstore-flow.js").write_text(
        source.replace("/*RESULTS*/[]", examples.strip()), encoding="utf-8")
    shutil.copy2(template / "bookstore-flow.css", out / "assets" / "bookstore-flow.css")


def main():
    copy_tree()
    cats, courses = navigation()
    if not cats:
        sys.exit("STUDY_GUIDE.md에서 카테고리 제목을 찾지 못했습니다.")
    write_order_files(cats, courses)
    out = Path(OUT)
    add_solution_previews(out)
    add_leetcode_previews(out)
    add_intro_editor(out)
    from lab.site import write_labs_page  # PyYAML 필요(mkdocs와 함께 설치됨)
    totals = write_labs_page(out, cats, courses)
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    write_bookstore_assets(out)
    shutil.copy2(os.path.join(ROOT, "scripts", "site", "labs.css"), os.path.join(OUT, "assets", "labs.css"))
    from lab.catalog import write_catalog
    from knowledge.build import publish
    catalog = write_catalog(out, cats)
    publish(out, catalog)
    print(f"{OUT} 준비 완료: 카테고리 {len(cats)}개, LAB {totals['courses']}개")


if __name__ == "__main__":
    main()
