# 효율적 AI LAB 안내

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 한 번에 처리하는 요청 수가 처리량과 개별 응답 시간에 주는 영향을 구분합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 같은 입력으로 배치 크기를 바꿔 초당 처리 건수와 요청당 지연을 각각 기록하세요. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 개요](../README.md) · [학습 순서](../learning-path.md)

모든 LAB은 [eff.py](eff.py) 한 파일로 돌아갑니다. 85만 파라미터 바이트 단위 GPT(4층·폭 128·4헤드·RoPE·문맥 256)를 이 저장소의 마크다운으로 CPU에서 학습한 뒤, 같은 모델에 프루닝·양자화·KV 캐시·StreamingLLM·증류·LoRA를 직접 걸어 품질(bpb)과 속도를 잽니다. GPU·API 키가 필요 없고 **비용은 0원**입니다.

## 준비

Ubuntu 22.04/24.04, Amazon Linux 2023 공용. 저장소 루트에서:

```bash
python3 -c "import torch" 2>/dev/null || python3 -m pip install torch==2.15.0
source ai-inference/efficient-ai/labs/env.sh
eff list
```

- python3가 없다면 Ubuntu `sudo apt-get install -y python3 python3-pip`, Amazon Linux `sudo dnf install -y python3 python3-pip`.
- PyTorch 설치는 디스크 약 1~2GB. CPU 전용 휠을 원하면 `--index-url https://download.pytorch.org/whl/cpu`(망에서 막히면 기본 PyPI 휠도 CPU에서 동작).
- 스레드 수는 `EFF_THREADS`(기본 4)로 바꿉니다. 속도 수치는 CPU마다 다르니 상대 비율을 보세요.

## 명령 목록

| 강의 | 명령 | 무엇을 보나 | 시간 |
| --- | --- | --- | --- |
| 00 | `eff train`, `eff profile` | 모델 학습, 파라미터·메모리·prefill/decode 속도 | 약 4분 / 수 초 |
| 01 | `eff prune --global --two-four`, `eff prune --finetune 150`, `eff prune-speed` | 희소율별 bpb, 미세조정 회복, 희소 커널 속도 | 각 수십 초 |
| 02 | `eff quant --method tensor channel group awq`, `eff int8-speed` | 비트·세분도별 bpb, CPU INT8 속도 | 각 수십 초 |
| 03 | `eff nas`, `eff distill` | 지연 예산 안 구조 탐색, KD 유무 | 수 초 / 약 1분 |
| 04 | `eff tinyml --res 160` | MobileNetV2 층별 활성 메모리, 패치 추론 피크 | 즉시 |
| 05 | `eff kv-size`, `eff kv-decode` | 공개 모델 KV 캐시 크기, 캐시 유무 속도 | 즉시 / 수 초 |
| 06 | `eff outlier`, `eff quant --method awq` | 이상치와 W8A8 오차(LLM.int8·SmoothQuant), AWQ | 즉시 / 수십 초 |
| 07 | `eff lora --rank 2 8` | LoRA vs 전체 미세조정(새 도메인 = 저장소 *.py) | 약 2분 |
| 08 | `eff stream --window 32 --sinks 1`, `eff sink` | 창·sink+창·재계산 비교, 층별 첫 토큰 어텐션 | 각 수 초 |
| 09 | `eff vit --res 224 1024` | ViT 해상도별 어텐션 비중 | 즉시 |
| 10 | `eff zero --params 70 --gpus 64`, `eff allreduce` | ZeRO 단계별 메모리, gloo all-reduce 실측 | 즉시 / 수 초 |

각 명령은 `--help`로 인자를 봅니다. 예: `eff quant --help`.

## 파일

| 파일 | 역할 |
| --- | --- |
| [eff.py](eff.py) | 모델·학습·모든 실험 명령 |
| [env.sh](env.sh) | `eff` 함수, 스레드 수, 의존성 안내, `lab_up`·`lab_check`·`lab_down` |
| [lab.yaml](lab.yaml) | LAB 메타데이터(비용·검증 상태·CI 범위) |

작업 파일은 `lab-workspaces/efficient-ai/`(gitignore)에만 씁니다. 지우려면 `rm -rf lab-workspaces/efficient-ai`.

## 검증

저장소 루트에서 공통 러너로 실행합니다([LAB 표준](../../../foundations/lab-standard.md)).

```bash
python3 scripts/lab_run.py ai-inference/efficient-ai               # 전체 강의(약 15분) + 예상 출력 비교
python3 scripts/lab_run.py ai-inference/efficient-ai --mode smoke  # lab_up → lab_check(약 30초) → lab_down
```

`lab_check`는 임시 폴더에 30스텝짜리 모델을 만들어 학습·프로파일·양자화·프루닝과 계산 명령을 한 번씩 돌립니다. CI는 GitHub 러너에서 전체 실행이 20분을 넘어 smoke만 돌립니다. `lab_down`은 `lab-workspaces/efficient-ai`를 지웁니다.

## 실제 모델로 넘어가려면

이 LAB은 현상의 방향을 작은 모델로 확인하는 용도입니다. 실제 7B급 모델의 AWQ·FP8·PagedAttention은 [vLLM 코스](../../vllm/README.md)에서 GPU로 확인합니다. 클라우드 GPU 비용은 [GPU 용량 계획](../../../ai-mlops/gpu-capacity-planning/README.md)의 요금표로 미리 계산하세요.
