"""Verify the published study guide, its shared paths, and the article contracts."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prepare_site as site  # noqa: E402
from lab.catalog import enrich, inventory  # noqa: E402
from lab.library import LEVELS, ROOT  # noqa: E402


class LibraryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = enrich(inventory(site.navigation()[0]))

    def test_one_reading_and_exercise_per_course(self):
        routes = self.data["routes"]
        for field in ("key", "read", "task"):
            self.assertEqual(len({x[field] for x in routes}), len(routes))
        for row in routes:
            with self.subTest(course=row["key"]):
                path, anchor = row["read"].split("#")
                md = (ROOT / path).read_text(encoding="utf-8")
                self.assertEqual(md.count(f'id="{anchor}"'), 1)
                exercise = row["task"].split("#")[1]
                self.assertEqual(md.count(f'id="{exercise}"'), 1)
                self.assertRegex(row["headline"][1], "[a-zA-Z]")
                self.assertRegex(row["goal"][1], "[a-zA-Z]")
                self.assertTrue(0 < row["reading"] < len(LEVELS))
                self.assertTrue(0 < row["practice"] < len(LEVELS))
                self.assertTrue((ROOT / row["target"].split("#")[0]).is_file())

    def test_no_source_appears_twice(self):
        rows = self.data["lessons"] + self.data["extra"] + self.data["projects"]
        self.assertEqual(len({x["file"] for x in rows}), len(rows))
        for row in rows:
            self.assertIn(row["difficulty"], range(1, len(LEVELS)))
        groups = self.data["topics"]
        self.assertTrue(all(len(g["courses"]) >= 2 for g in groups))
        self.assertTrue(all(len(g["focus"]) == 2 for g in groups))
        keys = [key for group in groups for key in group["courses"]]
        self.assertEqual(len(set(keys)), len(keys))

    def test_project_menu_uses_canonical_pages(self):
        projects = {x["file"] for x in self.data["projects"]}
        self.assertEqual({f"capstones/{p}" for p in site.project_links()},
                         {p for p in projects if p.startswith("capstones/")})
        main = (ROOT / "capstones/developer-platform.md").read_text(encoding="utf-8")
        for slug, stage in [("multi-cluster-gitops", "deploy"), ("enterprise-ai-gateway", "serve")]:
            page = f"capstones/{slug}.md"
            self.assertNotIn(page, projects)
            self.assertIn(f"bookstore_alias: {stage}", (ROOT / page).read_text(encoding="utf-8"))
            self.assertIn(f'id="{stage}"', main)
