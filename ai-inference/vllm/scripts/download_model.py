"""Resolve once, download exact HF commit, and record provenance for the lab."""
import argparse
import json
from pathlib import Path
from huggingface_hub import HfApi, snapshot_download

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--repo", default="openai-community/gpt2")
p.add_argument("--revision", default="main")
p.add_argument("--out", type=Path, required=True)
a = p.parse_args()
if a.out.exists():
    p.error("use a new output directory")
sha = HfApi().model_info(a.repo, revision=a.revision).sha
snapshot_download(a.repo, revision=sha, local_dir=a.out,
                  allow_patterns=["*.json", "*.safetensors", "merges.txt", "vocab.json", "*.model"])
(a.out/"source.json").write_text(json.dumps({"repo": a.repo, "revision": sha}, indent=2), encoding="utf-8")
print(sha)
