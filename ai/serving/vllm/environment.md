# vLLM 환경과 첫 설치

[코스](README.md) · [LAB](labs/README.md)

명령은 **Ubuntu 24.04 WSL2 또는 Linux의 Bash**, 저장소 루트 기준입니다. Windows PowerShell에 그대로 붙여 넣지 않습니다. 소스/모델은 가능하면 WSL Linux filesystem에 둡니다. GPU 실습에는 Docker Desktop WSL2 backend 또는 NVIDIA Container Toolkit이 구성된 Linux Docker가 필요합니다.

## 1. 환경 선택과 사전 확인

| 환경 | 이 과정의 역할 |
| --- | --- |
| Windows + WSL2 | 로컬 GPU vLLM 권장 경로. Windows NVIDIA driver를 사용 |
| 네이티브 Linux | GPU 서버·운영·다중 GPU 실습 경로 |
| Vagrant + VirtualBox | CPU·Kubernetes 제어 실습 가능. CUDA passthrough를 기본 경로로 두지 않음 |
| kind/minikube | llm-d simulator 가능. GPU 할당은 별도 설정과 검증 필요 |

32GB RAM·6GB VRAM급 PC는 작은 모델부터 시도할 출발점입니다. 6GB라는 수치만으로 현재 driver·runtime 호환이나 기동 성공을 보장하지 않습니다. vLLM 0.34의 공식 CUDA wheel은 CUDA 12.9 기반이며 Linux·Python 3.11–3.14·compute capability 7.5+를 요구합니다. **기존 560 계열 driver가 그대로라면 새 runtime 요구 사항을 먼저 대조**합니다. `nvidia-smi`의 CUDA 표시는 설치된 toolkit 버전이 아닙니다. WSL 안에 Linux NVIDIA driver를 중복 설치하지 않습니다. [공식 설치 소스](https://github.com/vllm-project/vllm/blob/v0.34.0/docs/getting_started/installation/gpu.cuda.inc.md) · [NVIDIA WSL](https://docs.nvidia.com/cuda/wsl-user-guide/index.html)

```bash
mkdir -p ai/serving/vllm/runs
uname -a
nvidia-smi
docker version
docker info
docker run --rm --gpus all --entrypoint python vllm/vllm-openai:v0.34.0 \
  -c 'import torch; x=torch.ones(8,device="cuda"); print(torch.__version__,torch.version.cuda,torch.cuda.get_device_name(),(x@x).item())'
docker image inspect vllm/vllm-openai:v0.34.0 --format '{{json .RepoDigests}}' \
  > ai/serving/vllm/runs/image-digest.json
```

CUDA tensor 결과가 `8.0`이고 장치가 의도한 GPU인지 확인합니다. 실패하면 driver/container integration을 고친 뒤 다시 검사합니다. 모델 서버의 옵션을 바꿔 이 단계의 오류를 숨기지 않습니다. 다운로드 image가 크므로 디스크 여유 30GB 이상을 출발 예산으로 잡고 실제 사용량을 확인합니다.

## 2. 공개 GPT-2 snapshot 준비

다운로드용 venv는 GPU engine과 분리합니다. 기본은 공개 모델이므로 token이 필요 없습니다.

```bash
python3 -m venv ai/serving/vllm/.venv
source ai/serving/vllm/.venv/bin/activate
python -m pip install huggingface-hub==0.36.2 transformers==4.57.3 tokenizers==0.22.1
python ai/serving/vllm/scripts/download_model.py \
  --revision 607a30d783dfa663caf39e06633721c8d4cfcd7e --out ai/serving/vllm/runs/gpt2-public
sha256sum ai/serving/vllm/runs/gpt2-public/config.json ai/serving/vllm/runs/gpt2-public/tokenizer.json \
  ai/serving/vllm/runs/gpt2-public/model.safetensors > ai/serving/vllm/runs/model-hashes.txt
bash ai/serving/vllm/scripts/serve.sh ai/serving/vllm/runs/gpt2-public off
```

foreground에서 startup 로그를 읽습니다. 다른 터미널에서 `/health`, `/v1/models`, 첫 completion을 확인합니다. 성공 시 `lab-model`이라는 API 이름이 `/model` 경로에 연결됩니다. script는 context 128·최대 동시 sequence 4·KV budget 256MiB·eager를 사용합니다. 이는 작은 실습 설정이고 최고 처리량 설정이 아닙니다. GPT-2 원본 position 한도는 1024이며 이 LAB은 128로 더 줄입니다.

## 3. Docker 없이 직접 설치하는 선택 경로

GPU driver와 공식 wheel 조건을 만족하는 **새 Linux venv**에서만 수행합니다. 다른 PyTorch 환경에 덮어 설치하지 않습니다.

```bash
python3 -m venv ai/serving/vllm/runs/engine-venv
source ai/serving/vllm/runs/engine-venv/bin/activate
python -m pip install 'vllm==0.34.0' --extra-index-url https://download.pytorch.org/whl/cu129
vllm download-kernels
vllm --version
vllm serve ai/serving/vllm/runs/gpt2-public --served-model-name lab-model \
  --host 127.0.0.1 --port 8000 --dtype float16 --max-model-len 128 \
  --max-num-seqs 4 --kv-cache-memory-bytes 268435456 --enforce-eager \
  --generation-config vllm --no-enable-prefix-caching
```

이 코스의 CPU 학습 venv에는 vLLM을 설치하지 않습니다. CPU 추론 backend를 추가하려면 [공식 CPU 설치](https://docs.vllm.ai/en/latest/getting_started/installation/cpu/)의 ISA·image·dtype 조건을 따로 확인합니다. 일반 Windows Python에서 CUDA wheel을 설치하는 방법은 아닙니다.

정리는 `docker stop vllm-lab` 또는 foreground `Ctrl+C`입니다. 모델 snapshot과 결과는 남습니다. 재시작 전 `docker ps -a --filter name=vllm-lab`로 기존 컨테이너를 확인합니다.
