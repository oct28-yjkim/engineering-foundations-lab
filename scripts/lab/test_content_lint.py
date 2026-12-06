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

    def test_terms_skip_code(self):
        text = "스냅샷을 찍습니다. `레플리카`\n```bash\necho 스냅샷\n```\n레플리카셋은 괜찮음\n"
        msgs = [m for _, m in run(cl.check_terms, text)]
        self.assertEqual(msgs, ["'스냅샷' → '스냅숏'"])

    def test_ascii_output_is_not_diagram(self):
        out = "실행 결과:\n\n```text\na -> b\nc -> d\n```\n"
        self.assertEqual(run(cl.check_diagrams, out), [])
        pic = "구성:\n\n```text\na -> b\nc -> d\n```\n"
        self.assertEqual(len(run(cl.check_diagrams, pic)), 1)


if __name__ == "__main__":
    unittest.main()
