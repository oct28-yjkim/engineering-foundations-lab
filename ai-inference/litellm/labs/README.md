# LiteLLM LAB 환경 준비 (Ubuntu · Amazon Linux)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 앱이 요청하는 모델 이름이 실제 모델과 어떻게 연결되는지 알아봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 같은 별칭으로 요청하고 선택된 백엔드, 응답과 오류 기록을 비교합니다. 기본은 모의 서버입니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 개요](../README.md) · [학습 순서](../learning-path.md)

모든 LAB은 **bash**에서, **저장소 루트**에서 실행합니다. LiteLLM Proxy와 부가 서비스는 Docker Compose로 띄우고, 공급자 자리에는 API 키가 필요 없는 **가짜 공급자 3개**(`mockllm.py`)를 둡니다. 그래서 07강의 선택 LAB 하나를 빼면 모두 무료이고 인터넷 API를 부르지 않습니다.

| 준비물 | 최소 | 권장 |
| --- | --- | --- |
| CPU | 2코어 | 4코어 |
| 메모리 | 4GB | 8GB |
| 디스크 | 5GB 여유 (LiteLLM 이미지 약 2GB) | 10GB |
| OS | Ubuntu 24.04/26.04, Amazon Linux 2023 (Windows는 WSL2 Ubuntu) | |
| 도구 | Docker + Compose v2, `curl`, `jq`, `python3` | |

## 실습 비용

