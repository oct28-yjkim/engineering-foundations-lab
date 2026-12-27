# 클라우드 GPU 서빙 — EKS GPU 노드·오토스케일링·KV-aware 라우팅

<!-- reading:start -->

<a id="read"></a>

## 모델 서버를 한 시간 더 켜 두면 무엇이 비싸질까?

**What does an extra hour of model serving cost?**

**해설 / Reading**　기초 / Basic

시간당 3달러인 서버 두 대를 한 시간 더 두면 이 예에서는 6달러입니다. 그 시간에 60건을 처리하면 한 건당 10센트입니다.

Two servers at three dollars an hour cost six dollars for an extra hour. At sixty requests that is ten cents per request.

같은 비용으로 여섯 건만 처리하면 한 건당 1달러입니다. 줄인 비용과 서버를 다시 준비하느라 기다린 시간을 함께 보세요.

At six requests the cost rises to a dollar each. Weigh idle savings against the delay of starting capacity again.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

요청량과 확장 기준을 바꿔 지연과 유휴 비용의 균형을 판단한다.

Vary traffic and scaling thresholds and compare latency with idle cost.

[과제 자료 / Exercise material](lessons/02-autoscaling.md) · [원리 더 읽기 / Further reading](lessons/00-overview.md)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [AI 추론](../README.md) › 클라우드 GPU 서빙

> **처음이라면 [환경 준비](environment.md) → [00 개요](lessons/00-overview.md) 순서로 시작하세요.**

[vLLM](../vllm/README.md)·[llm-d](../llm-d/README.md) 코스는 내 PC의 GPU 한 장이나 시뮬레이터로 서빙을 배웠습니다. 이 코스는 같은 서빙을 **AWS의 GPU 노드 위로 옮기고, 부하에 따라 늘리고 줄이며, 여러 GPU 중 어디로 보낼지 고르는 일**을 다룹니다. 각 강의는 "쉬운 용어 → 구조 → 동작 흐름 → 기능 → 복사해서 실행하는 LAB → 제약사항 → 문제 해결 → 확인 문제" 순서입니다.

출발점은 AWS [accelerated-compute-tutorials의 AI Infra 섹션](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/)입니다. LAB은 튜토리얼 원본 파일(고정 커밋)과 이 저장소의 매니페스트를 함께 씁니다.

## 강의

| 강의 | 주제 | 한 줄 설명 | 환경 | 실습비 (us-east-2) |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview.md) | 개요 | 클라우드 GPU 서빙의 층과 "파드 오토스케일 + 노드 오토스케일" 2단 구조 | 없음 | $0 |
| [01](lessons/01-eks-gpu-nodes.md) | EKS에 GPU 노드 붙이기 | Auto Mode NodePool로 GPU 노드를 필요할 때만 띄우기, 일반 EKS에서는 GPU Operator | EKS Auto Mode, g6.xlarge | 약 $0.91/h, 1회 약 $2 |
| [02](lessons/02-autoscaling.md) | vLLM 지표로 오토스케일 | k6로 포화점을 찾고 KEDA가 대기열 깊이로 replica를 늘리기 | 로컬 kind (가짜 vLLM) → 선택: EKS | $0 / 선택 시 약 $1.7/h |
| [03](lessons/03-dynamo-kv-routing.md) | KV-aware 라우팅 (Dynamo) | 같은 프롬프트 앞부분을 이미 캐시한 GPU로 보내 TTFT 줄이기, round-robin과 A/B | EKS Auto Mode, g6e.xlarge × 2 | 약 $4.11/h, 1회 약 $12~15 |

순서대로 하면 01에서 만든 클러스터를 02 EKS 경로에서 다시 쓰고, 03은 튜토리얼의 별도 클러스터를 씁니다. 세 강의를 모두 AWS에서 해도 **약 $15~20**입니다. 용어는 [용어 사전](glossary.md)에 모았습니다.

## LAB 자료

