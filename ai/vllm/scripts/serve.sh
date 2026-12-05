#!/usr/bin/env bash
set -euo pipefail
# Usage: bash scripts/serve.sh /absolute/path/to/HF-model [on|off]
model_dir=$(realpath "${1:?provide a local Hugging Face model directory}")
cache_mode=${2:-off}
[[ -f "$model_dir/config.json" && -f "$model_dir/tokenizer.json" ]] || {
  echo 'Need config.json, tokenizer.json and model weights from the same export.' >&2; exit 1;
}
case "$cache_mode" in
  on) cache_flag=--enable-prefix-caching ;;
  off) cache_flag=--no-enable-prefix-caching ;;
  *) echo 'cache mode must be on or off' >&2; exit 1 ;;
esac
docker info >/dev/null
# Fixed KV budget avoids claiming almost all VRAM on a shared desktop GPU.
# Container name conflicts are intentional: inspect/stop the old lab first.
exec docker run --rm --name vllm-lab --gpus all \
  -p 127.0.0.1:8000:8000 --shm-size=1g \
  --mount "type=bind,src=$model_dir,dst=/model,readonly" \
  vllm/vllm-openai:v0.34.0 \
  --model /model --served-model-name lab-model --dtype float16 \
  --max-model-len 128 --max-num-seqs 4 --max-num-batched-tokens 128 \
  --kv-cache-memory-bytes 268435456 --enforce-eager \
  --generation-config vllm "$cache_flag"
