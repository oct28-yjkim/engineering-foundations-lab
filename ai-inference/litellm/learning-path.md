# LiteLLM — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 모델을 교체해도 앱의 이름을 그대로 쓰는 이유는?

**Why keep the same model name in the app?**

**해설 / Reading**　입문 / Intro

앱이 ‘상담’이라는 별칭을 요청하면 게이트웨이가 실제 모델을 선택할 수 있습니다. 공급자를 바꿔도 앱의 요청 이름은 그대로입니다.

An app can request a support alias and let the gateway choose the backing model. The name stays stable when the provider changes.

같은 이름으로 호출해도 비용과 허용 기능이 같다는 보장은 없습니다. 요청 기록에는 별칭과 실제 선택한 모델을 함께 남기세요.

A stable alias does not guarantee the same cost or features. Log the alias and the resolved model.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

키 제한과 팀 예산이 만드는 거절 기록을 구별하고 사용액과 대조한다.

Distinguish a key restriction from a team budget limit using spend records.

[과제 자료 / Exercise material](lessons/04-virtual-keys-budgets.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-request.md) · [관련 글 / Related · 공용 AI 플랫폼 운영 / AI gateway operations](../ai-platform/README.md#read)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

먼저 LiteLLM이 무엇을 번역하는지(00·01) 보고, 게이트웨이를 세운 뒤(02), 여러 모델을 하나처럼 묶고(03), 누가 얼마나 쓰는지 통제하고(04), 비용을 줄이고(05), 지켜보고(06), 실제 백엔드를 붙이고(07), 아플 때를 연습합니다(08). 모든 강의가 같은 가짜 공급자 3개(mock-a, mock-b, vllm-mock)를 씁니다.

모든 강의는 같은 틀입니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 정리 |
| 2 | 구조 | 구성 요소와 설정 (다이어그램) |
| 3 | 동작 흐름 | 요청 하나가 실제로 처리되는 순서 (시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 주요 기능과 대표 설정·API |
| 5 | LAB | 복사해서 실행하는 bash, 실제 실행 결과 |
| 6 | 제약사항 | 무엇이 안 되고, 그때 무슨 일이 생기고, 어떻게 대비하나 |
| 7 | 문제 해결 | 증상별로 먼저 볼 것 |
| 8 | 확인 문제 | 접어 둔 답과 함께 |

## 2. 준비

| 단계 | 문서 | 내용 |
| --- | --- | --- |
| 1 | [LAB 환경 준비](labs/README.md) | Docker + Compose, `env.sh` 함수, 가짜 공급자 조작법 (5분) |

모든 bash 블록은 **저장소 루트**에서 `source ai-inference/litellm/labs/env.sh` 후 실행합니다. 강의마다 첫 블록이 필요한 설정 파일과 부가 서비스(`db`·`cache`·`obs`)로 Proxy를 다시 띄웁니다.

## 3. 강의

| 강의 | 계층 | 핵심 질문 | 대표 LAB | 부가 서비스 | 예상 시간 |
| --- | --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-request.md) | 전체 구조 | SDK와 Proxy는 어디에 놓이고 무엇을 하나? | 첫 요청, 응답 헤더 | | 1시간 |
| [01](lessons/01-sdk.md) | SDK | 함수 하나로 공급자 차이를 어떻게 숨기나? | 예외 통일, SDK Router | | 2시간 |
| [02](lessons/02-proxy-config.md) | Proxy 설정 | config.yaml 네 구역은 각각 무엇을 움직이나? | 별명 추가, 설정 실수 | | 2시간 |
| [03](lessons/03-routing-fallback.md) | 라우팅 | 배포가 고장 나면 요청은 어디로 가나? | cooldown 함정, 문맥 초과 fallback | | 3시간 |
| [04](lessons/04-virtual-keys-budgets.md) | 키·예산 | 누가 무엇을 얼마나 쓰는지 어떻게 막고 세나? | 예산 사후 차단, 팀 tpm | `db` | 3시간 |
| [05](lessons/05-caching.md) | 캐시 | 같은 질문의 비용을 어떻게 없애고, 언제 위험한가? | 캐시 적중, no-cache | `cache` | 1.5시간 |
| [06](lessons/06-observability.md) | 관측 | 사용자에게 안 보이는 장애를 어떻게 먼저 아나? | 배포 상태 지표, PromQL | `db` `obs` | 2.5시간 |
| [07](lessons/07-vllm-backends.md) | 백엔드 | 자체 모델과 상용 API를 어떻게 한 정책으로 묶나? | `/health`, 문맥 초과 → 상용 | | 2시간 |
| [08](lessons/08-operations.md) | 운영 | 공급자·DB·Redis가 아프면 게이트웨이는 어떻게 동작하나? | 장애 훈련 4종 | `db` `cache` `obs` | 3시간 |

합계 약 20시간. 07강 LAB 7-4(실제 Claude, 1회 약 0.0003달러)만 유료이고 선택입니다. 나머지는 모두 무료입니다.

## 4. 완료 기준

- 팀 하나에 별명 두 개(`chat`: 공급자 2곳 분산 + 자체 모델 fallback, `summary`: 출력 짧게)를 설계해 `config.yaml`로 만들고, 팀 예산·tpm을 건 가상 키로 실제 요청·거절을 보여 줄 수 있다.
- 배포 하나를 고장 냈을 때 응답 헤더·백엔드 통계·Prometheus 지표 세 곳에서 같은 사건을 찾아 설명할 수 있다.
- `allow_requests_on_db_unavailable`과 Redis 장애 시 동작을 근거로, 내 환경에서 fail-open/fail-closed 중 무엇을 고를지 한 문단으로 결정해 쓸 수 있다.
