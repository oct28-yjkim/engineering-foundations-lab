# CS336 — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 학습 전에 토큰 수와 자원량을 왜 계산할까?

**Why count tokens before starting a training run?**

**해설 / Reading**　기초 / Basic

문서 수가 같아도 평균 길이가 두 배라면 처리할 토큰 수가 달라집니다. 배치 하나의 토큰 수를 고정해도 전체 반복 횟수는 늘 수 있습니다.

With the same number of documents, doubling average length changes the token budget. A fixed batch size in tokens can still mean more steps.

패딩으로 채운 자리까지 계산하는 구현이라면 유효 토큰 수와 실제 연산량이 어긋납니다. 둘을 나눠 적으세요.

If the implementation processes padding, useful tokens and actual work diverge. Track both.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

병렬화 방식에 따라 나뉘는 계산과 통신 비용을 비교한다.

Compare computation and communication across parallelization strategies.

[과제 자료 / Exercise material](lessons/07-parallelism.md) · [원리 더 읽기 / Further reading](lessons/02-resource-accounting.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

강의는 원 강의 순서를 따르되, 같은 주제를 이어서 다룬 강의 두 개는 하나로 묶었습니다(L7+L8 병렬화, L9+L11 스케일링, L13+L14 데이터). 강의마다 아래 틀을 씁니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 |
| 2 | 구조 | 구성 요소와 연결(다이어그램) |
| 3 | 동작 흐름 | 학습 한 스텝·요청 하나가 처리되는 순서(시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 설계 선택과 대표 모델 |
| 5 | LAB | 복사해 실행하는 bash 명령과 실제 출력 |
| 6 | 제약사항 | 무엇이 안 되고 왜 그런가 |
| 7 | 문제 해결 | 증상별 원인·처방 |
| 8 | 확인 문제 | 접어 둔 답과 함께 |

## 2. 준비(한 번만, 약 5분, 0원)

Ubuntu·Amazon Linux 공용 bash, python3. 저장소 루트에서:

```bash
source ai-models/cs336/labs/env.sh
cs336_setup
cs336_fetch
cs336 list
```

## 3. 진행 순서(주 2강 기준 7주)

| 주 | 강의 | 시간(영상 + LAB) | 끝났다는 기준 |
| --- | --- | --- | --- |
| 1 | [01 개요와 토큰화](lessons/01-overview-tokenization.md) | 약 3시간 | 내 BPE가 공식 정답과 병합 순서까지 일치 |
| 1 | [02 자원 계산](lessons/02-resource-accounting.md) | 약 3시간 | 70B·15T 학습 일수와 8장 최대 모델을 냅킨으로 계산 |
| 2 | [03 구조와 하이퍼파라미터](lessons/03-architecture-hyperparameters.md) | 약 4시간(학습 15분 포함) | 처음부터 만든 모델로 문장 생성, 과적합 점검 습관 |
| 2 | [04 어텐션 대안과 MoE](lessons/04-attention-alternatives-moe.md) | 약 2시간 | 선형 어텐션 이중성, 균형 손실 의미 |
| 3 | [05 GPU와 TPU](lessons/05-gpus-tpus.md) | 약 3시간 | 루프라인 판정, Flash 순전파·역전파 직접 검증 |
| 3 | [06 커널과 Triton](lessons/06-kernels-triton.md) | 약 2시간 | 커널 합치기가 빠른 이유를 바이트로 설명 |
| 4 | [07 병렬화](lessons/07-parallelism.md) | 약 4시간 | DDP·ZeRO-1 직접 구현 결과가 단일 학습과 일치 |
| 4 | [08 스케일링 법칙](lessons/08-scaling-laws.md) | 약 4시간(스윕 약 1시간) | IsoFLOP로 최적 크기 법칙 맞추기 |
| 5 | [09 추론](lessons/09-inference.md) | 약 2시간 | 배치별 지연·처리량, 추측 디코딩 분포 보존 |
| 5 | [10 평가](lessons/10-evaluation.md) | 약 2시간 | 벤치마크별 약점, Elo 추정 |
| 6 | [11 데이터](lessons/11-data.md) | 약 3시간 | 필터 파이프라인 부품을 모두 돌리고 LSH 문턱 조절 |
| 6 | [12 SFT와 RLHF](lessons/12-sft-rlhf.md) | 약 2시간 | 응답 마스크, DPO 손실의 함정 |
| 7 | [13 RLVR과 GRPO](lessons/13-rlvr-grpo.md) | 약 3시간 | GRPO 변형별 이득 계산, 장난감 RLVR 학습 |
| 7 | [14 멀티모달](lessons/14-multimodal.md) | 약 2시간 | CLIP·SigLIP 차이, 이미지 토큰 비용 |

원 강의의 초청 강연 L18(Daniel Selsam), L19(Dan Fu)는 공개 자료가 없어 코스에 넣지 않았습니다. 영상은 재생목록에서 볼 수 있습니다.

## 4. 과제 원판까지 가려면

1. 각 과제 리포를 clone하고 `uv run pytest`로 테스트를 돌립니다. 테스트는 GPU 없이도 대부분 돌아갑니다(A2 Triton 테스트 제외).
2. 이 코스 LAB 코드를 참고하되 과제의 어댑터(`tests/adapters.py`) 형식에 맞춰 다시 작성합니다.
3. GPU 실험은 [비용 가이드](labs/README.md#gpu로-원판-과제-돌리기-비용-가이드)로 예산을 정한 뒤 진행합니다.

## 5. 강의 LAB 일괄 검증

강의 문서의 bash 블록을 공통 러너로 모두 실행하고, "예상 출력" 블록을 실제 출력과 비교합니다(약 3~4분, 규격: [LAB 표준](../../foundations/lab-standard.md)).

```bash
python3 scripts/lab_run.py ai-models/cs336            # 전체 강의
python3 scripts/lab_run.py ai-models/cs336 05         # 05 강의만
python3 scripts/lab_run.py ai-models/cs336 --fill 05  # 명령을 고친 뒤 예상 출력을 실측값으로 다시 채움
```

## 6. 다음 단계

- 논문 재현: [LLM 논문 실험](../llm-paper-lab/README.md)
- 실제 GPU 클러스터: [분산 학습](../../ai-mlops/distributed-training/README.md), [클라우드 GPU 서빙](../../ai-inference/cloud-gpu-serving/README.md)
