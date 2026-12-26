# 07. 연산 단위로 확대하고 profiler 지원 검증하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 프로파일러를 켠 구간 → 연산별 시간과 측정 오버헤드

1. **Skydive에 요청** “이 문서에서 ‘프로파일러를 켠 구간’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** GPU와 관측 도구의 지원 여부 및 비용을 먼저 확인하세요. 실습 단계 하나를 골라 시작·종료 시각과 출력 원본을 함께 남기세요.
3. **결과 확인** **연산별 시간과 측정 오버헤드**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

**마무리 질문** 프로파일러를 켜기 전후의 속도 차이가 측정 결과에 미치는 영향을 어떻게 확인할까요?

실행기 계획 · 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[이전: 공유·분할](06-sharing.md) · [목록](README.md) · [다음: 진단·복구](08-recovery.md)

긴 시간의 사용률 그래프로는 어떤 연산이 오래 걸렸는지 구분하기 어렵습니다. 프로파일러로 짧은 구간을 기록하고 **GPU 연산이 실제로 기록됐는지 확인합니다.** 파일이 만들어지거나 도구가 종료 코드 0을 반환해도 기록이 빠질 수 있습니다.

## 바로 실행하는 PyTorch trace

<!-- lab: paid tier=gpu -->
```bash
"$PY" scripts/gpu_load.py --mode compute --seconds 5 --trace "$LAB_RESULTS/07-compute-trace.json" > "$LAB_RESULTS/07-profile.jsonl"
cat "$LAB_RESULTS/07-compute-trace.json.summary.json"
```

동일한 5초 workload를 `--trace` 없이도 실행합니다. 스크립트는 먼저 비프로파일 timed run을 끝낸 뒤 **별도 5회 연산**만 trace에 기록합니다. 이 두 구간을 합쳐 성능 수치로 보고하지 않습니다. profiler 비용 자체를 정량화하려면 같은 구간의 on/off 측정을 추가 설계합니다.

trace를 로컬 Perfetto/Chrome trace viewer로 열어 `lab_step`, CUDA runtime, 실제 GPU kernel, copy lane을 구분합니다. `gpu_kernel_events=0`이면 CPU/API trace만 수집된 상태로 남깁니다. profiler activities에 CUDA가 나온다는 사실만으로 kernel lane 성공은 아닙니다.

## Nsight를 준비한 환경의 선택 실습

[공식 Nsight Systems 설치 조건](https://docs.nvidia.com/nsight-systems/InstallationGuide/index.html)과 [Nsight Compute 지원 조건](https://docs.nvidia.com/nsight-compute/ReleaseNotes/index.html)에 맞는 도구를 먼저 설치하고 버전을 기록합니다. 오래된 host driver에 최신 CUDA 기반 profiler를 무조건 붙이지 않습니다.

<!-- lab: paid tier=gpu -->
```bash
nsys --version
nsys profile --trace=cuda,nvtx --sample=none --cpuctxsw=none -o "$LAB_RESULTS/07-nsys" "$PY" scripts/gpu_load.py --mode compute --seconds 2
nsys stats --report cuda_gpu_kern_sum "$LAB_RESULTS/07-nsys.nsys-rep"
ncu --version
ncu --launch-count 1 --set basic "$PY" scripts/gpu_load.py --mode compute --seconds 1
```

NCU의 첫 launch는 검산/warmup일 수 있습니다. 실제 분석에서는 Systems에서 고른 이름으로 kernel 필터를 좁힙니다. kernel summary에 행이 없으면 GPU kernel trace 미수집입니다. runtime API 호출을 GPU 실행 시간으로 대체하지 않습니다.

## 현재 장비에서 확인한 한계

Windows 10 19045 / WSL 2.4.11 / RTX 3050 / driver 560.94 / PyTorch 2.6의 이전 검증에서 CPU/CUDA runtime trace는 나왔지만 GPU kernel event는 0이었습니다. Nsight Systems 2024.5.1도 GPU kernel table이 없었고 Nsight Compute 2024.3.2는 장치 오류였습니다. CUPTI library 경로를 수정해 초기화·device support 확인에 성공한 뒤에도 실제 kernel profiling은 실패했습니다. 원인은 확정하지 않았습니다.

Windows NVIDIA Control Panel의 성능 counter 접근 권한, host driver·WSL/tool 조합, 라이브러리 경로를 각각 확인합니다. [NVIDIA counter 권한 안내](https://developer.nvidia.com/ERR_NVGPUCTRPERM). 자동 driver 교체·재부팅 없이 미수집 상태를 보고할 수 있습니다. DCGM profiling과 hardware counter 경합도 확인합니다.

**완료:** 실제 kernel/copy lane의 증거 또는 실패 로그·버전·미확정 원인. 지원 환경에서는 [심화 분석](../profiling.md)에서 병목 kernel과 한 가지 개선을 선택하고, profiler 없이 같은 입력의 정확성·성능을 재검증합니다.
