"""lab.yaml 읽기, 코스 찾기, 강의 Markdown의 코드 블록·마커 해석."""
import pathlib
import re
import shlex

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
SKIP_TOP = {".git", ".github", ".site-src", "site", "lab-workspaces", "scripts", ".venv", "venv"}
RUN_LANGS = {"bash", "sh", "shell"}
EXPECT_LANGS = {"text", "console", "output", "plain", ""}
MARKER_WORDS = {"skip", "allow-fail", "expect-fail", "paid", "expect"}
MARKER_KEYS = {"reason", "tier", "match"}
MATCH_MODES = {"contains", "exact", "regex", "lines"}


class _Loader(yaml.SafeLoader):
    """날짜를 문자열 그대로 둡니다(스키마가 YYYY-MM-DD 문자열을 검사)."""


_Loader.yaml_implicit_resolvers = {
    k: [(tag, rx) for tag, rx in v if tag != "tag:yaml.org,2002:timestamp"]
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def load_yaml(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.load(fh, Loader=_Loader) or {}


def courses():
    """labs/ 디렉터리를 가진 <카테고리>/<코스> 경로 목록(저장소 기준 문자열)."""
    found = []
    for labs in sorted(ROOT.glob("*/*/labs")):
        if labs.is_dir() and labs.parts[len(ROOT.parts)] not in SKIP_TOP:
            found.append(str(labs.parent.relative_to(ROOT)))
    return found


def lab_file(course):
    return ROOT / course / "labs" / "lab.yaml"


def load_lab(course):
    path = lab_file(course)
    return load_yaml(path) if path.exists() else None


# ---------------------------------------------------------------- Markdown

FENCE = re.compile(r"^(?P<indent>[ \t]*)(?P<fence>`{3,}|~{3,})\s*(?P<info>[^`\s]*)[^`]*$")
MARKER = re.compile(r"^\s*<!--\s*lab:\s*(?P<body>.*?)\s*-->\s*$")
LEGACY = re.compile(r"^\s*<!--\s*(?P<kind>check|run):\s*(?P<word>[\w-]+)(?P<rest>.*?)-->\s*$")


class MarkerError(ValueError):
    pass


def parse_marker(body):
    """'skip reason="x y"' → {'skip': True, 'reason': 'x y'}"""
    out = {}
    try:
        tokens = shlex.split(body)
    except ValueError as exc:
        raise MarkerError(f"따옴표 오류: {body}") from exc
    for tok in tokens:
        if "=" in tok:
            key, val = tok.split("=", 1)
            if key not in MARKER_KEYS:
                raise MarkerError(f"알 수 없는 키 '{key}'")
            out[key] = val
        elif tok in MARKER_WORDS:
            out[tok] = True
        else:
            raise MarkerError(f"알 수 없는 마커 '{tok}'")
    if "match" in out and out["match"] not in MATCH_MODES:
        raise MarkerError(f"match는 {sorted(MATCH_MODES)} 중 하나: {out['match']}")
    if "tier" in out and out["tier"] not in {"api", "cloud", "gpu"}:
        raise MarkerError(f"tier는 api|cloud|gpu: {out['tier']}")
    return out


class Block:
    def __init__(self, lang, indent, open_line, close_line, code, markers, legacy):
        self.lang = lang
        self.indent = indent
        self.open_line = open_line    # 여는 펜스의 줄 번호(0부터)
        self.close_line = close_line  # 닫는 펜스의 줄 번호
        self.code = code
        self.markers = markers
        self.legacy = legacy          # 옛 마커(check:/run:)를 썼는지

    @property
    def is_expect(self):
        return "expect" in self.markers and self.lang in EXPECT_LANGS

    def __repr__(self):
        return f"Block({self.lang!r}, line={self.open_line + 1}, markers={self.markers})"


def parse_blocks(text, errors=None):
    """코드 블록 목록. errors 리스트를 주면 마커 오류를 (줄 번호, 메시지)로 모읍니다."""
    lines = text.split("\n")
    blocks, pending, legacy_pending = [], {}, False
    i, last_close = 0, -10
    while i < len(lines):
        line = lines[i]
        m = MARKER.match(line)
        if m:
            try:
                pending.update(parse_marker(m.group("body")))
            except MarkerError as exc:
                if errors is not None:
                    errors.append((i + 1, str(exc)))
            i += 1
            continue
        lg = LEGACY.match(line)
        if lg:
            kind, word = lg.group("kind"), lg.group("word")
            conv = {"skip": {"skip": True}, "error": {"expect-fail": True}}.get(word, {"skip": True})
            if "비용" in lg.group("rest"):
                conv = {"paid": True, "tier": "api"}
            between = [l for l in lines[last_close + 1:i] if l.strip()]
            if kind == "run" and blocks and not between:
                blocks[-1].markers.update(conv)  # 옛 온톨로지 방식: 블록 아래 주석
                blocks[-1].legacy = True
            else:
                pending.update(conv)
                legacy_pending = True
            i += 1
            continue
        f = FENCE.match(line)
        if f:
            fence, indent = f.group("fence"), f.group("indent")
            lang = f.group("info").strip().lower().lstrip("{.").split(",")[0].rstrip("}")
            j = i + 1
            close = re.compile(r"^[ \t]*" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}\s*$")
            while j < len(lines) and not close.match(lines[j]):
                j += 1
            body = lines[i + 1:j]
            if indent:
                body = [l[len(indent):] if l.startswith(indent) else l.lstrip() for l in body]
            code = "\n".join(body)
            blocks.append(Block(lang, indent, i, j, code, pending, legacy_pending))
            pending, legacy_pending = {}, False
            last_close = j
            i = j + 1
            continue
        if line.strip():
            pending, legacy_pending = {}, False
        i += 1
    return blocks


def lesson_files(course_dir, lab, picks):
    pattern = lab.get("runner", {}).get("lessons", "lessons/[0-9]*.md")
    files = sorted(course_dir.glob(pattern))
    if picks:
        files = [f for f in files if any(f.name.startswith(p) for p in picks)]
    return files
