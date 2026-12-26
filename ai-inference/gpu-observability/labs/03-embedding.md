# 03. 실제 임베딩에서 batch·입력 길이·CPU/GPU 비교

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 고정한 모델과 바꾼 배치 크기 → 입력 길이별 CPU와 GPU의 처리량

1. **Skydive에 요청** “이 문서에서 ‘고정한 모델과 바꾼 배치 크기’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** GPU와 관측 도구의 지원 여부 및 비용을 먼저 확인하세요. 실습 단계 하나를 골라 시작·종료 시각과 출력 원본을 함께 남기세요.
3. **결과 확인** **입력 길이별 CPU와 GPU의 처리량**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

**마무리 질문** 배치 크기와 입력 길이의 영향을 따로 측정하려면 무엇을 고정해야 하나요?

실행기 계획 · 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[이전: CUDA 부하](02-cuda-load.md) · [목록](README.md) · [다음: HTTP 서빙](04-serving.md)

MiniLM으로 실습용 문장을 384개의 숫자로 표현합니다. 문장을 토큰으로 나누고 모델을 실행한 뒤 결과를 옮기는 동안 CPU와 GPU 사용량이 어떻게 달라지는지 확인합니다.

터미널 A에서 180초 관측을 시작한 뒤 B에서 실행합니다. 모델 첫 다운로드가 길면 다운로드가 끝난 후 새 관측 창으로 다시 측정합니다.

<!-- lab: paid tier=gpu skip reason="다른 터미널(A)에서 관측을 켜 두는 명령" -->
```bash
"$PY" scripts/observe.py --seconds 180 --output "$LAB_RESULTS/03-embedding"
```

<!-- lab: paid tier=gpu -->
```bash
"$PY" scripts/embed_load.py --device cpu --batch 2 --repeat 1 --revision "$EMBED_REV" --seconds 30 > "$LAB_RESULTS/03-cpu.jsonl"
"$PY" scripts/embed_load.py --device cuda --batch 2 --repeat 1 --revision "$EMBED_REV" --seconds 30 > "$LAB_RESULTS/03-gpu-b2.jsonl"
"$PY" scripts/embed_load.py --device cuda --batch 8 --repeat 1 --revision "$EMBED_REV" --seconds 30 > "$LAB_RESULTS/03-gpu-b8.jsonl"
"$PY" scripts/embed_load.py --device cuda --batch 8 --repeat 8 --revision "$EMBED_REV" --seconds 30 > "$LAB_RESULTS/03-gpu-long.jsonl"
```

첫 비교는 device만, 다음은 batch만, 마지막은 문장 반복 길이만 바꿉니다. 실제 tokenizer token 수를 기록하고 max sequence length 초과는 조용히 자르지 않고 실패시킵니다.

## 출력과 지표 연결

- `shape=(batch,384)`·유한값·정규화 norm을 확인합니다. batch=1로 따로 계산한 벡터와 비교해 입력 순서도 검산합니다.
- warmup 3회는 측정에서 제외합니다. 최초 모델 로드와 CPU/GPU의 wall time을 throughput에 섞지 않습니다.
- `texts_per_second`, `input_tokens_per_second`, batch p50/p95, GPU peak allocated와 장치 VRAM/activity를 함께 봅니다.
- 이 수치는 반복 합성 입력의 처리량이며 고유 문서 수·검색 품질·end-to-end 인덱스 처리량이 아닙니다.
- CPU 결과와 CUDA 결과는 완전히 같은 bit를 요구하지 않습니다. dtype·수치 허용오차·검색 품질은 별도 평가 축입니다. FP16 확장은 고정 query-document 정답 세트로 품질을 먼저 검산합니다.

작은 batch에서는 CPU/tokenizer·Python 비용이 커 GPU 사용률이 낮을 수 있습니다. batch 확대가 항상 지연을 개선하지는 않습니다. 길어진 문장이 throughput을 낮추면 padding·token 수·최대 길이를 함께 확인합니다.

**복구:** 마지막 조건을 `--batch 2 --repeat 1`로 되돌려 첫 CUDA 조건과 비교합니다. OOM이 나면 더 큰 batch를 시도하지 않습니다. 각 프로세스 종료로 모델 VRAM은 해제됩니다. 모델/cache 파일은 다음 실습에 재사용합니다.

**완료:** CPU/GPU 비교 1개, batch 비교 1개, 길이 비교 1개와 결과 검산을 [보고서](../templates/experiment-report.md)에 작성합니다. 다음 단계는 같은 종류의 작업을 HTTP 서버 뒤에서 관측합니다.
