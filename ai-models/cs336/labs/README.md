# CS336 LAB 안내

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 텍스트 분해부터 작은 언어 모델의 학습과 평가까지 직접 이어 봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 분해한 토큰의 복원 결과와 학습 전후 손실을 확인합니다. 장시간 학습과 성능 비교는 별도 과제입니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 개요](../README.md) · [학습 순서](../learning-path.md)

CS336의 과제 5개(A1~A5)는 원래 B200 GPU로 수십 시간을 씁니다. 이 폴더는 각 과제의 핵심 부품을 **CPU에서 끝까지 돌아가는 축소판**으로 다시 만들었습니다. 모든 명령은 4코어 클라우드 컨테이너(Ubuntu 24.04, PyTorch 2.15 CPU)에서 실제로 실행했고, 강의 문서의 출력은 그때의 실측입니다. 축소판은 **비용 0원**입니다. GPU로 원판을 돌리고 싶다면 아래 [비용 가이드](#gpu로-원판-과제-돌리기-비용-가이드)를 보세요.

## 준비

Ubuntu 22.04/24.04, Amazon Linux 2023 공용. 저장소 루트에서:

```bash
source ai-models/cs336/labs/env.sh
cs336_setup     # 가상환경 + PyTorch CPU 휠(약 200MB) + numpy + regex
cs336_fetch     # 과제 리포 공개 테스트 데이터 약 7MB(고정 커밋)
cs336 list
```

- 작업 폴더는 `lab-workspaces/cs336/`(gitignore)입니다. 가상환경 위치를 바꾸려면 `export CS336_VENV=/경로` 후 source.
- PyTorch CPU 휠 서버(download.pytorch.org)가 막힌 네트워크에서는 PyPI 기본 휠로 자동 전환합니다(더 크지만 CPU에서 동작).
- 데이터는 `raw.githubusercontent.com`에서 받습니다. 과제 리포가 MIT 라이선스이고 커밋을 고정해 내용이 바뀌지 않습니다.

## 과제 → LAB 대응

| 과제 | 원판(GPU) | 이 폴더(CPU) | 강의 |
| --- | --- | --- | --- |
| [A1 basics](https://github.com/stanford-cs336/assignment1-basics) | BPE, 트랜스포머·AdamW 처음부터, TinyStories·OWT 학습 | [a1/bpe.py](a1/bpe.py)(공식 정답과 병합 일치), [a1/model.py](a1/model.py), [a1/train.py](a1/train.py)(0.85M 모델 학습·생성) | 01~03 |
| [A2 systems](https://github.com/stanford-cs336/assignment2-systems) | 벤치마크·프로파일, Triton FlashAttention-2, DDP, ZeRO-1 | [a2/flash.py](a2/flash.py)(float64 정확성), [a2/ddp.py](a2/ddp.py)(gloo 4프로세스) | 05~07 |
| [A3 scaling](https://github.com/stanford-cs336/assignment3-scaling) | 학습 API(수강생 전용)로 IsoFLOP, 최적 크기 예측 | [a3/isoflops.py](a3/isoflops.py)(공식 IsoFLOP 데이터 맞추기 + CPU 소형 스윕) | 08 |
| [A4 data](https://github.com/stanford-cs336/assignment4-data) | Common Crawl 필터링 파이프라인 + 8 GPU 학습 평가 | [a4/datafilter.py](a4/datafilter.py)(추출·PII·Gopher·품질 점수·중복 제거·LSH) | 11 |
| [A5 alignment](https://github.com/stanford-cs336/assignment5-alignment) | OLMo-2 1B를 GSM8K로 SFT·GRPO | [a5/grpo.py](a5/grpo.py)(채점기, 이득 변형, 길이 편향, 표 정책 GRPO) | 12~13 |

## 명령 목록

| 강의 | 명령 | 무엇을 보나 |
| --- | --- | --- |
| 01 | `py ai-models/cs336/labs/a1/bpe.py check-reference` / `train` / `encode-file` / `show` | BPE 공식 정답 일치, 압축률 |
| 02 | `cs336 napkin`, `dtype`, `intensity`, `matmul`, `checkpoint`, `py .../a1/train.py account` | 6ND·메모리, 자료형, 산술 강도, GPT-2 XL FLOPs 구성 |
| 03 | `cs336 arch`, `zloss`, `py .../a1/train.py prepare` / `train` / `generate` | 관례 값, z-loss, 처음부터 학습·생성 |
| 04 | `cs336 linear-attn`, `moe` | 선형 어텐션 두 형태, MoE 균형 손실 |
| 05 | `cs336 wave`, `tiling`, `py .../a2/flash.py check` / `memory` | 웨이브 양자화, 타일링, FlashAttention |
| 06 | `cs336 gelu [--compile]` | 커널 합치기 효과 |
| 07 | `py .../a2/ddp.py collectives` / `bandwidth` / `ddp [--flat]` / `zero1`, `cs336 parallel` | 집합 통신, DDP, ZeRO-1, 버블·메모리 |
| 08 | `py .../a3/isoflops.py fit` / `sweep`, `cs336 mup` | 스케일링 법칙, muP |
| 09 | `cs336 kvcache`, `specdec`, `quant` | 지연·처리량, 추측 디코딩, 양자화 |
| 10 | `cs336 elo` | Bradley-Terry 점수 |
| 11 | `py .../a4/datafilter.py extract` / `pii` / `gopher` / `lmscore` / `linedup` / `minhash` / `lsh` / `mixing` | 데이터 파이프라인 부품 |
| 12~13 | `py .../a5/grpo.py sft-mask` / `grade` / `advantages` / `lengthbias` / `train --variant ...` | SFT 마스크, RLVR·GRPO |
| 14 | `cs336 clip` | CLIP·SigLIP, 이미지 토큰 수 |

## 강의 LAB 일괄 검증

강의 문서의 bash 블록을 공통 러너로 순서대로 실행하고, "예상 출력" 블록을 실제 출력과 비교합니다(규격: [LAB 표준](../../../foundations/lab-standard.md)). `lab_up`이 가상환경·데이터를 준비하고 끝나면 `lab_down`이 데이터·체크포인트를 지웁니다(가상환경은 남김, 지우려면 `CS336_PURGE=1 lab_down`). 오래 걸리는 블록(본 학습, IsoFLOP 스윕, 학습한 모델로 생성)은 `skip` 마커로 제외되어 전체 약 3~4분입니다. 시간·처리량(`ms`, `GB/s`, `tok/s`)과 1e-5 미만 오차는 비교 전에 가립니다.

```bash
python3 scripts/lab_run.py ai-models/cs336            # 전체 강의
python3 scripts/lab_run.py ai-models/cs336 07 11      # 07, 11 강의만
python3 scripts/lab_run.py ai-models/cs336 --fill 07  # 명령을 고친 뒤 예상 출력을 실측값으로 다시 채움
```

## GPU로 원판 과제 돌리기: 비용 가이드

원판 과제는 각 과제 리포의 `uv` 환경(`uv run pytest`로 테스트)과 Triton·NCCL을 씁니다. 과제 PDF가 문제마다 B200 시간을 적어 두었으므로 그 합계에 요금을 곱했습니다.

| 과제 | B200 시간(과제 PDF) | RunPod $8.99/h | Modal $6.25/h | Nebius 선점 $3.05/h |
| --- | --- | --- | --- | --- |
| A1 | 7.5(학습률 2 + 배치 1 + 절제 실험 4개 2 + OWT 2 + 기본 0.5). 리더보드 포함 시 17.5 | $67 (리더보드 포함 $157) | $47 ($109) | $23 ($53) |
| A2 | 시간 명시 없음, 약 4로 추정(벤치마크 1장, DDP·리더보드 2장) | $36 | $25 | $12 |
| A3 | 12(학습 API 예산). API는 수강생 전용이라 외부에선 같은 양을 직접 학습 | $108 | $75 | $37 |
| A4 | 16(8장 x 약 2시간, 430M 모델 8.6B 토큰) | $144 | $100 | $49 |
| A5 | 26(GRPO 2 + 학습률 4 + 프롬프트 4 + 변형 8 + 오프폴리시 8) | $234 | $163 | $79 |
| 합계 | 약 65.5(리더보드 제외) | 약 $589 | 약 $409 | 약 $200 |

- 요금 출처: RunPod는 2026-12-06 요금 페이지(B200 $8.99, H100 SXM $4.39, H100 PCIe $2.89, A100 SXM $2.19). Modal·Nebius는 [CS336 강의 페이지](https://cs336.stanford.edu/)의 2026-03-28 표(Modal은 매달 $30 무료 크레딧, Lambda $6.69, RunPod $4.99, Together $7.49는 8장 단위). 요금은 자주 바뀌므로 실행 전 확인하세요.
- 시간은 "올바르고 효율적인 구현" 기준입니다. 디버깅 시간은 빠져 있으니 1.5~2배를 잡으세요. 디버깅은 이 폴더의 CPU 축소판이나 L4($0.69/h)·RTX 4090($0.89/h) 같은 싼 GPU에서 먼저 하는 편이 경제적입니다.
- H100으로 대신하면 시간당 요금은 절반 이하지만 B200보다 느려(bf16 밀집 약 989 vs 2,250 TFLOP/s) 시간이 늘어납니다. 총액은 비슷하거나 약간 낮은 정도로 보세요.
- A4의 8장 학습은 노드 하나에 8장이 붙은 인스턴스가 필요합니다. 1장으로 줄이면 시간은 8배, 총 GPU 시간은 비슷합니다.
- 최소 경험 경로를 원하면 A1 기본 학습(0.5h)과 A5 표준 GRPO(2h)만 돌려도 됩니다. RunPod 기준 약 $22, Modal 무료 크레딧 안에서 가능합니다.

## 이 축소판의 한계

| 항목 | 원판 | 축소판 |
| --- | --- | --- |
| 모델 크기 | 수천만~10억 파라미터 | 0.85M(A1), 표 정책(A5) |
| 데이터 | TinyStories 전체·OWT·Common Crawl·GSM8K 학습 | 과제 테스트 파일(TinyStories 5MB 등) |
| 커널 | Triton GPU 커널 | PyTorch float64(정확성만) |
| 통신 | NCCL·NVLink | gloo·같은 머신 프로세스 |
| 스케일링 | B200 학습 API | 공식 IsoFLOP 데이터 + CPU 스윕 |
| 정렬 | OLMo-2 1B + vLLM | 한 자리 덧셈 장난감 과제 |

축소판의 목적은 "알고리즘이 맞게 배선되었는지"와 "강의 공식이 숫자로 맞는지"를 확인하는 것입니다. 손실 값 자체를 원판과 비교하지 마세요.
