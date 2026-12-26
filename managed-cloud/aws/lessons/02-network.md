# AWS 02. 네트워크 — VPC·서브넷·보안 그룹·NAT·Flow Logs

[← AWS 01](01-iam.md) · [AWS 코스](../README.md) · [공통 강의 02](../../shared/lessons/02-network.md) · [다음: AWS 03 EKS →](03-eks.md)

인터넷에 직접 연결할 서버와 외부로 요청만 보낼 서버를 어떻게 나눌까요? 가용 영역(AZ) 2곳에 공인·사설 서브넷을 하나씩 만들고, 인터넷으로 나가는 경로를 각각 인터넷 게이트웨이와 NAT 게이트웨이로 지정합니다. 이 VPC는 03강 EKS와 04강 RDS에서도 씁니다.

## 1. AWS에서의 이름

| 공통 개념 | AWS | 특징 |
| --- | --- | --- |
| 가상 네트워크 | VPC | 리전 단위. 기본 VPC가 리전마다 이미 있음 |
| 서브넷 | Subnet | **AZ 하나에 속함** → HA는 AZ마다 서브넷 |
| 공인 출구 | Internet Gateway(IGW) + 라우팅 0.0.0.0/0 | IGW는 무료 |
| 사설 출구 | NAT Gateway (+ Elastic IP) | **AZ별** 리소스, 시간당 + GB당 |
| 방화벽 | Security Group(상태 저장, 리소스 단위) / NACL(상태 비저장, 서브넷 단위) | SG는 허용 규칙만 |
| 흐름 기록 | VPC Flow Logs → S3 / CloudWatch Logs | |

**그림 2-1. 물리 구조: 가용 영역 2개에 나눈 VPC 서브넷**

```mermaid
flowchart TB
    IGW["Internet Gateway"]
    subgraph VPC["VPC 10.20.0.0/16"]
        subgraph AZa["AZ a"]
            PUBa["public-a 10.20.0.0/24"]
            PRIVa["private-a 10.20.16.0/20"]
        end
        subgraph AZb["AZ b"]
            PUBb["public-b 10.20.1.0/24"]
            PRIVb["private-b 10.20.32.0/20"]
        end
        NAT["NAT GW (public-a)"]
        RTpub["rt-public: 0.0.0.0/0 → IGW"]
        RTpriv["rt-private: 0.0.0.0/0 → NAT"]
    end
    PUBa & PUBb -.-> RTpub --> IGW
    PRIVa & PRIVb -.-> RTpriv --> NAT --> IGW
```

**그림 2-2. 논리 구조: VPC 객체 사이의 연결**

```mermaid
flowchart LR
    VPC["VPC 10.20.0.0/16"] -->|"4개로 나눔"| SUB["서브넷 public-a·b · private-a·b<br/>각자 AZ 하나"]
    RTPUB["rt-public"] -->|"연결"| SUB
    RTPRIV["rt-private"] -->|"연결"| SUB
    RTPUB -->|"0.0.0.0/0"| IGW["Internet Gateway<br/>VPC에 1개 연결"]
    RTPRIV -->|"0.0.0.0/0"| NAT["NAT Gateway<br/>+ Elastic IP"]
    NAT -->|"놓인 곳"| SUB
    SG["보안 그룹"] -->|"ENI에 적용"| SUB
    TAG["kubernetes.io/role/elb 태그"] -.->|"03 EKS가 LB 서브넷 찾기"| SUB
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class TAG ctrl
```

실습은 비용 때문에 NAT를 AZ a에 **하나만** 둡니다. 운영에서는 AZ마다 하나씩 둬야 AZ 장애 때 다른 AZ의 사설 서브넷이 함께 끊기지 않습니다.

## 2. 실습 비용

