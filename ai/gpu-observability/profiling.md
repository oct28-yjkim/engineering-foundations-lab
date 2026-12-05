# 메모리·프로파일링 심화

[커리큘럼](curriculum.md) · [지표](metrics.md) · [실행 LAB 07](labs/07-profiling.md)

## 1. 먼저 좁힐 질문

- 요청 전체가 느린가, GPU forward만 느린가?
- CPU가 GPU에 일을 공급하지 못하는가?
- H2D/D2H 복사·동기화가 겹치지 않고 직렬화되는가?
- 특정 kernel이 오래 걸리는가, 짧은 kernel을 너무 많이 실행하는가?
- live tensor·cache·KV·workspace 중 무엇이 메모리를 늘리는가?

대시보드의 시각/대상으로 실험 범위를 정한 뒤 작은 재현 입력에 profiler를 적용합니다. 관측 부하가 달라진 실행의 지연을 운영 latency로 보고하지 않습니다.

## 2. PyTorch 메모리의 세 관점

`torch.cuda.memory_allocated()`는 tensor에 사용되는 메모리, `memory_reserved()`는 allocator가 관리하는 메모리를 보는 도구입니다. nvidia-smi의 장치 메모리와 범위가 다르며 CUDA context·다른 process·외부 라이브러리 할당은 별도로 고려합니다. `empty_cache()`는 사용하지 않는 cache를 반환할 수 있지만 살아 있는 tensor를 해제하는 함수는 아닙니다. [PyTorch CUDA semantics](https://docs.pytorch.org/docs/stable/notes/cuda.html)

직접 작성한 **단일 프로세스 inference 프로그램 안**에 삽입하는 예시입니다. `model`, `batch`는 이미 GPU에 준비했다고 가정하며 독립 실행 파일이 아닙니다.

```python
import torch

model.eval()
with torch.inference_mode():
    for _ in range(3):
        output = model(**batch)
        del output

torch.cuda.synchronize()
torch.cuda.reset_peak_memory_stats()
before_allocated = torch.cuda.memory_allocated()
before_reserved = torch.cuda.memory_reserved()

with torch.inference_mode():
    output = model(**batch)

torch.cuda.synchronize()
after_allocated = torch.cuda.memory_allocated()
after_reserved = torch.cuda.memory_reserved()
peak_allocated = torch.cuda.max_memory_allocated()
peak_reserved = torch.cuda.max_memory_reserved()
print({
    "before_allocated_bytes": before_allocated,
    "before_reserved_bytes": before_reserved,
    "after_allocated_bytes": after_allocated,
    "after_reserved_bytes": after_reserved,
    "peak_allocated_bytes": peak_allocated,
    "peak_reserved_bytes": peak_reserved,
})
```

여기서 after는 output 참조를 유지한 상태입니다. 참조 제거 후 live allocation도 따로 비교합니다. warmup 3회는 예시이며 compile·autotune·입력 shape별 안정화가 끝났다는 보장은 아닙니다. peak reset은 allocator/모델을 비우지 않습니다.

`torch.cuda.synchronize()`는 측정 경계를 맞추는 데 쓰지만 실행을 기다리게 하므로 production 요청마다 추가하지 않습니다. CPU wall-clock은 launch 시간만 잴 수 있으며 GPU 경과 시간은 CUDA event 등으로 별도 측정합니다. kernel 시간과 E2E 시간은 측정 범위를 나란히 표시합니다.

메모리 snapshot을 사용할 때는 PyTorch allocator가 보지 못하는 할당이 있음을 기록합니다. 필요하면 snapshot viewer로 활성 블록·할당/해제 시점·fragmentation 가설을 조사하되 private API는 버전 고정 후 사용합니다. [Understanding CUDA Memory Usage](https://docs.pytorch.org/docs/stable/torch_cuda_memory.html)

## 3. PyTorch Profiler로 연산과 복사 찾기

```python
from torch.profiler import profile, record_function, ProfilerActivity

with profile(
    activities=[ProfilerActivity.CPU, ProfilerActivity.CUDA],
    record_shapes=True,
    profile_memory=True,
) as prof:
    with torch.inference_mode(), record_function("lab_forward"):
        output = model(**batch)
    torch.cuda.synchronize()

prof.export_chrome_trace("lab-forward-trace.json")
```

정상 baseline과 warmup을 먼저 수행한 뒤 짧게 수집합니다. 이 snippet은 forward만 보고 tokenizer·HTTP·queue는 자동 포함하지 않습니다. `record_function`/NVTX로 각 구간을 감싸 범위를 확장합니다. shape/memory 기록의 추가 비용도 비교합니다. 연산별 누적 시간을 단순 합하면 중첩 실행 때문에 wall-clock과 다를 수 있습니다. [PyTorch Profiler recipe](https://docs.pytorch.org/tutorials/recipes/recipes/profiler_recipe.html)

## 4. Nsight Systems로 시스템 타임라인

[LAB 07](labs/07-profiling.md)에는 제공하는 `scripts/gpu_load.py`로 실행하는 명령과 kernel trace 성공 판정 기준이 있습니다. 아래는 사용자 workload로 확장하는 일반 형식입니다.

```bash
nsys profile --trace=cuda,nvtx --sample=none --cpuctxsw=none -d 20 -o gpu-lab-profile python workload.py
```

CUDA API·GPU kernel·copy·NVTX를 같은 시간축에서 보고 CPU 준비→copy→compute 사이의 빈 구간을 표시합니다. 설치 버전의 help에서 옵션/권한/지원 플랫폼을 확인합니다. profiler를 프로세스 외부에서 실행해도 이미 시작된 모든 서버 worker를 자동으로 추적하는 것으로 가정하지 않습니다. 대상 프로세스/자식 프로세스 범위와 정상 종료를 확인합니다. [Nsight Systems User Guide](https://docs.nvidia.com/nsight-systems/UserGuide/)

## 5. Nsight Compute로 kernel 한 개 분석

Systems에서 시간이 큰 kernel을 찾은 뒤 Compute에서 해당 kernel/실행 횟수만 제한해 봅니다. `ncu --help`와 설치 버전의 kernel 필터·section 설정을 먼저 확인합니다. 전체 모델에 모든 metric을 한꺼번에 수집하는 방식으로 시작하지 않습니다.

관찰 질문은 연산량/메모리 이동량, achieved bandwidth, occupancy·register/shared memory 제약, warp stall, tensor 연산 경로입니다. roofline은 arithmetic intensity와 장치/실측 bandwidth·연산 상한을 함께 사용합니다. 다른 GPU의 이론 수치를 그대로 넣지 않습니다.

수집 과정의 replay·직렬화·cache 조작이 실행에 영향을 줄 수 있습니다. 상세 지표를 보는 실행과 실제 성능을 비교하는 실행을 분리합니다. [Nsight Compute Profiling Guide](https://docs.nvidia.com/nsight-compute/ProfilingGuide/index.html)

## 6. 한 번에 하나의 개선과 반증

| 가설 | 변경 후보 | 성공 확인·실패 시 재검토 |
| --- | --- | --- |
| CPU 공급 부족 | tokenizer/worker·입력 준비 | GPU 공백 감소 + E2E/완료율 개선 |
| 작은 연산/launch 과다 | batch·fusion·graph 적용 검토 | 같은 품질에서 launch 비용 감소, tail 악화 여부 |
| 메모리 용량 압박 | batch/길이/KV 제한·dtype 검토 | OOM 감소 + 정상 결과 + goodput |
| 대역폭/복사 병목 | 불필요 copy·dtype·배치/데이터 배치 검토 | 전송량/시간 감소 + 결과 동일성 |
| 동기화/통신 병목 | barrier·stream·parallel 전략 검토 | critical path 단축, 정확성과 ordering 유지 |

DCGM profiling과 Nsight가 같은 hardware counter를 요구하면 충돌/간섭할 수 있습니다. 실습 환경의 수집 정책을 확인하고 상세 profiler 실행 창과 수집 공백을 기록합니다. 개선 후 profiler를 끄고 같은 workload를 다시 실행해야 최종 성능 증거가 됩니다.
