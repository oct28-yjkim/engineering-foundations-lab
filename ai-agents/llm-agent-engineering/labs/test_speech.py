"""Check the published voice examples without downloading models."""
import json
import unittest
import unicodedata
import wave

import speech


class SpeechTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads((speech.AUDIO / "record.json").read_text(encoding="utf-8"))

    def test_normalized_request(self):
        heard = self.record["transcript"]
        self.assertNotEqual(heard, speech.REQUEST)
        self.assertEqual(speech.normalize(unicodedata.normalize("NFD", heard)),
                         speech.normalize(speech.REQUEST))
        self.assertEqual(len(speech.normalize(heard)), 14)

    def test_only_supported_request_starts_workshop(self):
        self.assertEqual(speech.answer(self.record["transcript"]), self.record["reply"])
        for other in ("배송지 테스트 결과를 알려 주세요.", "", "주문을 취소해 주세요."):
            with self.subTest(text=other):
                self.assertEqual(speech.answer(other), "다시 말씀해 주세요.")

    def test_character_edits(self):
        for observed, expected in [("세건", 0), ("건", 1), ("세건더", 1), ("색건", 1), ("", 2)]:
            self.assertEqual(speech.edits("세건", observed), expected)
        with self.assertRaises(ValueError):
            speech.compare("세 건", " . ")

    def test_recorded_transcripts(self):
        ref = speech.normalize(self.record["reply"])
        self.assertEqual(len(ref), 17)
        for file, count in {"answer.wav": 1, "fast.wav": 2}.items():
            text = self.record["read_back"][file]
            self.assertEqual(speech.edits(ref, speech.normalize(text)), count)

    def test_example_audio(self):
        for name, seconds in {"request.wav": 3.065, "answer.wav": 3.622, "fast.wav": 2.995}.items():
            path = speech.AUDIO / name
            with self.subTest(file=name), wave.open(str(path), "rb") as wav:
                self.assertEqual((wav.getnchannels(), wav.getsampwidth(), wav.getframerate()),
                                 (1, 2, 44100))
                self.assertEqual(len(wav.readframes(wav.getnframes())), wav.getnframes() * 2)
                self.assertAlmostEqual(speech.duration(path), seconds, places=3)
