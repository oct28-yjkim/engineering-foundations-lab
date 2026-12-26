# 04. vLLM·TEI에 요청 부하를 주고 서버 지표 연결하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 요청 도착량 → 대기열 길이와 응답 지연이 함께 커진 구간

1. **Skydive에 요청** “이 문서에서 ‘요청 도착량’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** GPU와 관측 도구의 지원 여부 및 비용을 먼저 확인하세요. 실습 단계 하나를 골라 시작·종료 시각과 출력 원본을 함께 남기세요.
3. **결과 확인** **대기열 길이와 응답 지연이 함께 커진 구간**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

**마무리 질문** 요청이 느려진 구간과 서버의 대기열이 늘어난 구간이 일치하나요?

실행기 계획 · 기본 제외 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[이전: 임베딩](03-embedding.md) · [목록](README.md) · [다음: 수집·대시보드](05-metrics.md)

서버에 요청을 더 보내면 GPU 사용량과 응답 시간은 어떻게 달라질까요? 터미널 A에서 서버를 띄우고 B에서 측정을 시작한 뒤 C에서 요청을 보냅니다. 6GB GPU에서는 vLLM 종료 후 TEI를 시작합니다. 각 터미널은 [00의 작업 디렉터리와 환경 변수](00-prepare.md)를 사용합니다.

## 1. vLLM 정상 요청부터

터미널 A에서 작은 Qwen을 실행합니다. 첫 로딩은 수 분 걸릴 수 있으며 API readiness 전에는 부하를 시작하지 않습니다.

<!-- lab: paid tier=gpu skip reason="서버를 띄워 두는 터미널(A)" -->
```bash
VLLM_USE_V1=1 VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 OMP_NUM_THREADS=4 "$PY" -m vllm.entrypoints.openai.api_server --model Qwen/Qwen2.5-0.5B-Instruct --revision "$LLM_REV" --served-model-name lab-model --host 127.0.0.1 --port 18351 --dtype half --max-model-len 256 --max-num-seqs 2 --gpu-memory-utilization 0.45 --enforce-eager --disable-log-requests
```

C에서 정상 API와 부하 전 지표를 확인합니다.

<!-- lab: paid tier=gpu -->
```bash
curl --fail http://127.0.0.1:18351/v1/models
curl --fail http://127.0.0.1:18351/metrics > "$LAB_RESULTS/04-vllm-before.txt"
"$PY" scripts/http_load.py --kind vllm --url http://127.0.0.1:18351 --stream --seconds 1 --max-requests 1 --output "$LAB_RESULTS/04-vllm-smoke.json"
```

B에서 동시 수집을 시작합니다.

<!-- lab: paid tier=gpu skip reason="다른 터미널(A)에서 관측을 켜 두는 명령" -->
```bash
"$PY" scripts/observe.py --seconds 150 --metrics-url http://127.0.0.1:18351/metrics --output "$LAB_RESULTS/04-vllm-observe"
```

C에서 **동시성만** 변경합니다. 첫 오류/10초 초과로 client가 중단되면 증가를 멈춥니다. shell loop로 모든 조건을 자동 밀어붙이지 않습니다.

<!-- lab: paid tier=gpu -->
```bash
"$PY" scripts/http_load.py --kind vllm --url http://127.0.0.1:18351 --stream --concurrency 1 --seconds 30 --output "$LAB_RESULTS/04-vllm-c1.json"
"$PY" scripts/http_load.py --kind vllm --url http://127.0.0.1:18351 --stream --concurrency 2 --seconds 30 --output "$LAB_RESULTS/04-vllm-c2.json"
"$PY" scripts/http_load.py --kind vllm --url http://127.0.0.1:18351 --stream --concurrency 4 --seconds 30 --output "$LAB_RESULTS/04-vllm-c4.json"
```

그 다음에는 c1에서 `--repeat 8`만 변경해 입력 길이, 별도 실행에서 `--max-tokens 32`만 변경해 출력 **상한**을 비교합니다. EOS 때문에 실제 출력이 짧아질 수 있으므로 서버 usage의 실제 token 수를 기록합니다. 이 fixture는 같은 prompt를 반복하므로 서버 로그의 `enable_prefix_caching` 값과 cache hit 지표를 함께 남깁니다. cache가 켜져 있으면 warm cache 실험이며 cold prefill 성능으로 해석하지 않습니다. cache on/off 비교는 해당 버전의 `--help`로 옵션을 확인한 뒤 별도 서버 실행으로 분리합니다.

| client 출력 | 서버 raw metrics에서 찾을 항목 | 해석 |
| --- | --- | --- |
| 성공 수·오류·E2E p95 | request_success, e2e_request_latency | HTTP 200이라도 빈/깨진 결과면 성공에서 제외 |
| first_content p95 | time_to_first_token_seconds, queue | 첫 비어 있지 않은 SSE content 도착; 서버 TTFT와 범위가 다름 |
| content_chunk_gap | inter_token_latency 등 실제 노출 필드 | chunk는 여러 token일 수 있음. chunk gap을 ITL로 이름 바꾸지 않음 |
| output_tokens/s | generation_tokens counter | usage가 없으면 client token/s는 null; 추정하지 않음 |
| 지연·처리량 | running/waiting·KV cache·GPU activity/VRAM | c4가 max-num-seqs 2를 넘어도 queue/지연 증가가 반드시 재현되는 것은 아님 |

