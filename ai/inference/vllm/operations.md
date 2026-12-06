# vLLM 운영·장애 진단

[← 이 코스의 학습 순서·다음 단계](learning-path.md)

[실행 LAB](labs/README.md) · [GPU 관측 지표](../gpu-observability/metrics.md)

## 기준선 수집

```bash
nvidia-smi --query-gpu=name,memory.used,memory.total,utilization.gpu,temperature.gpu \
  --format=csv -l 2
# 다른 터미널
curl -fsS http://127.0.0.1:8000/metrics > ai/inference/vllm/runs/metrics-snapshot.txt
docker stats --no-stream vllm-lab
docker logs --tail 200 vllm-lab
```

`/metrics`의 실제 `HELP/TYPE`을 먼저 읽습니다. 대표 신호는 waiting/running gauge, request_success·prompt/generation token counters, TTFT·E2E histogram, prefix cache hit/query counters, KV 사용량입니다. metric의 존재와 단위를 endpoint에서 확인하고 [기존 PromQL](../gpu-observability/dashboards.md)의 이름과 대조합니다. KV 사용률은 전체 VRAM 사용률이 아니며 engine별 값을 namespace/model/version과 묶습니다.

| 증상 | 경쟁 원인 | 구별 증거 | 제한된 복구와 재검증 |
| --- | --- | --- | --- |
| 시작 실패·CUDA 오류 | driver/runtime 불일치, GPU 미전달 | 동일 image의 tensor smoke, `nvidia-smi`, startup log | runtime 경로부터 복구, 모델 요청 재시도 |
| 모델 다운로드 실패 | revision·네트워크·권한 | 저장소/commit 존재, HTTP 상태, 파일 hash | 정확한 공개 snapshot 재준비; 임의 weight 혼합 금지 |
| 400/404 증가 | context·모델 id·schema | 오류 body, `/v1/models`, tokenizer 길이 | 입력 계약 수정 후 동일 정상 요청 |
| 첫 출력 지연 | cold load/compile, queue·긴 prefill | warm/cold 분리, waiting, 입력 token 분포 | warm-up 또는 부하/입력 상한 변경, p95·오류 함께 검산 |
| VRAM 부족 | KV 예산, weight/activation, 다른 process | OOM stack·GPU process·context·동시성 | 한 번에 한 상한 축소; 정상화 후 원인과 한계 기록 |
| throughput 정체 | client/CPU/tokenizer, GPU memory/compute | client CPU·server CPU·GPU·queue | 측정 지점을 나눠 병목 검증; batch 무작정 증가 금지 |
| 취소 후 사용량 잔존 | abort 지연, reusable KV, allocator 예약 | running 감소·abort log·KV/allocated/reserved | 활성 요청 누수와 정상 예약 메모리 구별 |

## 배포와 운영 기능

**Readiness와 correctness:** `/health` 통과 후 golden prompt의 모델 ID·tokenizer·greedy next-token·usage를 검증합니다. custom export는 먼저 CPU logits parity를 통과해야 합니다. 품질과 API 가용성 관문은 따로 둡니다.

**용량:** 대표 입력 길이·출력 길이·동시성·오류율로 SLO를 정의하고 성공 throughput 및 목표 지연을 만족한 goodput을 따로 계산합니다. 기본 client는 closed-loop이므로 arrival-rate overload나 과부하 안정성을 보장하지 않습니다. 긴 시험은 요청 수·시간·VRAM 중단 조건을 먼저 적습니다.

**배포·rollback:** model revision·tokenizer hash·image digest·flags를 한 묶음으로 버전 관리합니다. 실습의 container restart는 중단 배포입니다. 무중단을 배우려면 별도 replica·충분한 GPU 여유·readiness·draining·routing이 필요하며 [llm-d 교체 LAB](../llm-d/gpt2.md)로 이어집니다.

**외부 노출:** 기본 서버는 localhost에만 bind합니다. 외부 서비스화 실습에서는 TLS·인증·요청 크기/시간 제한·rate limit을 앞단에서 설정하고, 관리 endpoint·metrics를 사용자 트래픽에서 분리합니다. 임의 remote model code 실행은 기본 경로에 없습니다. 로그의 prompt/응답·API key 보존 정책을 함께 설계합니다.

**종료:** client 실패와 진행 중 요청을 기록하고 서버를 내립니다. `--rm` container여도 읽기 전용 마운트의 모델 snapshot과 `runs/` 결과는 보존됩니다. 재시작 후 counter reset과 cold cache를 새 baseline으로 취급합니다.
