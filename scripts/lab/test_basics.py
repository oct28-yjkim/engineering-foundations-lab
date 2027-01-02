"""모든 과정의 로컬 예제를 실제 게재된 코드와 예상 출력으로 대조합니다."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab.common import ROOT, courses, lesson_files, load_lab, parse_blocks  # noqa: E402


class PracticeTest(unittest.TestCase):
    def test_examples(self):
        for course in courses():
            lab = load_lab(course)
            if lab.get("lifecycle") == "retired":
                continue
            page = ROOT / course / "labs/basics.md"
            with self.subTest(course=course):
                body = page.read_text(encoding="utf-8")
                sections = re.split(r'<a id="local-([\w-]+)"></a>', body)
                self.assertGreater(len(sections), 1)
                keys = sections[1::2]
                self.assertEqual(len(keys), len(set(keys)))
                files = lesson_files(ROOT / course, lab, [])
                self.assertNotIn(page, files)
                for key, text in zip(keys, sections[2::2]):
                    with self.subTest(lesson=key):
                        self.assertEqual(sum(f.stem.split("-")[0].lower() == key for f in files), 1)
                        code, expected = parse_blocks(text)
                        self.assertEqual(code.lang, "bash")
                        self.assertTrue(expected.is_expect)
                        self.assertEqual(expected.markers.get("match"), "exact")
                        source = re.fullmatch(r"python3 - <<'PY'\n(.+)\nPY", code.code, re.S)
                        self.assertIsNotNone(source)
                        with tempfile.TemporaryDirectory() as work:
                            run = subprocess.run(
                                [sys.executable, "-I", "-B", "-"], input=source[1],
                                text=True, capture_output=True, cwd=work, timeout=15)
                        self.assertEqual(run.returncode, 0, run.stderr)
                        self.assertEqual(run.stdout.rstrip("\n"), expected.code)

    @unittest.skipUnless(shutil.which("bash"), "Bash 필요")
    def test_ubuntu_recipe(self):
        script = ROOT / "foundations/numa/labs/ubuntu-image.sh"
        subprocess.run(["bash", "-n", str(script)], check=True)
        text = script.read_text(encoding="utf-8")
        import yaml
        config = yaml.safe_load(text.split("cat > user-data <<EOF\n")[1].split("\nEOF")[0])
        install = config["autoinstall"]
        serial = install["storage"]["layout"]["match"]["serial"]
        self.assertIn("drive=os,serial=" + serial, text)
        self.assertEqual(install["shutdown"], "poweroff")
        boot = text.split("\nboot)\n")[1].split(";;")[0]
        self.assertIn("-snapshot", boot)
        self.assertNotRegex(boot, r"-kernel|-initrd|media=cdrom|seed\.iso")


if __name__ == "__main__":
    unittest.main()
