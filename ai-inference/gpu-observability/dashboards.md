# 대시보드·PromQL·알림 설계

[시작](README.md) · [지표 계약](metrics.md) · [운영 진단](operations.md)

## 1. Grafana의 다섯 행

| 행 | 패널 | 이 화면에서 답할 질문 |
| --- | --- | --- |
| 사용자 경험 | 제공 부하·완료/오류/timeout·E2E p50/p95/p99·TTFT·ITL/TPOT·표본 수 | 어느 요청 집단이 목표를 못 지키는가? |
| 서버 작업 | running/waiting·queue age/time·batch·입출력 길이·token/s 또는 text/s | 수요·스케줄링·작업량 중 무엇이 바뀌었는가? |
| GPU | UUID별 activity·FB used/free·SM/DRAM/tensor activity·전력·clock·온도 | 자원 포화인지 유휴인지, 메모리/전력 제약인지? |
| 호스트·배포 | CPU·throttling·RAM·disk/network·replica·restart·모델 로드/warmup | GPU 이전/이후 또는 배포 상태에 병목이 있는가? |
| 수집 상태 | target up·scrape 실패·metric 부재·기대 GPU 수·최근 표본·collector 설정 | 관측 시스템이 빠뜨린 것은 없는가? |

필터는 cluster/node·model/revision·workload·instance·GPU UUID·MIG entity로 구성합니다. 모델 서버의 `instance`와 exporter의 `instance`는 주소/포트가 다르므로 동일 키로 바로 join하지 않습니다. node/UUID/파드 메타데이터 매핑을 별도 검산합니다.

온도·전력·지연 등 서로 단위가 다른 값을 한 축에 겹치지 않습니다. 부하 시작·설정 변경·rollout·재시작을 annotation으로 표시하고, 누락을 선으로 이어 정상처럼 보이게 하지 않습니다.

## 2. 복사 전에 확인할 쿼리 계약

다음 예시는 [환경 문서](environment.md)의 `job` 이름과 classic histogram의 `_bucket` 출력을 가정합니다. vLLM의 `model_name`, TEI scrape target의 `model` label을 사용합니다. 모델 revision이 다르면 추가 label을 유지합니다. 비교 대상의 bucket 경계도 같아야 합니다.

