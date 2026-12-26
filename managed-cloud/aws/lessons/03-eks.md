# AWS 03. EKS — 클러스터 생성·노드 그룹·업그레이드·Pod Identity

[← AWS 02](02-network.md) · [AWS 코스](../README.md) · [공통 강의 03](../../shared/lessons/03-kubernetes.md) · [다음: AWS 04 RDS →](04-rds.md)

Kubernetes에서 앱을 실행할 서버를 **노드**라고 합니다. 02강의 사설 서브넷에 노드 2대로 EKS 클러스터를 만들고 노드 수와 클러스터 버전을 바꿔 봅니다. 앱이 S3를 읽을 때 필요한 권한은 Pod Identity로 해당 앱에 부여합니다.

민감한 주문을 격리된 환경에서 처리하고 싶다면 [Nitro Enclaves 07강](../../nitro-enclaves/lessons/07-eks-node.md)에서 노드에 남은 장치 수를 확인합니다.

## 1. AWS에서의 이름

| 공통 개념 | EKS |
| --- | --- |
| control plane | EKS 클러스터 (AWS 계정에서 운영, 엔드포인트만 보임) |
| 노드 풀 | Managed node group = EC2 Auto Scaling Group + 시작 템플릿 |
| 클러스터 접근 권한 | **Access entry** (IAM principal → K8s 권한). 옛 방식 `aws-auth` ConfigMap |
| 워크로드 신원 | **EKS Pod Identity** (애드온 + association). 옛 방식 IRSA |
| 애드온 | `vpc-cni`, `coredns`, `kube-proxy`, `eks-pod-identity-agent`, `aws-ebs-csi-driver` |
| 업그레이드 점검 | Cluster insights |

**그림 3-1. 물리 구조: AWS 소유 control plane과 내 VPC의 노드**

```mermaid
flowchart LR
    subgraph AWSOWN["AWS 소유 계정"]
        CP["EKS control plane<br/>API 서버·etcd (여러 AZ)"]
    end
    subgraph MINE["내 계정 · VPC 10.20.0.0/16"]
        subgraph PRIV["사설 서브넷 a·b"]
            N1["노드 t3.medium"]
            N2["노드 t3.medium"]
        end
        NAT["NAT GW"]
        ASG["Auto Scaling Group"]
    end
    N1 & N2 -- "ENI (교차 계정)" --> CP
    ASG --> N1 & N2
    N1 --> NAT
    ME["kubectl"] -- "공인 엔드포인트 + IAM 토큰" --> CP
```

**그림 3-2. 논리 구조: EKS 클러스터를 이루는 객체**

```mermaid
flowchart LR
    CL["EKS 클러스터<br/>버전 · 엔드포인트"] -->|"가짐"| NG["관리형 노드 그룹<br/>t3.medium × 2"]
    NG -->|"구현"| ASG["Auto Scaling Group + 시작 템플릿"]
    NG -->|"노드 역할"| NROLE["IAM 역할<br/>Worker · CNI · ECR 읽기"]
    CL -->|"클러스터 역할"| CROLE["IAM 역할"]
    CL -->|"액세스 항목"| ACCESS["IAM 주체 → K8s 권한"]
    CL -->|"애드온"| ADD["vpc-cni · coredns · kube-proxy"]
    CL -->|"서브넷"| SUBS["private-a · private-b"]
```

## 2. 실습 비용

