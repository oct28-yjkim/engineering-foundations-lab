# vLLM·llm-d·GPT-2 검증 기록

## 2026-12-27 · [llm-d 실행 LAB](../llm-d/labs/README.md)

GitHub Actions Ubuntu에서 `python3 scripts/lab_run.py ai-inference/llm-d`로 kind·Helm 설치부터 D01~D08의 명령 블록 8개와 최종 검사·정리까지 통과했습니다. [실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043919945/job/160918885260)

CPU simulator의 정상 요청 20건과 단일 복제본 요청 12건이 성공했습니다. 두 장애 모두 503이었고, 각각 정상화 후 4건과 스트리밍 12건이 모두 성공했습니다. 마지막 검사에서 Ready 2개와 라우터 응답을 확인하고 클러스터를 정리했습니다. GPU 성능과 실제 모델의 접두사 캐시 적중률은 측정하지 않았습니다.

## 2026-12-05 · 실제 수행

- Windows Python 3.12.14 전용 venv, torch 2.9.1+cpu·transformers 4.57.3·tokenizers 0.22.1.
- 공통 client 검사 4개 통과: 실제 localhost HTTP/SSE, HTTP 오류, 잘린 stream, 빈 event, usage 누락 처리.
- GPT 모델 검사 5개 통과: causal independence, tied weight/checkpoint, 독립 HF logits 비교, 잘못된 정사각 projection 전치 검출, gradient/fixed-batch overfit, context guard.
- 합성 corpus로 **실제 CPU 학습 200 step** 수행. 451,584 parameter, train 640 token·validation 133 token, seed42. 고정 validation batch loss **5.735663 → 3.806413**. 최종 sampled train loss 0.969230. 일반화/언어모델 품질 benchmark가 아님.
- 학습 checkpoint의 HF export, 3개 prompt 전체 CPU FP32 logits 비교와 저장/재로드 검산 통과. 최대 절대 오차 **1.84774399e-6**, atol/rtol 각각 2e-5.
- checksum을 검증한 Helm 3.19.0과 공식 standalone chart 1.0.0으로 기본/prefix 설정을 렌더링. 각 10개 자원, pinned EPP/Envoy image·pool selector·서비스 포트 확인. Helm lint 통과.
- 공식 GAIE 1.6.2 `InferencePool` CRD schema로 기본/prefix의 2개 pool 검증. Python 구문·YAML parsing·문서 내부 파일 링크 304개, Bash 코드 블록 43개·script 7개 구문 검사 통과. 동시 반영된 OpenStack 코스를 보존한 최종 안내 문서 기준입니다.

학습 weight·다운로드한 도구·chart·rendered YAML·결과 JSON은 `runs/`에 있으며 Git에서 제외합니다. 합성 `data.txt`와 실행 코드는 저장소에 포함합니다. 재현 명령은 [GPT-2](../vllm/gpt2/README.md), [client](README.md), [llm-d 설치](../llm-d/environment.md)에 있습니다.

## 실행하지 않은 범위

- WSL/Linux GPU의 CUDA tensor smoke, vLLM 0.34/0.30 실제 GPU 서버·성능·취소·cache.
- GPU Kubernetes의 공개/custom GPT-2 Deployment, registry push, 실제 route·rollout·rollback.
- GPT-2 124M 장기 사전학습, 다중 GPU·P/D·KV events·autoscaling·외부 Gateway/인증.

Helm 렌더링과 schema 검사는 runtime readiness·plugin 동작·GPU 호환성을 보증하지 않습니다. 위 환경 실습을 수행한 학습자는 [보고서](report-template.md)에 image digest·model/tokenizer hash·명령·예상/실측·실패·복구를 추가합니다.
