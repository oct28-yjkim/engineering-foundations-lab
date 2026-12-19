"""Train a real tiny random-initialized decoder on the included synthetic text."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import torch
from tokenizers import ByteLevelBPETokenizer
from model import Config, GPT


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--steps", type=int, default=200)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    a = p.parse_args()
    if not 1 <= a.steps <= 10000:
        p.error("steps must be 1..10000")
    if a.out.exists():
        p.error("output exists; use a new directory")
    random.seed(a.seed)
    torch.manual_seed(a.seed)
    torch.set_num_threads(2)
    corpus = Path(__file__).with_name("data.txt").read_text(encoding="utf-8")
    lines = corpus.splitlines()
    train_text, val_text = "\n".join(lines[:-4]), "\n".join(lines[-4:])
    tok = ByteLevelBPETokenizer()
    tok.train_from_iterator([train_text], vocab_size=300, min_frequency=2,
                            special_tokens=["<|endoftext|>"])
    c = Config(vocab_size=tok.get_vocab_size())
    train_ids = torch.tensor(tok.encode(train_text).ids, dtype=torch.long)
    val_ids = torch.tensor(tok.encode(val_text).ids, dtype=torch.long)
    length = 32
    if min(len(train_ids), len(val_ids)) <= length:
        raise ValueError("both splits need at least 33 tokens")
    model = GPT(c).to(a.device)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=.01)
    def batch(ids, count=4):
        starts = torch.randint(len(ids)-length, (count,))
        x = torch.stack([ids[i:i+length] for i in starts]).to(a.device)
        y = torch.stack([ids[i+1:i+length+1] for i in starts]).to(a.device)
        return x, y
    eval_x, eval_y = batch(val_ids)
    with torch.no_grad():
        initial = model(eval_x, eval_y)[1].item()
    losses = []
    for step in range(a.steps):
        model.train()
        _, loss = model(*batch(train_ids))
        if not torch.isfinite(loss):
            raise RuntimeError("non-finite loss")
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if step % 20 == 0 or step == a.steps-1:
            losses.append({"step": step+1, "train_loss": loss.item()})
    model.eval()
    with torch.no_grad():
        final = model(eval_x, eval_y)[1].item()
    a.out.mkdir(parents=True)
    tok.save(str(a.out/"tokenizer.json"))
    model.cpu()
    checkpoint = model.checkpoint()
    checkpoint.update(step=a.steps, seed=a.seed, optimizer=opt.state_dict(),
                      torch_rng_state=torch.get_rng_state())
    torch.save(checkpoint, a.out/"checkpoint.pt")
    report = {"kind": "synthetic-tiny-training", "seed": a.seed, "steps": a.steps,
              "device": a.device, "corpus_sha256": hashlib.sha256(corpus.encode()).hexdigest(),
              "split": "last 4 lines held out; tokenizer trained on training split only",
              "train_tokens": len(train_ids), "val_tokens": len(val_ids),
              "parameters": sum(p.numel() for p in model.parameters()),
              "initial_val_loss": initial, "final_val_loss": final, "losses": losses}
    (a.out/"training.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
