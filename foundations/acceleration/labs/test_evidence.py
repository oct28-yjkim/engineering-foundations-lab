"""Check recorded experiments and refuse incomplete or unequal comparisons."""
import csv
import io
from contextlib import redirect_stdout
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from compare import summarize
from storage import fio_ab


ROOT = Path(__file__).resolve().parent
CRC = (ROOT / "evidence/crc/runs.csv").read_text(encoding="utf-8")


class EvidenceTests(unittest.TestCase):
    def test_crc_summary(self):
        out = io.StringIO()
        with redirect_stdout(out):
            summarize(CRC)
        self.assertIn("throughput_ratio=20.18", out.getvalue())

    def test_invalid_trials(self):
        for record in (CRC.replace("f38c05f0", "00000000", 1),
                       CRC.replace("16777216", "1", 1),
                       CRC.replace("1,2,sse42", "1,2,table", 1),
                       "\n".join(CRC.splitlines()[:-1])):
            with self.subTest(record=record[:100]), self.assertRaises(ValueError):
                summarize(record)

    def test_fio_trials(self):
        with (ROOT / "evidence/fio/runs.csv").open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 12)
        for i, row in enumerate(rows):
            pair, order = divmod(i, 2)
            self.assertEqual((int(row["pair"]), int(row["order"])), (pair + 1, order + 1))
            self.assertEqual(row["engine"], fio_ab.ENGINES[(pair % 2) ^ order])
            self.assertEqual(int(row["bytes"]), fio_ab.SIZE)
        for name, expected in zip(fio_ab.ENGINES, (75855, 65951)):
            self.assertEqual(round(median(float(r["iops"]) for r in rows if r["engine"] == name)), expected)

    def test_partial_write_is_cleaned_up(self):
        with TemporaryDirectory() as tmp, patch.object(fio_ab.subprocess, "check_output", return_value="fio-3.36"), \
                patch.object(fio_ab.shutil, "disk_usage") as disk, \
                patch.object(fio_ab.os, "urandom", side_effect=OSError("simulated write failure")):
            disk.return_value.free = 1024**3
            with self.assertRaisesRegex(OSError, "simulated write failure"):
                fio_ab.compare("fio", Path(tmp))
            self.assertFalse((Path(tmp) / "sample.bin").exists())

    def test_cpu_checksums(self):
        lines = (ROOT / "build/cpu-pair-wsl.txt").read_text(encoding="utf-8").splitlines()
        trials = [line.split() for line in lines if line[0].isdigit()]
        self.assertEqual(len(trials), 12)
        self.assertEqual(len({fields[-1] for fields in trials}), 1)
        for _, mode, a, b, *_ in trials:
            self.assertEqual(a == b, mode == "shared")


if __name__ == "__main__":
    unittest.main()