| 리소스 | 요금(us-east-1) | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| EKS control plane | **$0.10/시간** (표준 지원), 연장 지원 $0.60/시간 | 없음 (크레딧으로 충당) | [EKS 요금](https://aws.amazon.com/eks/pricing/) |
| 노드 t3.medium × 2 | $0.0416/시간 × 2 | 없음 | [EC2 온디맨드 요금](https://aws.amazon.com/ec2/pricing/on-demand/) |
| 노드 루트 EBS gp3 20GB × 2 | GB당 월 $0.08 → 시간당 약 $0.004 | — | [EBS 요금](https://aws.amazon.com/ebs/pricing/) |
| NAT Gateway (02에서 생성) | $0.045/시간 + $0.045/GB | — | [VPC 요금](https://aws.amazon.com/vpc/pricing/) |

**합계 약 $0.24/시간.** 생성 15분 + 실습 1시간 + 삭제 10분이면 약 $0.35입니다. **실습이 끝나면 반드시 클러스터를 지웁니다.** 노드만 0대로 줄여도 control plane $0.10/시간은 계속 나갑니다.

## 3. 준비

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
echo "$VPC_ID $PRIV_A $PRIV_B $PUB_A $PUB_B $NAT_ID"   # 02에서 저장한 값. 비어 있으면 02부터
aws ec2 describe-nat-gateways --nat-gateway-ids "$NAT_ID" --query 'NatGateways[0].State' --output text  # available
eksctl version && kubectl version --client                     # 설치는 환경 준비 문서
CLUSTER="$PREFIX-eks"; lab_save CLUSTER "$CLUSTER"
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　파드의 요청량과 배치 조건 → 스케줄링 결과와 서비스 응답

1. **Skydive에 요청** “이 실습에서 ‘파드의 요청량과 배치 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 3-1. 지원 버전 보고, 한 단계 낮은 버전으로 만들기’입니다.
3. **결과 확인** **스케줄링 결과와 서비스 응답**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 노드의 사설 IP와 파드 IP가 같은 서브넷 대역에서 나오는 것은 무엇 때문이며, 어떤 운영 문제를 일으킬 수 있나요?

실행기 계획 · 기본 제외 10 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 3-1. 지원 버전 보고, 한 단계 낮은 버전으로 만들기

업그레이드를 직접 해 보려고 **최신보다 한 단계 낮은 버전**으로 만듭니다.

<!-- lab: paid tier=cloud -->
```bash
aws eks describe-cluster-versions \
  --query 'clusterVersions[].[clusterVersion,versionStatus,endOfStandardSupportDate]' --output table
K_OLD=$(aws eks describe-cluster-versions \
  --query 'clusterVersions[?versionStatus==`STANDARD_SUPPORT`].clusterVersion' --output text \
  | tr '\t' '\n' | sort -V | tail -2 | head -1)
echo "생성 버전: $K_OLD"

eksctl create cluster --name "$CLUSTER" --region "$AWS_REGION" --version "$K_OLD" \
  --vpc-private-subnets "$PRIV_A,$PRIV_B" --vpc-public-subnets "$PUB_A,$PUB_B" \
  --nodegroup-name ng1 --node-type t3.medium --nodes 2 --nodes-min 1 --nodes-max 3 \
  --node-private-networking --managed \
  --tags "$TAG_KEY=$TAG_VALUE,LabId=$LAB_ID"           # 15분 안팎
```

eksctl은 CloudFormation 스택 2개(클러스터, 노드 그룹)를 만듭니다. 진행 상황은 다른 터미널에서 봅니다.

<!-- lab: paid tier=cloud -->
```bash
aws cloudformation describe-stacks --query "Stacks[?contains(StackName,'$CLUSTER')].[StackName,StackStatus]" --output table
```

### LAB 3-2. 무엇이 만들어졌나

<!-- lab: paid tier=cloud -->
```bash
aws eks describe-cluster --name "$CLUSTER" \
  --query 'cluster.{ver:version,status:status,endpoint:endpoint,auth:accessConfig.authenticationMode,public:resourcesVpcConfig.endpointPublicAccess}'
aws eks list-nodegroups --cluster-name "$CLUSTER"
aws eks describe-nodegroup --cluster-name "$CLUSTER" --nodegroup-name ng1 \
  --query 'nodegroup.{scaling:scalingConfig,ami:amiType,asg:resources.autoScalingGroups[0].name,ver:version}'
aws eks list-addons --cluster-name "$CLUSTER"
aws eks list-access-entries --cluster-name "$CLUSTER"    # 클러스터를 만든 내 IAM principal이 들어 있음

kubectl get nodes -o wide                                # 사설 IP 10.20.x.x, Ready 2대
kubectl get pods -A
```

노드의 `INTERNAL-IP`가 02에서 만든 사설 서브넷 대역인지 확인합니다. 파드 IP도 같은 대역에서 나옵니다(VPC CNI).

<!-- lab: paid tier=cloud -->
```bash
kubectl get pods -A -o wide | awk 'NR==1 || /coredns/'
aws ec2 describe-subnets --subnet-ids "$PRIV_A" "$PRIV_B" --query 'Subnets[].AvailableIpAddressCount'  # 줄어든 수 확인
```

### LAB 3-3. 워크로드 배포와 노드 수 조정

<!-- lab: paid tier=cloud -->
```bash
kubectl create deployment web --image=nginx:1.29.8 --replicas=4
kubectl wait --for=condition=available deploy/web --timeout=180s
kubectl get pods -o wide                                 # 두 노드에 나뉨

aws eks update-nodegroup-config --cluster-name "$CLUSTER" --nodegroup-name ng1 \
  --scaling-config minSize=1,maxSize=3,desiredSize=3
aws eks wait nodegroup-active --cluster-name "$CLUSTER" --nodegroup-name ng1
kubectl get nodes                                        # 3대 (2~4분 후)

aws eks update-nodegroup-config --cluster-name "$CLUSTER" --nodegroup-name ng1 \
  --scaling-config minSize=1,maxSize=3,desiredSize=2
```

줄일 때는 ASG가 노드를 골라 종료하고 그 위 파드는 다른 노드로 재생성됩니다. 관리형 노드 그룹은 종료 전에 노드를 drain합니다.

### LAB 3-4. Pod Identity로 S3 읽기 권한 주기

<!-- lab: paid tier=cloud -->
```bash
eksctl create addon --cluster "$CLUSTER" --name eks-pod-identity-agent
kubectl -n kube-system get ds eks-pod-identity-agent

cat > /tmp/pod-trust.json <<'EOF'
{"Version":"2012-10-17","Statement":[{"Effect":"Allow",
  "Principal":{"Service":"pods.eks.amazonaws.com"},
  "Action":["sts:AssumeRole","sts:TagSession"]}]}
EOF
POD_ROLE="$PREFIX-pod-s3-read"; lab_save POD_ROLE "$POD_ROLE"
aws iam create-role --role-name "$POD_ROLE" --assume-role-policy-document file:///tmp/pod-trust.json \
  --tags "Key=LabId,Value=$LAB_ID"
aws iam attach-role-policy --role-name "$POD_ROLE" --policy-arn arn:aws:iam::aws:policy/AmazonS3ReadOnlyAccess

kubectl create serviceaccount s3-reader
aws eks create-pod-identity-association --cluster-name "$CLUSTER" \
  --namespace default --service-account s3-reader \
  --role-arn "arn:aws:iam::$ACCOUNT_ID:role/$POD_ROLE"

kubectl run awscli --rm -i --restart=Never --image=amazon/aws-cli:2.43.3 \
  --overrides='{"spec":{"serviceAccountName":"s3-reader"}}' -- sts get-caller-identity
kubectl run awscli2 --rm -i --restart=Never --image=amazon/aws-cli:2.43.3 -- sts get-caller-identity || true
```

첫 번째는 `assumed-role/<pod 역할>/eks-...`가 나오고, 서비스 계정이 없는 두 번째는 **노드 역할**로 나옵니다. 노드 역할 권한을 파드가 같이 쓰게 되는 것이 Pod Identity가 필요한 이유입니다. 운영에서는 노드의 IMDS 홉 제한(`HttpPutResponseHopLimit=1`)으로 파드가 노드 역할을 못 쓰게 막습니다.

### LAB 3-5. 업그레이드 점검과 control plane 업그레이드

<!-- lab: paid tier=cloud -->
```bash
aws eks list-insights --cluster-name "$CLUSTER" \
  --query 'insights[].[name,insightStatus.status,kubernetesVersion]' --output table

K_NEW=$(aws eks describe-cluster-versions \
  --query 'clusterVersions[?versionStatus==`STANDARD_SUPPORT`].clusterVersion' --output text | tr '\t' '\n' | sort -V | tail -1)
UPD=$(aws eks update-cluster-version --name "$CLUSTER" --kubernetes-version "$K_NEW" --query update.id --output text)
while sleep 30; do
  S=$(aws eks describe-update --name "$CLUSTER" --update-id "$UPD" --query update.status --output text); echo "$S"
  [ "$S" != InProgress ] && break
done                                                      # 8~15분
kubectl version | tail -1                                 # Server Version이 새 버전
kubectl get nodes                                         # 노드는 아직 옛 버전 (허용 범위 안)
```

업그레이드 중에도 `kubectl get pods`가 계속 응답하는지 다른 터미널에서 확인해 봅니다. 노드까지 올리려면:

<!-- lab: paid tier=cloud -->
```bash
aws eks update-nodegroup-version --cluster-name "$CLUSTER" --nodegroup-name ng1   # 노드 교체, 10분+
aws eks wait nodegroup-active --cluster-name "$CLUSTER" --nodegroup-name ng1
kubectl get nodes                                         # 새 버전 노드
```

## 5. 정리

07 장애 훈련을 이어서 할 계획이면 남겨 둡니다. 아니면 지금 지웁니다.

<!-- lab: paid tier=cloud -->
```bash
kubectl delete deployment web --ignore-not-found
aws eks list-pod-identity-associations --cluster-name "$CLUSTER" --query 'associations[].associationId' --output text \
  | tr '\t' '\n' | xargs -r -I{} aws eks delete-pod-identity-association --cluster-name "$CLUSTER" --association-id {}
eksctl delete cluster --name "$CLUSTER" --region "$AWS_REGION" --wait     # 10분 안팎
aws iam detach-role-policy --role-name "$POD_ROLE" --policy-arn arn:aws:iam::aws:policy/AmazonS3ReadOnlyAccess
aws iam delete-role --role-name "$POD_ROLE"
aws eks list-clusters                                    # 비어 있으면 끝
```

## 6. 제약·함정

| 함정 | 설명 |
| --- | --- |
| LoadBalancer Service를 남긴 채 삭제 | ELB와 ENI가 남아 VPC 삭제 실패 → 클러스터 삭제 전에 `kubectl delete svc` |
| 연장 지원 자동 진입 | 표준 지원이 끝나면 요금 6배. `upgradePolicy.supportType=STANDARD`로 바꾸면 대신 자동 업그레이드 |
| control plane 다운그레이드 | 불가 |
| t3 계열 파드 수 한도 | ENI·IP 수로 노드당 파드 최대치가 정해짐 (t3.medium 17개) |

## 7. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 노드 그룹 `CREATE_FAILED`, 노드 NotReady | 사설 서브넷 NAT 경로(02 LAB 2-3), 노드 역할 정책 |
| `kubectl` `You must be logged in to the server (Unauthorized)` | `aws eks update-kubeconfig --name $CLUSTER`, access entry에 현재 principal이 있나 |
| 파드 `Pending`, 이벤트 `Too many pods` | 노드당 파드 한도 → 노드 추가 또는 prefix delegation |
| `eksctl delete` 실패 | CloudFormation 이벤트(`describe-stack-events`)에서 삭제 실패 리소스 확인 |

## 8. 확인 문제

1. 노드의 사설 IP와 파드 IP가 같은 서브넷 대역에서 나오는 것은 무엇 때문이며, 어떤 운영 문제를 일으킬 수 있나요?
2. Pod Identity 없이 파드가 S3를 읽을 수 있었다면 어떤 권한 경로를 탄 것인가요?
