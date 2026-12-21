import io
import re
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from desk import example, incoming, lookup, route, timing


class BookshopTests(unittest.TestCase):
    def test_menu(self):
        self.assertEqual(incoming("2"), "shipping / queued")
        self.assertEqual(incoming("9"), "ask-again")

    def test_closed_before_capacity(self):
        self.assertEqual(incoming("1", opened=False, full=True), "returns / closed")
        self.assertEqual(incoming("1", full=True), "returns / at-capacity")

    def test_queue_channel(self):
        self.assertEqual(route("CHAT", allowed=("VOICE",)), "wait-channel")
        self.assertEqual(route("VOICE", allowed=("VOICE",)), "offer")

    def test_status_and_capacity(self):
        self.assertEqual(route("CHAT", available=False), "wait-status")
        self.assertEqual(route("CHAT", free=0), "wait-capacity")
        self.assertEqual(route("CHAT", free=1), "offer")

    def test_verified_order(self):
        self.assertEqual(lookup("B-102", authorized=True), "P2-v2 / 3 days")

    def test_no_default_policy(self):
        self.assertEqual(lookup("B-102", authorized=False, timeout=True), "verify")
        self.assertEqual(lookup("B-102", authorized=True, timeout=True), "handoff")
        self.assertEqual(lookup("B-999", authorized=True), "handoff")

    def test_missing_queue_and_zero_wait(self):
        record = {"InitiationTimestamp": "2026-12-01T23:59:55+00:00"}
        self.assertEqual(timing(record), (None, None, None))
        stamp = "2026-12-02T00:00:05+00:00"
        record["Queue"] = {"EnqueueTimestamp": stamp}
        self.assertEqual(timing(record), (10, None, None))
        record["Queue"]["DequeueTimestamp"] = stamp
        self.assertEqual(timing(record), (10, 0, None))

    def test_invalid_order(self):
        with self.assertRaises(ValueError):
            timing({"InitiationTimestamp": "2026-12-01T10:00:30+00:00",
                    "Queue": {"EnqueueTimestamp": "2026-12-01T10:00:00+00:00"}})

    def test_published_results(self):
        lessons = Path(__file__).resolve().parents[1] / "lessons"
        for key in ("01", "02", "03", "04"):
            with self.subTest(lesson=key):
                article, = lessons.glob(f"{key}-*.md")
                body = article.read_text(encoding="utf-8")
                expected, = re.findall(r"```text\n(.*?)\n```", body, re.S)
                with redirect_stdout(io.StringIO()) as output:
                    example(key)
                self.assertEqual(output.getvalue(), expected + "\n")
