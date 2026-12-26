# vLLM 실행 LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 학습한 모델을 내보낸 뒤 서버가 같은 입력을 일관되게 처리하는지 확인합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 토큰과 출력, 첫 토큰 시간과 생성 속도를 대조합니다. CPU에서의 내보내기와 실제 GPU 서빙은 따로 확인합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

**마무리 질문** 동시에 처리하는 요청이 늘면 첫 토큰까지의 시간과 전체 처리량이 각각 어떻게 달라질까요?

실행기 계획 · 기본 제외 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[설치](../environment.md)를 마치고 저장소 루트에서 실행합니다. 서버 기동·확인·정리는 `source ai-inference/vllm/labs/env.sh` 후 `lab_up`(백그라운드 serve.sh, prefix cache off)·`lab_check`·`lab_down`으로도 할 수 있고, GPU 호스트에서는 `python3 scripts/lab_run.py ai-inference/vllm --include-paid`가 아래 블록을 차례로 실행합니다([LAB 표준](../../../foundations/lab-standard.md)). 아래 model 이름은 `lab-model`, port는 8000입니다. 결과 파일 이름은 매번 새로 정합니다.

## V01–02: 정상 completion과 streaming

<!-- lab: paid tier=gpu -->
```bash
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/v1/models
curl -fsS http://127.0.0.1:8000/v1/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"lab-model","prompt":"The purpose of this lab is","max_tokens":16,"temperature":0,"seed":42}'
python3 ai-inference/common/client.py --stream --out ai-inference/vllm/runs/stream-01.json
python3 ai-inference/common/client.py --stream --out ai-inference/vllm/runs/stream-02.json
curl -fsS http://127.0.0.1:8000/metrics > ai-inference/vllm/runs/metrics-start.txt
```

`choices.text`, `finish_reason`, `usage`, model id를 읽습니다. 두 greedy 출력과 tokenizer가 동일한지 비교합니다. `[DONE]` 없는 stream은 실패입니다. 첫 SSE event는 빈 문자열일 수 있어 첫 event 시각을 TTFT로 쓰지 않습니다. GPT-2의 완성문이 자연스럽다는 이유만으로 품질 평가를 통과시키지 않습니다.

독립 확인: prompt token 수를 tokenizer로 계산해 API `usage.prompt_tokens`와 대조합니다. tokenizer 설치는 [GPT-2 환경](../gpt2/README.md)을 사용할 수 있습니다.

<!-- lab: paid tier=gpu -->
```bash
python3 -c 'from transformers import AutoTokenizer; t=AutoTokenizer.from_pretrained("ai-inference/vllm/runs/gpt2-public"); print(len(t.encode("The purpose of this lab is", add_special_tokens=False)))'
```

## V03–04: 입력·출력·동시성을 분리

<!-- lab: paid tier=gpu -->
```bash
python3 ai-inference/common/client.py --requests 2 --out ai-inference/vllm/runs/warmup.json
for c in 1 2 4; do
  python3 ai-inference/common/client.py --requests 24 --concurrency "$c" --stream \
    --out "ai-inference/vllm/runs/concurrency-$c.json"
done
curl -fsS http://127.0.0.1:8000/metrics > ai-inference/vllm/runs/metrics-end.txt
```

반복 3회는 파일 이름에 run 번호를 추가합니다. 다음에는 concurrency를 고정하고 output 8/16/32만 변경합니다. input 길이는 tokenizer token 수 기준으로 비교하며 `input+max_tokens <=128`을 지킵니다. queue·running·token counter 증가·p95·실패율을 나란히 적습니다. 24개는 초기 기능 관측용이며 실제 용량 판단에는 더 많은 표본과 대표 입력 분포가 필요합니다. 증상이 안 나오면 '미재현'으로 기록합니다.

## V05: prefix cache on/off

1. cache off baseline을 저장하고 `docker stop vllm-lab`로 종료합니다.
2. `bash ai-inference/vllm/scripts/serve.sh ai-inference/vllm/runs/gpt2-public on`으로 새 서버를 켭니다.
3. 아래 고정 prefix를 준비하고 token 수를 확인합니다. 128 context에서 output 8을 남겨야 합니다.

