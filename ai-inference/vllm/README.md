# vLLM 실습 — 설치부터 추론 엔진·운영까지

<!-- reading:start -->

<a id="read"></a>

## 첫 토큰을 받기 전에는 어떤 일이 일어날까?

**What happens before the first token arrives?**

**해설 / Reading**　기초 / Basic

모델이 첫 토큰을 계산하는 데 80밀리초가 걸려도 대기열에서 2초를 보냈다면 사용자는 2초 넘게 기다립니다.

An 80 ms computation still feels slow after two seconds in a queue.

요청 도착, 처리 시작, 첫 토큰 전송 시각을 나눠 기록합니다. 대기 시간이 길다면 생성 속도만 높여서는 원인을 확인하기 어렵습니다.

Record arrival, processing start and first token separately. Generation speed alone cannot explain queue time.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

요청 대기와 생성 구간을 나눠 첫 응답 지연의 근거를 찾는다.

Separate queuing from processing in a request timeline.

[과제 자료 / Exercise material](labs/README.md) · [원리 더 읽기 / Further reading](internals.md) · [관련 글 / Related · GPT-2 구현 → 추론 → 배포 / GPT-2 serving](gpt2/README.md#read)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [AI 추론](../README.md) › vLLM

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

[AI 지도](../../ai-models/ai-overview.md) · [전체 서빙 경로](../common/README.md) · [llm-d](../llm-d/README.md)

vLLM은 모델 weight를 읽어 token을 생성하고, 여러 요청의 scheduling과 KV cache를 관리하는 추론 엔진입니다. 이 코스에서는 **서버 설치 → API → prefill/decode → batching·cache → 지표 → 오류 재현·복구**를 실제 요청으로 익힙니다. 학습은 PyTorch/GPT 코드가 담당하고 vLLM은 학습된 결과를 서빙합니다.

**기본 8회·약 20시간**, [GPT-2 확장 6회·약 18시간](gpt2/README.md)을 제공합니다. 기준은 **vLLM 0.34.0**, 공개 baseline은 `openai-community/gpt2` 124M입니다. GPT-2는 completion 모델이며 채팅 지시·tool calling 모델로 평가하지 않습니다.

| 문서 | 제공 내용 |
| --- | --- |
| [환경·설치](environment.md) | WSL2/Linux, GPU 접근, 고정 image, 모델 snapshot |
| [커리큘럼](curriculum.md) | 8회 목표·결과물·완료 기준 |
| [실행 LAB](labs/README.md) | 복사해 실행할 API·streaming·cache·오류/복구 절차 |
| [내부 동작](internals.md) | scheduler·KV block·attention·worker 경계와 소스 읽기 |
| [운영](operations.md) | latency·VRAM·queue 관측, 사건별 진단, 용량·배포 |
| [GPT-2 구현→서빙](gpt2/README.md) | 실제 tiny trainer, HF export·수치 비교, 124M 연결 |
| [출처·버전](references.md) | 조사한 공식 문서·고정 소스·호환성 |
| [검증 기록](../common/validation.md) | 실제 수행 검사와 미실행 제품 환경 |

## 기능을 어느 수준까지 배우나

| 기능 | 기본/심화 실습 | 한계 |
| --- | --- | --- |
| Completion·sampling·SSE | 실제 GPT-2 API, temperature·출력 제한, 종료/오류 | 호환 API라고 모든 OpenAI 기능이 있는 것은 아님 |
| Continuous batching | 동시성 1/2/4, queue·token/s·tail 비교 | batch 크기와 동시 요청 수는 다름 |
| Paged KV·prefix reuse | 반복 prefix, cache on/off, hit/query 관측 | prefix 재사용과 response cache는 다름 |
| Chunked prefill·자원 상한 | token budget·context·max seq를 한 변수씩 변경 | 큰 문맥은 GPT-2의 position 한계를 넘어갈 수 없음 |
| TP/PP·quantization·LoRA | 별도 심화에서 지원 모델·장비·backend를 선택 | GPT-2에 모든 기능을 적용한다고 가정하지 않음 |
| 운영 | 오류·취소·재시작·모델 교체·회복 검증 | localhost 실습에는 외부 인증 gateway·TLS가 없음 |

GPU가 없으면 GPT-2 CPU 학습/변환과 llm-d simulator 경로부터 진행할 수 있습니다. 그것을 vLLM GPU 실행 이수로 기록하지는 않습니다.

**앞단 게이트웨이:** vLLM 서버를 여러 앱·팀이 같이 쓰려면 [LiteLLM](../litellm/README.md)을 앞에 둡니다. `hosted_vllm/lab-model`로 이 코스의 서버를 연결하고 가상 키·예산·문맥 초과 시 상용 모델 fallback을 붙이는 과정은 [LiteLLM 07강](../litellm/lessons/07-vllm-backends.md)에 있습니다.
