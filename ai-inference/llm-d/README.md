# llm-d 실습 — 설치·라우팅·내부 동작·운영

<!-- reading:start -->

<a id="read"></a>

## 같은 질문 스무 건이 서버에 균등하게 갈까?

**Will two servers split twenty requests evenly?**

**해설 / Reading**　응용 / Applied

이전 질문의 앞부분을 이미 계산한 서버가 있습니다. 비슷한 질문을 그쪽으로 보내면 계산을 덜 할 수 있지만 대기열도 길어질 수 있습니다.

One server already holds a shared prefix. Sending similar requests there can save computation while extending its queue.

요청 수가 15대 5로 나뉘었다면 대기 시간과 재사용한 계산량도 보세요. 균등 분배만으로 좋은 경로를 정할 수 없습니다.

For a 15–5 split, compare wait times and reused work. Even request counts alone do not identify the best route.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

라우팅 기준을 바꾸고 서버별 처리량과 복구 시점을 비교한다.

Compare load distribution and recovery across routing policies.

[과제 자료 / Exercise material](labs/README.md) · [원리 더 읽기 / Further reading](internals.md) · [관련 글 / Related · vLLM](../vllm/README.md#read)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [AI 추론](../README.md) › llm-d

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

[AI 지도](../../ai-models/ai-overview.md) · [vLLM](../vllm/README.md) · [전체 서빙 경로](../common/README.md)

llm-d는 Kubernetes 위에서 여러 추론 서버를 연결하고 요청 경로·cache locality·부하를 조정하는 분산 추론 스택입니다. **vLLM이 token을 계산하는 engine이라면 llm-d는 요청을 보낼 engine과 역할을 조정하는 계층**입니다. Kubernetes scheduler가 파드를 Node에 배치하는 일과 EPP가 추론 요청을 backend에 배분하는 일도 구분합니다.

기본은 **8회·약 20시간**, 이어서 [GPT-2 실제 배포](gpt2.md) 약 6시간입니다. 기준은 **llm-d 1.0.0, Router/Simulator 1.0.0, GAIE CRD 1.6.2**입니다. 1.0의 standalone chart를 사용하므로 별도 Istio 설치 없이 Envoy sidecar와 EPP를 배울 수 있습니다. 예전 `helmfile`·modelservice chart 절차와 혼합하지 않습니다.

| 문서 | 배우고 실행할 것 |
| --- | --- |
| [환경·설치](environment.md) | 전용 kind, CRD·Helm chart, 공식 simulator 2 replicas |
| [기본 8회](curriculum.md) | 단계별 목표·결과물·통과 기준 |
| [실행 LAB](labs/README.md) | router 경유 요청·분산·scale·selector 장애·복구 |
| [내부 동작](internals.md) | InferencePool·Envoy ext_proc·EPP·plugins·KV 경계 |
| [운영](operations.md) | ready endpoint·오류 층·SLO·drain·rollout·복구 |
| [GPT-2 배포](gpt2.md) | 공개 GPT-2와 직접 학습한 artifact를 실제 vLLM으로 서빙 |
| [다중 GPU 심화](advanced.md) | prefix tuning·Gateway·P/D·autoscaling·KV events |
| [출처·버전](references.md) · [검증](../common/validation.md) | 고정 upstream 근거와 실제 수행 범위 |

## 두 경로의 차이

**로컬 CPU 기본:** 실제 Kubernetes·Envoy·llm-d EPP와 공식 `llm-d-inference-sim`을 실행합니다. 요청/응답·routing·replica·선택 실패·복구를 체험하지만 simulator는 neural network weight를 계산하지 않습니다. 응답·latency·KV 정보는 합성이고 GPU 성능 측정 결과가 아닙니다.

**실제 모델:** GPU가 할당되는 별도 Kubernetes에서 simulator를 0으로 줄인 뒤 GPT-2 vLLM Deployment로 교체합니다. GPU 한 장이면 1 replica로 전체 API 경로를 검증하고, 실제 부하 분산/고가용성은 2개 이상의 GPU 자원을 확보해 확장합니다. WSL의 GPU 인식과 Kubernetes의 `nvidia.com/gpu` allocatable은 별도 조건입니다.

기본 파일은 설치 script·Helm values·Deployment·클라이언트·장애 명령을 제공합니다. 제품을 실제로 기동해 검증했는지는 [검증 기록](../common/validation.md)에 별도로 적었습니다.

**게이트웨이와의 역할 분담:** llm-d는 같은 모델의 여러 vLLM 복제본 사이에서 KV·부하를 보고 파드를 고릅니다. 어느 모델·공급자로 보낼지, 누구에게 얼마나 허용할지는 그 앞의 AI 게이트웨이가 맡습니다. [LiteLLM 07강](../litellm/lessons/07-vllm-backends.md)의 계층 그림을 참고하세요.
