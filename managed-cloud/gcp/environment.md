# GCP 환경 준비 — gcloud·kubectl·인증 플러그인·로그인

[GCP 코스](README.md) · [00 강의](lessons/00-project-guardrails.md)

Ubuntu 24.04와 Amazon Linux 2023에서 같은 명령으로 동작합니다. Windows는 WSL2 Ubuntu에서 실행합니다. 브라우저만 있으면 Cloud Shell(gcloud·kubectl·psql 기본 설치, 무료)에서도 모든 LAB을 할 수 있습니다.

## 1. 도구 설치

| 도구 | 용도 | 확인 명령 |
| --- | --- | --- |
| Google Cloud CLI (`gcloud`, `bq`) | 모든 LAB | `gcloud version` |
| kubectl + `gke-gcloud-auth-plugin` | 03·07 | `kubectl version --client`, `gke-gcloud-auth-plugin --version` |
| jq, psql | 01·04·05·06 | `jq --version`, `psql --version` |

```bash
if command -v apt-get >/dev/null; then sudo apt-get update && sudo apt-get install -y jq curl postgresql-client
else sudo dnf install -y jq curl postgresql17; fi

# Google Cloud CLI (아카이브 설치: 배포판 공용)
ARCH=$(uname -m); GARCH=$([ "$ARCH" = aarch64 ] && echo arm || echo x86_64)
curl -sSLo /tmp/gcloud.tar.gz "https://dl.google.com/dl/cloudsdk/channels/rapid/downloads/google-cloud-cli-linux-${GARCH}.tar.gz"
tar -xzf /tmp/gcloud.tar.gz -C "$HOME"
"$HOME/google-cloud-sdk/install.sh" --quiet --path-update=true
source "$HOME/.bashrc"

gcloud components install kubectl gke-gcloud-auth-plugin --quiet
```

apt 저장소로 설치했다면 구성 요소는 `sudo apt-get install -y google-cloud-cli-gke-gcloud-auth-plugin kubectl`로 설치합니다.

## 2. 로그인

```bash
gcloud auth login                         # 브라우저로 Google 계정 로그인
gcloud auth application-default login     # (선택) SDK·Terraform이 쓸 ADC 자격 증명
gcloud config set compute/region us-central1
```

GCP는 사람에게 장기 키를 주지 않습니다. 서비스 계정 키 파일(JSON)은 만들지 말고 01 강의의 impersonation을 씁니다.

## 3. 결제 계정과 체험 크레딧

| 항목 | 내용 |
| --- | --- |
| 체험 | 신규 고객 $300 크레딧, 90일 ([Free Program](https://cloud.google.com/free/docs/free-cloud-features)) |
| 결제 계정 확인 | `gcloud billing accounts list` (OPEN=True) |
| 예산 알림 | [00 LAB 0-3](lessons/00-project-guardrails.md) |

## 4. 리전

기본 `us-central1`(Free Tier e2-micro 대상, 요금표 기준)입니다. 서울은 `source` 전에 `export REGION=asia-northeast3 ZONE=asia-northeast3-a`. GKE 관리 수수료 크레딧은 리전과 무관하게 존 클러스터 1개에 적용됩니다.
