# 공식 출처와 소스 탐색 지도

[시작](README.md) · [커리큘럼](curriculum.md) · [검증 범위](validation.md)

문서 확인일은 **2026-12-05 (Asia/Seoul)**입니다. 아래 stable/latest URL은 계속 변할 수 있습니다. 학습자가 사용하는 버전의 문서·package/image digest·source commit과 실제 /metrics를 함께 고정합니다. 이 과정의 14모듈 순서·실습·평가표는 저장소용 독자 설계입니다.

## 도구·계약별 읽기

| 자료 | 읽을 질문 | 연결 |
| --- | --- | --- |
| [NVIDIA SMI](https://docs.nvidia.com/deploy/nvidia-smi/index.html) | utilization·process·memory·query·지원 범위 | M02·05 |
| [NVIDIA GPU telemetry](https://docs.nvidia.com/datacenter/cloud-native/gpu-telemetry/latest/about-telemetry.html) | GPU→exporter→Prometheus/Grafana·PodResources | M03·11 |
| [DCGM Exporter 설치](https://docs.nvidia.com/datacenter/dcgm/latest/installation/install-dcgm-exporter.html) | 실행 방식·호환성·collector 선택 | M03 |
| [Exporter Metrics](https://docs.nvidia.com/datacenter/dcgm/latest/reference/dcgm-exporter-metrics.html) | legacy/canonical 이름·type·노출 여부 | M04 |
| [DCGM Field Identifiers](https://docs.nvidia.com/datacenter/dcgm/latest/dcgm-api/dcgm-api-field-ids.html) | 단위·entity·activity와 occupancy | M04·10 |
| [DCGM 기능/Profiling](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/feature-overview.html#profiling) | 활동 지표·hardware counter 제약 | M10 |
| [vLLM Production Metrics](https://docs.vllm.ai/en/latest/usage/metrics/) | 실제 endpoint·metric 목록 | M06 |
| [vLLM Metrics 설계](https://docs.vllm.ai/en/stable/design/metrics/) | TTFT/ITL/TPOT·engine/요청 관측 경계 | M06·14 |
| [vLLM OpenAI-compatible server](https://docs.vllm.ai/en/latest/serving/openai_compatible_server/) | 모델/요청 API·실제 serving 준비 | L1·L3 |
| [TEI Metrics](https://huggingface.co/docs/text-embeddings-inference/metrics) | request/input 분모·batch·오류 집계·포트 | M07 |
| [TEI Quick Tour](https://huggingface.co/docs/text-embeddings-inference/quick_tour) | embedding/rerank 요청과 배치 | L1·L4 |
| [Triton Metrics](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/metrics.html) | request/inference/exec·duration 단위 | 일반 모델 확장 |
| [PyTorch CUDA semantics](https://docs.pytorch.org/docs/stable/notes/cuda.html) | 비동기 실행·allocated/reserved·cache | M05·09 |
| [PyTorch memory snapshots](https://docs.pytorch.org/docs/stable/torch_cuda_memory.html) | allocator가 보는/못 보는 메모리 | M05·09 |
| [PyTorch Profiler](https://docs.pytorch.org/tutorials/recipes/recipes/profiler_recipe.html) | CPU/CUDA·shape·memory·trace | M09 |
| [Nsight Systems](https://docs.nvidia.com/nsight-systems/UserGuide/) | CPU/GPU/copy 타임라인·대상 범위 | M09 |
| [Nsight Compute](https://docs.nvidia.com/nsight-compute/ProfilingGuide/index.html) | kernel metric·replay·overhead | M10 |
| [Time-slicing](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-sharing.html) · [MIG](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/) | 공유/격리·장치 귀속 제약 | M11 |
| [NCCL Troubleshooting](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/troubleshooting.html) | topology·환경·통신 진단 | M12 |
| [Xid Errors](https://docs.nvidia.com/deploy/xid-errors/index.html) | driver event별 원인/대응 조사 | 운영 진단 |
| [Prometheus histogram](https://prometheus.io/docs/practices/histograms/) · [함수](https://prometheus.io/docs/prometheus/latest/querying/functions/) | percentile·rate·reset·부재 | M04 |
| [Prometheus 설정](https://prometheus.io/docs/prometheus/latest/configuration/configuration/) · [알림](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) | target·scrape·rule·for | M03·13 |
| [AMD Device Metrics Exporter](https://github.com/ROCm/device-metrics-exporter) | NVIDIA 외 GPU의 대응 관측 경로 | 선택 확장 |

공식 지표 정의를 학습자 실험에 적용하는 과정에서는 실제 workload/배포에 대한 판단이 추가됩니다. 예를 들어 “CPU 병목일 수 있다”는 진단 가설이며 공식 문서만으로 해당 실행의 원인이 확인된 것은 아닙니다.

## 고정 소스에서 metric 생성 지점 찾기

| 프로젝트 | 시작 검색어/영역 | 제출할 설명 |
| --- | --- | --- |
| [NVIDIA/dcgm-exporter](https://github.com/NVIDIA/dcgm-exporter) | collector CSV·field·PodResources·UUID | 선택 field→entity→label→Prometheus sample 경로 |
| [vllm-project/vllm](https://github.com/vllm-project/vllm) | `time_to_first_token_seconds`, `kv_cache_usage_perc`, scheduler | 기록 시작/종료 시점·engine 범위·실패/취소의 포함 여부 |
| [huggingface/text-embeddings-inference](https://github.com/huggingface/text-embeddings-inference) | `te_embed_success`, `te_request_failure`, queue/batch | request/input 단위가 갈리는 지점·batch/빈 poll |
| [pytorch/pytorch](https://github.com/pytorch/pytorch) | CUDA caching allocator·profiler | live allocation·cache·peak와 외부 할당 경계 |
| [prometheus/prometheus](https://github.com/prometheus/prometheus) | scrape·rate·histogram·rule | reset·staleness·label 집계가 그래프에 미치는 영향 |

파일 위치는 version별로 이동할 수 있으므로 현재 웹 경로를 모든 release에 적용하지 않습니다. 선택한 checkout에서 `rg`로 문자열을 찾고 호출부/테스트/변경 이력으로 이어 갑니다. 최종 기록은 commit SHA, 경로/행, 코드에서 확인한 사실, 문서와의 차이, 실제 실행 확인 여부입니다.

## 버전 갱신 체크

모델 서버나 exporter 업그레이드 때는 이름뿐 아니라 type·단위·labels·histogram bucket·기록 대상·기본 collector·권한·하드웨어 지원을 비교합니다. 이전/새 /metrics snapshot을 같은 정상 workload 뒤 저장하고 dashboard/rule을 재검산합니다. 사라진 metric을 0으로 대체해 업그레이드 성공처럼 보이게 하지 않습니다.
