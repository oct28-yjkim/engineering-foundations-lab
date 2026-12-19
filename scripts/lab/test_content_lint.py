"""콘텐츠 표준 검사 단위 테스트: python3 -B -m unittest discover -s scripts/lab -p 'test_*.py'"""
import pathlib
import sys
import textwrap
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import content_lint as cl  # noqa: E402

GOOD = textwrap.dedent('''\
    # 01. 테스트

    ## 1. 쉬운 말로 먼저

    ## 2. 구조

    **그림 1-1. 물리 구조: 노드 배치**

    ```mermaid
    flowchart TB
        A["노드 A"] -->|"쓰기"| B[("디스크")]
    ```

    **그림 1-2. 논리 구조: 객체 관계**

    ```mermaid
    flowchart LR
        T["토픽"] -->|"1:N"| P["파티션"]
    ```

    ## 3. 동작 흐름

    **그림 1-3. 동작 흐름: 쓰기**

    ```mermaid
    sequenceDiagram
        autonumber
        participant C as 클라이언트
        C->>C: 요청
    ```

    ## 5. LAB

    ## 6. 제약사항과 주의점
    ''')


def run(fn, text):
    found = []
    fn("x.md", text.splitlines(), lambda rel, line, kind, msg: found.append((line, msg)))
    return found


class ContentLintTest(unittest.TestCase):
    def test_good_lesson_has_all_elements(self):
        self.assertTrue(all(cl.lesson_status(GOOD).values()), cl.lesson_status(GOOD))

    def test_section_anchors_keep_natural_headings_checkable(self):
        article = (GOOD.replace("1. 쉬운 말로 먼저", "저장하는 곳 { #1-쉬운-말로-먼저 }")
                   .replace("2. 구조", "저장 위치 { #2-구조-한-장으로-보기 }")
                   .replace("3. 동작 흐름", "요청 순서 { #3-동작-흐름 }")
                   .replace("5. LAB", "직접 실행하기 { #5-lab }")
                   .replace("6. 제약사항과 주의점", "운영할 때 { #6-제약사항과-주의점 }"))
        self.assertTrue(all(cl.lesson_status(article).values()))
        self.assertFalse(cl.lesson_status(article.replace("#5-lab", "#5-lab-test"))["LAB"])
        self.assertFalse(cl.lesson_status(article.replace("## ", "### "))["구조"])
        self.assertFalse(cl.lesson_status(article.replace("sequenceDiagram", ""))["흐름"])

    def test_missing_caption_and_flow(self):
        st = cl.lesson_status("## 1. 쉬운 말로 먼저\n## 2. 구조\n## 3. 동작 흐름\n")
        self.assertFalse(st["흐름"])
        self.assertFalse(st["물리 그림"])

    def test_not_applicable_counts(self):
        st = cl.lesson_status("물리 구조: 해당 없음 (순수 수학)\n")
        self.assertTrue(st["물리 그림"])

    def test_diagram_rules(self):
        bad = "```mermaid\ngraph TD\n    A[라벨] --> B\n```\n"
        msgs = [m for _, m in run(cl.check_diagrams, bad)]
        self.assertIn("graph 대신 flowchart", msgs)
        self.assertTrue(any("캡션" in m for m in msgs))
        td = "**그림 1-1. 논리 구조: x**\n\n```mermaid\nflowchart TD\n    A[라벨] --> B\n```\n"
        msgs = [m for _, m in run(cl.check_diagrams, td)]
        self.assertEqual(msgs, ["TD 대신 TB", "라벨에 큰따옴표 없음"])

    def test_good_diagrams_pass(self):
        self.assertEqual(run(cl.check_diagrams, GOOD), [])

    def test_parts_keep_the_original_figure_type(self):
        for part in ("1-2a", "1-2b", "1-2c"):
            text = f"**그림 {part}. 물리 구조: 실행 위치**"
            self.assertTrue(cl.lesson_status(text)["물리 그림"])
        self.assertIsNone(cl.CAPTION.match("**그림 1-2abc. 물리 구조: 실행 위치**"))

    def test_terms_skip_code(self):
        text = "스냅숏을 찍습니다. `레플리카`\n```bash\necho 스냅숏\n```\n레플리카셋은 괜찮음\n"
        msgs = [m for _, m in run(cl.check_terms, text)]
        self.assertEqual(msgs, ["'스냅숏' → '스냅샷'"])

    def test_ascii_output_is_not_diagram(self):
        out = "실행 결과:\n\n```text\na -> b\nc -> d\n```\n"
        self.assertEqual(run(cl.check_diagrams, out), [])
        pic = "구성:\n\n```text\na -> b\nc -> d\n```\n"
        self.assertEqual(len(run(cl.check_diagrams, pic)), 1)


if __name__ == "__main__":
    unittest.main()
