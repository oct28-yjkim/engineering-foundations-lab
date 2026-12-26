# AWS 10. internal ALB·NLB — NLB가 ALB를 대상으로, NodePort 대상과 비교

[← AWS 09](09-transit-gateway.md) · [AWS 코스](../README.md) · [대응표: 트래픽 진입](../../shared/service-map/02-traffic-dns.md#nlb-alb) · [다음: AWS 11 가중치 DNS →](11-weighted-dns-cutover.md)

고정 IP로 요청을 받으면서 HTTP 경로에 따라 처리할 곳을 고르려면 두 로드 밸런서를 함께 쓸 수 있습니다. 09강의 공유 VPC에서 **NLB**가 연결을 받고 **ALB**가 요청을 Lambda에 전달합니다. EC2 없이 spoke-a에서 요청을 보내 blue의 응답을 확인합니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| ALB | 요청의 호스트 이름과 HTTP 경로에 따라 처리할 서버나 함수를 선택합니다. IP 주소는 바뀔 수 있습니다. |
| NLB | 이 실습에서는 가용 영역마다 고정 IP로 TCP 연결을 받아 ALB에 전달합니다. |
| 대상 그룹 | 로드 밸런서가 보낼 곳 목록 + 헬스 체크 |
| 대상 유형 | `instance`(노드 포트로), `ip`(IP로), `lambda`, `alb`(NLB 전용) |
| NodePort | K8s가 모든 노드에 여는 30000~32767 포트. instance 대상이 여기로 보냄 |
| internal | 사설 IP로만 연결을 받도록 설정한 로드 밸런서입니다. VPC 안이나 TGW·VPN으로 연결된 네트워크에서 접근합니다. |

## 2. 구조

**그림 10-1. 물리 구조: spoke-a에서 shared VPC의 NLB·ALB까지**

```mermaid
flowchart LR
    subgraph A["spoke-a VPC"]
        P["probe Lambda<br/>(VPC 연결)"]
    end
    subgraph SH["shared VPC"]
        NLB["internal NLB :80<br/>SG: PL internal 허용<br/>AZ별 고정 IP"]
        TGALB["대상 그룹 type=alb<br/>TCP 80"]
        ALB["internal ALB :80<br/>SG: PL internal 허용"]
        TGL["대상 그룹 type=lambda"]
    end
    BLUE["blue Lambda<br/>body: blue"]
    P -- "TGW" --> NLB --> TGALB --> ALB --> TGL --> BLUE
```

**그림 10-2. 논리 구조: 리스너·대상 그룹·대상의 연결**

```mermaid
flowchart LR
    NLB["NLB"] -->|"리스너 TCP 80"| TG1["대상 그룹 type=alb"]
    TG1 -->|"대상"| ALB["ALB"]
    ALB -->|"리스너 HTTP 80 → 규칙"| TG2["대상 그룹 type=lambda"]
    TG2 -->|"대상"| FN["blue Lambda"]
    SG["보안 그룹"] -->|"적용"| NLB
    SG -->|"적용"| ALB
    PL["prefix list internal"] -->|"출발지 참조"| SG
    HC["상태 확인"] -.->|"대상 그룹마다"| TG1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class HC ctrl
```

## 3. 동작 흐름

**그림 10-3. 동작 흐름: NLB → ALB → Lambda 요청 하나**

```mermaid
sequenceDiagram
    autonumber
    participant P as probe Lambda (10.31.x)
    participant N as NLB (10.30.x 고정)
    participant A as ALB (10.30.y, 바뀔 수 있음)
    participant L as blue Lambda
    P->>P: NLB DNS 이름 → AZ별 고정 IP 2개
    P->>N: TCP 80 (TGW 경유, NLB SG가 PL internal 확인)
    N->>A: TCP 그대로 전달. NLB가 ALB의 현재 IP를 자동 추적
    A->>A: 리스너 80 → 기본 규칙 → lambda 대상 그룹
    A->>L: 이벤트(JSON)로 HTTP 요청 전달
    L-->>A: {"statusCode":200,"body":"blue"}
    A-->>P: HTTP 200 blue
```

## 4. 실습 비용

| 리소스 | 요금(us-east-1) | 공식 요금 |
| --- | --- | --- |
| ALB | **$0.0225/시간** + LCU $0.008/시간(실습량은 최소) | [ELB 요금](https://aws.amazon.com/elasticloadbalancing/pricing/) |
| NLB | **$0.0225/시간** + NLCU $0.006/시간 | 같은 페이지 |
| Lambda 3개 | 월 100만 요청·40만 GB-초 무료 → 0원 | [Lambda 요금](https://aws.amazon.com/lambda/pricing/) |
| 09의 TGW attachment 3개 | $0.15/시간 (계속) | [TGW 요금](https://aws.amazon.com/transit-gateway/pricing/) |

09~10을 함께 1시간 하면 약 **$0.20 + 분석비**입니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　리스너와 대상 그룹 → 내부 요청의 도착지와 대상 상태

1. **Skydive에 요청** “이 실습에서 ‘리스너와 대상 그룹’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 10-1. Lambda 실행 역할과 함수 코드’입니다.
3. **결과 확인** **내부 요청의 도착지와 대상 상태**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** ALB만 쓰지 않고 NLB를 앞에 둔 이유 두 가지는?

실행기 계획 · 기본 제외 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
echo "TGW=$TGW_ID shared=$VPC_SHARED a=$VPC_A"     # 09에서 저장한 값
```

### LAB 10-1. Lambda 실행 역할과 함수 코드

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/lambda-trust.json" <<'EOF'
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Principal": { "Service": "lambda.amazonaws.com" }, "Action": "sts:AssumeRole" }] }
EOF
FN_ROLE_ARN=$(aws iam create-role --role-name "$PREFIX-lambda" --assume-role-policy-document "file://$LAB_DIR/lambda-trust.json" \
  --tags "Key=LabId,Value=$LAB_ID" --query Role.Arn --output text)
aws iam attach-role-policy --role-name "$PREFIX-lambda" --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam attach-role-policy --role-name "$PREFIX-lambda" --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole
lab_save FN_ROLE_ARN "$FN_ROLE_ARN"
sleep 10

# 백엔드: 환경 변수 COLOR를 그대로 돌려줌 (ALB 대상 응답 형식)
cat > "$LAB_DIR/backend.py" <<'EOF'
import os
def handler(event, context):
    return {"statusCode": 200, "statusDescription": "200 OK", "isBase64Encoded": False,
            "headers": {"Content-Type": "text/plain"}, "body": os.environ["COLOR"]}
EOF
# 테스트 클라이언트: URL을 여러 번 호출하고 응답·해석된 IP별 개수를 셈
cat > "$LAB_DIR/probe.py" <<'EOF'
import socket, time, urllib.request
def handler(event, context):
    url = event["url"]; host = url.split("/")[2].split(":")[0]
    counts, resolved = {}, {}
    for _ in range(int(event.get("count", 10))):
        try:
            ip = socket.gethostbyname(host); resolved[ip] = resolved.get(ip, 0) + 1
            body = urllib.request.urlopen(url, timeout=3).read().decode()[:40]
        except Exception as e:
            body = "ERROR " + type(e).__name__
        counts[body] = counts.get(body, 0) + 1
        time.sleep(float(event.get("interval", 0)))
    return {"counts": counts, "resolved": resolved}
EOF
python3 - "$LAB_DIR" <<'EOF'
import sys, zipfile
d = sys.argv[1]
for name in ("backend", "probe"):
    with zipfile.ZipFile(f"{d}/{name}.zip", "w") as z:
        z.write(f"{d}/{name}.py", "app.py")
EOF
ls -l "$LAB_DIR"/*.zip
```

### LAB 10-2. blue 백엔드와 VPC 안 테스트 클라이언트

<!-- lab: paid tier=cloud -->
```bash
mk_backend() {  # mk_backend 색 → FN_<색>_ARN
  local arn
  arn=$(aws lambda create-function --function-name "$PREFIX-$1" --runtime python3.13 --handler app.handler \
    --role "$FN_ROLE_ARN" --zip-file "fileb://$LAB_DIR/backend.zip" --environment "Variables={COLOR=$1}" \
    --tags "LabId=$LAB_ID" --query FunctionArn --output text)
  lab_save "FN_${1^^}_ARN" "$arn"
}
mk_backend blue

aws lambda create-function --function-name "$PREFIX-probe" --runtime python3.13 --handler app.handler \
  --role "$FN_ROLE_ARN" --zip-file "fileb://$LAB_DIR/probe.zip" --timeout 120 \
  --vpc-config "SubnetIds=$SUB_A_A,$SUB_A_B,SecurityGroupIds=$SG_A" --tags "LabId=$LAB_ID"
aws lambda wait function-active-v2 --function-name "$PREFIX-probe"     # VPC 함수는 ENI 준비로 1~2분
```

### LAB 10-3. internal ALB (대상 = Lambda)

<!-- lab: paid tier=cloud -->
```bash
SG_ALB=$(aws ec2 create-security-group --group-name "$PREFIX-alb" --description "efl internal alb" --vpc-id "$VPC_SHARED" \
  --tag-specifications "$(tagspec security-group "$PREFIX-alb")" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$SG_ALB" \
  --ip-permissions "IpProtocol=tcp,FromPort=80,ToPort=80,PrefixListIds=[{PrefixListId=$PL_INTERNAL}]"
lab_save SG_ALB "$SG_ALB"

mk_alb() {  # mk_alb 색 → ALB_<색>_ARN, ALB_<색>_DNS, TG_<색>_ARN
  local c="${1^^}" fn alb tg
  fn="FN_${c}_ARN"
  alb=$(aws elbv2 create-load-balancer --name "$PREFIX-$1" --type application --scheme internal \
    --subnets "$SUB_SHARED_A" "$SUB_SHARED_B" --security-groups "$SG_ALB" \
    --tags "Key=LabId,Value=$LAB_ID" --query 'LoadBalancers[0].LoadBalancerArn' --output text)
  tg=$(aws elbv2 create-target-group --name "$PREFIX-tg-$1" --target-type lambda \
    --tags "Key=LabId,Value=$LAB_ID" --query 'TargetGroups[0].TargetGroupArn' --output text)
  aws lambda add-permission --function-name "$PREFIX-$1" --statement-id alb-invoke --action lambda:InvokeFunction \
    --principal elasticloadbalancing.amazonaws.com --source-arn "$tg" >/dev/null
  aws elbv2 register-targets --target-group-arn "$tg" --targets "Id=${!fn}"
  aws elbv2 wait load-balancer-available --load-balancer-arns "$alb"
  aws elbv2 create-listener --load-balancer-arn "$alb" --protocol HTTP --port 80 \
    --default-actions "Type=forward,TargetGroupArn=$tg" >/dev/null
  lab_save "ALB_${c}_ARN" "$alb"; lab_save "TG_${c}_ARN" "$tg"
  lab_save "ALB_${c}_DNS" "$(aws elbv2 describe-load-balancers --load-balancer-arns "$alb" \
    --query 'LoadBalancers[0].DNSName' --output text)"
}
mk_alb blue                         # 2~4분. mk_backend·mk_alb는 net.sh에도 있어 11에서 다시 씁니다
probe "http://$ALB_BLUE_DNS/" 5     # {"counts": {"blue": 5}, "resolved": {...ALB IP 2개}}
```

spoke-a의 Lambda가 TGW를 지나 shared VPC의 ALB까지 왔습니다. `resolved`에 보이는 ALB IP는 **ALB가 확장·교체되면 바뀝니다.**

### LAB 10-4. NLB → ALB (`alb` 타입 대상 그룹)

<!-- lab: paid tier=cloud -->
```bash
SG_NLB=$(aws ec2 create-security-group --group-name "$PREFIX-nlb" --description "efl internal nlb" --vpc-id "$VPC_SHARED" \
  --tag-specifications "$(tagspec security-group "$PREFIX-nlb")" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$SG_NLB" \
  --ip-permissions "IpProtocol=tcp,FromPort=80,ToPort=80,PrefixListIds=[{PrefixListId=$PL_INTERNAL}]"
lab_save SG_NLB "$SG_NLB"

# SG는 생성할 때만 붙일 수 있음(나중에 추가 불가)
NLB_ARN=$(aws elbv2 create-load-balancer --name "$PREFIX-nlb" --type network --scheme internal \
  --subnets "$SUB_SHARED_A" "$SUB_SHARED_B" --security-groups "$SG_NLB" \
  --tags "Key=LabId,Value=$LAB_ID" --query 'LoadBalancers[0].LoadBalancerArn' --output text)
lab_save NLB_ARN "$NLB_ARN"

# 대상 그룹: TCP, 포트는 ALB 리스너 포트(80)와 같아야 함, 헬스 체크는 HTTP
TG_NLB=$(aws elbv2 create-target-group --name "$PREFIX-tg-alb" --target-type alb --protocol TCP --port 80 \
  --vpc-id "$VPC_SHARED" --health-check-protocol HTTP --health-check-path / \
  --tags "Key=LabId,Value=$LAB_ID" --query 'TargetGroups[0].TargetGroupArn' --output text)
lab_save TG_NLB "$TG_NLB"
aws elbv2 register-targets --target-group-arn "$TG_NLB" --targets "Id=$ALB_BLUE_ARN,Port=80"
aws elbv2 wait load-balancer-available --load-balancer-arns "$NLB_ARN"
aws elbv2 create-listener --load-balancer-arn "$NLB_ARN" --protocol TCP --port 80 \
  --default-actions "Type=forward,TargetGroupArn=$TG_NLB" >/dev/null
aws elbv2 wait target-in-service --target-group-arn "$TG_NLB" --targets "Id=$ALB_BLUE_ARN,Port=80"   # 1~3분

lab_save NLB_DNS "$(aws elbv2 describe-load-balancers --load-balancer-arns "$NLB_ARN" --query 'LoadBalancers[0].DNSName' --output text)"
probe "http://$NLB_DNS/" 10        # blue 10, resolved는 NLB 고정 IP 2개
```

NLB의 IP가 고정인지 확인합니다. 이 IP를 사내 방화벽·파트너 허용 목록에 등록하는 것이 이 구성을 쓰는 이유입니다.

<!-- lab: paid tier=cloud -->
```bash
aws ec2 describe-network-interfaces --filters "Name=description,Values=ELB net/$PREFIX-nlb/*" \
  --query 'NetworkInterfaces[].[AvailabilityZone,PrivateIpAddress]' --output text
aws elbv2 describe-target-health --target-group-arn "$TG_NLB" \
  --query 'TargetHealthDescriptions[].[Target.Id,TargetHealth.State]' --output text
```

### LAB 10-5. NodePort 대상과 비교 (선택, AWS 03 클러스터 필요)

EKS의 `type: NodePort` Service(포트 30080)를 NLB의 **instance 대상**으로 붙이는 방식입니다. 운영에서는 AWS Load Balancer Controller의 `TargetGroupBinding`이 노드 교체 때 대상을 자동으로 갱신합니다. 손으로 하면 이렇게 됩니다.

<!-- lab: paid tier=cloud -->
```bash
TG_NODE=$(aws elbv2 create-target-group --name "$PREFIX-tg-node" --target-type instance --protocol TCP --port 30080 \
  --vpc-id "$VPC_ID" --health-check-protocol TCP --tags "Key=LabId,Value=$LAB_ID" \
  --query 'TargetGroups[0].TargetGroupArn' --output text)
NODES=$(aws ec2 describe-instances --filters "Name=tag:eks:cluster-name,Values=$CLUSTER" "Name=instance-state-name,Values=running" \
  --query 'Reservations[].Instances[].InstanceId' --output text)
aws elbv2 register-targets --target-group-arn "$TG_NODE" --targets $(for i in $NODES; do printf 'Id=%s ' "$i"; done)
aws elbv2 describe-target-health --target-group-arn "$TG_NODE" --query 'TargetHealthDescriptions[].[Target.Id,TargetHealth.State]' --output text
aws elbv2 delete-target-group --target-group-arn "$TG_NODE"      # 확인 후 삭제
```

| 비교 | instance + NodePort | ip 대상 | alb 대상(이 LAB) |
| --- | --- | --- | --- |
| 등록 단위 | 노드 | 파드 IP | ALB 1개 |
| 노드 그룹 교체 | 새 노드 등록·옛 노드 해제 필요(컨트롤러가 자동) | 영향 적음 | 영향 없음 |
| 홉 | NLB → 노드 → kube-proxy → 파드 | NLB → 파드 | NLB → ALB → 대상 |
| 클라이언트 IP | 보존(기본) | 보존 설정 | ALB 접근 로그·`X-Forwarded-For`로 확인 |
| L7 라우팅 | 없음 | 없음 | ALB 규칙 |

## 6. GCP·Azure에서 같은 일

GCP 내부 ALB와 Azure Application Gateway는 **사설 IP를 고정으로 받으므로 NLB를 앞에 둘 필요가 없습니다.** 고정 IP를 예약해 로드 밸런서에 붙이는 부분만 보면 이렇습니다.

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: 내부 ALB용 프록시 전용 서브넷 + 고정 내부 IP 예약 → 전달 규칙에 지정
gcloud compute networks subnets create proxy-only --purpose REGIONAL_MANAGED_PROXY --role ACTIVE \
  --region asia-northeast3 --network shared --range 10.30.100.0/23
gcloud compute addresses create ilb-ip --region asia-northeast3 --subnet shared-a --addresses 10.30.0.50
gcloud compute forwarding-rules create ilb-fr --load-balancing-scheme INTERNAL_MANAGED --network shared \
  --subnet shared-a --address ilb-ip --ports 80 --region asia-northeast3 \
  --target-http-proxy ilb-proxy --target-http-proxy-region asia-northeast3
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: 내부 Load Balancer(L4)는 프런트엔드 사설 IP를 직접 지정
az network lb create -g efl-lab -n efl-ilb --sku Standard --vnet-name hub --subnet shared-a \
  --private-ip-address 10.40.0.50 --frontend-ip-name fe --backend-pool-name be
```

## 7. 정리

11~12를 이어서 하면 지우지 않습니다. 그만한다면 `bash managed-cloud/aws/labs/cleanup-scenarios.sh`. 수동으로 지울 때 순서: NLB 리스너·NLB → `alb` 대상 그룹(ALB 등록 해제) → ALB → Lambda 대상 그룹 → Lambda.

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| NLB SG는 생성할 때만 | 나중에 붙일 수 없음. SG 없는 NLB는 대상 쪽 SG에서 NLB 사설 IP·클라이언트 IP를 허용해야 함 |
| `alb` 대상 그룹 포트 | ALB 리스너 포트와 다르면 헬스 체크 실패 |
| ALB 하나는 NLB 2개까지 | 대상 그룹당 ALB 1개 |
| 등록된 ALB 삭제 불가 | 대상 그룹에서 먼저 해제 |
| 같은 VPC·같은 계정만 | 다른 VPC로 노출하려면 NLB 앞에 PrivateLink(엔드포인트 서비스) |
| VPC Lambda 삭제 | Hyperplane ENI가 정리되는 데 수십 분 → 서브넷·VPC 삭제가 그동안 실패 |

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| probe가 `ERROR timeout` | NLB·ALB SG의 PL internal, TGW 경로(09), shared VPC 라우팅의 PL spokes |
| `alb` 대상이 `unhealthy` | ALB 리스너 포트·헬스 체크 경로, ALB SG가 NLB IP(10.30.x) 허용 |
| ALB가 502 | Lambda 응답 형식(`statusCode`·`body`), `add-permission` 누락 |
| probe가 `ERROR gaierror` | VPC DNS 지원·Lambda 서브넷 |

## 10. 확인 문제

1. ALB만 쓰지 않고 NLB를 앞에 둔 이유 두 가지는?
2. ALB SG를 PL internal 대신 NLB SG만 허용하도록 바꾸면 어떤 경로가 막히나요? (11에서 클라이언트가 ALB에 직접 붙는 경우를 생각해 보세요)
3. 노드 그룹을 교체할 때 instance 대상 방식에서 생길 수 있는 장애는?