설치한 Prometheus가 native histogram만 수집하도록 바뀌었다면 전용 문법으로 다시 작성합니다. percentile의 해상도는 bucket 설정에 영향을 받고 여러 instance의 p95 평균은 전체 p95가 아닙니다. [Prometheus histogram 설명](https://prometheus.io/docs/practices/histograms/)

### 장치 activity와 메모리

```promql
DCGM_FI_DEV_GPU_UTIL{job="dcgm"}

100 * DCGM_FI_DEV_FB_USED{job="dcgm"}
  / (DCGM_FI_DEV_FB_USED{job="dcgm"} + DCGM_FI_DEV_FB_FREE{job="dcgm"})
```

첫 쿼리는 원래 %이므로 100을 곱하지 않습니다. 둘째는 같은 entity/labels에서 **used+free 대비 used**를 계산합니다. reserved를 제외한 분모일 수 있어 명목 VRAM 전체 대비 점유율과 다를 수 있습니다. total과 reserved의 실제 계약을 확인합니다. 부재·지원 불가 값·중복 수집을 먼저 처리하고 모든 GPU를 무조건 sum하지 않습니다.

### vLLM 지연·작업량

```promql
histogram_quantile(
  0.95,
  sum by (le, model_name) (
    rate(vllm:time_to_first_token_seconds_bucket{job="vllm"}[5m])
  )
)

sum by (model_name) (
  rate(vllm:generation_tokens_total{job="vllm"}[5m])
)

sum by (model_name) (
  vllm:num_requests_waiting{job="vllm"}
)

100 * vllm:kv_cache_usage_perc{job="vllm"}
```

TTFT histogram은 관측된 요청만 반영할 수 있으므로 client timeout·실패·표본 수도 같이 봅니다. 생성 token/s는 SLO와 품질을 만족한 **goodput**과 같지 않습니다. waiting 합계는 engine당 series가 한 번만 수집된다는 조건을 확인합니다. KV는 0–1을 %로 바꾼 예시입니다.

### TEI 처리량·지연

```promql
sum by (model) (rate(te_request_count{job="tei"}[5m]))

sum by (model) (rate(te_embed_success{job="tei"}[5m]))

histogram_quantile(
  0.95,
  sum by (le, model) (
    rate(te_request_duration_bucket{job="tei"}[5m])
  )
)

sum by (model) (te_queue_size{job="tei"})

sum by (model, err) (rate(te_request_failure{job="tei"}[5m]))
```

각각 요청 유입/s, 성공 text/s, 성공 요청 p95, 대기 input 수, 오류 발생 rate입니다. 마지막 값은 동일 요청 분모의 HTTP 오류율이 아닙니다. batch 하나의 text 수가 달라지는 실험에서 앞의 두 처리량을 같이 보고 길이 분포까지 고정합니다. [TEI metrics](https://huggingface.co/docs/text-embeddings-inference/metrics)

### 수집 상태

```promql
up{job="dcgm"}

absent(up{job="dcgm"})

absent_over_time(DCGM_FI_DEV_FB_USED{job="dcgm"}[5m])
```

`up=0`은 알려진 target의 scrape 실패, `absent(up...)`는 target series 자체 부재입니다. 마지막 식은 해당 선택자에서 전체 field가 사라진 상황만 찾습니다. **GPU 여러 개 중 한 개 누락**은 기대 GPU inventory와 UUID/entity 집합을 비교해야 하며 위 식만으로 검출되지 않습니다. `up=1`도 exporter 내부 장치 수집 성공을 보장하지 않습니다. counter는 집계 전에 rate를 적용해 reset을 처리합니다. [PromQL 함수](https://prometheus.io/docs/prometheus/latest/querying/functions/)

## 3. SLI·SLO·goodput

실험 전에 아래 값을 숫자로 결정하되 서비스별 baseline과 사용자 요구로 정합니다. 예시 임계값을 운영 표준처럼 복사하지 않습니다.

| workload | SLI | 반드시 함께 정의 |
| --- | --- | --- |
| 대화형 LLM | client TTFT·ITL/TPOT·완료율·E2E | 입력/출력 길이 구간·streaming·timeout·취소·완료 사유 |
| 온라인 임베딩 | client request p95·HTTP 실패율 | batch/입력 길이·vector 차원·truncation·유효 입력 |
| 대량 임베딩 | 고유 문서/chunk 완료율·texts/s·token/s·최고 오래된 미처리 항목 | 재시도 중복 제외·인덱스 완료와 embedding 완료 분리·마감 시각 |
| GPU 플랫폼 | 할당 가능한 장치·건강 상태·수집 coverage | 물리/MIG/shared 자원 단위·planned maintenance |

**Goodput = 정한 지연·성공·품질 조건을 모두 만족한 작업량 / 시간.** LLM은 완료 요청 또는 생성 token 중 분모를 선택하고, 임베딩은 고유 text/chunk 단위를 선택합니다. 해당 조건을 연결하는 client 원장/계측이 필요하며 token counter 하나에서 goodput을 만들어내지 않습니다.

capacity는 요청률/동시성을 제한적으로 증가시키며 찾습니다. 요청을 보내려던 속도와 실제 전송 속도, 완료 속도를 모두 기록합니다. 응답이 느리면 부하도 줄어드는 closed-loop와 일정 도착률을 유지하는 open-loop는 다른 시험입니다. load generator CPU/네트워크가 먼저 포화되지 않았는지 확인합니다.

## 4. 알림과 대응

| 유형 | 조건 설계 | 조치 연결 |
| --- | --- | --- |
| 사용자 영향 | latency/오류 SLO 위반 + 최소 표본 + 지속/여러 관측 창 | workload·rollout·queue 비교, 제한/rollback/확장 판단 |
| capacity 경고 | queue/age 증가 + 처리율 정체 + 수요 증가 | backlog 해소 시간, admission·batch·replica 검토 |
| 메모리 | 실제 CUDA OOM/요청 실패 또는 여유 축소+증가 추세 | 입력/동시성/KV 설정·allocator·다른 process 확인 |
| 장치 건강 | 신규 Xid log·ECC 증가·장치 이탈·throttle 신호 | 노드/GPU·영향 workload 특정, runbook과 담당자 연결 |
| 관측 실패 | up=0·필수 field 부재·기대 UUID 누락 | 수집 경로/권한/collector/서비스 발견 복구 |

다음은 **학습용** rule 예시입니다. 2분은 exporter 수집 실패의 연속성을 관찰하기 위한 선택값이며 사용자 SLO 기준이 아닙니다.

```yaml
groups:
  - name: gpu-lab-collection
    rules:
      - alert: GpuExporterScrapeFailed
        expr: up{job="dcgm"} == 0
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "GPU exporter scrape failed"
          description: "Check the exporter target, reachability, and logs."
      - alert: GpuExporterTargetMissing
        expr: absent(up{job="dcgm"})
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "No GPU exporter target is present"
          description: "Compare service discovery with the expected inventory."
```

rule 파일을 Prometheus `rule_files`에 등록하고 `promtool check rules <파일>`로 확인합니다. firing 화면만으로 알림 전달을 검증했다고 하지 않습니다. 실제 receiver가 필요한 실습에서는 수신·중복 억제·silence·resolved까지 별도로 검증합니다. [Prometheus alerting rules](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/)

GPU 95%, VRAM 90%, 온도 특정 숫자 같은 보편 임계값을 주 경보로 삼지 않습니다. 정상 baseline·장치 사양·사용자 영향에 맞춰 정하고, 경고마다 담당자·runbook·되돌림·정상 복귀 조건을 붙입니다.

## 5. 비용·에너지

- GPU-hour당 처리량 = 유효 작업량 / 실제 사용 GPU-hours. TP replica는 사용한 모든 GPU 시간을 포함합니다.
- 단위 비용 = 관측 창의 귀속 비용 / SLO·품질 조건을 통과한 작업량. 유휴·warmup·실패·재시도 비용을 포함할지 명시합니다.
- GPU 에너지/작업 = 장치 에너지 counter 증가량 / 유효 작업량. 단위 변환·reset·동시 workload 귀속 확인.
- 전력 W 표본을 적분하는 추정은 표본 간격과 누락을 밝히고, GPU energy를 서버/시설 전체 energy로 표시하지 않습니다.

정가·할인·예약 약정·스토리지/네트워크 비용은 환경마다 다르므로 실제 비용 원장을 넣습니다. GPU activity를 비용 할인율이나 유효 작업 비율로 곱하지 않습니다.
