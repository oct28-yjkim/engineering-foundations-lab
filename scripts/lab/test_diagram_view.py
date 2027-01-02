"""강의 요약 그림과 접힌 원본을 함께 검사한다."""
from html import escape
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import diagram_view as dv  # noqa: E402


CAPTION = "<p><strong>그림 0-2a. 물리 구조: 주문 처리</strong></p>"


class DiagramViewTest(unittest.TestCase):
    def test_original_kept_once_with_its_own_settings(self):
        source = '%%{init: {"flowchart":{"useMaxWidth":false}}}%%\nflowchart TB\nA --> B'
        pre = f'<pre class="mermaid"><code>{escape(source)}</code></pre>'
        for block in (pre, f'<div class="reading-figure">{pre}</div>'):
            with self.subTest(block=block):
                result = dv.on_page_content(CAPTION + "\n" + block)
                self.assertEqual(result.count(block), 1)
                summary, original = result.split('<details class="dv-original">')
                self.assertIn("주문 처리", summary)
                self.assertNotIn("그림 0-2a", summary)
                self.assertIn(block + "</details>", original)
                self.assertEqual(dv.on_page_content(result), result)

    def test_unsupported_or_uncaptioned_stays_visible(self):
        for source in ("erDiagram\nA ||--|| B : order", "flowchart TB\nA -->", "flowchart LR\nclass missing"):
            html = CAPTION + f'<pre class="mermaid"><code>{escape(source)}</code></pre>'
            self.assertEqual(dv.on_page_content(html), html)
        plain = '<pre class="mermaid"><code>flowchart LR\nA --&gt; B</code></pre>'
        self.assertEqual(dv.on_page_content(plain), plain)

    def test_shared_scope_and_direction(self):
        graph = dv.parse("""flowchart TB
            subgraph PC["PC 한 대"]
                subgraph K["클러스터"]
                    A["서버 1"] & B["서버 2"]
                end
            end
            A & B -.->|복제| D["백업"]:::ext
        """)
        view, = dv.panels(graph)
        self.assertEqual(view.count("PC 한 대"), 1)
        self.assertEqual(view.count("클러스터"), 1)
        self.assertEqual(view.count("복제"), 2)
        self.assertEqual(view.count("dv-right dv-dotted"), 2)
        self.assertIn("dv-in", view)
        self.assertIn("dv-external", view)

    def test_replicas_are_comparable_and_not_sequential(self):
        graph = dv.parse('flowchart TB\nA --- X\nB --- Y\nC --- Z')
        view, = dv.panels(graph)
        self.assertEqual(view.count('class="dv-pair"'), 3)
        self.assertNotIn("dv-right", view)

    def test_messages_keep_response_and_note_with_branch(self):
        yes, no = dv.panels(dv.parse("""sequenceDiagram
            participant B as 브로커
            alt 정상
                A->>B: 조회
                B-->>A: 주문 A
            else 중단
                Note over B: 연결 종료
            end
        """))
        self.assertIn("정상", yes)
        self.assertIn("dv-left dv-dotted", yes)
        self.assertLess(yes.index("조회"), yes.index("주문 A"))
        self.assertIn("중단", no)
        self.assertIn("브로커 — 연결 종료", no)

    def test_nested_state_has_its_own_start(self):
        graph = dv.parse("stateDiagram-v2\n[*] --> BUILD\nstate BUILD {\n[*] --> WAIT\n}")
        self.assertEqual([node.groups for node in graph.nodes.values() if node.label == "시작"],
                         [(), ("BUILD",)])

    def test_interrupted_reply_points_back_to_sender(self):
        result, = dv.panels(dv.parse("sequenceDiagram\nA->>B: 요청\nB--xA: 응답 유실"))
        self.assertIn("dv-left dv-dotted dv-stop", result)
        self.assertIn("전달 중단", result)

    def test_untrusted_labels_are_text(self):
        graph = dv.parse('flowchart TB\nA["웹<br/><img src=x>"] -->|<script>| B')
        view, = dv.panels(graph)
        self.assertIn("<small>&lt;img src=x&gt;</small>", view)
        self.assertIn("&lt;script&gt;", view)
        self.assertNotIn("<img", view)
