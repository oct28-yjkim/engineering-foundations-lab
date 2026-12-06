# LiteLLM — AI 게이트웨이 딥다이브

[전체 지도](../../STUDY_GUIDE.md) › [AI 추론](../README.md) › LiteLLM

LiteLLM은 **OpenAI·Anthropic·Bedrock·자체 vLLM 등 100개가 넘는 LLM 공급자를 OpenAI 형식 하나로 부르게 해 주는 오픈소스 라이브러리이자 게이트웨이**입니다. 파이썬에서 함수로 쓰면 SDK, 서버로 띄우면 Proxy(AI Gateway)입니다. Proxy는 공급자 키를 한곳에 모으고, 앱마다 가상 키·예산·rate limit을 주고, 여러 모델 사이의 라우팅·재시도·fallback·캐시·지표를 처리합니다.

기준 버전: LiteLLM **v1.112.2** (Docker Hub `litellm/litellm:v1.112.2`, PyPI `litellm==1.112.2`, 2026-12 기준 stable) · PostgreSQL 18 · Redis 8.12 · Prometheus 3.16.

## 이 코스에서 얻는 것

- SDK와 Proxy가 각각 어디에 놓이고 무엇을 하는지, 요청 하나가 Proxy 안에서 지나가는 순서
- `config.yaml` 네 구역(`model_list`·`litellm_settings`·`router_settings`·`general_settings`)으로 게이트웨이 구성
- 같은 이름 아래 여러 배포를 두고 **분배·재시도·cooldown·fallback·문맥 초과 fallback**을 직접 일으켜 확인
- 가상 키·팀으로 허용 모델·예산·rpm/tpm을 걸고 403·429·예산 초과를 재현, 사용액이 어디에 쌓이는지 확인
- Redis 응답 캐시로 공급자 호출을 줄이고, 캐시가 위험한 경우를 판단
- Prometheus 지표·SpendLogs·JSON 로그로 "사용자에게 안 보이는 장애"를 먼저 찾기
- [vLLM](../vllm/README.md) 같은 자체 모델과 상용 API를 한 게이트웨이 뒤에 묶기
- 느린 공급자·429 폭주·DB 중지·Redis 중지 장애 훈련과 운영 점검표

## 강의 구성

모든 강의는 [OpenStack 코스](../../provisioning/openstack/learning-path.md)와 같은 틀입니다: **쉬운 말 표 → 구조 그림 → 동작 흐름 → 기능 한눈에 → LAB(복사해 실행) → 제약사항 → 문제 해결 → 확인 문제**. LAB은 API 키가 필요 없는 **가짜 공급자**(`labs/mockllm.py`)로 실행하므로 무료이고, 출력은 모두 실제 실행 결과입니다.

| 강의 | 주제 | 대표 LAB |
| --- | --- | --- |
| [00](lessons/00-overview-first-request.md) | 전체 구조와 첫 요청 | 별명→공급자, `x-litellm-*` 헤더, SDK와 Proxy 비교 |
| [01](lessons/01-sdk.md) | SDK | 공급자 접두어, 스트리밍, 예외 통일, `mock_response`·비용 계산, SDK Router |
| [02](lessons/02-proxy-config.md) | Proxy 구조와 config.yaml | 모델 목록·정보, SSE, 별명 추가, 설정 실수 3종 |
| [03](lessons/03-routing-fallback.md) | 라우팅·재시도·fallback | weight 3:1, 재시도·cooldown, fallback, 문맥 초과 fallback, 지연 기반 라우팅 |
| [04](lessons/04-virtual-keys-budgets.md) | 가상 키·팀·예산·rate limit | 403·429·예산 초과, 팀 tpm, SpendLogs SQL |
| [05](lessons/05-caching.md) | 캐싱 | Redis 캐시 적중, 캐시 키·TTL, no-cache, 키가 달라지는 조건 |
| [06](lessons/06-observability.md) | 관측 | `/metrics` 인증, 배포 장애 지표, PromQL, SpendLogs 집계 |
| [07](lessons/07-vllm-backends.md) | vLLM·상용 API 백엔드 | `hosted_vllm/`, `/health`, 문맥 초과 → 상용 모델(선택, 유료 약 0.0003달러) |
| [08](lessons/08-operations.md) | 운영·장애 훈련 | 느린 공급자, 429 폭주, DB 중지(fail-open의 대가), Redis 중지 |

