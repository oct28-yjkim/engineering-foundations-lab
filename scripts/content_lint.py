#!/usr/bin/env python3
"""콘텐츠 표준 검사 — 강의 5요소, mermaid 그림 규칙, 쓰지 않을 용어.

사용(저장소 루트):
  python3 scripts/content_lint.py                 # 세 검사 모두, 경고만 출력(exit 0)
  python3 scripts/content_lint.py --elements      # 강의 5요소 헤딩·그림 캡션
  python3 scripts/content_lint.py --diagrams      # mermaid 규칙, ASCII 그림 후보
  python3 scripts/content_lint.py --terms         # 용어 표준의 "쓰지 않을 표기"
  python3 scripts/content_lint.py --summary       # 코스별 5요소 충족 표(Markdown)
  python3 scripts/content_lint.py streaming/kafka # 경로를 주면 그 아래만
  python3 scripts/content_lint.py --strict        # 경고가 있으면 exit 1
규격: foundations/lesson-standard.md, foundations/diagram-standard.md, foundations/terminology.md
"""
import argparse
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".github", "scripts", "site", "node_modules"}

# foundations/terminology.md 2절 표와 같이 고칩니다: (정규식, 통일안)
TERMS = [
    (r"레플리카(?!셋)", "복제본"),
    (r"[레리]플리케이션", "복제"),
    (r"복사본", "사본"),
    (r"스냅숏", "스냅샷"),
    (r"커미트", "커밋"),
    (r"(?<!와이드 )[컬칼]럼", "열"),
    (r"색인(?! ?작업)", "인덱스"),
    (r"(?<![품본성물체기자])질의(?! ?응답)", "쿼리"),
    (r"프로듀서", "생산자"),
    (r"컨슈머", "소비자"),
    (r"리밸런(?:스|싱)", "재조정"),
    (r"제어 ?평면", "컨트롤 플레인"),
    (r"데이터 평면", "데이터 플레인"),
    (r"콘텍스트", "컨텍스트"),
    (r"리포지터리|레포(?![트팅])", "리포지토리"),
    (r"로드밸런서|부하 ?분산기", "로드 밸런서"),
    (r"레이턴시", "지연 시간"),
    (r"[스쓰]루풋", "처리량"),
    (r"파인 ?튜닝", "미세 조정"),
    (r"(?<![A-Za-z`])Pods?(?![A-Za-z`])(?! ?(Identity|Security|Disruption|Readiness))", "파드"),
    (r"메세지", "메시지"),
    (r"디렉토리", "디렉터리"),
    (r"쉘(?![로])", "셸"),
    (r"쓰레드", "스레드"),
    (r"워크플로우", "워크플로"),
    (r"아키텍쳐", "아키텍처"),
    (r"메소드", "메서드"),
    (r"엑세스", "액세스"),
    (r"캐쉬", "캐시"),
    (r"탬플릿", "템플릿"),
]
TERM_RES = [(re.compile(p), s) for p, s in TERMS]


def section(title, anchor):
    """제목을 바꿔도 기존 절 주소를 명시한 H2는 같은 학습 요소로 인식한다."""
    return re.compile(r"^## (?:" + title + r"|.+ \{ *#" + anchor + r" *\}$)", re.M)


ELEMENTS = [
    ("개념", section(r"1\. (쉬운 말|.*에서의 이름)", r"1-쉬운-말로-먼저")),
    ("구조", section(r"2\. 구조", r"2-구조(?:-[\w-]+)?")),
    ("흐름", section(r"3\. .*흐름", r"3-동작-흐름(?:-[\w-]+)?")),
    ("제약", section(r"\d+\. 제약", r"\d+-제약사항과-주의점")),
    ("LAB", section(r"\d+\. LAB", r"\d+-lab")),
]
CAPTION = re.compile(r"^\*\*그림 [0-9A-Za-z]+-[0-9]+[a-z]?\. (물리 구조|논리 구조|동작 흐름|상태 변화): .+\*\*\s*$")
NOT_APPLICABLE = re.compile(r"(물리|논리) 구조: 해당 없음")
FENCE = re.compile(r"^(```+|~~~+)\s*([\w+-]*)")
ARROW = re.compile(r"(-->|->|→|←|<-|▶|▼|↓|↑)")
OUTPUT_HINT = re.compile(r"출력|expect|결과|실행하면|나옵니다|보입니다|로그")


def md_files(paths):
    roots = [ROOT / p for p in paths] if paths else [ROOT]
    for root in roots:
        files = [root] if root.is_file() else sorted(root.rglob("*.md"))
        for f in files:
            if not SKIP_DIRS.intersection(f.relative_to(ROOT).parts):
                yield f


def blocks(lines):
    """(언어, 시작 줄 번호(0부터), 본문 줄 목록)을 돌려줍니다."""
    out, fence, lang, start, buf = [], None, "", 0, []
    for i, line in enumerate(lines):
        m = FENCE.match(line)
        if fence is None and m:
            fence, lang, start, buf = m.group(1)[:3], m.group(2), i, []
        elif fence is not None and line.startswith(fence):
            out.append((lang, start, buf))
            fence = None
        elif fence is not None:
            buf.append(line)
    return out


