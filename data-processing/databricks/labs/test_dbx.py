"""dbx.py의 Spark 없이 도는 부분(SQL 나누기·매개변수·로그 요약) 단위 테스트."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dbx  # noqa: E402


class SplitSql(unittest.TestCase):
    def test_semicolons_inside_quotes_and_comments(self):
        text = "SELECT 'a;b' AS x; -- c; d\nSELECT `w;z` FROM t;\n\nSELECT 3"
        self.assertEqual(dbx.split_sql(text), ["SELECT 'a;b' AS x", "SELECT `w;z` FROM t", "SELECT 3"])

    def test_empty_statements_dropped(self):
        self.assertEqual(dbx.split_sql(";;\n-- only comment\n;"), [])


class Bind(unittest.TestCase):
    def test_named_parameter_becomes_literal(self):
        out = dbx.bind("CREATE TABLE IDENTIFIER(:t) AS SELECT ':t' AS k", {"t": "c.s.x"})
        self.assertEqual(out, "CREATE TABLE IDENTIFIER('c.s.x') AS SELECT ':t' AS k")

    def test_quote_escaped_and_unknown_kept(self):
        self.assertEqual(dbx.bind("SELECT :a, :b", {"a": "it's"}), "SELECT 'it''s', :b")


class Fmt(unittest.TestCase):
    def test_values(self):
        self.assertEqual(dbx.fmt(None), "NULL")
        self.assertEqual(dbx.fmt(True), "true")
        self.assertEqual(dbx.fmt([1, None]), "[1, NULL]")
        self.assertEqual(dbx.fmt({"a": 1}), "{a -> 1}")


class Log(unittest.TestCase):
    def test_summary(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "_delta_log"))
            actions = [
                {"commitInfo": {"operation": "WRITE"}},
                {"add": {"path": "part-00001-0b7014e7-4e8b-44a3-9862-7ebc8a336eed-c000.snappy.parquet",
                         "stats": json.dumps({"numRecords": 2})}},
                {"remove": {"path": "part-00000-aaaa.parquet"}},
                {"txn": {"appId": "q1", "version": 3}},
            ]
            with open(os.path.join(d, "_delta_log", "00000000000000000001.json"), "w") as f:
                f.write("\n".join(json.dumps(a) for a in actions) + "\n")
            buf = io.StringIO()
            with redirect_stdout(buf):
                dbx.cmd_log([d])
            self.assertEqual(buf.getvalue().strip(),
                             "v1: op=WRITE ; add part-00001 rows=2 ; remove part-00000 ; txn app=q1 v=3")


if __name__ == "__main__":
    unittest.main()
