"""사이트 자료 모음에 들어가는 주소, 표시 이름과 출처를 검사한다."""
from pathlib import Path
import sys
from types import SimpleNamespace as Item
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import references  # noqa: E402


def page(body, path="lessons/00-start"):
    return Item(file=Item(src_uri="streaming/kafka/" + path + ".md"),
                content=body, title="강의", url="streaming/kafka/" + path + "/",
                ancestors=[Item(title=title) for title in ("강의", "Apache Kafka", "이벤트 스트리밍")])


def inventory(*pages):
    return references.inventory(pages, "https://me.github.io/lab/", "https://github.com/me/lab")


class ReferenceTest(unittest.TestCase):
    def test_curated_sites_do_not_count_as_citations(self):
        body = '<a href="https://aiengineeringfromscratch.com/">AI Engineering from Scratch</a>'
        curated = page(body)
        curated.file.src_uri = "learning-links.md"
        self.assertEqual(inventory(curated), dict(rows=[], sources=[]))
        self.assertEqual(len(inventory(curated, page(body))["sources"]), 1)

    def test_exclude_site_repo_local_and_code_examples(self):
        urls = ["#here", "../demo/", "javascript:void(0)", "file:///data",
                "https://me.github.io/lab/labs/", "https://github.com/me/lab",
                "https://github.com/me/lab/tree/main", "http://localhost:8090/",
                "http://127.0.0.1:8090/", "http://[::1]/", "http://10.0.0.1/",
                "https://token@server.org/", "https://test.example.org/"]
        body = "".join(f'<a href="{url}">제외</a>' for url in urls)
        body += '<pre><a href="https://github.com/me/demo">예제</a></pre>'
        self.assertEqual(inventory(page(body)), dict(rows=[], sources=[]))

    def test_same_url_can_have_many_sources_and_names(self):
        url = "https://kafka.apache.org/43/design/design/"
        first = page(f'<a href="{url}">공식 문서</a> <a href="{url}">공식 문서</a>')
        second = page(f'<a href="{url}"><code>Kafka</code>의 저장 방식</a>', "advanced/storage")
        data = inventory(second, first)
        row, = data["rows"]
        self.assertEqual(row["sources"], [0, 1])
        self.assertEqual(row["title"], "Kafka의 저장 방식")
        self.assertIn("공식 문서", row["names"])
        self.assertEqual(data["sources"][0]["course"], "Apache Kafka")
        self.assertEqual(data["sources"][0]["path"], first.url)

    def test_distinct_sections_and_other_repositories_survive(self):
        body = ('<a href="https://www.youtube.com/watch?v=5&amp;t=20">강연</a>'
                '<a href="https://arxiv.org/abs/1706.03762">논문</a>'
                '<a href="https://github.com/me/lab-other">구현</a>'
                '<a href="https://me.github.io/guide/#a">첫 절</a>'
                '<a href="https://me.github.io/guide/#b">다음 절</a>')
        rows = inventory(page(body))["rows"]
        self.assertEqual(len(rows), 5)
        self.assertEqual({r["kind"] for r in rows}, {"문서·웹", "GitHub", "영상", "논문"})
        self.assertIn("https://www.youtube.com/watch?v=5&t=20", {r["url"] for r in rows})