## 시작하기

1. [LAB 환경 준비](labs/README.md): Docker 설치 후 `source ai-inference/litellm/labs/env.sh && ll_up` (5분, 무료)
2. [학습 순서](learning-path.md)대로 00강부터 진행
3. 막히는 용어는 [쉬운 용어 사전](glossary.md)

## 다른 코스와의 연결

| 코스 | 연결되는 주제 |
| --- | --- |
| [vLLM](../vllm/README.md) | LiteLLM 뒤의 자체 모델 서버. 07강에서 `hosted_vllm/lab-model`로 연결 (vLLM 코스의 `--served-model-name lab-model`, `--max-model-len 128`과 같게 맞춤) |
| [llm-d](../llm-d/README.md) | 같은 모델의 여러 vLLM 복제본 사이 KV-aware 라우팅. LiteLLM은 그 위에서 "어느 모델·공급자로"를 결정 |
| [클라우드 GPU 서빙](../cloud-gpu-serving/README.md) | EKS 위 vLLM·Dynamo를 LiteLLM 별명 하나로 앱에 노출 |
| [GPU 관측](../gpu-observability/README.md) | 게이트웨이 지표(요청·지연·비용)와 GPU 지표를 함께 보기 |
| [MCP](../../ai-agents/mcp/README.md) | 에이전트가 쓰는 LLM 호출을 게이트웨이로 모아 키·비용 통제. LiteLLM Proxy는 MCP 게이트웨이 기능도 제공 |
| [온톨로지](../../ai-agents/ontology/README.md) | 06강 에이전트(`agent.py`)의 Claude 호출을 게이트웨이 뒤로 옮기면 팀 예산·fallback 적용 |
| [PostgreSQL](../../databases/postgresql/README.md) · [Prometheus 관측](../../observability/README.md) | 04·06강의 저장소와 지표 수집 |
| [비밀 관리](../../secrets-management/README.md) | 마스터 키·salt 키·공급자 키 보관 (08강 점검표) |

## 공식 자료

- LiteLLM: [문서 홈](https://docs.litellm.ai/) · [Proxy 빠른 시작](https://docs.litellm.ai/docs/proxy/quick_start) · [Docker 배포](https://docs.litellm.ai/docs/proxy/docker_quick_start) · [config 전체 항목](https://docs.litellm.ai/docs/proxy/config_settings) · [Router·라우팅](https://docs.litellm.ai/docs/routing) · [신뢰성](https://docs.litellm.ai/docs/proxy/reliability) · [Virtual Keys](https://docs.litellm.ai/docs/proxy/virtual_keys) · [예산](https://docs.litellm.ai/docs/proxy/budgets) · [Rate limits](https://docs.litellm.ai/docs/proxy/rate_limits) · [캐싱](https://docs.litellm.ai/docs/proxy/caching) · [Prometheus](https://docs.litellm.ai/docs/proxy/prometheus) · [로깅](https://docs.litellm.ai/docs/proxy/logging) · [Health](https://docs.litellm.ai/docs/proxy/health) · [운영 권장 설정](https://docs.litellm.ai/docs/proxy/prod) · [예외 통일](https://docs.litellm.ai/docs/exception_mapping) · [vLLM 공급자](https://docs.litellm.ai/docs/providers/vllm)
- 소스·릴리스: [GitHub BerriAI/litellm](https://github.com/BerriAI/litellm) · [PyPI](https://pypi.org/project/litellm/) · [Docker Hub litellm/litellm](https://hub.docker.com/r/litellm/litellm)
- 백엔드: [vLLM OpenAI 호환 서버](https://docs.vllm.ai/en/latest/serving/openai_compatible_server.html) · [Anthropic 요금](https://platform.claude.com/docs/en/about-claude/pricing)
