"""Hadoop LAB 보조 스크립트 단위 테스트(Docker 불필요).

실행: python3 -B -m unittest discover -s data-processing/hadoop/labs -p 'test_*.py'
"""
import hashlib
import pathlib
import subprocess
import sys
import unittest
from collections import Counter

LABS = pathlib.Path(__file__).resolve().parent
JOBS = LABS / "jobs"


def run(args, data=b""):
    return subprocess.run(args, input=data, stdout=subprocess.PIPE, check=True).stdout


def mapreduce(text, combine=False):
    """맵 → (컴바이너) → 정렬 → 리듀스를 한 프로세스 안에서 흉내 냅니다."""
    mapped = run([sys.executable, str(JOBS / "wc_mapper.py")], text)
    if combine:
        mapped = run([sys.executable, str(JOBS / "wc_reducer.py")], b"".join(sorted(mapped.splitlines(True))))
    return run([sys.executable, str(JOBS / "wc_reducer.py")], b"".join(sorted(mapped.splitlines(True))))


class GenWords(unittest.TestCase):
    def test_deterministic_size(self):
        # 05·06 강의의 입력 크기(20만 줄 = 9,793,185바이트)는 시드 42에 고정됩니다.
        out = run([sys.executable, str(JOBS / "gen_words.py"), "200000"])
        self.assertEqual(len(out), 9793185)
        self.assertEqual(out.count(b"\n"), 200000)

    def test_seed_changes_output(self):
        a = run([sys.executable, str(JOBS / "gen_words.py"), "1000"])
        b = run([sys.executable, str(JOBS / "gen_words.py"), "1000", "7"])
        self.assertNotEqual(hashlib.md5(a).digest(), hashlib.md5(b).digest())

    def test_zipf_top_words(self):
        # 06 강의 상위 3단어: hadoop > spark > yarn
        out = run([sys.executable, str(JOBS / "gen_words.py"), "200000"])
        top = [w for w, _ in Counter(out.split()).most_common(3)]
        self.assertEqual(top, [b"hadoop", b"spark", b"yarn"])


class Streaming(unittest.TestCase):
    TEXT = b"b a c\na b\n\nc c a\n"

    def test_word_count(self):
        self.assertEqual(mapreduce(self.TEXT), b"a\t3\nb\t2\nc\t3\n")

    def test_combiner_same_result(self):
        # 리듀서를 컴바이너로 써도 결과가 같아야 합니다(합은 결합·교환 법칙 성립).
        self.assertEqual(mapreduce(self.TEXT, combine=True), mapreduce(self.TEXT))

    def test_corpus_counts_match_counter(self):
        text = run([sys.executable, str(JOBS / "gen_words.py"), "2000"])
        got = dict(l.split(b"\t") for l in mapreduce(text).splitlines())
        want = Counter(text.split())
        self.assertEqual({k: int(v) for k, v in got.items()}, dict(want))


class RackScript(unittest.TestCase):
    def test_mapping(self):
        # getent로 풀리지 않는 이름은 그대로 비교합니다.
        out = run(["bash", str(LABS / "conf" / "rack.sh"), "efl-hadoop-worker1-1", "worker2",
                   "efl-hadoop-worker3-1", "namenode"]).decode().split()
        self.assertEqual(out, ["/rack1", "/rack1", "/rack2", "/default-rack"])


if __name__ == "__main__":
    unittest.main()