| 리소스 | 요금(us-east-1) | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| VPC·서브넷·라우팅 표·IGW·SG | 무료 | — | [VPC 요금](https://aws.amazon.com/vpc/pricing/) |
| NAT Gateway | **$0.045/시간 + 처리 $0.045/GB** | 없음 (크레딧으로 충당) | [VPC 요금](https://aws.amazon.com/vpc/pricing/) |
| 공인 IPv4 (NAT에 붙은 EIP) | $0.005/시간 | 무료 플랜 크레딧 | [공인 IPv4 요금](https://aws.amazon.com/vpc/pricing/) |
| Flow Logs → S3 | 수집 GB당 과금(실습량은 수 센트 미만) + S3 저장 | — | [CloudWatch 요금(Vended logs)](https://aws.amazon.com/cloudwatch/pricing/) |

이 LAB을 1시간 하고 NAT를 지우면 약 $0.05입니다. **NAT를 켠 채 하루 두면 약 $1.2, 한 달이면 약 $36**입니다.

## 3. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　서브넷 경로와 보안 규칙 → 양방향 통신이 가능한 구간

1. **Skydive에 요청** “이 실습에서 ‘서브넷 경로와 보안 규칙’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 2-1. VPC와 서브넷 4개’입니다.
3. **결과 확인** **양방향 통신이 가능한 구간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 사설 서브넷의 라우팅 표에서 0.0.0.0/0 경로를 지우면 03의 EKS 노드에 어떤 증상이 생기나요?

실행기 계획 · 기본 제외 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
AZ_A=$(aws ec2 describe-availability-zones --query 'AvailabilityZones[0].ZoneName' --output text)
AZ_B=$(aws ec2 describe-availability-zones --query 'AvailabilityZones[1].ZoneName' --output text)
```

### LAB 2-1. VPC와 서브넷 4개

<!-- lab: paid tier=cloud -->
```bash
VPC_ID=$(aws ec2 create-vpc --cidr-block 10.20.0.0/16 \
  --tag-specifications "$(tagspec vpc)" --query Vpc.VpcId --output text)
aws ec2 modify-vpc-attribute --vpc-id "$VPC_ID" --enable-dns-hostnames
lab_save VPC_ID "$VPC_ID"

mk_subnet() {  # mk_subnet 이름 CIDR AZ
  aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block "$2" --availability-zone "$3" \
    --tag-specifications "$(tagspec subnet "$PREFIX-$1")" --query Subnet.SubnetId --output text
}
lab_save PUB_A  "$(mk_subnet public-a  10.20.0.0/24  "$AZ_A")"
lab_save PUB_B  "$(mk_subnet public-b  10.20.1.0/24  "$AZ_B")"
lab_save PRIV_A "$(mk_subnet private-a 10.20.16.0/20 "$AZ_A")"
lab_save PRIV_B "$(mk_subnet private-b 10.20.32.0/20 "$AZ_B")"

# EKS가 로드 밸런서를 놓을 서브넷을 찾는 태그
aws ec2 create-tags --resources "$PUB_A" "$PUB_B"   --tags Key=kubernetes.io/role/elb,Value=1
aws ec2 create-tags --resources "$PRIV_A" "$PRIV_B" --tags Key=kubernetes.io/role/internal-elb,Value=1

aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" \
  --query 'Subnets[].[Tags[?Key==`Name`]|[0].Value,CidrBlock,AvailabilityZone,AvailableIpAddressCount]' --output table
```

`AvailableIpAddressCount`가 /24는 251, /20은 4091입니다. AWS가 서브넷마다 **5개**를 예약하기 때문입니다.

### LAB 2-2. 공인 라우팅: IGW

<!-- lab: paid tier=cloud -->
```bash
IGW_ID=$(aws ec2 create-internet-gateway --tag-specifications "$(tagspec internet-gateway)" \
  --query InternetGateway.InternetGatewayId --output text)
aws ec2 attach-internet-gateway --internet-gateway-id "$IGW_ID" --vpc-id "$VPC_ID"
lab_save IGW_ID "$IGW_ID"

RT_PUB=$(aws ec2 create-route-table --vpc-id "$VPC_ID" --tag-specifications "$(tagspec route-table "$PREFIX-rt-public")" \
  --query RouteTable.RouteTableId --output text)
aws ec2 create-route --route-table-id "$RT_PUB" --destination-cidr-block 0.0.0.0/0 --gateway-id "$IGW_ID"
aws ec2 associate-route-table --route-table-id "$RT_PUB" --subnet-id "$PUB_A"
aws ec2 associate-route-table --route-table-id "$RT_PUB" --subnet-id "$PUB_B"
aws ec2 modify-subnet-attribute --subnet-id "$PUB_A" --map-public-ip-on-launch
aws ec2 modify-subnet-attribute --subnet-id "$PUB_B" --map-public-ip-on-launch
lab_save RT_PUB "$RT_PUB"
```

### LAB 2-3. 사설 라우팅: NAT Gateway (여기서부터 과금)

<!-- lab: paid tier=cloud -->
```bash
EIP_ALLOC=$(aws ec2 allocate-address --domain vpc --tag-specifications "$(tagspec elastic-ip)" \
  --query AllocationId --output text)
NAT_ID=$(aws ec2 create-nat-gateway --subnet-id "$PUB_A" --allocation-id "$EIP_ALLOC" \
  --tag-specifications "$(tagspec natgateway)" --query NatGateway.NatGatewayId --output text)
lab_save EIP_ALLOC "$EIP_ALLOC"; lab_save NAT_ID "$NAT_ID"
aws ec2 wait nat-gateway-available --nat-gateway-ids "$NAT_ID"     # 1~3분

RT_PRIV=$(aws ec2 create-route-table --vpc-id "$VPC_ID" --tag-specifications "$(tagspec route-table "$PREFIX-rt-private")" \
  --query RouteTable.RouteTableId --output text)
aws ec2 create-route --route-table-id "$RT_PRIV" --destination-cidr-block 0.0.0.0/0 --nat-gateway-id "$NAT_ID"
aws ec2 associate-route-table --route-table-id "$RT_PRIV" --subnet-id "$PRIV_A"
aws ec2 associate-route-table --route-table-id "$RT_PRIV" --subnet-id "$PRIV_B"
lab_save RT_PRIV "$RT_PRIV"

aws ec2 describe-route-tables --filters "Name=vpc-id,Values=$VPC_ID" \
  --query 'RouteTables[].[Tags[?Key==`Name`]|[0].Value,Routes[?DestinationCidrBlock==`0.0.0.0/0`]|[0].[GatewayId,NatGatewayId]]' --output text
```

### LAB 2-4. 보안 그룹: DB용 (04에서 사용)

<!-- lab: paid tier=cloud -->
```bash
SG_DB=$(aws ec2 create-security-group --group-name "$PREFIX-db" --description "efl lab db" \
  --vpc-id "$VPC_ID" --tag-specifications "$(tagspec security-group "$PREFIX-db")" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$SG_DB" --protocol tcp --port 5432 --cidr "$(myip)/32"
aws ec2 authorize-security-group-ingress --group-id "$SG_DB" --protocol tcp --port 5432 --cidr 10.20.0.0/16
lab_save SG_DB "$SG_DB"
aws ec2 describe-security-groups --group-ids "$SG_DB" --query 'SecurityGroups[0].IpPermissions'
```

인바운드는 **내 공인 IP /32와 VPC 내부만** 엽니다. 아웃바운드는 기본으로 전체 허용입니다.

### LAB 2-5. Flow Logs: 거부된 트래픽만 S3로

<!-- lab: paid tier=cloud -->
```bash
FLOW_BUCKET="$PREFIX-flowlogs-$ACCOUNT_ID"
if [ "$AWS_REGION" = "us-east-1" ]; then aws s3api create-bucket --bucket "$FLOW_BUCKET"
else aws s3api create-bucket --bucket "$FLOW_BUCKET" --create-bucket-configuration "LocationConstraint=$AWS_REGION"; fi
aws s3api put-bucket-tagging --bucket "$FLOW_BUCKET" --tagging "TagSet=[{Key=LabId,Value=$LAB_ID}]"
lab_save FLOW_BUCKET "$FLOW_BUCKET"

aws ec2 create-flow-logs --resource-type VPC --resource-ids "$VPC_ID" --traffic-type REJECT \
  --log-destination-type s3 --log-destination "arn:aws:s3:::$FLOW_BUCKET" \
  --max-aggregation-interval 60 --tag-specifications "$(tagspec vpc-flow-log)"
```

인터넷에서는 공인 IP를 가진 모든 주소로 스캔이 들어오므로, 03에서 노드가 생기고 10분쯤 뒤 버킷에 REJECT 기록이 쌓입니다.

<!-- lab: paid tier=cloud -->
```bash
aws s3 ls "s3://$FLOW_BUCKET/" --recursive | tail -3
# 한 파일 열어 보기: version account-id interface-id srcaddr dstaddr srcport dstport protocol packets bytes start end action log-status
aws s3 cp "s3://$FLOW_BUCKET/$(aws s3 ls "s3://$FLOW_BUCKET/" --recursive | tail -1 | awk '{print $4}')" - | gunzip | head -5
```

## 4. 정리

03·04를 **바로 이어서 하면 지우지 않습니다.** 오늘 그만한다면 NAT만 지워 과금을 멈춥니다(VPC·서브넷·SG는 무료).

<!-- lab: paid tier=cloud -->
```bash
# NAT만 정리 (다음에 LAB 2-3만 다시 실행)
aws ec2 delete-nat-gateway --nat-gateway-id "$NAT_ID"
aws ec2 wait nat-gateway-deleted --nat-gateway-ids "$NAT_ID"
aws ec2 release-address --allocation-id "$EIP_ALLOC"
```

네트워크 전체 삭제는 코스 끝에 [정리 스크립트](../labs/cleanup.sh)로 합니다. 의존 순서(NAT → EIP → 라우팅 연결 → 서브넷 → IGW 분리 → VPC)를 스크립트가 지킵니다.

## 5. 제약·함정

| 함정 | 설명 |
| --- | --- |
| NAT는 AZ 리소스 | NAT가 있는 AZ가 죽으면 다른 AZ 사설 서브넷도 외부 단절 |
| VPC 삭제 실패 `DependencyViolation` | ENI(로드 밸런서·Lambda·EKS가 만든 것)가 남아 있음 |
| EIP는 NAT를 지워도 남음 | 명시적으로 `release-address` |
| SG 규칙 수 | 기본 SG당 인바운드 60개 한도 |

## 6. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 사설 서브넷 VM이 외부로 안 나감 | `describe-route-tables`에서 사설 서브넷 연결과 NAT 경로, NAT `State` |
| NAT가 `failed` | 공인 서브넷이 아닌 곳에 만듦(IGW 경로 없음) |
| 공인 서브넷 VM에 공인 IP 없음 | `map-public-ip-on-launch` 미설정 |

## 7. 확인 문제

1. 사설 서브넷의 라우팅 표에서 0.0.0.0/0 경로를 지우면 03의 EKS 노드에 어떤 증상이 생기나요?
2. NAT 처리 비용을 줄이기 위해 S3 트래픽에 쓸 수 있는 무료 엔드포인트는?
