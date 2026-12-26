# 기존 L0–L7 개념·사건 카드

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 주어진 증상과 가설 → 가설을 구별할 수 있는 측정값

1. **Skydive에 요청** “이 문서에서 ‘주어진 증상과 가설’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 첫 사례의 조건과 결과를 종이에 나눠 적으세요. 다음 사례에서 조건 하나가 달라졌을 때의 결과를 예상하고 본문과 대조하세요.
3. **결과 확인** **가설을 구별할 수 있는 측정값**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[시작](../README.md) · [환경](../environment.md) · [운영표](../operations.md) · [기록 양식](../templates/experiment-report.md)

실행 순서는 [새 00–08 LAB](README.md)을 따릅니다. 아래는 실험 가설·평가를 확장하는 기존 수동 설계 카드입니다. 모든 LAB은 대상/버전 확인 → 정상 기능 → 원리 설명 → 정상 관측 → 제약/사건 → 조치/같은 입력 재검증 순서로 진행합니다.

기본 이수는 L0–L2, L3 또는 L4, 서로 다른 사건 두 개의 회복 증거입니다. 약 12–18시간을 계획하되 환경 준비/모델 다운로드 시간은 별도입니다. 두 workload 전체, profiler, 클러스터는 심화에서 확장합니다. 정상 기준선이 실패하면 장애를 추가하지 않습니다.

## 공통 실험 계약

- 합성 입력만 사용하고 모델·tokenizer revision·dtype·입력 hash를 기록합니다.
- GPU 한 장에서는 LLM과 임베딩을 각각 측정합니다. 동시 실행은 별도 간섭 실험입니다.
- warmup 종료 조건(모델 로드/컴파일 완료와 지연 안정)을 정하고 cold-start 결과는 별도로 남깁니다.
- 예: 각 조건 warmup 후 5분 측정 × 3회. 지표 변동·표본 수에 따라 늘릴 수 있으나 처음 정한 시간/자원 상한 안에서 진행합니다.
- 부하 조건은 예를 들어 동시성 1→2→4→8까지만. 첫 오류/목표 지연 초과/정한 VRAM 여유 미달에서 중단하고 미재현을 허용합니다.
- 변경은 한 번에 하나, 원복 후 동일 fixture·측정 창으로 재검증합니다. p95/p99는 표본 수와 bucket 해상도를 함께 보고합니다.
- 외부 포트 공개·GPU reset·driver 변경·MIG 재구성·운영 OOM 유발은 기본 실습에 포함하지 않습니다.

## L0. 장치와 측정 경로 지도 — 약 1시간

**정상 기능:** [환경](../environment.md)의 nvidia-smi로 장치 UUID·VRAM·프로세스를 확인하고 단일 합성 요청의 모델 출력 형태를 검산합니다.

**원리/관측:** 요청이 client→API→queue/tokenizer→GPU→응답을 지나는 순서를 그립니다. 각 구간을 어느 도구로 볼지, 직접 볼 수 없는 구간은 어디인지 표시합니다.

**제약:** GPU/driver·profiler 지원과 컨테이너 PID 가시성 확인. GPU가 없으면 조사형으로 남깁니다.

**완료:** 환경 원장 + 요청 응답 + 5계층 관측 지도. 명령 성공만으로 정상 모델 추론을 인증하지 않습니다.

## L1. 유휴·모델 로드·warmup·부하 기준선 — 약 2–3시간

1. 모델 서버를 실행하기 전 장치 snapshot을 기록합니다.
2. 선정한 revision의 모델 서버를 준비하고 모델 로드 후 VRAM/활동을 기록합니다.
3. 정상 요청을 반복해 warmup을 분리합니다.
4. 일정한 입력 길이·batch·동시성으로 측정하고 client 원장을 남깁니다.
5. raw metrics, GPU CSV, Prometheus 쿼리 결과를 같은 시간 구간으로 보존합니다.
6. 요청을 멈춘 뒤 activity·queue·VRAM이 어떻게 달라지는지 설명합니다.

**정상 요청 예시:** LLM 서버에는 chat template이 있는 모델을 `lab-model` 이름으로, TEI에는 dense embedding 모델을 준비했다고 가정합니다. Linux shell 예시이며 인증을 사용하는 환경에는 해당 실습용 인증을 별도 적용합니다.