<!-- lab: paid tier=gpu -->
```bash
python3 -c 'from pathlib import Path; Path("ai-inference/vllm/runs/prefix.txt").write_text("A cache stores earlier tokens. "*8, encoding="utf-8")'
curl -fsS http://127.0.0.1:8000/metrics > ai-inference/vllm/runs/cache-before.txt
python3 ai-inference/common/client.py --prompt-file ai-inference/vllm/runs/prefix.txt --max-tokens 8 \
  --stream --out ai-inference/vllm/runs/cache-cold.json
python3 ai-inference/common/client.py --prompt-file ai-inference/vllm/runs/prefix.txt --max-tokens 8 \
  --requests 12 --stream --out ai-inference/vllm/runs/cache-warm.json
curl -fsS http://127.0.0.1:8000/metrics > ai-inference/vllm/runs/cache-after.txt
```

실제 노출되는 prefix cache hit/query counter의 **증가량**을 확인합니다. 짧은 prefix는 완성 block을 만들지 않아 hit가 적을 수 있습니다. 작은 GPT-2·짧은 출력에서는 overhead 때문에 latency 향상이 안 보일 수 있습니다. hit 증가와 latency 개선을 별도로 판단합니다. 다른 첫 단어로 바꾼 입력도 비교하고, 재시작 후 cache가 보존됐다고 가정하지 않습니다.

## V06: 실패와 회복

사건 A, 없는 model 이름:

<!-- lab: paid tier=gpu -->
```bash
python3 ai-inference/common/client.py --model does-not-exist --out ai-inference/vllm/runs/wrong-model.json
python3 ai-inference/common/client.py --out ai-inference/vllm/runs/recovered-model.json
```

첫 명령의 nonzero exit와 HTTP 오류를 보존합니다. 서버 종료가 아니라 요청 model 계약 문제임을 `/v1/models`로 가릅니다. 두 번째 명령은 정상이어야 합니다.

사건 B, context 초과:

<!-- lab: paid tier=gpu -->
```bash
python3 -c 'from pathlib import Path; Path("ai-inference/vllm/runs/too-long.txt").write_text("hello "*200, encoding="utf-8")'
python3 ai-inference/common/client.py --prompt-file ai-inference/vllm/runs/too-long.txt \
  --out ai-inference/vllm/runs/context-error.json
python3 ai-inference/common/client.py --out ai-inference/vllm/runs/recovered-context.json
```

GPU OOM과 입력 길이 검증 실패는 다릅니다. 모델 position 한도를 넘겨 `max-model-len`만 키우는 조치는 하지 않습니다. 선택 실험으로 GPT-2에 `/v1/chat/completions`를 보내 chat template 부재를 확인합니다. template 문자열을 붙이는 것만으로 instruction tuning이 생기지 않습니다.

## V07–08: 취소·종료·재배포

`curl -N --max-time 0.05`와 streaming 요청으로 client timeout을 유도해 exit 28을 기록합니다. 출력 64 token·context 합 128 이하로 제한합니다. 요청이 너무 빨리 끝나면 취소는 미재현입니다. 서버 로그와 running gauge가 줄어드는지 확인하고 다른 정상 요청이 회복되는지 검사합니다.

<!-- lab: paid tier=gpu -->
```bash
docker logs vllm-lab > ai-inference/vllm/runs/server-before-stop.txt 2>&1
docker stop vllm-lab
```

같은 snapshot으로 재기동해 정상 입력·streaming·token usage를 다시 확인합니다. counter reset은 오류 증가로 해석하지 않습니다. 다음 [GPT-2 LAB](../gpt2/README.md)에서 custom export로 model 경로를 교체하고 공개 baseline으로 되돌립니다. 재시작/교체 중의 진행 요청은 실패할 수 있으며 자동 무손실 전환을 주장하지 않습니다.
