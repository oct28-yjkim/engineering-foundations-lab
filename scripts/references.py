"""완성된 각 문서의 본문에서 외부 링크와 인용한 글을 모은다."""
from html.parser import HTMLParser
from ipaddress import ip_address
import re
from urllib.parse import urlsplit


class BodyLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.href = None
        self.parts = []
        self.pre = 0

    def handle_starttag(self, tag, attrs):
        if tag == "pre":
            self.pre += 1
        if tag == "a" and not self.pre:
            self.href = dict(attrs).get("href")
            self.parts = []
        if tag == "br":
            self.parts.append(" ")

    def handle_data(self, data):
        if self.href:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "pre":
            self.pre = max(0, self.pre - 1)
        if tag == "a" and self.href:
            text = " ".join("".join(self.parts).split())
            if text:
                self.links.append((self.href.strip(), text))
            self.href = None


def external_host(url, internal):
    """자체 사이트, 이 저장소, 실습용 로컬 주소와 예시 주소는 제외한다."""
    try:
        parsed = urlsplit(url)
        host = (parsed.hostname or "").rstrip(".")
        if parsed.scheme not in ("http", "https") or parsed.username is not None:
            return None
        if not host or host.endswith((".localhost", ".test", ".invalid", ".example", ".local")):
            return None
        if any(host == name or host.endswith("." + name)
               for name in ("example.com", "example.org", "example.net")):
            return None
        try:
            if not ip_address(host).is_global:
                return None
        except ValueError:
            if "." not in host:
                return None
        for base in internal:
            root = base.path.rstrip("/")
            if host == base.hostname and (parsed.path == root or parsed.path.startswith(root + "/")):
                return None
    except ValueError:
        return None
    return host.removeprefix("www.")


def kind(host, url):
    if host in {"youtube.com", "youtu.be", "vimeo.com"}:
        return "영상"
    if host in {"github.com", "raw.githubusercontent.com", "gist.github.com"}:
        return "GitHub"
    if (host in {"arxiv.org", "doi.org", "papers.neurips.cc", "jmlr.org", "aclanthology.org",
                 "proceedings.mlr.press", "openreview.net", "dl.acm.org", "link.springer.com"}
            or host in {"usenix.org", "vldb.org"} and ".pdf" in url.lower()):
        return "논문"
    return "문서·웹"


def source(page):
    parents = [item.title for item in reversed(list(page.ancestors))]
    parts = page.file.src_uri.split("/")
    category = parents[0] if parents else "공통 자료"
    course = parents[1] if len(parents) > 1 else category
    if parts[0] == "foundations" and len(parts) == 2:
        category, course = "공통 자료", "기술 글쓰기"
    elif parts[0] == "capstones":
        category, course = "공통 자료", "실전 프로젝트"
    elif parts[0] == "operations":
        category, course = "공통 자료", "장애 진단"
    return dict(title=page.title, path=page.url, category=category, course=course)


def inventory(pages, site_url, repo_url):
    internal = [urlsplit(url) for url in (site_url, repo_url) if url]
    sources, links = [], {}
    for page in sorted(pages, key=lambda p: ("/lessons/" not in p.file.src_uri, p.file.src_uri)):
        # 직접 고른 학습 사이트와 강의에서 인용한 자료는 별도로 관리한다.
        if page.file.src_uri in {"references.md", "learning-links.md"}:
            continue
        if not page.content or "http" not in page.content:
            continue
        parser = BodyLinks()
        parser.feed(page.content)
        parser.close()
        index = len(sources)
        for url, name in parser.links:
            host = external_host(url, internal)
            if not host:
                continue
            if index == len(sources):
                sources.append(source(page))
            # 같은 문서의 다른 절, 버전, 동영상 시점은 별개의 읽을거리로 남긴다.
            row = links.setdefault(url, dict(url=url, host=host, kind=kind(host, url),
                                             names=[], sources=[]))
            if name not in row["names"]:
                row["names"].append(name)
            if index not in row["sources"]:
                row["sources"].append(index)
    for row in links.values():
        names = row["names"]
        names.sort(key=lambda s: (s in {"공식 문서", "참고 문서", "요금", "원문", "문서", "GitHub 원본"},
                                  s.startswith("http"), len(s) < 5))
        row["title"] = re.sub(r"^공식 문서[:：]\s*", "", names[0])
    rows = sorted(links.values(), key=lambda row: (-len(row["sources"]), row["title"].casefold()))
    return dict(sources=sources, rows=rows)


def on_env(env, *, config, files):
    # 모든 페이지의 마크다운 변환이 끝난 시점이라 빌드 순서에 의존하지 않는다.
    target = files.get_file_from_path("references.md").page
    pages = (f.page for f in files.documentation_pages() if f.page is not None)
    target.meta["references"] = inventory(pages, config.site_url, config.repo_url)
    return env