```bash
curl --fail --silent --show-error --max-time 30 http://127.0.0.1:8000/v1/models

curl --fail --silent --show-error --max-time 30 http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"lab-model","messages":[{"role":"user","content":"Name one color."}],"max_tokens":16,"stream":false}'

curl --fail --silent --show-error --max-time 30 http://127.0.0.1:8080/embed \
  -H 'Content-Type: application/json' \
  -d '{"inputs":["A cat sleeps.","A dog runs."],"truncate":false}'
```

API 형태·지원 모델은 [vLLM 서버 문서](https://docs.vllm.ai/en/latest/serving/openai_compatible_server/)와 [TEI Quick Tour](https://huggingface.co/docs/text-embeddings-inference/quick_tour)를 확인합니다. 서버 설치·모델 다운로드 명령은 선택한 GPU와 runtime의 공식 설치 절차를 따릅니다.

**완료:** 응답 내용/차원·유한값·순서를 검산하고 “요청이 없는데 VRAM이 유지되는 이유”의 후보를 설명합니다. 위 non-streaming curl로 TTFT/ITL을 측정했다고 하지 않습니다. HTTP 첫 byte 시간도 첫 생성 token 시간과 같지 않습니다.

## L2. GPU가 쉰 것인가, 수집이 끊긴 것인가 — 약 2시간

**정상:** L1 workload를 낮은 부하로 유지하며 exporter `up=1`, 실제 GPU field와 server counter 변화를 확인합니다.

**사건:** 자신이 관리하는 실습 exporter만 잠시 중지합니다. 모델 서버와 GPU 설정은 바꾸지 않습니다. 재기동 절차를 먼저 준비합니다.

**경쟁 가설:** A 실제 유휴 / B 수집 경로 단절. nvidia-smi·정상 client 응답·server metrics는 지속되는지 확인하고 Prometheus up/stale·Grafana no-data를 대조합니다.

**복구:** 동일 exporter 설정으로 재기동, raw /metrics→target up→필수 UUID/field→화면 순서로 확인합니다.

**완료:** 0과 no-data의 화면/쿼리 차이, 알림 pending/firing/resolved, 모델 응답 유지 여부를 기록합니다. exporter 자체 metric이 있으나 GPU field만 없는 경우는 지원/권한/collector 문제로 별도 분석합니다.

## L3. LLM의 TTFT·decode·KV 압박 — 약 3–4시간

**정상:** 짧은 prompt·작은 출력 상한·동시성 1에서 올바른 완료와 client/server 지연을 확보합니다. streaming client는 첫 비어 있지 않은 출력·이후 chunk·완료를 기록하고 chunk와 token 수를 혼동하지 않습니다.

**실험:** 다른 조건을 고정하고 (a) prompt 길이, (b) 출력 상한, (c) 동시성을 각각 독립적으로 바꿉니다. prefix cache on/off·재사용 여부는 기록합니다. 한 번에 세 축을 바꾸지 않습니다.

**관측:** client TTFT/E2E/timeout, server queue/prefill/decode, running/waiting·KV·input/output token/s, GPU activity·메모리.

**사건:** 상한 안에서 queue/tail 증가를 관찰하거나, 유효 길이 제한을 넘는 합성 입력 한 건을 보내 거부 위치를 확인합니다. 오류 응답도 보존할 수 있게 client를 준비합니다. 포화가 나오지 않으면 미재현으로 남깁니다.

**진단/복구:** queue 증가와 긴 prefill, client buffering을 경쟁 가설로 비교합니다. 부하/입력 조건 하나를 원복하고 정상 입력의 지연·완료·출력 형식을 다시 확인합니다.

**완료:** “TTFT 상승 = GPU 연산 부족”으로 단정하지 않는 비교표. prefill은 항상 compute-bound, decode는 항상 memory-bound라는 고정 법칙 대신 현재 batch·길이·장비의 측정으로 판단합니다.

## L4. 임베딩의 batch·길이·backlog — 약 3–4시간

**정상:** 같은 모델 revision으로 고정 text 집합을 임베딩하고 출력 수=입력 수, 차원·유한값·입력 순서를 검산합니다. normalize를 요구한 경우에만 norm 조건을 확인합니다.

**실험:** 작은 client batch에서 시작해 설정된 상한 내에서 증가시킵니다. 다음 실험에서는 batch를 고정하고 짧은/긴 text의 혼합 비율을 바꿉니다. 긴 문서의 chunk 정책·truncation 여부·유효 입력 token 수를 기록합니다.

**관측:** requests/s·고유 성공 texts/s·입력 token/s·queue·tokenization·inference·E2E p95·VRAM. client batch와 서버가 합친 실행 batch를 구분합니다.

**사건:** 설정된 max client batch 또는 입력 길이를 넘는 합성 요청 한 건으로 validation/overload/추론 오류를 구별합니다. HTTP 상태와 TEI 오류 종류를 보존합니다. 제한값을 확인하지 않은 채 무제한 batch를 만들지 않습니다.

**복구:** 정상 batch/길이로 되돌려 누락·중복 없이 vector를 다시 확보합니다. downstream 인덱스가 있다면 성공 ID 집합도 대조합니다.

**완료:** batch 확대의 throughput 이득과 tail/메모리 비용을 함께 제시. 최적화 전후 고정 query-document relevance 평가로 품질을 비교합니다. 테스트 fixture가 제공되는 것은 아니므로 정답/판정 기준을 먼저 작성합니다.

## L5. GPU 앞단의 병목 — 심화 3–4시간

**정상:** CPU tokenizer·데이터 로더·client의 자원이 충분한 기준선을 먼저 잡습니다.

**사건:** 자신이 작성한 실습 전처리에 제한된 지연을 넣거나 worker 수 하나만 줄입니다. 이미 운영 중인 공용 노드의 CPU quota는 바꾸지 않습니다.

**관측:** client 제공 부하·server 도착률·tokenization·queue·CPU/throttling·GPU 공백. 낮은 GPU 활동과 낮은 수요, CPU 입력 공급 부족을 구별합니다.

**복구/완료:** 주입 지연/worker 설정을 원복해 같은 입력의 처리량과 latency가 회복되는지 검산합니다. synthetic 지연을 실제 tokenizer 결함 재현으로 표시하지 않습니다.

## L6. VRAM·allocator·짧은 profiler — 심화 4–6시간

[프로파일링](../profiling.md)을 따라 정상 forward의 메모리와 타임라인을 수집합니다. dtype·batch·길이 중 한 변수만 바꾸고 peak·live/reserved·장치 메모리를 함께 기록합니다.

OOM은 폐기 가능한 단일 프로세스에서만 선택합니다. 먼저 자원 상한·저장할 로그·원복을 정합니다. 상한 안에서 재현되지 않으면 OOM 미재현으로 남깁니다. 커널 OOM 로그/exit 상태·CUDA 예외·클라이언트 실패를 연결하고 host RAM 부족과 구분합니다.

**완료:** profiler 없는 기준선과의 성능 차이, 메모리 시점별 비교, 최적화 후 동일 입력의 수치 허용오차/품질·지연·메모리 회복. `empty_cache()` 호출만으로 누수 복구를 주장하지 않습니다.

## L7. 다중 GPU 또는 통합 캡스톤 — 심화/추가 환경

- 단일 GPU: LLM 또는 임베딩 하나를 골라 SLO·goodput·단위 비용까지 연결합니다.
- 다중 GPU: replica 확장과 tensor parallel 확장을 별도 비교합니다. 실제 GPU 수·topology·NCCL/통신·rank별 시간을 기록합니다.
- Kubernetes: [분산 문서](../distributed.md)의 UUID→파드 매핑, 공유 한계, ServiceMonitor 발견, pending/restart를 확인합니다.
- 공통: 사건 두 개를 복구하고 팀원이 실행 조건·미실측 부분을 구별할 수 있는 [보고서](../templates/experiment-report.md)를 제출합니다.

GPU가 없으면 공개/제공 기록의 출처를 명시한 진단 설계를 제출합니다. 가상 수치·기대 그래프를 실제 GPU 실행 증거로 사용하지 않습니다.
