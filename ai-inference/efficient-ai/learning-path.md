# 효율적 AI — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 모델이 작아지면 언제 응답도 빨라질까?

**When does a smaller model respond faster?**

**해설 / Reading**　기초 / Basic

가중치를 낮은 정밀도로 저장하면 읽을 데이터가 줄어듭니다. 실행 장치가 그 형식을 바로 처리하지 못하면 매번 변환하는 비용이 생길 수 있습니다.

Lower precision reduces the bytes read for weights. Hardware that cannot use the format directly may need extra conversions.

같은 입력과 장비에서 오차와 지연을 함께 보세요. 파일 크기만으로는 고객이 기다릴 시간을 알 수 없습니다.

Compare error and latency on the same device and input. File size alone cannot predict waiting time.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

양자화 전후 오차와 지연을 함께 비교해 채택 조건을 정한다.

Measure quality and latency before and after quantization.

[과제 자료 / Exercise material](lessons/02-quantization.md) · [원리 더 읽기 / Further reading](lessons/00-overview-metrics.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

강의는 원 강의 순서(일반 기법 → TinyML → LLM → 장문맥 → 시각 생성 → 분산 학습)를 따릅니다. 00강에서 학습한 작은 GPT를 01~08강 LAB이 계속 다시 쓰므로 00부터 순서대로 읽는 것을 권합니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 |
| 2 | 구조 | 구성 요소와 연결 (다이어그램) |
| 3 | 동작 흐름 | 한 요청·한 스텝이 처리되는 순서 (시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 설계 선택과 강의 수치 |
| 5 | LAB | 복사해 실행하는 bash 명령과 실제 출력 |
| 6 | 제약사항 | 무엇이 안 되고 왜 그런가 |
| 7 | 문제 해결 | 증상별 원인·처방 |
| - | 확인 문제 | 접어 둔 답과 함께 |

## 2. 준비 (한 번만)

Ubuntu 22.04/24.04, Amazon Linux 2023 공용 bash. python3와 PyTorch(CPU)만 필요합니다. 저장소 루트에서:

```bash
python3 -c "import torch" 2>/dev/null || python3 -m pip install torch==2.15.0
source ai-inference/efficient-ai/labs/env.sh
eff train
```

`eff train`은 4스레드 CPU에서 약 4분 걸리고, 결과는 `lab-workspaces/efficient-ai/tiny.pt`에 저장됩니다. 비용은 0원입니다.

## 3. 진행 순서

| 주 | 강의 | 시간(영상 + LAB) | 끝났다는 기준 |
| --- | --- | --- | --- |
| 1 | [00 개요와 효율 지표](lessons/00-overview-metrics.md) | 약 3시간 | Conv 층의 파라미터·MAC 계산, prefill vs decode 차이 설명 |
| 1 | [01 프루닝과 희소성](lessons/01-pruning.md) | 약 3시간 | 비정형이 안 빨라지는 이유를 LAB 수치로 설명 |
| 2 | [02 양자화](lessons/02-quantization.md) | 약 3시간 | S·Z 손계산, 세분도별 4·3bit 품질 차이 |
| 2 | [03 NAS와 지식 증류](lessons/03-nas-distillation.md) | 약 4시간 | MAC ≠ 지연, KD 손실 구성 |
| 3 | [04 TinyML](lessons/04-tinyml.md) | 약 3시간 | 피크 메모리 계산, 패치 추론의 대가 |
| 3 | [05 트랜스포머와 LLM](lessons/05-transformer-llm.md) | 약 2시간 | 공개 모델의 KV 캐시 크기 계산 |
| 4 | [06 LLM 양자화와 서빙](lessons/06-llm-deployment.md) | 약 3시간 | SmoothQuant·AWQ·PagedAttention·추측 디코딩을 한 줄씩 |
| 4 | [07 사후학습과 PEFT](lessons/07-post-training.md) | 약 2시간 | GRPO 병목, LoRA 파라미터 계산 |
| 5 | [08 장문맥 LLM](lessons/08-long-context.md) | 약 2시간 | sink + 창이 왜 필요한지, 위치 재부여 |
| 5 | [09 ViT와 디퓨전 가속](lessons/09-vision-diffusion.md) | 약 4시간 | 해상도별 어텐션 비중, 디퓨전 가속 세 축 |
| 6 | [10 분산 학습](lessons/10-distributed-training.md) | 약 3시간 | ZeRO 메모리 계산, all-reduce 비교 |

## 4. 강의 LAB 일괄 검증

강의 문서의 bash 블록을 공통 러너로 모두 실행하고 예상 출력과 비교합니다(4스레드 CPU에서 약 15분, 대부분 00의 1,200스텝 학습). bpb·속도 숫자는 CPU와 학습 말뭉치에 따라 달라 비교에서 가립니다.

```bash
python3 scripts/lab_run.py ai-inference/efficient-ai            # 전체
python3 scripts/lab_run.py ai-inference/efficient-ai 00 06 08   # 일부 강의만(00이 체크포인트를 만듦)
python3 scripts/lab_run.py ai-inference/efficient-ai --mode smoke   # 약 30초: 30스텝 모델로 주요 명령만
```

CI는 시간 때문에 `--mode smoke`만 돌립니다([lab.yaml](labs/lab.yaml)).

## 5. 다음 단계

- 실제 서빙 엔진: [vLLM](../vllm/README.md) → [llm-d](../llm-d/README.md)
- 실제 분산 학습: [분산 학습](../../ai-mlops/distributed-training/README.md)
- GPU에 올릴 때 인스턴스·비용: [GPU 용량 계획](../../ai-mlops/gpu-capacity-planning/README.md)
