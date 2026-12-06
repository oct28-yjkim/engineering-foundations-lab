# 학생이 구현할 학습·평가 실행 계약

**현재 기존 `train_gpt.py`에는 `--config`, `--smoke`만 있습니다.** 아래 옵션은 L03~L08에서 추가할 과제이며 지금 실행 가능한 옵션으로 안내하지 않습니다. 실제 학습을 하지 않고 종료 코드 0을 내는 골격을 training 성공으로 등록하지 않습니다.

## Trainer CLI

구현 후 사용할 인터페이스 예시:

```bash
python3 train_gpt.py --config /inputs/config.json --data-manifest /inputs/data.json --output-dir /outputs/run-001
python3 train_gpt.py --config /inputs/config.json --data-manifest /inputs/data.json --output-dir /outputs/run-001 --resume /outputs/run-001/latest.pt
python3 evaluate_gpt.py --checkpoint /outputs/run-001/latest.pt --data-manifest /inputs/validation.json --output /outputs/run-001/eval.json
```

`--smoke`는 환경/정답 검사에만 사용합니다. 학습은 optimizer update를 실제로 수행하고 finite loss·global step·checkpoint artifact를 확인해야 성공합니다. 잘못된 config, 없는 데이터, NaN/Inf, checkpoint/tokenizer 불일치는 nonzero로 종료합니다. 아직 구현하지 않은 옵션을 무시하지 않습니다.

## 입력과 출력

| 항목 | 필수 내용 |
| --- | --- |
| data manifest | 원문 출처/허용 조건, revision·hash, train/val split, 문서/토큰 수, shard checksum |
| tokenizer | 종류·version·vocab size·EOT·byte fallback 정책, 파일 hash |
| config | seed, shape, context, batch/accumulation/world size, optimizer/schedule, precision, token/step 예산 |
| run.json | code commit, image digest, hardware, 라이브러리 버전, inputs hash, from_scratch=true/false |
| metrics.jsonl | step·tokens_seen·train loss·val loss·lr·tokens/sec·peak memory, 측정 단위/창 |
| checkpoint | model·optimizer·scheduler·RNG·data cursor·step, 완료 여부·checksum |
| eval.json | 같은 validation split/tokenizer, token-weighted loss·perplexity, 고정 생성 설정 |

PyTorch checkpoint는 신뢰한 자기 학습 산출물만 읽고 model-state 중심 형식과 사용 중인 PyTorch의 안전한 load 옵션을 확인합니다. 외부 임의 pickle을 자동으로 실행하는 경로를 만들지 않습니다.

## Kubeflow 연결 순서

1. CLI가 CPU에서 계약을 만족한 뒤 같은 명령을 학습용 image에 넣습니다. CPU smoke Dockerfile은 학습 의존성을 설치하지 않으므로 그대로 training image라고 부르지 않습니다.
2. CPU PyTorch 또는 검증한 CUDA/PyTorch 조합과 dependencies를 고정하고 `pip freeze`·image digest를 기록합니다. 코드와 config만 image에 복사하고 데이터·weight·credential은 별도 mount합니다.
3. Job에 resource request/limit, `backoffLimit=0`, deadline, 명시적인 output PVC를 지정합니다. 실패하면 evidence를 보존하고 resume 가능 여부를 결정합니다.
4. KFP container component에 입력 parameter/hash와 output artifact를 선언합니다. 이 코스의 `pipeline_smoke.py`는 단일 smoke task 예시이므로 학습/평가 task로 직접 확장해야 합니다.
5. L07에서만 Trainer runtime/TrainJob으로 옮깁니다. `num_nodes`만 늘리기 전에 분산 correctness 검사와 데이터 분할 계약을 통과합니다.

로컬 kind 기본 SC의 PVC는 node-local입니다. train/evaluate Pod가 서로 다른 node에 배치되면 PVC의 node affinity·접근 모드를 고려해야 합니다. 한 PVC를 무작정 모든 rank에 RWX로 요청하지 않습니다. 여러 노드 학습은 실제 RWX/공유 object storage 또는 rank별 shard 설계가 필요합니다.

## serving API 계약 예시

요청 `{"prompt":"Hello", "max_new_tokens":32, "temperature":0.8, "seed":42}`에 대해 completion, model_version, tokenizer_version, prompt/generated token 수를 반환합니다. max_new_tokens 상한, context 초과·빈 입력·미지원 tokenizer 오류, 동시성/timeout을 정의합니다. 스트리밍·KV cache·continuous batching·vLLM은 선택 심화이며 이 코스 파일만으로 제공되지 않습니다.
