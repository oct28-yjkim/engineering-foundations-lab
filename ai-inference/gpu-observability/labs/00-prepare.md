# 00. 실행 환경과 재현 원장 준비

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** GPU와 도구 버전 → 다음 실행과 대조할 환경 기록

1. **Skydive에 요청** “이 문서에서 ‘GPU와 도구 버전’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** GPU와 관측 도구의 지원 여부 및 비용을 먼저 확인하세요. 실습 단계 하나를 골라 시작·종료 시각과 출력 원본을 함께 남기세요.
3. **결과 확인** **다음 실행과 대조할 환경 기록**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

**마무리 질문** 다음 실행과 비교하려면 모델과 GPU의 어떤 버전 및 설정을 남겨야 할까요?

실행기 계획 · 기본 제외 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[이전: 실습 순서](README.md) · [다음: 유휴 기준선](01-baseline.md)

GPU 사용량을 비교하려면 같은 장치에서 어떤 작업을 실행했는지 알아야 합니다. 먼저 GPU와 드라이버 버전, 실행 환경을 기록합니다. 이 경로의 명령은 WSL2 Ubuntu 또는 native Linux의 **Bash**에서 실행합니다. Windows PowerShell에 그대로 붙여 넣지 않습니다. Windows native, Ubuntu, Amazon Linux의 차이는 [플랫폼 표](../platforms.md)에서 먼저 선택합니다.

## 1. GPU와 버전 확인

Windows + WSL2 사용자만, Windows PowerShell에서 먼저 확인합니다(Ubuntu·Amazon Linux 호스트는 건너뜁니다).

```powershell
wsl --version
wsl --list --verbose
nvidia-smi
```

Linux 셸(WSL Ubuntu, Ubuntu, Amazon Linux)에서:

<!-- lab: paid tier=gpu -->
```bash
uname -a
cat /etc/os-release
nvidia-smi
docker version
docker info --format '{{json .Runtimes}}'
```

WSL에서 명령을 못 찾으면 `/usr/lib/wsl/lib/nvidia-smi`를 사용합니다. **WSL에는 Linux NVIDIA display driver를 설치하지 않습니다.** Windows driver가 GPU를 제공하며 Linux CUDA runtime/toolkit은 그 위에서 동작합니다. PyTorch wheel 실행에 nvcc가 필수는 아닙니다. [NVIDIA WSL 안내](https://docs.nvidia.com/cuda/wsl-user-guide/index.html)

Docker는 이 LAB에서 **Ubuntu 내부 Docker Engine** 하나를 사용합니다. Docker Desktop context와 혼용하지 않습니다. `docker run --rm --gpus all nvidia/cuda:12.6.3-base-ubuntu24.04 nvidia-smi`로 노출을 확인합니다. 실패하면 [NVIDIA Container Toolkit 설치 안내](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)에 따라 signed repository·toolkit·runtime을 구성한 뒤 확인합니다. 이 저장소의 부하 스크립트가 시스템 설정을 변경하지는 않습니다.

## 2. 저장소와 Python 준비

처음 clone한다면 WSL의 Linux 파일시스템에서 진행합니다. NTFS의 `/mnt/c`에서도 실행되지만 모델 로딩·작은 파일 I/O 시간이 달라질 수 있습니다.

<!-- lab: skip reason="저장소를 처음 받을 때 한 번" -->
```bash
git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git
cd engineering-foundations-lab/ai-inference/gpu-observability
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lab.txt
```

Ubuntu에서 venv 모듈이 없으면 `sudo apt-get install -y python3.12-venv`, Amazon Linux 2023은 `sudo dnf install -y python3.12 python3.12-pip`를 먼저 실행합니다. **Python 3.12 / Linux x86_64 / RTX 3050 / driver 560.94**에서 확인한 과거 호환 조합을 고정했습니다. 최신 production 권장 버전이나 전체 의존성 lock은 아닙니다. 다른 GPU·driver에서는 CUDA wheel·서버 버전의 지원표를 다시 맞춥니다.

매 새 터미널에서 저장소의 `ai-inference/gpu-observability`로 이동한 뒤 다음을 실행합니다. 모든 뒤쪽 명령의 작업 디렉터리는 이곳입니다.

<!-- lab: paid tier=gpu -->
```bash
export PY="$PWD/.venv/bin/python"
export HF_HOME="$PWD/.cache/huggingface"
export HF_HUB_DISABLE_XET=1
export LAB_RESULTS="$PWD/results"
export EMBED_REV=1110a243fdf4706b3f48f1d95db1a4f5529b4d41
export LLM_REV=7ae557604adf67be50417f59c2c2f167def9a775
mkdir -p "$LAB_RESULTS"
"$PY" -m pip freeze > "$LAB_RESULTS/packages.txt"
nvidia-smi > "$LAB_RESULTS/device.txt"
"$PY" -c 'import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available()); assert torch.cuda.is_available()'
```

모델은 공개 MiniLM와 Qwen 0.5B를 고정 revision으로 다운로드합니다. 최초 다운로드에는 인터넷·디스크 공간이 필요하고 모델 라이선스는 각 model card를 따릅니다. 모델/cache/results는 Git에서 제외합니다.

## 3. 자원·중단 계약

- 시작은 30초, 동시성 1, 작은 batch. 시간 상한은 스크립트당 300초입니다.
- 6GB GPU에서는 vLLM과 TEI를 하나씩 실행합니다. 다른 사용자의 GPU 작업을 종료하지 않습니다.
- 첫 HTTP 오류, E2E 10초 초과, 자신이 정한 VRAM 여유 미달이면 다음 조건으로 올리지 않습니다.
- `Ctrl+C` 또는 문서의 해당 프로세스/컨테이너 stop으로 중단합니다. GPU reset·MIG 변경·무제한 OOM은 하지 않습니다.
- 30초 smoke로 성능 결론을 내리지 않습니다. 정상 확인 후 같은 조건 3회, 필요하면 300초 창으로 비교합니다. warmup 안정 여부·표본 수도 남깁니다.

**완료:** [실험 원장](../templates/experiment-report.md)에 OS·driver·CUDA runtime·패키지·모델 SHA·GPU·상한 기록. CUDA가 확인되면 [01](01-baseline.md)로 이동합니다.