vLLM 0.8.5의 [metric 정의](https://docs.vllm.ai/en/v0.8.5/serving/metrics.html)와 실제 `/metrics`를 우선합니다. engine V0/V1·버전에 따라 label과 이름이 다릅니다.

## 2. vLLM 종료 후 TEI

A에서 `Ctrl+C`, `nvidia-smi`로 모델 프로세스 종료를 확인합니다. TEI는 RTX 3050 **SM86**용 이미지이며 다른 GPU에 무조건 재사용하지 않습니다.

<!-- lab: paid tier=gpu skip reason="서버를 띄워 두는 터미널(A)" -->
```bash
export TEI_IMAGE=ghcr.io/huggingface/text-embeddings-inference@sha256:57f80068bbdd3cf8c8899e8347b91ff30d45c3b608cefab5974bb9ac90ffe3b9
mkdir -p "$HF_HOME/hub"
docker run --rm --name gpu-lab-tei --gpus all -p 127.0.0.1:18352:80 -v "$HF_HOME/hub:/data" "$TEI_IMAGE" --model-id sentence-transformers/all-MiniLM-L6-v2 --revision "$EMBED_REV" --dtype float16 --max-concurrent-requests 16 --max-batch-tokens 512 --max-client-batch-size 8
```

이 버전에서는 client batch가 내부 여러 입력 작업으로 풀립니다. `max-client-batch-size=8` 실험에 맞춰 `max-concurrent-requests=16`으로 둡니다. 상한 4에서 batch 8을 보내면 queue의 `Full(..)` panic과 연결 종료가 실제 발생했습니다. 메모리를 늘리는 조치가 아니라 입력 수용 설정을 맞춘 것입니다. 다른 버전의 처리 계약은 다시 확인합니다.

다른 터미널 C에서 health와 정상 요청을 확인합니다.

<!-- lab: paid tier=gpu -->
```bash
curl --fail http://127.0.0.1:18352/health
"$PY" scripts/http_load.py --kind tei --url http://127.0.0.1:18352 --batch 2 --seconds 1 --max-requests 1 --output "$LAB_RESULTS/04-tei-smoke.json"
```

B:

<!-- lab: paid tier=gpu skip reason="다른 터미널(A)에서 관측을 켜 두는 명령" -->
```bash
"$PY" scripts/observe.py --seconds 120 --metrics-url http://127.0.0.1:18352/metrics --output "$LAB_RESULTS/04-tei-observe"
```

C:

<!-- lab: paid tier=gpu -->
```bash
"$PY" scripts/http_load.py --kind tei --url http://127.0.0.1:18352 --batch 2 --seconds 30 --output "$LAB_RESULTS/04-tei-b2.json"
"$PY" scripts/http_load.py --kind tei --url http://127.0.0.1:18352 --batch 8 --seconds 30 --output "$LAB_RESULTS/04-tei-b8.json"
"$PY" scripts/http_load.py --kind tei --url http://127.0.0.1:18352 --batch 8 --repeat 8 --seconds 30 --output "$LAB_RESULTS/04-tei-long.json"
```

응답 수·384차원·유한값·normalize norm을 검사합니다. HTTP harness의 shape 검사만으로 입력 순서나 검색 품질을 인증하지 않으며 [03의 순서 검산](03-embedding.md)을 함께 수행합니다. texts/s와 requests/s를 구분하고 TEI `te_request_count`, queue/inference/tokenization histogram, 서버가 합친 batch를 확인합니다. TEI 1.7.4에서는 API port의 `/metrics`를 실측했습니다. 다른 버전은 [metrics endpoint 계약](https://huggingface.co/docs/text-embeddings-inference/metrics)을 확인합니다.

## 부하 방식의 한계와 정리

이 client는 **closed-loop**입니다. worker가 응답을 받은 후 다음 요청을 보냅니다. 고정 RPS arrival/open-loop 부하가 아니므로 overload 시 실제 유입보다 낮은 부하를 줄 수 있습니다. warmup 1개를 제외하고 drain 시간까지 분모에 포함합니다. `--seconds`는 요청 투입 창이며 모델 로드·warmup·진행 요청의 종료까지 포함한 총 실행 시간이 아닙니다. 작은 표본 p95는 꼬리 지연의 확정 결론이 아닙니다. 각 요청의 원본 상태·지연을 JSON에 남깁니다. LLM의 `response_excerpt`가 실제 색상 이름인지 직접 확인합니다. 비어 있지 않다는 자동 검사만으로 의미 품질을 인증하지 않습니다.

**완료:** c1→c2 및 b2→b8에서 사용자 지연·서버 queue·GPU 사용을 같은 UTC 창으로 연결. 정상 출력을 확인한 뒤 [05](05-metrics.md)에서는 같은 요청을 대시보드에 연결합니다. 종료는 `docker stop gpu-lab-tei`; API/collector는 자동 종료 또는 각 터미널의 `Ctrl+C`입니다.
