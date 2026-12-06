# Azure 환경 준비 — az·kubectl·로그인

[Azure 코스](README.md) · [00 강의](lessons/00-subscription-guardrails.md)

Ubuntu 24.04와 Amazon Linux 2023에서 같은 명령으로 동작합니다. Windows는 WSL2 Ubuntu에서 실행합니다. 브라우저만 있으면 Azure Cloud Shell(Bash, az·kubectl·psql 기본 설치)에서도 모든 LAB을 할 수 있습니다.

## 1. 도구 설치

| 도구 | 용도 | 확인 명령 |
| --- | --- | --- |
| Azure CLI (`az`) 2.60 이상 | 모든 LAB | `az version` |
| kubectl, kubelogin | 03·07 | `kubectl version --client` |
| jq, psql | 01·04·05·06 | `jq --version`, `psql --version` |

```bash
if command -v apt-get >/dev/null; then
  sudo apt-get update && sudo apt-get install -y jq curl postgresql-client
  curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash           # Ubuntu/Debian 공식 스크립트
else
  sudo dnf install -y jq curl postgresql17
  sudo rpm --import https://packages.microsoft.com/keys/microsoft.asc
  sudo dnf install -y https://packages.microsoft.com/config/rhel/9.0/packages-microsoft-prod.rpm
  sudo dnf install -y azure-cli
fi
sudo az aks install-cli                                             # kubectl + kubelogin
```

## 2. 로그인

```bash
az login                          # 브라우저 로그인 (원격 셸이면 az login --use-device-code)
az account list -o table
az account set --subscription "<실습 구독 이름 또는 ID>"
```

사람 계정은 Entra ID 사용자로 로그인합니다. 자동화에는 서비스 주체 비밀 대신 관리 ID·OIDC 페더레이션을 씁니다(01 강의).

## 3. 무료 계정

| 항목 | 내용 |
| --- | --- |
| 크레딧 | 가입 후 30일간 $200 |
| 12개월 무료 | PostgreSQL Flexible Server B1ms 750시간·스토리지 32GB, B2pts/B2ats v2 VM 750시간 등 |
| 상시 무료 | AKS Free 티어 control plane, 아웃바운드 100GB 등 |
| 출처 | [Azure 무료 서비스](https://azure.microsoft.com/pricing/free-services/) |

무료 계정은 리전 vCPU 한도가 작고(보통 4), 일부 리전에서 특정 SKU 생성이 막힐 수 있습니다. 생성이 거부되면 `export LOCATION=eastus2`처럼 리전을 바꿉니다.

## 4. 리전

기본 `eastus`입니다. 서울은 `source` 전에 `export LOCATION=koreacentral`. 리전별 단가는 [06 LAB 6-5](lessons/06-cost.md)의 Retail Prices API로 비교합니다.
