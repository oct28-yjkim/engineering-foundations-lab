import unittest
import torch
from model import Config, GPT
from export_hf import convert


class Tests(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(2)
        torch.manual_seed(123)
        self.model = GPT(Config(vocab_size=32, n_positions=16, n_layer=2, n_head=2, n_embd=32)).eval()

    def test_future_tokens_cannot_change_past_logits(self):
        a = torch.tensor([[1, 2, 3, 4]])
        b = torch.tensor([[1, 2, 7, 8]])
        torch.testing.assert_close(self.model(a)[0][:, :2], self.model(b)[0][:, :2], atol=0, rtol=0)

    def test_weight_tying_and_checkpoint(self):
        self.assertIs(self.model.lm_head.weight, self.model.transformer.wte.weight)
        copy = GPT(self.model.config)
        copy.load_state_dict(self.model.state_dict())
        ids = torch.tensor([[1, 2]])
        torch.testing.assert_close(self.model(ids)[0], copy(ids)[0], atol=0, rtol=0)

    def test_logits_against_independent_hf_and_bad_square_transpose(self):
        hf = convert(self.model)
        ids = torch.tensor([[1, 2, 3, 4], [4, 3, 2, 1]])
        ours = self.model(ids)[0]
        torch.testing.assert_close(ours, hf(ids).logits, atol=2e-5, rtol=2e-5)
        with torch.no_grad():
            # A square projection has the same shape when transposed incorrectly.
            hf.transformer.h[0].attn.c_proj.weight.copy_(self.model.transformer.h[0].attn.c_proj.weight)
        self.assertGreater((ours-hf(ids).logits).abs().max().item(), 1e-4)

    def test_gradients_and_fixed_batch_overfit(self):
        x = torch.tensor([[1, 2, 3, 4]])
        y = torch.tensor([[2, 3, 4, 5]])
        opt = torch.optim.AdamW(self.model.parameters(), lr=.01)
        initial = self.model(x, y)[1].item()
        for _ in range(25):
            opt.zero_grad()
            loss = self.model(x, y)[1]
            loss.backward()
            self.assertTrue(all(torch.isfinite(p.grad).all() for p in self.model.parameters() if p.grad is not None))
            opt.step()
        self.assertLess(self.model(x, y)[1].item(), initial*.25)

    def test_context_guard(self):
        with self.assertRaises(ValueError):
            self.model(torch.ones(1, 17, dtype=torch.long))


if __name__ == "__main__":
    unittest.main()
