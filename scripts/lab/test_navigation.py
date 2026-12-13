"""학습 지도에서 읽은 과정과 웹 메뉴의 이름·순서·경로를 비교합니다."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prepare_site as site  # noqa: E402
from lab import site as lab_site  # noqa: E402


class NavigationTest(unittest.TestCase):
    def test_lab_links_and_section_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            course = root / "demo"
            (course / "labs").mkdir(parents=True)
            (course / "lessons").mkdir()
            guide = course / "labs/basics.md"
            guide.write_text('# 데모\n\n목차\n\n<a id="local-00"></a>\n', encoding="utf-8")
            article = course / "lessons/00-article.md"
            regular = course / "lessons/01-regular.md"
            fenced = "```html\n<!-- lab-links -->\n```"
            article.write_text("# 글\n\n사례\n\n" + fenced +
                               "\n\n## 실행하기 { #5-lab }\n\n<!-- lab-links -->\n", encoding="utf-8")
            regular.write_text("# 기본\n\n소개\n", encoding="utf-8")
            with patch.object(lab_site, "ROOT", root):
                lab_site.lesson_index(root, "demo", {})
            text = article.read_text(encoding="utf-8")
            self.assertIn(fenced, text)
            self.assertIn("{ #5-lab }\n\n[로컬 예제와 예상 출력]", text)
            self.assertIn("00-article.md#5-lab)", guide.read_text(encoding="utf-8"))
            self.assertIn("# 기본\n\n[과정별 실습 단계]", regular.read_text(encoding="utf-8"))

    def test_guide_uses_parent_and_ignores_extra_text(self):
        with tempfile.TemporaryDirectory() as root, patch.object(site, "ROOT", root):
            Path(root, "STUDY_GUIDE.md").write_text(
                "### [분류](demo/README.md)\n"
                "| [확장](demo/parent/extra/README.md) |\n"
                "| [두 번째](demo/second/learning-path.md)<br>학교 123 |\n"
                "| [상위 과정](demo/parent/README.md) |\n", encoding="utf-8")
            _, groups = site.read_guide()
            self.assertEqual(list(groups["demo"].items()),
                             [("second", "두 번째"), ("parent", "상위 과정")])

    def test_section_titles_and_order(self):
        cats, groups = site.navigation()
        with tempfile.TemporaryDirectory() as tmp, patch.object(site, "OUT", tmp):
            # 원본 트리를 바꾸지 않고 문서의 경로만 재현합니다.
            root = Path(tmp)
            for category in [d for _, d in cats] + sorted(site.GUIDE_FOLDERS):
                base = Path(site.ROOT, category)
                for path in base.rglob("*.md"):
                    target = root / category / path.relative_to(base)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.touch()
            site.write_order_files(cats, groups)

            def menu(path):
                return yaml.safe_load((path / ".pages").read_text(encoding="utf-8"))

            for group, labels in groups.items():
                nav = menu(root / group)["nav"]
                self.assertEqual([entry for entry in nav if isinstance(entry, str) and entry in labels],
                                 list(labels), group)
                for folder, title in labels.items():
                    self.assertEqual(menu(root / group / folder)["title"], title, folder)
            self.assertTrue(site.GUIDE_FOLDERS.isdisjoint(groups))
            self.assertEqual(menu(root)["nav"], ["...", *groups, "references.md", "learning-links.md"])
            self.assertEqual(menu(root / "capstones")["title"], "실전 프로젝트")
            projects = menu(root / "capstones")["nav"]
            self.assertEqual(projects[0], "README.md")
            self.assertEqual(projects[1:], [{v: k} for k, v in site.project_links().items()])

    def test_guide_menu_shows_routes_catalog_and_writing(self):
        # MkDocs 전용 YAML 태그가 쓰인 확장 설정은 제외하고 메뉴만 읽습니다.
        config = Path(site.ROOT, "mkdocs.yml").read_text(encoding="utf-8")
        nav = yaml.safe_load(config.split("\ntheme:", 1)[0])
        top = nav["nav"]
        self.assertEqual([next(iter(x)) for x in top if isinstance(x, dict)],
                         ["홈", "전체 학습 지도", "외부 참고 자료", "외부 학습링크"])
        self.assertEqual(top[-2:], [{"외부 참고 자료": "references.md"}, {"외부 학습링크": "learning-links.md"}])
        guide = next(x["전체 학습 지도"] for x in top if "전체 학습 지도" in x)
        self.assertEqual(guide, [
            {"과정 찾기": "STUDY_GUIDE.md"},
            {"학습자료 목록": "foundations/catalog.md"},
            {"개념별 학습 경로": "knowledge/index.md"},
            {"기술 글쓰기": ["foundations/README.md"]},
        ])
        for pattern in ("/labs.md", "/operations/**", "/capstones/**", "/foundations/templates/**"):
            self.assertIn(pattern, nav["not_in_nav"].splitlines())
        self.assertIn("/REFERENCE.md", nav["not_in_nav"].splitlines())

    def test_home_and_map_links(self):
        home = Path(site.ROOT, "README.md").read_text(encoding="utf-8")
        topics = home.split('class="start-links"', 1)[1].split("</div>", 1)[0]
        for row in topics.splitlines():
            if row.startswith("- **"):
                self.assertNotIn("[", row.split("**")[1])
                self.assertEqual(row.count("]("), 1)
        self.assertIn("(foundations/posix-linux/lessons/00-interfaces.md)", topics)
        self.assertIn("[전체 학습 지도](STUDY_GUIDE.md)", home)
        self.assertNotIn("(foundations/README.md)", home)
        study = Path(site.ROOT, "STUDY_GUIDE.md").read_text(encoding="utf-8")
        for link in ("[학습자료 목록](foundations/catalog.md)", "[기술 글쓰기](foundations/README.md)",
                     "[실습 환경과 비용](https://oct28-yjkim.github.io/engineering-foundations-lab/labs/)",
                     "[장애 진단](operations/README.md)", "[실전 프로젝트](capstones/README.md)"):
            self.assertIn(link, study)

    def test_yaml_characters_in_title(self):
        title = '주제: "실습" #1'
        self.assertEqual(yaml.safe_load(site.menu_label(title)), title)
