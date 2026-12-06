# 지표 사전 — 숫자를 읽기 전에 단위와 관측 범위부터

[시작](README.md) · [수집](environment.md) · [쿼리](dashboards.md)

각 지표에 **의미·단위·type·수집 위치·대상 entity·집계 창·reset/미지원 조건**을 붙입니다. 아래 이름은 공식 문서에서 확인한 대표 예시입니다. 버전과 collector 설정에 따라 달라지므로 실제 `/metrics`와 일치하는 항목만 사용합니다.

## 1. GPU 하드웨어

| 신호·대표 이름 | 단위/type와 의미 | 함께 볼 것·오해 |
| --- | --- | --- |
| `DCGM_FI_DEV_GPU_UTIL` | % / gauge, 표본 창의 GPU 활동 | 이론 FLOPS 달성률·SM occupancy·업무 효율이 아님 |
| `DCGM_FI_DEV_FB_USED`, `FB_FREE` | DCGM field 문서는 MB 표기 / gauge, 장치 framebuffer 점유/여유 | exporter HELP의 단위·byte 환산·reserved 처리 확인; nvidia-smi의 MiB 표기와 대조. weights·context·cache도 포함될 수 있음 |
| `DCGM_FI_DEV_MEM_COPY_UTIL` | % / gauge, 메모리 활동 관련 지표 | VRAM 용량의 사용 비율이 아님. 해당 GPU의 지원·정의 확인 |
| `DCGM_FI_PROF_SM_ACTIVE` | 0–1 / gauge, SM 활동 비율 | SM이 활동한 시간과 얼마나 많은 warp가 상주했는지는 다름 |
| `DCGM_FI_PROF_SM_OCCUPANCY` | 0–1 / gauge, 최대치 대비 활성 warp 비율 | occupancy가 높아도 stall·대역폭 병목 가능 |
| `DCGM_FI_PROF_PIPE_TENSOR_ACTIVE` | 0–1 / gauge, tensor 파이프 활동 | dtype·kernel 경로가 다르면 낮을 수 있음; 단독 장애 지표 아님 |
| `DCGM_FI_PROF_DRAM_ACTIVE` | 0–1 / gauge, DRAM 활동 | 용량 점유와 별개. 메모리 병목 가설을 타임라인/대역폭과 검증 |
| `DCGM_FI_DEV_GPU_TEMP` | °C / gauge | 장치 한계·ambient·clock·throttle 원인과 대조 |
| `DCGM_FI_DEV_POWER_USAGE` | W / gauge | 전력 제한·clock·작업량과 대조. 높은 전력만으로 문제 아님 |
| `DCGM_FI_DEV_SM_CLOCK`, `MEM_CLOCK` | MHz / gauge | idle 절전과 thermal/power 제한을 구분 |
| PCIe·NVLink 전송 | byte/s 또는 누적 byte 등 field별 상이 | link 방향·단위·scope 확인. 이미 전송률인 gauge에 rate 적용 금지 |
| ECC·remapped rows·PCIe 오류 | field별 counter/gauge | 신규 증가·기존 누적·reset·하드웨어 지원 구분 |
| `DCGM_FI_DEV_XID_ERRORS` | 일반 exporter에서 최근 Xid 코드 / gauge | 오류 횟수가 아님. rate/increase로 건수 계산하지 않고 driver log의 시각/내용 확인 |
| `DCGM_FI_DEV_TOTAL_ENERGY_CONSUMPTION` | 통상 mJ / counter | reset과 장치 범위 확인, J로 변환 시 /1000. 서버 전체 소비전력과 다름 |

