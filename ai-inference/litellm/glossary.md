# LiteLLM 용어 사전 — 쉬운 말로

[전체 지도](../../STUDY_GUIDE.md) › [AI 추론](../README.md) › [LiteLLM](README.md) › 용어 사전

강의를 읽다 막히는 용어를 찾습니다. "쉬운 말" 칸은 처음 감을 잡기 위한 비유이고, 자세한 설명은 오른쪽 강의로 이동합니다.

## 전체 구조

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 공급자 | provider | 모델을 실제로 돌리는 곳. OpenAI, Anthropic, Bedrock, 자체 vLLM | [00](lessons/00-overview-first-request.md) |
| AI 게이트웨이 | AI gateway | 모든 LLM 호출이 지나가는 공용 교환기 | [00](lessons/00-overview-first-request.md) |
| OpenAI 형식 | OpenAI format | `/v1/chat/completions` + `messages`. LiteLLM의 공용 규격 | [00](lessons/00-overview-first-request.md) |
| 가짜 공급자 | mock | 이 코스의 `mockllm.py`. 질문을 되돌려 주고 오류·지연을 마음대로 냄 | [00](lessons/00-overview-first-request.md), [LAB 준비](labs/README.md) |

## SDK

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| `litellm.completion` | — | 어느 공급자든 부르는 함수 하나 | [01](lessons/01-sdk.md) |
| 공급자 접두어 | provider prefix | `openai/`, `anthropic/`, `hosted_vllm/`. 번역기를 고르는 국가 번호 | [01](lessons/01-sdk.md) |
| `api_base` | — | 공급자 HTTP 주소 | [01](lessons/01-sdk.md) |
| 스트리밍 chunk | streaming chunk | 조금씩 오는 응답 조각 (`delta.content`) | [01](lessons/01-sdk.md) |
| 예외 통일 | exception mapping | 공급자 오류를 `RateLimitError` 같은 같은 예외로 바꿈 (OpenAI 예외 상속) | [01](lessons/01-sdk.md) |
| `mock_response` | — | 네트워크 없이 가짜 답을 돌려주는 테스트 옵션 | [01](lessons/01-sdk.md) |
| 가격표 | model cost map | 모델별 토큰 단가·문맥 길이 표 | [01](lessons/01-sdk.md), [04](lessons/04-virtual-keys-budgets.md) |

## Proxy

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| `config.yaml` | — | Proxy의 설계도. 네 구역으로 나뉨 | [02](lessons/02-proxy-config.md) |
| `model_name` (별명) | model alias | 클라이언트가 부르는 내선 번호 | [00](lessons/00-overview-first-request.md), [02](lessons/02-proxy-config.md) |
| 배포 | deployment | 별명에 연결된 실제 공급자 설정 한 줄 | [02](lessons/02-proxy-config.md), [03](lessons/03-routing-fallback.md) |
| `litellm_params` · `model_info` | — | 배포의 호출 인자 · 단가·문맥 메모 | [02](lessons/02-proxy-config.md) |
| `os.environ/X` | — | 설정에 값 대신 환경 변수 이름을 적는 문법 | [02](lessons/02-proxy-config.md) |
| 마스터 키 | master key | 모든 권한을 가진 관리자 키 | [00](lessons/00-overview-first-request.md), [04](lessons/04-virtual-keys-budgets.md) |
| liveliness · readiness · `/health` | — | 살아 있나 · 받을 준비 됐나 · 백엔드를 실제로 불러 봄 | [02](lessons/02-proxy-config.md) |

