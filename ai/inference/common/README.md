# 추론 서빙 공통 도구와 이수 경로

[전체 지도](../../../STUDY_GUIDE.md) › [AI](../../README.md) › [추론 서빙](../README.md) › 서빙 공통

[AI 지도](../../README.md) · [vLLM](../vllm/README.md) · [llm-d](../llm-d/README.md) · [검증 기록](validation.md)

추천 순서는 **vLLM 기본 8회 → GPT-2 6회 → llm-d 기본 8회 → GPT-2 클러스터 배포**입니다. llm-d의 CPU 경로는 vLLM과 병행해도 됩니다. Python·HTTP·Docker 기초가 필요하며 llm-d에서는 Pod/Deployment/Service·label·namespace를 먼저 알아야 합니다. 제품을 사용하는 기본 과정과 소스 분석·다중 GPU 심화는 각각 이수합니다.

| 경로 | 환경 | 학습 결과 |
| --- | --- | --- |
| vLLM 기본 8회·약 20시간 | WSL2/Linux + 호환 NVIDIA GPU, Docker | 실제 추론·streaming·cache·성능·오류/복구 |
| GPT-2 연결 6회·약 18시간 | tiny 학습/변환은 CPU, vLLM 검증은 GPU | 수동 attention 모델 → HF 변환 → 서빙 계약 → 배포 |
| llm-d 기본 8회·약 20시간 | WSL2/Linux, Docker + kind, GPU 불필요 | 실제 라우터 + 공식 simulator의 배치·선택·장애/복구 |
| llm-d GPT-2·약 6시간 | GPU가 할당되는 별도 Kubernetes | 실제 GPT-2 백엔드, custom artifact, 교체·복구 |

시간은 실습 예산이며 이미지 다운로드·환경 수리·장기 사전학습 시간은 별도입니다. GPT-2 124M을 처음부터 구현하는 자세한 학습은 [기존 GPT 과정](https://github.com/oct28-yjkim/gpt-from-scratch)과 [Kubeflow 연계](../../mlops/kubeflow/llm/README.md)를 사용합니다. 여기에는 그 결과를 실제 서빙 형식으로 옮기는 실행 예제를 추가합니다.

## 요청 도구

저장소 루트, Python 3.11+에서 실행합니다. 패키지 설치는 필요 없습니다. 서버는 먼저 해당 코스에서 켭니다.

```bash
python3 ai/inference/common/client.py --url http://127.0.0.1:8000 \
  --model lab-model --requests 12 --concurrency 2 --stream \
  --out ai/inference/common/runs/baseline.json
```

`--prompt-file`로 UTF-8 합성 입력을 지정할 수 있습니다. 요청은 최대 1,000개, 동시성 16, 요청당 출력 512 token, timeout 60초로 제한됩니다. 기본값은 1요청·16 token입니다. API key가 있는 별도 실습 서버는 `LAB_API_KEY` 환경변수를 읽습니다. 파일에는 응답 본문이 남으므로 합성 입력만 사용합니다. 기존 결과 파일은 덮어쓰지 않습니다.

| 출력 | 해석 |
| --- | --- |
| `status`, `ok`, `error` | HTTP 오류와 잘린 SSE를 실패로 기록. 실패를 성공 latency 표본에 합치지 않음 |
| `e2e_ms` | 요청 시작부터 전체 응답 수신까지의 client 지연 |
| `first_text_ms` | 첫 **비어 있지 않은 text event** 수신까지; 네트워크·직렬화 포함. 서버 TTFT와 같지 않음 |
| `text_events` | text chunk 개수. tokenizer token 수 또는 ITL 표본 수가 아님 |
| `usage` | 서버가 준 token 수. 미제공이면 null이며 문자열 길이로 만들지 않음 |
| `output_tokens_per_s` | 모든 성공 요청에 usage가 있을 때만, 성공 출력 token 합 / 전체 측정시간 |
| p50/p95 | 성공 표본의 nearest-rank 값. 12개는 기능 확인용; 성능 결론에는 부족 |

warm-up 2요청은 별도 파일에 저장하고 비교에서 제외합니다. 이후 같은 prompt·출력 길이·seed로 3회 반복해 표본 수, 오류율, 처리량, 지연을 함께 적습니다. 고정 동시성의 closed-loop 부하이며 고정 도착률·과부하 모델을 재현하지 않습니다. client timeout 후 서버 취소 여부는 서버의 running/로그까지 확인해야 합니다.

## 공통 이수 증거

[실험 기록 양식](report-template.md)에 버전·model revision·tokenizer hash·환경, 예상/실제 결과, 설정 차이, 성공/실패 수, 지표와 로그를 남깁니다. 각 제품에서 정상 기능과 서로 다른 장애 두 건의 복구를 확인합니다. simulator·CPU 학습·GPU 추론·다중 GPU 결과는 서로 바꿔 표시하지 않습니다.

```bash
python3 -m unittest discover -s ai/inference/common -p 'test_*.py' -v
```

이 검사는 실제 localhost HTTP fixture와 통신하며 client 오류 처리를 검증합니다. vLLM이나 llm-d 실행 검사는 아닙니다.
