# 02. CUDA 연산·복사·CPU 공급 지연 만들기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 연산·복사·데이터 공급 지연 → 각 부하에서 바뀐 GPU 지표

1. **Skydive에 요청** “이 문서에서 ‘연산·복사·데이터 공급 지연’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** GPU와 관측 도구의 지원 여부 및 비용을 먼저 확인하세요. 실습 단계 하나를 골라 시작·종료 시각과 출력 원본을 함께 남기세요.
3. **결과 확인** **각 부하에서 바뀐 GPU 지표**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

**마무리 질문** 연산 장치가 일할 때와 CPU 데이터를 기다릴 때의 지표는 어떻게 다른가요?

실행기 계획 · 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[이전: 기준선](01-baseline.md) · [목록](README.md) · [다음: 임베딩](03-embedding.md)

같은 GPU에서 행렬을 곱할 때, 메모리만 확보할 때, CPU에서 데이터를 복사할 때의 지표를 비교합니다. 한 번에 한 조건만 바꿔 어떤 작업이 수치에 영향을 주는지 확인합니다.

## 같은 관측 창에서 한 변수씩 변경

터미널 A:

<!-- lab: paid tier=gpu skip reason="다른 터미널(A)에서 관측을 켜 두는 명령" -->
```bash
"$PY" scripts/observe.py --seconds 150 --output "$LAB_RESULTS/02-cuda"
```

터미널 B에서 아래를 차례대로 실행합니다.

<!-- lab: paid tier=gpu -->
```bash
"$PY" scripts/gpu_load.py --mode compute --size 1024 --seconds 30 > "$LAB_RESULTS/02-compute.jsonl"
"$PY" scripts/gpu_load.py --mode compute --size 1024 --delay-ms 50 --seconds 30 > "$LAB_RESULTS/02-delay.jsonl"
"$PY" scripts/gpu_load.py --mode copy --mib 64 --seconds 30 > "$LAB_RESULTS/02-copy.jsonl"
"$PY" scripts/gpu_load.py --mode compute --size 1024 --seconds 30 > "$LAB_RESULTS/02-recovered.jsonl"
```

행렬곱은 1로 채운 두 행렬의 결과가 size인지 확인하고, 작은 무작위 행렬은 CPU 결과와 비교합니다. 5회 warmup을 제외하고 매 반복 CUDA 완료를 동기화하므로 단순 kernel enqueue 속도가 아닙니다. `iterations_per_second`는 이 harness의 동기화·Python 비용을 포함합니다. 모드가 다른 iteration/s를 같은 처리량 단위로 비교하지 않습니다.

## 무엇을 읽는가

| 변경 | 관측 신호 | 가능한 설명과 반증 |
| --- | --- | --- |
| compute → 50ms delay | iteration/s, GPU activity, VRAM | 입력 공급 간격으로 처리량/활동이 낮아질 수 있음. VRAM 감소가 필수는 아님 |
| hold → compute | VRAM vs GPU activity·전력 | 같은 메모리 사용이라도 연산이 있어야 activity가 높아짐 |
| copy 64MiB | copy 횟수/s, memory activity, profiler copy 구간 | H2D 전송 부하. GPU DRAM 대역폭·PCIe 최대 대역폭 benchmark라고 부르지 않음 |
| delay → 원복 | 같은 size의 iteration/s와 activity | 기준선 회복 여부. 다른 프로세스·clock·온도 차이가 남으면 기록 |

`utilization.memory`는 메모리 활동 비율이며 VRAM 점유율이 아닙니다. 높은 GPU activity만으로 SM occupancy나 Tensor Core 활용률을 알 수 없습니다. [지표 계약](../metrics.md)과 [NVIDIA SMI](https://docs.nvidia.com/deploy/nvidia-smi/index.html)를 대조합니다.

**사건/복구:** 50ms 인위적 지연은 CPU 공급 병목을 배우는 모형입니다. 실제 tokenizer 장애 재현으로 기록하지 않습니다. 지연만 제거한 동일 행렬곱으로 회복을 검산합니다.

**완료:** 기준선/지연/원복의 실행량·메모리·activity 3열 비교. GPU가 낮게 사용되어도 GPU 증설이 답이 아닌 이유를 설명합니다. 각 작업은 30초 자동 종료; 오류/OOM이면 중단하고 size나 다른 작업의 점유부터 확인합니다.
