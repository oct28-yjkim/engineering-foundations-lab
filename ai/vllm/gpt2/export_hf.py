"""Convert this course's Linear GPT weights to HF GPT-2 and require logits parity."""
import argparse
import json
from pathlib import Path
import torch
from transformers import GPT2Config, GPT2LMHeadModel, PreTrainedTokenizerFast
from model import Config, GPT

TRANSPOSE = ("attn.c_attn.weight", "attn.c_proj.weight", "mlp.c_fc.weight", "mlp.c_proj.weight")


def convert(model):
    c = model.config
    config = GPT2Config(vocab_size=c.vocab_size, n_positions=c.n_positions,
                       n_ctx=c.n_positions, n_embd=c.n_embd, n_layer=c.n_layer,
                       n_head=c.n_head, layer_norm_epsilon=c.layer_norm_epsilon,
                       activation_function="gelu_new", resid_pdrop=0, embd_pdrop=0,
                       attn_pdrop=0, bos_token_id=0, eos_token_id=0, tie_word_embeddings=True)
    config._attn_implementation = "eager"
    hf = GPT2LMHeadModel(config).eval()
    mapped = {key: value.t().contiguous() if key.endswith(TRANSPOSE) else value
              for key, value in model.state_dict().items()}
    hf.load_state_dict(mapped, strict=True)
    return hf


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        p.error("export exists; use a new directory")
    torch.set_num_threads(2)
    # Only load this course's own checkpoint; do not unpickle arbitrary downloads.
    ckpt = torch.load(a.run/"checkpoint.pt", map_location="cpu", weights_only=True)
    model = GPT(Config(**ckpt["config"])).eval()
    model.load_state_dict(ckpt["model"], strict=True)
    tokenizer = PreTrainedTokenizerFast(tokenizer_file=str(a.run/"tokenizer.json"),
        bos_token="<|endoftext|>", eos_token="<|endoftext|>", pad_token="<|endoftext|>",
        model_max_length=model.config.n_positions)
    if len(tokenizer) != model.config.vocab_size or tokenizer.eos_token_id != 0:
        raise ValueError("tokenizer/config mismatch")
    hf = convert(model)
    errors = []
    with torch.no_grad():
        for prompt in ["The lab", "A cache stores", "A request can fail."]:
            ids = tokenizer(prompt, return_tensors="pt")["input_ids"]
            ours = model(ids)[0]
            reference = hf(ids).logits
            torch.testing.assert_close(ours, reference, atol=2e-5, rtol=2e-5)
            errors.append((ours-reference).abs().max().item())
    a.out.mkdir(parents=True)
    hf.save_pretrained(a.out, safe_serialization=True)
    tokenizer.save_pretrained(a.out)
    reloaded = GPT2LMHeadModel.from_pretrained(a.out, attn_implementation="eager").eval()
    with torch.no_grad():
        torch.testing.assert_close(model(ids)[0], reloaded(ids).logits, atol=2e-5, rtol=2e-5)
    report = {"max_abs_logit_error": max(errors), "atol": 2e-5, "rtol": 2e-5,
              "prompts": 3, "checkpoint_step": ckpt.get("step"),
              "scope": "CPU fp32 scratch -> HF + saved/reloaded HF; vLLM not tested here"}
    (a.out/"parity.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
