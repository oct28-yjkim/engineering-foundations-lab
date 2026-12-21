# Nitro Enclaves 실습 환경과 정리 순서

[학습 순서](README.md) · [검증 범위](labs/validation.md) · [용어 사전](glossary.md)

**12강은 AWS 계정 없이 마칠 수 있습니다.** 먼저 로컬에서 거절 조건을 확인합니다. 아래 EC2·KMS·EKS 절은 실제 하드웨어와 계정에서 검증하는 선택 과정입니다. 여기에 적은 AWS 결과는 확인할 기준입니다.

## 로컬 준비

저장소 루트에서 Python 3.10 이상을 사용합니다. Windows에서는 `python3` 대신 `py -3`을 사용할 수 있습니다. 스크립트 인자를 01부터 12까지 바꾸면 각 강의 예제가 실행됩니다.

```bash
python3 --version
python3 -B managed-cloud/nitro-enclaves/labs/shop.py 04
python3 -B -m unittest discover -s managed-cloud/nitro-enclaves/labs -p 'test_*.py'
```

첫 실험에서 B-102와 incomplete가 차례로 나오면 한 요청은 제대로 읽었고 다른 요청은 끝 표시가 없어서 거절했습니다. 전체 검사에는 같은 저장소의 [Bedrock 서점 예제](../bedrock/labs/shop.py)도 사용합니다.

<a id="ec2"></a>

## 선택 1 · 서울 리전에서 부모 EC2 준비