| 항목 | 비용 |
| --- | --- |
| LiteLLM(MIT, Enterprise 기능 제외)·PostgreSQL·Redis·Prometheus 이미지 | 무료 |
| 가짜 공급자 | 0원 (API 키·GPU 불필요) |
| 내 PC(WSL2 Ubuntu 포함) | 0원 |
| EC2로 할 경우 | `t3.large`(2 vCPU, 8GB) 서울 리전 온디맨드 시간당 약 0.1달러 수준, 20시간 코스면 약 2달러 + EBS. 정확한 금액은 [EC2 요금](https://aws.amazon.com/ec2/pricing/on-demand/) |
| 07강 LAB 7-4 (실제 Claude Haiku 5.5, 선택) | 1회 약 0.0003달러. Opus 5.5로 바꾸면 약 0.01달러. [07강 비용 가이드](../lessons/07-vllm-backends.md#lab-7-4-선택-유료-실제-claude를-fallback으로) |
| 07강 LAB 7-5 (진짜 vLLM, 선택) | GPU 장비 비용. [vLLM 환경](../../vllm/environment.md) 참고 |

## 1. Docker 설치 (처음 한 번)

```bash
# Ubuntu
sudo apt update && sudo apt install -y docker.io docker-compose-v2 curl jq python3
# Amazon Linux 2023 (Compose 플러그인은 GitHub 릴리스에서 설치)
sudo dnf install -y docker jq python3
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -fsSLo /usr/local/lib/docker/cli-plugins/docker-compose \
  "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-$(uname -m)"
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose

sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
newgrp docker
docker compose version
```

## 2. 첫 실행

```bash
source ai-inference/litellm/labs/env.sh
ll_up                       # 기본 설정 01-basic.yaml. 처음엔 이미지 받느라 1~3분
chat fast "안녕"
ll_down
```

`[mock-a #1] 안녕 | http://mock-a:8000/v1 | retries=0 fallbacks=0`이 나오면 준비 완료입니다.

## 3. env.sh가 만드는 것

| 이름 | 뜻 |
| --- | --- |
| `ll_up [설정] [db] [cache] [obs]` | 가짜 공급자 + Proxy 시작. 뒤의 단어로 PostgreSQL·Redis·Prometheus를 함께 켬. 예: `ll_up 04-keys.yaml db` |
| `ll_config 설정` | 설정 파일만 바꿔 Proxy 재시작 (켜 둔 부가 서비스 유지) |
| `ll_logs [줄수]` · `ll_wait` | Proxy 로그 · 준비될 때까지 대기 |
| `ll_down` · `ll_reset`(= `lab_down`) | 전부 중지 · 중지 + DB 볼륨 삭제 + 남은 컨테이너 확인 |
| `lab_up` · `lab_check` | `ll_up`과 같음 · 준비 상태·별명 2개 응답·모델 목록 확인(기본 설정으로 다시 띄움) |
| `chat 별명 "질문" ['{"추가":"JSON"}']` | 채팅 1회. 응답, 처리한 백엔드 주소, 재시도·fallback 횟수를 한 줄로 출력. 키는 `$LL_KEY` |
| `llapi 메서드 경로 [JSON]` | 마스터 키로 관리 API 호출. 예: `llapi GET /model/info` |
| `llpy` | Proxy 컨테이너 안의 파이썬으로 SDK 코드 실행 (`llpy <<'PY' ... PY`) |
| `mock a` (또는 `b`, `v`) + `stats`, `reset`, JSON | 가짜 공급자(a=mock-a, b=mock-b, v=vllm-mock) 조작. 아래 4절 |
| `mock_stats` · `mock_reset` | 세 공급자 통계 · 초기화 |
| `$LL_URL` `$LITELLM_MASTER_KEY` `$LL_KEY` `$LL_LAB` | Proxy 주소, 마스터 키(`sk-lab-master`), `chat`이 쓸 키, LAB 폴더 |

## 4. 가짜 공급자 조작법

| 명령 | 효과 |
| --- | --- |
| `mock a '{"status":500}'` | mock-a가 모든 요청에 500 (429, 503, 401, 400도 가능. 429는 `Retry-After: 1` 포함) |
| `mock a '{"status":500,"fail_every":3}'` | 3번째 요청마다 한 번 실패 |
| `mock a '{"latency_ms":5000}'` | 응답 전에 5초 대기 |
| `mock v '{"context":64}'` | 문맥 한도를 64토큰으로 (넘으면 `context_length_exceeded`) |
| `mock a reset` | 정상으로 |
| `mock a` | `requests`(받은 수), `served`(응답 완성 수), `failures` |

토큰 수는 실제 토크나이저 대신 "글자 4개 = 토큰 1개"로 어림하고, `max_tokens`는 단어 수로 자릅니다. vllm-mock은 [vLLM 코스](../../vllm/README.md)의 서버처럼 모델 이름 `lab-model`, 문맥 128토큰입니다.

## 5. 파일

| 파일 | 내용 | 쓰는 강의 |
| --- | --- | --- |
| `compose.yaml` | 가짜 공급자 3개, `litellm/litellm:v1.112.2`, 프로필 `db`·`cache`·`obs` | 전체 |
| `mockllm.py` | OpenAI 호환 가짜 서버 (표준 라이브러리만) | 전체 |
| `configs/01-basic.yaml` | 별명 2개 | 00~02 |
| `configs/03-routing.yaml` · `03-latency.yaml` | 그룹·weight·재시도·fallback·cooldown / 지연 기반 | 03 |
| `configs/04-keys.yaml` | DB, 모델 단가 | 04 |
| `configs/05-cache.yaml` | Redis 캐시 | 05 |
| `configs/06-obs.yaml` · `prometheus.yml` | Prometheus 콜백, JSON 로그 / scrape 설정 | 06 |
| `configs/07-backends.yaml` | vLLM + Anthropic, fallback | 07 |
| `configs/08-ops.yaml` | 운영 설정 묶음 | 08 |
| `lab.yaml` | LAB 메타데이터(비용·검증 상태·CI·출력 비교에서 가릴 값) | 유지보수 |

## 6. 검증 기록 (2026-12-06)

| 범위 | 결과 |
| --- | --- |
| 00~08강 bash 블록 (LAB 7-4·7-5 제외) | 공통 러너 `python3 scripts/lab_run.py ai-inference/litellm`(약 15분)로 Ubuntu 24.04 + Docker 29.9 + Compose 5.7에서 일괄 실행. 강의의 예상 출력은 `--fill`로 채운 실측값이며, 실행마다 바뀌는 지연·비용·키·요청 번호·응답 ID는 비교에서 가림(`lab.yaml`의 `runner.masks`) |
| 이미지 | `litellm/litellm:v1.112.2`(LiteLLM 1.112.2), `mirror.gcr.io/library/postgres:18.7`, `mirror.gcr.io/library/redis:8.12.1`, `prom/prometheus:v3.16.0`, `python:3.13.18-slim` |
| LAB 7-4 (실제 Claude) | 검증 환경에 API 키가 없어 미실행. 키 없이 `/health`가 `Missing Anthropic API Key`로 unhealthy를 내는 것과, 가격표의 Haiku 5.5·Opus 5.5 단가까지 확인 |
| LAB 7-5 (진짜 vLLM) | GPU가 없어 미실행. 같은 `hosted_vllm/lab-model` 설정을 OpenAI 호환 가짜 서버로 확인 |
| 참고 | Docker Hub `postgres`·`redis` 공식 이미지는 같은 내용의 `mirror.gcr.io/library/...`로 받음(Docker Hub 요청 한도 회피). 시작 시 인터넷 가격표 대신 이미지 안 사본 사용(`LITELLM_LOCAL_MODEL_COST_MAP=True`) |
