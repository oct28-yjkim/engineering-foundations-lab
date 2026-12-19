"""paper_checks.py 단위 테스트. 저장소 루트에서:
python3 -B -m unittest discover -s ai-models/llm-paper-lab/labs -p "test_*.py" -v
"""

import contextlib
import io
import math
import unittest

import paper_checks as pc


def run_quiet(name: str) -> int:
    with contextlib.redirect_stdout(io.StringIO()):
        return pc.main([name])


class CommandTests(unittest.TestCase):
    def test_every_command_passes(self):
        for name in pc.COMMANDS:
            with self.subTest(command=name):
                self.assertEqual(run_quiet(name), 0)

    def test_all_reports_every_command(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(pc.main(["all"]), 0)
        self.assertIn(f"{len(pc.COMMANDS)}/{len(pc.COMMANDS)} PASS", buf.getvalue())


class FormulaTests(unittest.TestCase):
    def test_chinchilla_optimum_satisfies_first_order_condition(self):
        n, d = pc.chinchilla_optimum(1e22)
        c = pc.CHINCHILLA
        self.assertAlmostEqual(6 * n * d, 1e22, delta=1e10)
        self.assertAlmostEqual(c["alpha"] * c["A"] * n ** -c["alpha"],
                               c["beta"] * c["B"] * d ** -c["beta"], places=12)

    def test_quant_bits_match_qlora_text(self):
        self.assertEqual(pc.quant_bits(), 0.5)
        self.assertAlmostEqual(pc.quant_bits(double=True), 0.1270, places=4)

    def test_online_softmax_merge_is_associative_with_empty_block(self):
        b = pc.block_stats([1.0, 3.0], [[1.0, 2.0], [3.0, 4.0]])
        merged = pc.merge_stats(pc.block_stats([], []), b)
        self.assertEqual(merged, b)

    def test_speculative_preserves_target_and_detects_wrong_resampling(self):
        p, q = [0.5, 0.5, 0.0], [0.0, 0.2, 0.8]
        _, final = pc.spec_final(p, q)
        self.assertTrue(all(abs(a - b) < 1e-12 for a, b in zip(final, p)))
        _, wrong = pc.spec_final(p, q, fix_residual=False)
        self.assertGreater(max(abs(a - b) for a, b in zip(wrong, p)), 0.1)

    def test_rag_sequence_and_token_differ(self):
        seq, tok = pc.rag_values([0.5, 0.5], [[0.9, 0.1], [0.1, 0.9]])
        self.assertAlmostEqual(seq, 0.09)
        self.assertAlmostEqual(tok, 0.25)

    def test_vote_contract(self):
        self.assertEqual(pc.vote(["1/2"])[0], "ABSTAIN(파싱 실패)")
        self.assertEqual(pc.vote(["3", "3.0", "4"])[0], "3")
        self.assertEqual(pc.vote(["A", "B"])[0], "ABSTAIN(동률)")

    def test_agent_rejects_before_execution(self):
        status, trace = pc.run_agent([{"tool": "shell", "args": {"cmd": "ls"}}])
        self.assertEqual(status, "REJECTED")
        self.assertIn("허용 목록 밖", trace[0])

    def test_toolformer_filter_uses_min_of_two_baselines(self):
        self.assertEqual(pc.toolformer_keep(2.0, 1.1, 1.2, 0.5), (math.fsum([1.1, -1.2]), False))
        self.assertTrue(pc.toolformer_keep(2.0, 1.8, 1.2, 0.5)[1])

    def test_checker_rejects_duplicate_keys_and_fake_sources(self):
        allowed = {"doc-1"}
        self.assertFalse(pc.check_response('{"answer":"x","answer":"y","source_ids":["doc-1"],"abstain":false}', allowed)[0])
        self.assertFalse(pc.check_response('{"answer":"x","source_ids":["doc-2"],"abstain":false}', allowed)[0])
        self.assertTrue(pc.check_response('{"answer":"x","source_ids":["doc-1"],"abstain":false}', allowed)[0])


if __name__ == "__main__":
    unittest.main()