[계정과 예산부터 확인](../aws/lessons/00-account-guardrails.md)합니다. [지원 조건과 요금](https://docs.aws.amazon.com/enclaves/latest/user/nitro-enclave.html)에 따르면 Enclaves 자체에 추가 요금은 없습니다. EC2, EBS, 공인 IPv4, KMS 키와 요청, EKS 제어 영역, NAT와 로그 등에는 비용이 발생할 수 있습니다. 전용 실습 환경에서 시작 시각과 종료 담당자를 기록합니다.

AWS CLI가 설정된 터미널에서 아래 조회로 계정과 기능을 확인합니다. 예를 들어 m6i.large와 m6i.xlarge는 같은 계열이지만 지원 여부가 다릅니다. 특정 가용 영역에서 유형을 제공하는지와 실제 여유 용량은 별도로 확인합니다.

```bash
aws sts get-caller-identity
aws ec2 describe-instance-types --region ap-northeast-2 --instance-types m6i.large m6i.xlarge --query 'InstanceTypes[].[InstanceType,NitroEnclavesSupport,VCpuInfo.DefaultVCpus,MemoryInfo.SizeInMiB]' --output table
aws ec2 describe-instance-type-offerings --region ap-northeast-2 --location-type availability-zone --filters Name=instance-type,Values=m6i.xlarge --query 'InstanceTypeOfferings[].[Location,InstanceType]' --output table
```

[공식 시작 절차](https://docs.aws.amazon.com/enclaves/latest/user/getting-started.html)에서 지원되는 Amazon Linux 2023 인스턴스의 고급 세부 정보에서 Nitro Enclaves를 활성화하고 최대 절전은 끕니다. 관리 접속은 실습 계정이 허용하는 경로로 제한합니다. 아래 명령은 실습용 EC2 안에서 실행합니다. Docker 그룹은 호스트에서 강한 권한을 가지므로 실습용 사용자에게만 부여합니다.

```bash
sudo dnf install -y aws-nitro-enclaves-cli aws-nitro-enclaves-cli-devel docker
sudo usermod -aG ne,docker "$USER"
cat /etc/nitro_enclaves/allocator.yaml
sudo systemctl enable --now nitro-enclaves-allocator.service docker
```

접속을 종료하고 다시 연결한 뒤 `id`, `nitro-cli --version`, `docker info`로 권한을 확인합니다. 이 예제는 최소 2 vCPU와 512MiB를 예약한 환경을 전제로 합니다. [할당 서비스와 코어 제약](https://docs.aws.amazon.com/enclaves/latest/user/nitro-enclave-cli-install.html)을 확인하세요.

<a id="hello"></a>

## 선택 2 · Hello Enclaves의 시작과 종료

비어 있는 작업 폴더에서 자체 예제만 실행합니다. 이 단계에서는 콘솔을 관찰하기 위해 디버그를 켭니다. 민감한 값이나 운영용 키를 넣지 않습니다.

```bash
docker build -t shop-hello:1.0.0 /usr/share/nitro_enclaves/examples/hello
nitro-cli build-enclave --docker-uri shop-hello:1.0.0 --output-file hello.eif
nitro-cli describe-eif --eif-path hello.eif
nitro-cli run-enclave --cpu-count 2 --memory 512 --eif-path hello.eif --debug-mode
nitro-cli describe-enclaves
```

[파일 검사](https://docs.aws.amazon.com/enclaves/latest/user/cmd-nitro-describe-eif.html) 결과의 PCR0와 실행 결과의 EnclaveID, EnclaveCID를 따로 적습니다. 아래 ID는 방금 생성한 항목으로 바꿉니다. 콘솔은 읽기 전용입니다. 출력을 확인한 뒤 콘솔에서 나와 해당 실행만 종료합니다.

```bash
ID='<방금 확인한 EnclaveID>'
nitro-cli console --enclave-id "$ID"
nitro-cli terminate-enclave --enclave-id "$ID"
nitro-cli describe-enclaves
```

Hello 예제에는 서점 통신 기능이 없습니다. 연결을 직접 시험할 때는 [공식 Python vsock 서버와 클라이언트](https://docs.aws.amazon.com/enclaves/latest/user/enclave-networking.html)를 별도로 빌드하고 실제 CID와 포트를 맞춥니다.

## 선택 3 · KMS 승인과 거절을 한 쌍으로 확인

[실행 증명 절차](https://docs.aws.amazon.com/enclaves/latest/user/connect-enclave-kms.html)에 따라 KMS 클라이언트가 포함된 별도 이미지를 준비합니다. 예제의 확인용 평문 반환을 실데이터 처리에 사용하지 않습니다. 가짜 주문만 넣고 키, 프록시 대상과 요청의 리전을 일치시킵니다.

1. 실습 전용 대칭 키와 역할을 분리합니다. 관리 권한을 보존하고 [키 정책과 모든 허용 경로](https://docs.aws.amazon.com/kms/latest/developerguide/policy-evaluation.html)를 검토합니다. 부모 역할에는 키 정책을 바꾸거나 권한을 추가하는 권한을 주지 않습니다.
2. 검토한 일반 모드 이미지의 PCR0를 승인 기록에 넣습니다. [증명 조건](https://docs.aws.amazon.com/kms/latest/developerguide/conditions-nitro-enclave.html)에서 `kms:RecipientAttestation:ImageSha384`를 확인합니다. 임의로 받은 값을 자동 승인하지 않습니다.
3. 다음 네 경우에 같은 역할과 테스트 암호문을 사용합니다. 결과를 기록할 때 원문과 데이터 키는 제외합니다.

| 요청 | 기대 결과 |
| --- | --- |
| 승인 이미지 A가 수신자 지정 | KMS 응답에서 수신자용 암호문 확인, 내부 앱만 가상 결과 반환 |
| 같은 역할이 증명 없이 요청 | 복호화 거절 |
| 다른 측정값을 가진 B로 요청 | A만 허용된 동안 거절 |
| 디버그 모드 실행 | 0으로 구성된 측정값을 허용하지 않아 거절 |

4. [CloudTrail](https://docs.aws.amazon.com/enclaves/latest/user/logging-enclaves-using-cloudtrail.html)에서 실행 ID, 이미지 측정값, 시각과 오류를 대조합니다. 예상 밖 성공이 있으면 원인을 확인할 때까지 후속 배포를 보류합니다.

<a id="eks"></a>

## 선택 4 · EKS에서 관리 파드와 엔클레이브 구별하기

[기본 EKS 환경](../aws/lessons/03-eks.md)과 [공식 Enclaves 튜토리얼](https://docs.aws.amazon.com/enclaves/latest/user/kubernetes.html)을 함께 사용합니다. 현재 클러스터를 확인한 뒤 전용 EC2 노드 그룹에서 수행합니다. [Fargate](https://docs.aws.amazon.com/eks/latest/userguide/fargate.html)는 이 절차에 필요한 데몬셋을 지원하지 않습니다.

1. 시작 템플릿에서 `EnclaveOptions.Enabled`를 켜고 공식 Amazon Linux 2023 사용자 데이터로 CLI와 CPU·메모리 예약을 준비합니다. 이 템플릿으로 전용 노드 그룹을 만듭니다.
2. [AWS 디바이스 플러그인](https://github.com/aws/aws-nitro-enclaves-k8s-device-plugin)의 배포 파일을 검토한 버전으로 고정해 설치합니다. 전용 노드의 라벨에 `aws-nitro-enclaves-k8s-dp=enabled`를 지정하고 대상 노드마다 데몬셋이 준비됐는지 확인합니다.
3. [07강](lessons/07-eks-node.md)의 장치 요청과 함께 예약한 큰 메모리 페이지의 단위와 양을 맞춥니다. `ENCLAVE_CPU_ADVERTISEMENT`를 켠 경우에만 플러그인이 광고한 CPU 자원도 요청합니다.
4. 공식 Hello Enclaves 예제의 EIF와 실행 도구를 관리 이미지에 포장해 레지스트리에 올립니다. 공식 예제 배포 파일에서 이미지 주소와 노드 선택 조건을 맞춰 시험합니다. 아래는 조회 명령입니다.

```bash
kubectl config current-context
kubectl get nodes -l aws-nitro-enclaves-k8s-dp=enabled
kubectl get daemonsets -A
kubectl describe node '<node-name>'
kubectl describe pod '<pod-name>' -n '<namespace>'
```

마지막 두 줄의 자리표시는 실제 이름으로 바꿉니다. 노드의 Allocatable, 이미 할당한 자원, 파드 이벤트 순으로 확인합니다. 관리 컨테이너의 시작 기록에서 실제 실행 ID를 찾고 시험 요청으로 응답까지 확인합니다. [같은 노드에서의 인가 시험](lessons/08-eks-caller.md)을 별도로 수행합니다.

파드 전체 격리가 필요하면 여기서 시작한 EIF 방식과 [EKS의 기밀 파드 절차](https://docs.aws.amazon.com/eks/latest/userguide/sandboxing-confidential-setup.html)를 구별합니다. [09강](lessons/09-sandboxes.md)에서 실행 클래스와 정책을 비교합니다.

## 종료 후 비용과 잔여 자원 확인

- 새 요청을 중단합니다. 실습에서 시작한 엔클레이브와 관리 파드가 다시 생성되지 않도록 배포의 소유자와 종료 절차를 확인합니다.
- 전용 배포, 서비스와 로드 밸런서, 노드 그룹을 정리합니다. 클러스터와 네트워크는 이 실습을 위해 새로 만든 경우에만 정리합니다. 공유 리소스는 유지합니다.
- 전용 EC2 인스턴스와 잔여 볼륨, 이미지, 로그, 공인 IP와 NAT 비용을 확인합니다. 테스트 키와 부여한 권한은 관리자의 보존·폐기 절차를 따릅니다.
- [최종 과제](assessment.md)에 리전·종료 시각·남은 자원을 기록하고 비용 화면을 다시 확인합니다.
