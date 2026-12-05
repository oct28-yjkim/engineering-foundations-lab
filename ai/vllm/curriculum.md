# vLLM 기본 8회와 심화

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

[실행 LAB](labs/README.md) · [기록 양식](../serving-common/report-template.md)

| 회차·시간 | 배우는 것 | 실습과 통과 기준 |
| --- | --- | --- |
| V01·3h | runtime·driver·model·tokenizer | 설치, CUDA tensor, 모델 snapshot/hash, 실제 completion 성공 |
| V02·2h | API·sampling·streaming | 같은 prompt의 greedy 반복, SSE 완료, usage·finish reason 확인 |
| V03·2h | tokenize→prefill→decode | 입력/출력 길이 각각 변경, client 지연과 서버 지표의 경계를 설명 |
| V04·3h | scheduler·continuous batching | concurrency 1/2/4, throughput와 p95·queue를 함께 비교 |
| V05·3h | KV block·prefix cache | cache off/on 각각 cold/warm 실험, hit/query 증거와 재시작 영향 |
| V06·2h | context·자원·API 제약 | 긴 입력·없는 model 이름·chat 오용, 오류 분류와 정상 요청 회복 |
| V07·3h | 운영·취소·재시작 | 종료 중 요청과 새 요청 구분, 지표 reset·새 baseline, incident 2건 |
| V08·2h | 배포·회귀·버전 | GPT-2 artifact 고정, 모델 교체 전후 평가, rollback 계획과 보고서 |

**기본 완료:** 실행 증거가 있는 정상/streaming 요청, 기능 변경 실험 2개, 서로 다른 사건 2개와 동일 입력 복구, 소스 함수 2개 추적. 지표 이름을 외우거나 서버가 뜬 것만으로 끝내지 않습니다.

## 심화 과제

1. **Chunked prefill:** `vllm serve --help`의 현재 flag 확인 후 `--enable-chunked-prefill`과 token budget 128/256을 비교합니다. GPT-2 context 1024 이내에서 긴/짧은 prompt를 섞고 short-request tail을 기록합니다. 새 명령은 script 복사본에서 변경하고 diff를 제출합니다.
2. **Tensor/pipeline parallel:** 실제 2개 이상 GPU에서 지원 모델의 head 수·layer 분할과 TP/PP 설정을 확인합니다. 동일 모델 1 GPU와 비교해 통신·메모리·latency를 기록합니다. replica 수 증가와 TP를 구분합니다. GPU 한 장의 two-process 실험을 TP 이수로 부르지 않습니다.
3. **LoRA·quantization:** 지원 표에 표시된 별도 모델과 라이선스가 확인된 adapter/quantized artifact를 사용합니다. base/adapter id, rank, dtype, 정확도 회귀, 지원 backend를 기록합니다. **이 GPT-2 기본 예제에는 LoRA·양자화 weight가 없습니다.**
4. **프로파일러:** [GPU 관측](../gpu-observability/README.md)과 연결해 prefill과 decode의 연산/메모리 차이를 trace에서 찾습니다. profiler overhead가 없는 baseline도 함께 남깁니다.

심화는 구현·장비·실측 자료를 추가하는 과제이며 기본 파일이 해당 환경을 자동으로 만들지 않습니다.
