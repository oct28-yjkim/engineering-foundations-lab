# GPU 용량 계획 — 가속기 선택·메모리 계산·구매 옵션

[전체 지도](../../STUDY_GUIDE.md) › [MLOps](../README.md) › GPU 용량 계획

> **처음이라면 [00 개요](lessons/00-overview.md)부터 시작하세요.** 모든 LAB은 Python 3만 있으면 되고 **비용 $0**입니다(04 강의의 조회 명령은 AWS 계정이 있으면 무료로 실행).

GPU를 쓰기 전에 답해야 하는 질문 세 가지를 다룹니다. **어떤 가속기가 맞나, 몇 장이 필요한가, 어떻게 사야 싸고 확실한가.** 다른 AI 인프라 코스(클라우드 GPU 서빙, 분산 학습)의 실습비와 인스턴스 선택은 모두 이 코스의 계산과 요금표를 근거로 합니다. 각 강의는 "쉬운 용어 → 구조 → 동작 흐름 → 기능 → 복사해서 실행하는 LAB → 제약사항 → 문제 해결 → 확인 문제" 순서입니다.

출발점은 AWS [accelerated-compute-tutorials의 AI Infra 섹션](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/)입니다.

## 강의

| 강의 | 주제 | 한 줄 설명 | LAB |
| --- | --- | --- | --- |
| [00](lessons/00-overview.md) | 개요 | 워크로드 정의 → 가속기 → 수량 → 구매 방식 → 리전의 결정 순서 | 결정표 채우기 |
| [01](lessons/01-accelerator-selection.md) | 가속기 선택 | 학습/추론, Dense/MoE, 데이터 타입(BF16·FP8·FP4)으로 인스턴스 계열 고르기 | 인스턴스 사양 비교 |
| [02](lessons/02-memory-sizing.md) | GPU 메모리 계산 | 가중치 + KV cache + 오버헤드, 학습 상태 16 B/param, 필요한 GPU 수 | [sizing.py](labs/sizing.py) |
| [03](lessons/03-purchase-options.md) | 구매 옵션과 요금 | On-Demand·ODCR·Capacity Blocks·Spot·Savings Plans 비교, 요금표 직접 뽑기 | [prices.py](labs/prices.py) |
| [04](lessons/04-capacity-blocks.md) | Capacity Blocks와 가용량 확인 | 오퍼링 조회, 이진 탐색으로 남은 수량 추정, Spot placement score | [cb_probe.py](labs/cb_probe.py) |

용어는 [용어 사전](glossary.md)에 모았습니다.

## LAB 자료

| 파일 | 역할 |
| --- | --- |
| [labs/sizing.py](labs/sizing.py) | 추론·학습 메모리, KV cache 용량, 인스턴스별 적합 여부 |
| [labs/prices.py](labs/prices.py) | AWS Price List(공개)에서 GPU 인스턴스 온디맨드 시간당 요금 추출 |
| [labs/cb_probe.py](labs/cb_probe.py) | Capacity Block 가용 수량 이진 탐색 (조회만, `--mock`으로 오프라인 연습) |
| [labs/env.sh](labs/env.sh) | `sizing`·`prices`·`cb_probe` 단축 함수, `lab_up`·`lab_check`·`lab_down` |
| [labs/lab.yaml](labs/lab.yaml) | LAB 메타데이터(비용·검증 상태·CI) |
| [labs/validation.md](labs/validation.md) | 실제로 실행해 본 범위 |

강의의 LAB 블록은 저장소 루트에서 공통 러너로 한 번에 실행하고 예상 출력과 비교합니다([LAB 표준](../../foundations/lab-standard.md)). 요금 숫자는 AWS가 갱신할 때마다 바뀌므로 비교에서 가립니다.

```bash
python3 scripts/lab_run.py ai-mlops/gpu-capacity-planning        # 00~04 전체(약 10초, 공개 요금 파일 스트리밍)
python3 scripts/lab_run.py ai-mlops/gpu-capacity-planning 02     # 한 강의만
```

## 다른 코스와의 연결

- KV cache가 실제로 어떻게 쓰이는지: [vLLM](../../ai-inference/vllm/README.md), [클라우드 GPU 서빙 03](../../ai-inference/cloud-gpu-serving/lessons/03-dynamo-kv-routing.md)
- 병렬화 방식과 통신량: [분산 학습 00](../distributed-training/lessons/00-overview.md)
- 큰 모델 학습에 Capacity Block이 필요한 이유: [분산 학습 04](../distributed-training/lessons/04-large-scale-stack.md)
- 할당량·비용 알림·고아 리소스 찾기 같은 클라우드 공통 운영: [매니지드 클라우드 운영](../../managed-cloud/README.md) ([AWS 06 비용](../../managed-cloud/aws/lessons/06-cost.md), [AWS 07 할당량](../../managed-cloud/aws/lessons/07-incident-drills.md))

## 근거 자료

- 튜토리얼: [가속기 선택 가이드](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/xc-selection-guide/) · [인프라 의사결정 가이드](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/infra-decision-guide/) · [리전 선택 고려사항](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/self-hosted-llm-considerations/) · [구매 옵션](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/purchase-options/) · [Capacity Blocks 실전 가이드](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/capacity-blocks-guide/) · [CB/OD 가용량 모니터링](https://awslabs.github.io/accelerated-compute-tutorials/ko/ai-infra/operations/cb-monitoring-system/) (원본 [awslabs/accelerated-compute-tutorials](https://github.com/awslabs/accelerated-compute-tutorials), MIT-0)
- AWS: [EC2 On-Demand 요금](https://aws.amazon.com/ec2/pricing/on-demand/) · [Price List API](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/price-changes.html) · [Capacity Blocks for ML](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-capacity-blocks.html) · [Capacity Blocks 요금](https://aws.amazon.com/ec2/capacityblocks/pricing/) · [Spot placement score](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-placement-score.html)
- [ZeRO: Memory Optimizations Toward Training Trillion Parameter Models](https://arxiv.org/abs/1910.02054) (혼합 정밀도 Adam 16 B/param)