## 라우팅과 장애 대응

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 모델 그룹 | model group | 같은 별명을 가진 배포 묶음 | [03](lessons/03-routing-fallback.md) |
| 라우팅 전략 | routing strategy | 그룹에서 배포를 고르는 규칙 (`simple-shuffle` 기본) | [03](lessons/03-routing-fallback.md) |
| `weight` | — | 무작위 선택 비중 | [03](lessons/03-routing-fallback.md) |
| 재시도 | retry | 같은 그룹 안에서 다시 보내기 | [03](lessons/03-routing-fallback.md) |
| cooldown | — | 자주 실패한 배포를 잠시 후보에서 빼기 | [03](lessons/03-routing-fallback.md), [08](lessons/08-operations.md) |
| fallback | — | 그룹이 끝내 실패하면 다른 그룹으로 | [03](lessons/03-routing-fallback.md) |
| `context_window_fallbacks` | — | 문맥 초과일 때만 큰 모델로 | [03](lessons/03-routing-fallback.md), [07](lessons/07-vllm-backends.md) |
| `No deployments available` | — | 그룹 전체가 cooldown 중 | [03](lessons/03-routing-fallback.md) |

## 키와 예산

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 가상 키 | virtual key | Proxy가 발급하는 사원증. 공급자 키는 숨김 | [04](lessons/04-virtual-keys-budgets.md) |
| 팀 · 사용자 | team · user | 키를 묶는 부서 · 사람. 단계마다 한도 | [04](lessons/04-virtual-keys-budgets.md) |
| `max_budget` · `budget_duration` | — | 달러 한도 · 초기화 주기 | [04](lessons/04-virtual-keys-budgets.md) |
| `rpm_limit` · `tpm_limit` | — | 분당 요청 수 · 토큰 수 한도 | [04](lessons/04-virtual-keys-budgets.md) |
| spend · SpendLogs | — | 사용액 · 요청별 명세서 테이블 | [04](lessons/04-virtual-keys-budgets.md), [06](lessons/06-observability.md) |
| `LITELLM_SALT_KEY` | — | DB 암호화 키. 바꾸면 안 됨 | [04](lessons/04-virtual-keys-budgets.md), [08](lessons/08-operations.md) |

## 캐시

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 응답 캐시 | response cache | 같은 질문이면 저장된 답 | [05](lessons/05-caching.md) |
| 캐시 키 | cache key | 모델·메시지·파라미터로 만든 해시 | [05](lessons/05-caching.md) |
| DualCache | — | 메모리 + Redis 2단 캐시 | [05](lessons/05-caching.md), [08](lessons/08-operations.md) |
| 의미 캐시 | semantic cache | 비슷한 질문도 같은 답 (임베딩) | [05](lessons/05-caching.md) |
| `no-cache` · `no-store` | — | 이번엔 캐시 안 읽기 · 안 쓰기 | [05](lessons/05-caching.md) |

## 관측

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 콜백 | callback | 요청이 끝나면 남기는 기록기 | [06](lessons/06-observability.md) |
| `/metrics` | — | Prometheus 계기판. 키 필요 | [06](lessons/06-observability.md) |
| `litellm_deployment_state` | — | 배포 신호등 0/1/2 | [06](lessons/06-observability.md) |
| `json_logs` | — | 한 줄 JSON 로그 | [06](lessons/06-observability.md) |

## 백엔드

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| `hosted_vllm/` | — | vLLM 서버 전용 공급자 | [07](lessons/07-vllm-backends.md) |
| served-model-name | — | vLLM이 부르는 모델 이름 | [07](lessons/07-vllm-backends.md) |
| `max_input_tokens` | — | 모델 문맥 길이 메모 | [07](lessons/07-vllm-backends.md) |
| `host.docker.internal` | — | 컨테이너에서 본 내 PC 주소 | [07](lessons/07-vllm-backends.md) |

## 운영

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 배포 `timeout` · `request_timeout` | deployment timeout | 한 번 호출 상한 · 요청 전체 상한 | [08](lessons/08-operations.md) |
| fail-open · fail-closed | — | 의존성 장애 때 통과 · 차단 | [08](lessons/08-operations.md) |
| `allow_requests_on_db_unavailable` | — | DB가 죽어도 요청 처리 (모르는 키도 통과) | [08](lessons/08-operations.md) |
| 롤링 재시작 | rolling restart | 인스턴스를 하나씩 재시작 | [08](lessons/08-operations.md) |
