"""공통 강의 화면과 링크 보존 규칙을 MkDocs 설치 없이 검사한다."""
from pathlib import Path, PurePosixPath
import sys
from types import SimpleNamespace as Item
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import reading  # noqa: E402


class ReadingTest(unittest.TestCase):
    def test_map_positions_and_course_shortcuts(self):
        import prepare_site
        from lab.catalog import read_routes

        guide = Path(prepare_site.ROOT, "STUDY_GUIDE.md").read_text(encoding="utf-8")
        self.assertEqual(list(reading.MAP_PLACES), [key for _, key in prepare_site.read_guide()[0]])
        _, meta, _ = self.render("STUDY_GUIDE.md", "")
        self.assertEqual(meta["map_places"], list(reading.MAP_PLACES.items()))
        for route in read_routes(guide):
            for source in (route["entry"], route["first"]):
                location = reading.map_location(PurePosixPath(source))
                # OpenBao와 Vault의 공통 첫 글은 같은 분야를 가리킨다.
                key = route["cat"] + "/shared" if "/shared/" in source else route["key"]
                self.assertTrue((location["key"] + "/").startswith(key + "/"), source)
        for path in ("foundations/catalog.md", "foundations/templates/README.md", "labs.md"):
            self.assertIsNone(reading.map_location(PurePosixPath(path)))

    def test_map_targets_fit_and_do_not_overlap(self):
        boxes = []
        for key, (x, y, width, sx, sy) in reading.MAP_PLACES.items():
            self.assertTrue(width / 2 < x < 1536 - width / 2 and 25 < y < 999, key)
            self.assertTrue(66 < sx < 1470 and 66 < sy < 958, key)
            for px, py, pw, psx, psy in boxes:
                self.assertTrue(abs(y - py) >= 50 or abs(x - px) >= (width + pw) / 2, key)
                self.assertGreater((sx - psx)**2 + (sy - psy)**2, 132**2, key)
            boxes.append((x, y, width, sx, sy))

    def render(self, path, body, meta=None):
        section = Item(id="1-쉬운-말로-먼저", title="1. 쉬운 말로 먼저")
        page = Item(file=Item(src_uri=path), meta=meta or {}, is_homepage=path == "README.md",
                    ancestors=[Item(title=t) for t in ("강의", "과정", "분야")],
                    toc=[Item(children=[section, Item(id="5-lab", title="5. LAB")])])
        files = Item(get_file_from_path=lambda name: Item(src_uri=name, url="course/")
                     if name == "topic/course/README.md" else None)
        out = reading.on_page_content(body, page=page, files=files, config={})
        return out, page.meta, section.title

    def test_default_covers_each_kind_of_document(self):
        for path in ("README.md", "labs.md", "STUDY_GUIDE.md", "foundations/catalog.md",
                     "topic/course/learning-path.md", "topic/course/lessons/02-test.md",
                     "topic/course/advanced/01-test.md", "topic/course/labs/README.md",
                     "topic/course/glossary.md"):
            with self.subTest(path=path):
                _, meta, _ = self.render(path, "<h1>테스트</h1>")
                self.assertEqual(meta["template"], "reading.html")
                self.assertEqual(meta["reading_wide"], path in reading.DIRECTORIES)
        _, meta, _ = self.render("topic/course/lessons/02-test.md", "", {"series": "직접 지정"})
        self.assertEqual((meta["series"], meta["lesson"], meta["course_url"]),
                         ("직접 지정", "과정 02강", "course/"))

    def test_figure_sizing_and_local_settings(self):
        path = "topic/course/lessons/02-test.md"
        block = '<pre class="mermaid"><code>{}</code></pre>'
        source = 'flowchart TB\n    A --&gt; B'
        custom = block.format('%%{init: {"sequence":{"width":80}}}%%\nsequenceDiagram\n    A-&gt;&gt;B: 요청')
        example = "<pre><code>flowchart LR\nA --&gt; B</code></pre>"
        body = "\n".join([block.format(source), custom, example])
        out, _, _ = self.render(path, body)
        self.assertEqual(out.count('class="reading-figure"'), 1)
        self.assertIn('"useMaxWidth":false', out)
        self.assertIn(source, out)
        self.assertIn(custom, out)
        self.assertIn(example, out)

    def test_links_and_original_anchors(self):
        lab = '<p><a href="../../labs/#steps">과정별 실습 단계</a></p>'
        nav = '<p><a href="../../">학습 순서</a></p>'
        ref = '<p><a href="../glossary/">용어 사전</a></p>'
        lead = '<p><a href="../first/">앞에서</a> 사용한 파일을 엽니다.</p>'
        alert = '<blockquote>\n<p><a href="../cost/">비용 주의</a></p>\n</blockquote>'
        code = '<pre><code>echo "&lt;h2&gt;"\n</code></pre>'
        h2 = '<h2 id="1-쉬운-말로-먼저">1. 쉬운 말로 먼저<a href="#1-쉬운-말로-먼저">¶</a></h2>'
        body = "\n".join(['<h1 id="original">02. 주제</h1>', lab, nav, ref, lead, alert,
                          h2, '<h2 id="5-lab">5. LAB<a href="#5-lab">¶</a></h2>', code, '<hr />', nav])
        out, _, title = self.render("topic/course/lessons/02-test.md", body)
        self.assertTrue(out.startswith('<h1 id="original">주제</h1>\n' + lead))
        self.assertIn(alert, out)
        self.assertIn('id="1-쉬운-말로-먼저">개념과 용어<a href="#1-쉬운-말로-먼저">', out)
        self.assertEqual(title, "1. 개념과 용어")
        self.assertIn('id="5-lab">직접 실습하기', out)
        self.assertIn('</h2>\n' + lab + '\n' + code, out)
        self.assertGreater(out.index(ref), out.index(code))
        self.assertEqual(out.count(nav), 1)

    def test_only_body_headings_lose_outline_numbers(self):
        body = (
            '<h1 id="c-01">C-01. Gateway</h1>\n'
            '<h2 id="2-구조">2. 구조</h2>\n'
            '<h3 id="2-1">2-1. <code>HTTP</code> 요청</h3>\n'
            '<h3 id="22">2.2 응답</h3>\n'
        )
        unchanged = (
            '<h3 id="lab">LAB 0-1. 서버 확인</h3>\n'
            '<p>그림 0-1. 구조</p>\n'
            '<ol><li>명령을 실행합니다.</li></ol>\n'
            '<pre><code>1. 출력\n2-1. 예시</code></pre>\n'
            '<h2 id="units">120ms가 걸린 이유</h2>\n'
            '<h3 id="version">3.12 버전</h3>\n'
            '<h2 id="qty">12 CPU cores</h2>\n'
            '<h2 id="date">2026-12-06 검증 기록</h2>'
        )
        out, meta, _ = self.render("topic/course/lessons/01-test.md", body + unchanged)
        self.assertEqual(meta["lesson"], "과정 01강")
        self.assertIn('<h1 id="c-01">Gateway</h1>', out)
        self.assertIn('<h3 id="2-1"><code>HTTP</code> 요청</h3>', out)
        self.assertIn('<h3 id="22">응답</h3>', out)
        self.assertIn(unchanged, out)

    def test_module_titles_and_technical_identifiers(self):
        for path, original, expected in (
            ("advanced/01-storage.md", "M01–M02. 저장 구조", "저장 구조"),
            ("advanced/01-storage.md", "OS01 · 쓰기", "쓰기"),
            ("learning-path.md", "1. 무엇을 배우는가", "무엇을 배우는가"),
            ("glossary.md", "AWS 08. IAM", "AWS IAM"),
            ("glossary.md", "00 개요", "개요"),
            ("glossary.md", "15-721 OLAP", "15-721 OLAP"),
            ("lessons/02-topic.md", "GPT-2 추론", "GPT-2 추론"),
            ("lessons/01-topic.md", "2주 미니 연구", "2주 미니 연구"),
        ):
            with self.subTest(path=path, title=original):
                out, _, _ = self.render("topic/course/" + path, f'<h2 id="keep">{original}</h2>')
                self.assertIn(f'<h2 id="keep">{expected}</h2>', out)

    def test_intro_goals_keep_content_and_leave_other_lists_visible(self):
        items = '<ul>\n<li>실행 시간을 비교합니다.</li>\n</ul>'
        for label in ("이 강의를 마치면:", "이 강연을 마치면:", "이 강의를 마치면 다음을 할 수 있습니다.",
                      "이 강의를 마치면 다음 두 가지를 할 수 있습니다."):
            with self.subTest(label=label):
                body = f'<h1>관측</h1>\n<p>{label}</p>\n{items}\n<p>주의 사항</p>\n{items}'
                out = reading.introduction(body, lesson=True)
                self.assertIn(f'</summary>{items}</details>', out)
                self.assertIn(f'<p>주의 사항</p>\n{items}', out)
                self.assertEqual(out.count('reading-goals'), 1)

    def test_terms_show_meaning_and_retain_full_table(self):
        prefix = '<p>배송 앱은 주문을 읽는다.</p><h2 id="1-쉬운-말로-먼저">1. 쉬운 말로 먼저</h2>'
        rows = ''.join(f'<tr><td>{x}</td><td>비유</td><td>뜻 {x}</td></tr>'
                       for x in ('A', 'B', 'C', '주문'))
        table = ('<table><thead><tr><th>용어</th><th>비유</th><th>실제 뜻</th></tr></thead>'
                 f'<tbody>{rows}</tbody></table>')
        result = reading.key_terms(prefix + table)
        self.assertIn('<dl class="reading-terms"><dt>주문</dt><dd>뜻 주문</dd>', result)
        self.assertEqual(result.count(table), 1)
        unique = prefix + table.replace('<td>A', '<td id="unique">A')
        self.assertEqual(reading.key_terms(unique), unique)
