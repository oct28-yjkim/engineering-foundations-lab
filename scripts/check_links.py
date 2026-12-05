#!/usr/bin/env python3
"""저장소 안의 마크다운 상대 링크와 #앵커가 실제 파일·제목을 가리키는지 검사합니다.

사용법: python3 scripts/check_links.py [저장소 루트]
깨진 링크가 하나라도 있으면 종료 코드 1을 반환합니다. 외부 URL은 검사하지 않습니다.
"""
import os
import re
import sys
import unicodedata

LINK = re.compile(r"\]\(([^)\s]+)\)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
HTML_ID = re.compile(r"<a\s[^>]*(?:id|name)=\"([^\"]+)\"")


def slugify(title):
    """GitHub 방식에 가까운 제목 앵커를 만듭니다."""
    title = re.sub(r"<[^>]+>", "", title)
    title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title)
    title = title.replace("`", "").strip().lower()
    out = []
    for ch in title:
        cat = unicodedata.category(ch)
        if ch in " -":
            out.append("-" if ch == " " else ch)
        elif ch == "_" or cat[0] in ("L", "N", "M"):
            out.append(ch)
    return "".join(out)


def anchors(path, cache={}):
    if path not in cache:
        seen, result, in_fence = {}, set(), False
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if FENCE.match(line):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                result.update(i.lower() for i in HTML_ID.findall(line))
                m = HEADING.match(line)
                if m:
                    slug = slugify(m.group(2))
                    n = seen.get(slug, 0)
                    seen[slug] = n + 1
                    result.add(slug if n == 0 else f"{slug}-{n}")
        cache[path] = result
    return cache[path]


def main(root):
    root = os.path.abspath(root)
    total, broken = 0, []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in (".git", ".site-src", "site")]
        for name in filenames:
            if not name.endswith(".md"):
                continue
            src = os.path.join(dirpath, name)
            rel = os.path.relpath(src, root)
            with open(src, encoding="utf-8") as fh:
                text = fh.read()
            for m in LINK.finditer(text):
                target = m.group(1)
                if re.match(r"^[a-zA-Z][a-zA-Z+.-]*:", target):
                    continue
                total += 1
                path, _, frag = target.partition("#")
                dest = os.path.normpath(os.path.join(dirpath, path)) if path else src
                if not os.path.exists(dest):
                    broken.append((rel, target, "파일 없음"))
                elif frag and dest.endswith(".md") and frag.lower() not in anchors(dest):
                    broken.append((rel, target, "앵커 없음"))
    for rel, target, why in broken:
        print(f"{rel}: {target} ({why})")
    print(f"검사한 링크 {total}개, 깨진 링크 {len(broken)}개")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..")))
