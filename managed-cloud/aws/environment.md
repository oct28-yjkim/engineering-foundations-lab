# AWS 환경 준비 — CLI·eksctl·kubectl·로그인

[AWS 코스](README.md) · [00 강의](lessons/00-account-guardrails.md)

Ubuntu 24.04와 Amazon Linux 2023에서 같은 명령으로 동작합니다. Windows는 WSL2 Ubuntu에서 실행합니다.

## 1. 도구 설치

| 도구 | 용도 | 확인 명령 |
| --- | --- | --- |
| AWS CLI v2 | 모든 LAB | `aws --version` |
| eksctl | 03 EKS 생성·삭제 | `eksctl version` |
| kubectl | 03·07 | `kubectl version --client` |
| jq, psql | 01·04·05 | `jq --version`, `psql --version` |

```bash
# 공통 패키지
if command -v apt-get >/dev/null; then sudo apt-get update && sudo apt-get install -y unzip jq curl postgresql-client
else sudo dnf install -y unzip jq curl postgresql17; fi

ARCH=$(uname -m)                                          # x86_64 또는 aarch64
# AWS CLI v2 (Amazon Linux 2023에는 기본 설치되어 있음)
curl -sSLo /tmp/awscliv2.zip "https://awscli.amazonaws.com/awscli-exe-linux-${ARCH}.zip"
unzip -qo /tmp/awscliv2.zip -d /tmp && sudo /tmp/aws/install --update

# eksctl
EARCH=$([ "$ARCH" = aarch64 ] && echo arm64 || echo amd64)
curl -sSL "https://github.com/eksctl-io/eksctl/releases/latest/download/eksctl_Linux_${EARCH}.tar.gz" | tar xz -C /tmp
sudo install /tmp/eksctl /usr/local/bin/eksctl

# kubectl (EKS 버전과 ±1 minor 이내)
KV=$(curl -sL https://dl.k8s.io/release/stable.txt)
curl -sSLo /tmp/kubectl "https://dl.k8s.io/release/${KV}/bin/linux/${EARCH}/kubectl"
sudo install /tmp/kubectl /usr/local/bin/kubectl
```

## 2. 로그인

**권장: IAM Identity Center(SSO).** 관리 콘솔에서 Identity Center를 켜고 사용자에게 `AdministratorAccess` 권한 세트를 준 뒤:

```bash
aws configure sso                 # SSO 시작 URL, 리전, 계정, 권한 세트 선택 → 프로필 이름 예: efl
export AWS_PROFILE=efl
aws sso login                     # 세션 만료 시 다시
aws sts get-caller-identity
```

개인 실습 계정에서 SSO를 켜기 어렵다면 IAM 사용자 액세스 키를 쓸 수 있습니다. 이 경우 **루트 사용자 키는 만들지 않고**, 실습이 끝나면 키를 비활성화합니다.

```bash
aws configure                     # Access key ID, Secret, region(us-east-1), output(json)
```

## 3. 계정 안전장치 (한 번만)

| 항목 | 방법 |
| --- | --- |
| 루트 MFA | 콘솔 → 보안 자격 증명 → MFA 할당 |
| 예산 알림 | [00 LAB 0-2](lessons/00-account-guardrails.md) |
| 결제 정보 접근 | IAM 사용자로 Budgets·Cost Explorer를 쓰려면 루트로 "IAM 사용자의 결제 정보 접근" 활성화 |

## 4. 리전

기본 `us-east-1`(가장 저렴하고 요금표 기준)입니다. 서울 리전으로 하려면 `source` 전에 `export AWS_REGION=ap-northeast-2`. 서울은 대체로 10~25% 비쌉니다([06 LAB 6-6](lessons/06-cost.md)에서 직접 비교).