| 파일 | 역할 |
| --- | --- |
| [labs/aws-lab.sh](labs/aws-lab.sh) | 튜토리얼 원본 받기, 쿼터 확인, 요금 미터, 남은 GPU·클러스터 확인 |
| [labs/eks/](labs/eks/run.sh) | 01·02 강의 EKS 경로: Auto Mode 클러스터, g6.xlarge NodePool, CUDA 테스트, vLLM, KEDA |
| [labs/local/fake_vllm.py](labs/local/fake_vllm.py) | GPU 없이 vLLM의 포화 동작과 `vllm:*` 지표를 흉내 내는 서버 |
| [labs/local/saturation.js](labs/local/saturation.js) | k6 계단식 부하로 포화점 찾기 |
| [labs/local/run.sh](labs/local/run.sh) | 02 강의 로컬 경로: kind + Prometheus + KEDA + 가짜 vLLM |
| [labs/dynamo/run.sh](labs/dynamo/run.sh) | 03 강의: 튜토리얼 dynamo-kv-routing을 단계 함수로 |
| [labs/env.sh](labs/env.sh) | 로컬 경로 `lab_up`·`lab_check`·`lab_down`, `fake_vllm` |
| [labs/lab.yaml](labs/lab.yaml) | LAB 메타데이터(비용·검증 상태·CI) |
| [labs/validation.md](labs/validation.md) | 실제로 실행해 본 범위와 못 해 본 범위 |

로컬 경로(00 계산, 02의 포화점)는 저장소 루트에서 공통 러너로 실행합니다([LAB 표준](../../foundations/lab-standard.md)). EKS·Dynamo 블록은 `paid` 마커가 있어 `--include-paid`를 줄 때만 실행되고, kind 블록은 러너에서 제외합니다.

```bash
python3 scripts/lab_run.py ai-inference/cloud-gpu-serving     # 약 2분
```

## 다른 코스와의 연결

- 서빙 엔진 자체(배치, KV cache, prefix caching): [vLLM](../vllm/README.md)
- 같은 질문(어느 replica로 보낼까)을 Gateway API로 푸는 방법: [llm-d D05 prefix/load aware](../llm-d/curriculum.md), [llm-d 심화](../llm-d/advanced.md)
- GPU 지표와 대시보드: [GPU 관측](../gpu-observability/README.md)
- 인스턴스 선택과 KV cache 메모리 계산: [GPU 용량 계획](../../ai-mlops/gpu-capacity-planning/README.md)
- 학습한 LoRA 어댑터 서빙: [분산 학습 03](../../ai-mlops/distributed-training/lessons/03-kuberay-lora.md)
- EKS 자체 운영(VPC·노드 그룹·업그레이드·Pod Identity·비용·장애 훈련): [매니지드 클라우드 운영 — AWS 03 EKS](../../managed-cloud/aws/lessons/03-eks.md)

## 근거 자료

- 튜토리얼: [GPU Operator (Private EKS)](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/orchestration/private-eks-gpu-operator/) · [vLLM 모니터링](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/operations/monitoring-scaling/) · [KV-Aware Routing (Dynamo)](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/orchestration/dynamo-kv-routing/) (원본 [awslabs/accelerated-compute-tutorials](https://github.com/awslabs/accelerated-compute-tutorials), MIT-0)
- AWS: [EKS Auto Mode 가속 워크로드](https://docs.aws.amazon.com/eks/latest/userguide/auto-accelerated.html) · [AI 추론 스케일링 임계값 찾기](https://docs.aws.amazon.com/eks/latest/userguide/ml-inference-autoscaling-thresholds.html) · [HPA·KEDA로 추론 오토스케일](https://docs.aws.amazon.com/eks/latest/userguide/ml-inference-autoscaling-hpa-keda.html)
- [KEDA Prometheus scaler](https://keda.sh/docs/latest/scalers/prometheus/) · [k6 ramping-arrival-rate](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors/ramping-arrival-rate/) · [vLLM 지표](https://docs.vllm.ai/en/latest/design/metrics.html) · [NVIDIA Dynamo 라우터](https://docs.dynamo.nvidia.com/dynamo/v1.4.0/knowledge-base/modular-components/router/overview)