필드 의미·단위·지원 entity의 기준은 [DCGM Field Identifiers](https://docs.nvidia.com/datacenter/dcgm/latest/dcgm-api/dcgm-api-field-ids.html)입니다. exporter의 legacy 이름과 canonical field 매핑은 [Exporter Metrics](https://docs.nvidia.com/datacenter/dcgm/latest/reference/dcgm-exporter-metrics.html), 상세 활동 지표는 [DCGM Profiling](https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/feature-overview.html#profiling)과 대조합니다.

`nvidia-smi utilization.memory` 역시 메모리 용량 점유율로 읽지 않습니다. `memory.used / memory.total`과 서로 다른 질문에 답합니다. [NVIDIA SMI](https://docs.nvidia.com/deploy/nvidia-smi/index.html)

**대표 반례:** VRAM이 높고 GPU activity가 낮다면 모델이 로드된 채 기다리는 정상 상태, 미리 확보한 cache, CPU 병목, 낮은 요청률을 모두 후보로 둡니다. 메모리 누수라고 확정하려면 같은 입력 반복 후 live allocation 추세 등 추가 증거가 필요합니다.

## 2. LLM 서빙

| 질문 | vLLM 대표 metric 또는 관측 위치 | 해석 |
| --- | --- | --- |
| 요청이 얼마나 대기하는가? | `vllm:num_requests_waiting`, `num_requests_running` | gauge. queue와 running은 서로 다른 상태 |
| 첫 출력이 느린가? | `vllm:time_to_first_token_seconds` | histogram. server 기준과 client 기준의 시작/끝을 구분 |
| 생성 중 출력 간격이 느린가? | `vllm:inter_token_latency_seconds` | histogram. 스트리밍 출력 event 간 간격 |
| 요청당 생성 속도는? | `vllm:request_time_per_output_token_seconds` | 요청당 TPOT. ITL과 표본 가중치가 다름 |
| 전체 완료가 느린가? | `vllm:e2e_request_latency_seconds` | histogram. 실패/취소의 포함 여부를 별도로 확인 |
| queue/prefill/decode 중 어디인가? | `vllm:request_queue_time_seconds`, `request_prefill_time_seconds`, `request_decode_time_seconds` | 구간별 histogram; 각 구간 p95 합은 E2E p95가 아님 |
| 얼마나 계산했는가? | `vllm:prompt_tokens_total`, `generation_tokens_total` | counter의 rate를 입력/생성 token/s로 분리 |
| 몇 요청을 완료했는가? | `vllm:request_success_total` | finish reason과 출력 제한을 확인. client가 사용한 성공과 동일하다고 단정하지 않음 |
| KV cache가 얼마나 찼는가? | `vllm:kv_cache_usage_perc` | 이름에 perc가 있어도 0–1 비율. VRAM 전체 비율과 다름 |
| cache 이득·압박은? | 실제 노출된 prefix hit/query·preemption 관련 지표 | 버전별 단위·counter 이름 확인; 토큰/요청 분모를 혼합하지 않음 |

기준은 [vLLM Metrics 설계](https://docs.vllm.ai/en/stable/design/metrics/)와 [Production Metrics](https://docs.vllm.ai/en/latest/usage/metrics/)입니다. 오래된 dashboard의 `gpu_cache_usage_perc` 등과 현재 이름을 무조건 섞지 않습니다. endpoint에서 확인되지 않은 metric은 별도 계측 또는 미지원으로 기록합니다.

TTFT는 queue·prefill만으로 완전히 설명되지 않을 수 있습니다. client에서는 네트워크·gateway·stream buffering도 포함됩니다. 요청당 TPOT는 일반적으로 출력 token 수가 2 이상일 때 `(E2E - TTFT)/(출력 token 수 - 1)`로 이해하되 서버/벤치마크의 한 토큰 응답 처리 차이를 확인합니다. streaming chunk가 여러 token을 담으면 event 간격과 token당 시간은 달라집니다.

## 3. 임베딩·reranker

| 관측 단위 | TEI 대표 metric | 확인할 내용 |
| --- | --- | --- |
| HTTP 요청 | `te_request_count`, `te_request_success` | batch 요청 하나와 입력 text 여러 개를 구분 |
| text 입력 | `te_embed_count`, `te_embed_success` | 성공 text/s의 분모. 한 요청의 text 수가 달라져도 비교 가능 |
| 요청 지연 | `te_request_duration` | 성공 요청의 histogram; timeout은 client에서 별도 기록 |
| text별 지연 | `te_embed_duration`, `te_embed_queue_duration` | 요청 단위 지연과 구분 |
| 전처리/추론 | `te_embed_tokenization_duration`, `te_embed_inference_duration` | GPU 밖의 시간을 분리 |
| 대기열 | `te_queue_size` | 대기 input 수 gauge |
| batch | `te_batch_next_size`, `te_batch_next_tokens` | scheduler poll의 histogram, 빈 poll 포함 여부 확인 |
| 오류 | `te_request_failure{err=...}` | 입력/route별 집계 경계가 요청 counter와 다를 수 있음 |
| rerank | `te_predict_*` | query-text pair 수를 작업량으로 사용 |

TEI의 counter는 이름에 `_total`이 없어도 counter일 수 있습니다. 특히 `te_request_failure / te_request_count`를 HTTP 오류율로 사용하지 않습니다. 동일 분모의 HTTP client/gateway 완료 기록을 따로 둡니다. [TEI 공식 metric 계약](https://huggingface.co/docs/text-embeddings-inference/metrics)

임베딩 pipeline에서는 **원문 문서 수 → chunk 수 → text 입력 수 → token 수 → 반환 vector 수 → 색인 성공 수**를 연결합니다. 재시도/중복과 길이 제한으로 버린 입력도 기록합니다. GPU 처리 성공이 vector DB 색인 성공을 의미하지 않습니다. [Qdrant 트랙](../../../search/qdrant/README.md)과 연결합니다.

## 4. 일반 모델·호스트·요청 추적

Triton의 `nv_inference_request_success`, `nv_inference_count`, `nv_inference_exec_count`는 요청·sample·backend 실행이라는 다른 단위입니다. `nv_inference_queue_duration_us` 같은 누적 duration의 rate/count 비율은 **평균 구간 시간**이며 p95가 아닙니다. cache·batch·ensemble 사용 시 metric 적용 범위를 확인합니다. [Triton Metrics](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/metrics.html)

호스트에서는 CPU 코어별 사용/포화·컨테이너 CPU throttling·RAM/host OOM·disk latency·network·파일 읽기·tokenizer worker를 같이 봅니다. trace에는 request 수신→queue→tokenization→H2D→inference→postprocess→응답 span을 둘 수 있습니다. 모든 span을 runtime이 기본 제공하지는 않으므로 직접 계측한 범위를 표시합니다.

metric label은 model/version·환경·instance·GPU UUID 등 제한된 집합을 선택합니다. request ID·원문·user ID는 label로 사용하지 않습니다. trace ID는 제한된 로그/trace 연결이나 지원하는 exemplar로 연결하고 metric cardinality를 무한히 늘리지 않습니다.

## 5. 숫자를 결론으로 바꾸기 위한 체크

1. 0인가, series 부재인가, N/A인가, stale 표본인가?
2. %인가 0–1인가? ms/us/s, MiB/byte가 섞이지 않았는가?
3. 물리 GPU인가 MIG instance인가? 같은 장치가 Pod별로 중복됐는가?
4. 완료·실패·timeout·취소·재시도의 분모가 같은가?
5. workload 길이·batch·cache·모델 revision이 같은가?
6. 계측 변경·restart·label 교체가 값의 변화를 만들었는가?

모든 그래프에 이 여섯 질문의 답을 남길 수 있어야 원인 분석 자료로 사용합니다.