def prose_lines(lines):
    """코드 블록·인라인 코드·링크 주소·HTML 주석을 지운 줄(줄 번호 유지)."""
    out, in_code = [], False
    for line in lines:
        if FENCE.match(line):
            in_code = not in_code
            out.append("")
            continue
        if in_code:
            out.append("")
            continue
        line = re.sub(r"`[^`]*`", "", line)
        line = re.sub(r"\]\([^)]*\)", "]", line)
        line = re.sub(r"<!--.*?-->|<[^>]+>", "", line)
        line = re.sub(r"https?://\S+", "", line)
        out.append(line)
    return out


def check_terms(rel, lines, warn):
    for n, line in enumerate(prose_lines(lines), 1):
        for rx, sug in TERM_RES:
            for m in rx.finditer(line):
                warn(rel, n, "terms", f"'{m.group(0)}' → '{sug}'")


def prev_text(lines, start):
    i = start - 1
    while i >= 0 and not lines[i].strip():
        i -= 1
    return lines[i] if i >= 0 else ""


def check_diagrams(rel, lines, warn):
    for lang, start, body in blocks(lines):
        if lang == "mermaid":
            first = next((b.strip() for b in body if b.strip() and not b.strip().startswith("%%")), "")
            kind = first.split()[0] if first else ""
            if kind == "graph":
                warn(rel, start + 1, "diagrams", "graph 대신 flowchart")
            if kind == "flowchart":
                parts = first.split()
                if len(parts) < 2:
                    warn(rel, start + 1, "diagrams", "flowchart 방향(TB/LR) 없음")
                elif parts[1] == "TD":
                    warn(rel, start + 1, "diagrams", "TD 대신 TB")
                for j, b in enumerate(body):
                    if re.search(r"\b[A-Za-z_][\w-]*\[(?![\"(\[])[^\]]", b):
                        warn(rel, start + 2 + j, "diagrams", "라벨에 큰따옴표 없음")
            if not CAPTION.match(prev_text(lines, start).strip()):
                warn(rel, start + 1, "diagrams", "그림 위 캡션(**그림 N-M. 유형: 범위**) 없음")
        elif lang in ("text", ""):
            if sum(1 for b in body if ARROW.search(b)) >= 2 and not re.search(r"^\s*\d+\. │", "\n".join(body), re.M):
                ctx = "\n".join(lines[max(0, start - 4):start])
                if not OUTPUT_HINT.search(ctx):
                    warn(rel, start + 1, "diagrams", "ASCII 그림 후보(그림이면 mermaid로)")


def lesson_status(text):
    st = {name: bool(rx.search(text)) for name, rx in ELEMENTS}
    caps = [m.group(1) for m in (CAPTION.match(l.strip()) for l in text.splitlines()) if m]
    na = set(NOT_APPLICABLE.findall(text))
    st["물리 그림"] = "물리 구조" in caps or "물리" in na
    st["논리 그림"] = "논리 구조" in caps or "논리" in na
    if "동작 흐름" not in caps and "상태 변화" not in caps and not re.search(r"^\s*(sequenceDiagram|stateDiagram)", text, re.M):
        st["흐름"] = False
    return st


def is_lesson(f):
    return f.parent.name == "lessons" and re.match(r"\d", f.name)


def check_elements(rel, text, warn):
    for name, ok in lesson_status(text).items():
        if not ok:
            warn(rel, 1, "elements", f"{name} 없음")


def summary(files):
    courses = {}
    for f in files:
        if is_lesson(f):
            courses.setdefault(f.parent.parent.relative_to(ROOT).as_posix(), []).append(lesson_status(f.read_text(encoding="utf-8")))
    cols = [n for n, _ in ELEMENTS] + ["물리 그림", "논리 그림"]
    print("| 코스 | 강의 | " + " | ".join(cols) + " |")
    print("| --- | --- | " + " | ".join("---" for _ in cols) + " |")
    for c, rows in sorted(courses.items()):
        n = len(rows)
        cells = [f"{sum(r[k] for r in rows)}/{n}" for k in cols]
        print(f"| {c} | {n} | " + " | ".join(cells) + " |")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--elements", action="store_true")
    ap.add_argument("--diagrams", action="store_true")
    ap.add_argument("--terms", action="store_true")
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)
    files = list(md_files(a.paths))
    if a.summary:
        summary(files)
        return 0
    run_all = not (a.elements or a.diagrams or a.terms)
    found = []

    def warn(rel, line, kind, msg):
        found.append((rel, line, kind, msg))

    for f in files:
        rel = f.relative_to(ROOT).as_posix()
        text = f.read_text(encoding="utf-8")
        lines = text.splitlines()
        if (run_all or a.terms) and rel != "foundations/terminology.md":
            check_terms(rel, lines, warn)
        if run_all or a.diagrams:
            check_diagrams(rel, lines, warn)
        if (run_all or a.elements) and is_lesson(f):
            check_elements(rel, text, warn)
    for rel, line, kind, msg in found:
        print(f"{rel}:{line}: [{kind}] {msg}")
    counts = {}
    for _, _, kind, _ in found:
        counts[kind] = counts.get(kind, 0) + 1
    print(f"경고 {len(found)}개 " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())), file=sys.stderr)
    return 1 if a.strict and found else 0


if __name__ == "__main__":
    sys.exit(main())
