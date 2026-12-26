# AWS 14. ECS Fargate — ECR 풀스루 캐시 · Secrets Manager · SSM · KMS · ALB · 오토스케일

[← AWS 13](13-cloudtrail-investigation.md) · [AWS 코스](../README.md) · [대응표: 컴퓨트](../../shared/service-map/03-compute-serverless.md#ecs) · [다음: AWS 15 Glue·Athena →](15-glue-athena.md)

Secrets Manager에서 비밀번호를 바꿨는데도 실행 중인 앱이 예전 값을 씁니다. 이 구성에서는 ECS가 **태스크를 시작할 때** 비밀번호와 설정을 컨테이너에 전달하기 때문입니다. Fargate에서 앱을 실행하고 재배포 전후의 값을 비교합니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| 클러스터 | ECS 서비스와 태스크를 묶어 관리하는 단위입니다. Fargate를 쓰면 실행할 서버는 AWS가 관리합니다. |
| 태스크 정의 | 컨테이너 설계도(이미지·CPU·메모리·환경 변수·비밀값·로그). 고칠 때마다 **새 리비전** |
| 태스크 | 컨테이너 1개 이상을 함께 실행하는 단위입니다. Fargate에서는 태스크마다 네트워크 인터페이스(ENI) 1개를 할당합니다. |
| 서비스 | "태스크 N개를 항상 유지"하는 관리자. ALB 대상 등록·롤링 배포 담당 |
| 실행 역할 | **ECS 에이전트**가 이미지 pull·비밀값 읽기·로그 쓰기에 쓰는 역할 |
| 태스크 역할 | **컨테이너 안의 앱**이 AWS API를 부를 때 쓰는 역할 |
| 풀스루 캐시 | public.ecr.aws나 Docker Hub에서 이미지를 처음 가져올 때 ECR에 복사해 두는 기능입니다. |
| 회로 차단기 | 새 리비전 태스크가 계속 실패하면 배포를 멈추고 이전 리비전으로 되돌림 |

## 2. 구조

**그림 14-1. 물리 구조: VPC 서브넷의 ALB와 Fargate 태스크**

```mermaid
flowchart LR
    U["내 PC (myip)"] --> ALB["ALB :80<br/>SG: myip만"]
    subgraph VPC["AWS 02의 VPC (public 서브넷 2개)"]
        ALB --> T1["태스크 web #1<br/>공인 IP(이미지 pull용)"]
        ALB --> T2["태스크 web #2"]
    end
    ECR["ECR 풀스루 캐시<br/>ecr-public/nginx/nginx"] -. 이미지 .-> T1
    SM["Secrets Manager<br/>(KMS 키로 암호화)"] -. DB_PASSWORD .-> T1
    SSM["SSM Parameter<br/>GREETING"] -. 환경 변수 .-> T1
    T1 --> CW["CloudWatch Logs<br/>/efl/ecs/web"]
    AAS["Application Auto Scaling<br/>CPU 50% 목표"] -. desiredCount .-> T2
```

**그림 14-2. 논리 구조: 클러스터·서비스·태스크 정의**

```mermaid
flowchart LR
    CL["클러스터"] -->|"가짐"| SVC["서비스 web<br/>desiredCount"]
    SVC -->|"리비전 지정"| TD["태스크 정의 web:N<br/>CPU · 메모리 · awsvpc"]
    TD -->|"가짐"| CD["컨테이너 정의<br/>이미지 · 포트 · 로그"]
    CD -->|"secrets 참조"| SEC["Secrets Manager · SSM 파라미터"]
    TD -->|"실행 역할 · 태스크 역할"| ROLE["IAM 역할 2개"]
    SVC -->|"등록"| TG["ALB 대상 그룹"]
    SVC -->|"실행"| TASK["태스크 (실행 중 사본)"]
    AS["Auto Scaling 대상 + 정책"] -.->|"desiredCount 조정"| SVC
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class AS ctrl
```

## 3. 동작 흐름

**그림 14-3. 동작 흐름: 태스크 시작부터 헬스 체크까지**

```mermaid
sequenceDiagram
    autonumber
    participant S as ECS 서비스
    participant A as ECS 에이전트(실행 역할)
    participant E as ECR
    participant K as Secrets Manager·SSM·KMS
    participant C as 컨테이너 web
    participant L as ALB
    S->>A: 태스크 시작 (리비전 N)
    A->>E: 이미지 pull. 캐시에 없으면 ECR이 public.ecr.aws에서 가져와 저장
    A->>K: GetSecretValue·GetParameters (KMS Decrypt)
    A->>C: 비밀값을 환경 변수로 넣고 시작
    C->>C: GREETING 로그 출력 → nginx 실행
    S->>L: 태스크 IP를 대상 그룹에 등록
    L->>C: 헬스 체크 GET / → 200
    Note over S,C: 비밀값을 바꿔도 이미 실행 중인 태스크는 옛 값.<br/>force-new-deployment로 새 태스크를 띄워야 반영
```

## 4. 실습 비용

| 리소스 | 요금(us-east-1) | 공식 요금 |
| --- | --- | --- |
| Fargate 태스크 2개 (0.25 vCPU·0.5GB) | vCPU **$0.04048/시간** + GB **$0.004445/시간** → 태스크당 약 $0.0123/시간 | [Fargate 요금](https://aws.amazon.com/fargate/pricing/) |
| ALB | **$0.0225/시간** + LCU | [ELB 요금](https://aws.amazon.com/elasticloadbalancing/pricing/) |
| 공인 IPv4 (태스크 2 + ALB 2) | 개당 $0.005/시간 | [VPC 요금](https://aws.amazon.com/vpc/pricing/) |
| KMS 키 | 월 $1(시간 비례) + 요청 1만 건당 $0.03 | [KMS 요금](https://aws.amazon.com/kms/pricing/) |
| Secrets Manager 비밀 1개 | 월 $0.40(시간 비례) | [Secrets Manager 요금](https://aws.amazon.com/secrets-manager/pricing/) |
| ECR 저장 | GB-월 $0.10 (nginx 이미지 약 70MB) | [ECR 요금](https://aws.amazon.com/ecr/pricing/) |
| SSM 표준 파라미터·CloudWatch Logs | 무료 / 실습량은 1센트 미만 | |

1시간이면 약 **$0.07**입니다. 오토스케일 실습에서 태스크가 4개로 늘면 그동안 태스크 비용이 두 배가 됩니다. NAT 게이트웨이는 쓰지 않습니다(태스크에 공인 IP를 줘서 ECR에 직접 접근).

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　태스크 정의와 네트워크 설정 → 실행 중인 작업과 중지 사유

1. **Skydive에 요청** “이 실습에서 ‘태스크 정의와 네트워크 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 14-1. ECR 풀스루 캐시’입니다.
3. **결과 확인** **실행 중인 작업과 중지 사유**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 사설 서브넷으로 옮길 때 NAT 대신 VPC 엔드포인트를 쓰면 필요한 엔드포인트 목록과 월 비용은?

실행기 계획 · 기본 제외 11 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

AWS 02(VPC)를 먼저 해서 `VPC_ID`·`PUB_A`·`PUB_B`가 저장돼 있어야 합니다.

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
echo "VPC=$VPC_ID public=$PUB_A,$PUB_B"
aws iam create-service-linked-role --aws-service-name ecs.amazonaws.com 2>/dev/null || true   # 계정에서 처음이면
```

### LAB 14-1. ECR 풀스루 캐시

public.ecr.aws 이미지는 인증 없이 캐시할 수 있습니다. Docker Hub를 캐시하려면 Secrets Manager에 Docker Hub 자격 증명(`ecr-pullthroughcache/` 접두사)이 필요합니다.

<!-- lab: paid tier=cloud -->
```bash
aws ecr create-pull-through-cache-rule --ecr-repository-prefix "$PREFIX-pub" \
  --upstream-registry-url public.ecr.aws
lab_save IMAGE "$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$PREFIX-pub/nginx/nginx:1.29.8"
aws ecr describe-pull-through-cache-rules --query 'pullThroughCacheRules[].[ecrRepositoryPrefix,upstreamRegistryUrl]' --output table
```

리포지토리는 **첫 pull 때** 자동으로 생깁니다. 그래서 실행 역할에 `ecr:CreateRepository`·`ecr:BatchImportUpstreamImage` 권한이 필요합니다(14-3).

<a id="lab-14-2"></a>

### LAB 14-2. KMS 키 · Secrets Manager · SSM Parameter

<!-- lab: paid tier=cloud -->
```bash
KMS_KEY=$(aws kms create-key --description "$PREFIX ecs secrets" \
  --tags "TagKey=LabId,TagValue=$LAB_ID" --query KeyMetadata.KeyId --output text)
aws kms create-alias --alias-name "alias/$PREFIX-app" --target-key-id "$KMS_KEY"
lab_save KMS_KEY "$KMS_KEY"
lab_save KMS_ARN "arn:aws:kms:$AWS_REGION:$ACCOUNT_ID:key/$KMS_KEY"

lab_save SECRET_ARN "$(aws secretsmanager create-secret --name "$PREFIX/db-password" \
  --kms-key-id "$KMS_KEY" --secret-string "first-$(od -An -N6 -tx1 /dev/urandom | tr -d ' \n')" \
  --tags "Key=LabId,Value=$LAB_ID" --query ARN --output text)"

aws ssm put-parameter --name "/$PREFIX/greeting" --type SecureString --key-id "$KMS_KEY" \
  --value "hello-v1" --tags "Key=LabId,Value=$LAB_ID"
lab_save PARAM_ARN "arn:aws:ssm:$AWS_REGION:$ACCOUNT_ID:parameter/$PREFIX/greeting"
```

SSM `String`은 무료·평문, `SecureString`은 KMS로 암호화됩니다. Secrets Manager는 유료지만 **자동 교체(rotation)**·교차 계정 공유·버전 단계(AWSCURRENT/AWSPREVIOUS)가 있습니다.

### LAB 14-3. 실행 역할 (이미지·비밀값·로그)

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/ecs-trust.json" <<'EOF'
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Principal": { "Service": "ecs-tasks.amazonaws.com" }, "Action": "sts:AssumeRole" }] }
EOF
lab_save EXEC_ROLE_ARN "$(aws iam create-role --role-name "$PREFIX-ecs-exec" \
  --assume-role-policy-document "file://$LAB_DIR/ecs-trust.json" --tags "Key=LabId,Value=$LAB_ID" \
  --query Role.Arn --output text)"
aws iam attach-role-policy --role-name "$PREFIX-ecs-exec" \
  --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy

cat > "$LAB_DIR/ecs-exec-extra.json" <<EOF
{ "Version": "2012-10-17", "Statement": [
  { "Effect": "Allow", "Action": "secretsmanager:GetSecretValue", "Resource": "$SECRET_ARN" },
  { "Effect": "Allow", "Action": "ssm:GetParameters", "Resource": "$PARAM_ARN" },
  { "Effect": "Allow", "Action": "kms:Decrypt", "Resource": "$KMS_ARN" },
  { "Effect": "Allow", "Action": ["ecr:CreateRepository", "ecr:BatchImportUpstreamImage"],
    "Resource": "arn:aws:ecr:$AWS_REGION:$ACCOUNT_ID:repository/$PREFIX-pub/*" } ] }
EOF
aws iam put-role-policy --role-name "$PREFIX-ecs-exec" --policy-name secrets-and-cache \
  --policy-document "file://$LAB_DIR/ecs-exec-extra.json"
```

앱이 S3·DynamoDB 등을 직접 부른다면 **태스크 역할**(`taskRoleArn`)을 따로 만듭니다. 실행 역할에 앱 권한을 섞지 않습니다.

### LAB 14-4. 클러스터 · 로그 그룹 · 태스크 정의

<!-- lab: paid tier=cloud -->
```bash
aws ecs create-cluster --cluster-name "$PREFIX" --settings name=containerInsights,value=disabled \
  --tags "key=LabId,value=$LAB_ID" >/dev/null
aws logs create-log-group --log-group-name "/efl/ecs/$PREFIX-web" --tags "LabId=$LAB_ID"
aws logs put-retention-policy --log-group-name "/efl/ecs/$PREFIX-web" --retention-in-days 1

python3 - > "$LAB_DIR/taskdef.json" <<'EOF'
import json, os
e = os.environ
print(json.dumps({
  "family": f"{e['PREFIX']}-web",
  "requiresCompatibilities": ["FARGATE"], "networkMode": "awsvpc",
  "cpu": "256", "memory": "512",
  "runtimePlatform": {"cpuArchitecture": "X86_64", "operatingSystemFamily": "LINUX"},
  "executionRoleArn": e["EXEC_ROLE_ARN"],
  "containerDefinitions": [{
    "name": "web", "image": e["IMAGE"], "essential": True,
    "portMappings": [{"containerPort": 80, "protocol": "tcp"}],
    "secrets": [
      {"name": "DB_PASSWORD", "valueFrom": e["SECRET_ARN"]},
      {"name": "GREETING", "valueFrom": e["PARAM_ARN"]}],
    "entryPoint": ["sh", "-c"],
    "command": ["echo \"greeting=$GREETING password_prefix=$(echo $DB_PASSWORD | cut -c1-6)\"; exec nginx -g 'daemon off;'"],
    "logConfiguration": {"logDriver": "awslogs", "options": {
      "awslogs-group": f"/efl/ecs/{e['PREFIX']}-web", "awslogs-region": e["AWS_REGION"],
      "awslogs-stream-prefix": "web"}}}]}, indent=1))
EOF
lab_save TASKDEF_ARN "$(aws ecs register-task-definition --cli-input-json "file://$LAB_DIR/taskdef.json" \
  --query taskDefinition.taskDefinitionArn --output text)"
echo "$TASKDEF_ARN"
```

실습에서는 비밀값 앞 6글자만 로그에 찍어 "주입됐다"는 것만 확인합니다. 실제 서비스에서는 비밀값을 로그에 남기지 않습니다.

### LAB 14-5. ALB와 서비스

<!-- lab: paid tier=cloud -->
```bash
SG_WEB_ALB=$(aws ec2 create-security-group --group-name "$PREFIX-web-alb" --description "web alb" --vpc-id "$VPC_ID" \
  --tag-specifications "$(tagspec security-group "$PREFIX-web-alb")" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$SG_WEB_ALB" --protocol tcp --port 80 --cidr "$(myip)/32"
SG_TASK=$(aws ec2 create-security-group --group-name "$PREFIX-web-task" --description "web task" --vpc-id "$VPC_ID" \
  --tag-specifications "$(tagspec security-group "$PREFIX-web-task")" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$SG_TASK" --protocol tcp --port 80 --source-group "$SG_WEB_ALB"
lab_save SG_WEB_ALB "$SG_WEB_ALB"; lab_save SG_TASK "$SG_TASK"

WEB_ALB=$(aws elbv2 create-load-balancer --name "$PREFIX-web" --type application --scheme internet-facing \
  --subnets "$PUB_A" "$PUB_B" --security-groups "$SG_WEB_ALB" --tags "Key=LabId,Value=$LAB_ID" \
  --query 'LoadBalancers[0].LoadBalancerArn' --output text)
WEB_TG=$(aws elbv2 create-target-group --name "$PREFIX-web" --target-type ip --protocol HTTP --port 80 \
  --vpc-id "$VPC_ID" --health-check-path / --health-check-interval-seconds 10 --healthy-threshold-count 2 \
  --tags "Key=LabId,Value=$LAB_ID" --query 'TargetGroups[0].TargetGroupArn' --output text)
aws elbv2 modify-target-group-attributes --target-group-arn "$WEB_TG" \
  --attributes Key=deregistration_delay.timeout_seconds,Value=10
aws elbv2 wait load-balancer-available --load-balancer-arns "$WEB_ALB"
aws elbv2 create-listener --load-balancer-arn "$WEB_ALB" --protocol HTTP --port 80 \
  --default-actions "Type=forward,TargetGroupArn=$WEB_TG" >/dev/null
lab_save WEB_ALB "$WEB_ALB"; lab_save WEB_TG "$WEB_TG"
lab_save WEB_DNS "$(aws elbv2 describe-load-balancers --load-balancer-arns "$WEB_ALB" --query 'LoadBalancers[0].DNSName' --output text)"

aws ecs create-service --cluster "$PREFIX" --service-name web --task-definition "$TASKDEF_ARN" \
  --desired-count 2 --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[$PUB_A,$PUB_B],securityGroups=[$SG_TASK],assignPublicIp=ENABLED}" \
  --load-balancers "targetGroupArn=$WEB_TG,containerName=web,containerPort=80" \
  --deployment-configuration "deploymentCircuitBreaker={enable=true,rollback=true},maximumPercent=200,minimumHealthyPercent=100" \
  --health-check-grace-period-seconds 30 --tags "key=LabId,value=$LAB_ID" >/dev/null
aws ecs wait services-stable --cluster "$PREFIX" --services web     # 2~4분
curl -s -o /dev/null -w "HTTP %{http_code}\n" "http://$WEB_DNS/"
logtail "/efl/ecs/$PREFIX-web" 10 | grep greeting
aws ecr describe-repositories --query "repositories[?starts_with(repositoryName,'$PREFIX-pub')].repositoryName" --output text
```

기대 결과: `HTTP 200`, 로그에 `greeting=hello-v1 password_prefix=first-` 두 줄(태스크 2개), 그리고 캐시가 만든 리포지토리 `…-pub/nginx/nginx`.

### LAB 14-6. 비밀값 교체와 재배포

<!-- lab: paid tier=cloud -->
```bash
aws ssm put-parameter --name "/$PREFIX/greeting" --type SecureString --key-id "$KMS_KEY" --value "hello-v2" --overwrite
aws secretsmanager put-secret-value --secret-id "$SECRET_ARN" --secret-string "second-$(od -An -N6 -tx1 /dev/urandom | tr -d ' \n')"
sleep 30
logtail "/efl/ecs/$PREFIX-web" 2 | grep greeting || echo "새 로그 없음 = 기존 태스크는 옛 값 그대로"

aws ecs update-service --cluster "$PREFIX" --service web --force-new-deployment >/dev/null
aws ecs wait services-stable --cluster "$PREFIX" --services web
logtail "/efl/ecs/$PREFIX-web" 5 | grep greeting     # hello-v2, second-
aws ecs describe-services --cluster "$PREFIX" --services web \
  --query 'services[0].deployments[].[status,rolloutState,runningCount,taskDefinition]' --output table
```

`secrets`의 `valueFrom`에 버전을 적지 않으면 태스크 **시작 시점의 최신 값**을 읽습니다. 리비전은 그대로인데 값이 바뀌었으니 "같은 리비전 재배포"(`--force-new-deployment`)로 충분합니다.

### LAB 14-7. 회로 차단기 (일부러 실패하는 리비전)

<!-- lab: paid tier=cloud -->
```bash
sed 's#"image": "[^"]*"#"image": "'"$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$PREFIX-pub/nginx/nginx:no-such-tag"'"#' \
  "$LAB_DIR/taskdef.json" > "$LAB_DIR/taskdef-bad.json"
BAD_TD=$(aws ecs register-task-definition --cli-input-json "file://$LAB_DIR/taskdef-bad.json" \
  --query taskDefinition.taskDefinitionArn --output text)
aws ecs update-service --cluster "$PREFIX" --service web --task-definition "$BAD_TD" >/dev/null
for i in $(seq 1 "$([ -n "${CHECK_LOG:-}" ] && echo 1 || echo 40)"); do
  aws ecs describe-services --cluster "$PREFIX" --services web \
    --query 'services[0].deployments[].[status,rolloutState,taskDefinition]' --output text; echo ---
  sleep 15
done
aws ecs describe-services --cluster "$PREFIX" --services web --query 'services[0].events[:5].message' --output text
curl -s -o /dev/null -w "롤백 중에도 HTTP %{http_code}\n" "http://$WEB_DNS/"
```

`CannotPullContainerError`가 반복되면 `rolloutState`가 `FAILED`가 되고 이전 리비전으로 `PRIMARY`가 돌아옵니다(약 5~10분). `minimumHealthyPercent=100`이라 그동안 기존 태스크 2개가 계속 응답합니다.

### LAB 14-8. CPU 목표 추적 오토스케일

<!-- lab: paid tier=cloud -->
```bash
aws application-autoscaling register-scalable-target --service-namespace ecs \
  --resource-id "service/$PREFIX/web" --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 1 --max-capacity 4
cat > "$LAB_DIR/tt.json" <<'EOF'
{ "TargetValue": 50.0,
  "PredefinedMetricSpecification": { "PredefinedMetricType": "ECSServiceAverageCPUUtilization" },
  "ScaleOutCooldown": 60, "ScaleInCooldown": 120 }
EOF
aws application-autoscaling put-scaling-policy --service-namespace ecs \
  --resource-id "service/$PREFIX/web" --scalable-dimension ecs:service:DesiredCount \
  --policy-name cpu50 --policy-type TargetTrackingScaling \
  --target-tracking-scaling-policy-configuration "file://$LAB_DIR/tt.json" --query 'Alarms[].AlarmName' --output text

# 부하: 내 PC에서 1~2분 요청 (nginx 정적 페이지라 CPU가 많이 오르지는 않음. 오르지 않으면 목표를 10으로 낮춰 보세요)
for i in $(seq 1 3000); do curl -s -o /dev/null "http://$WEB_DNS/" & [ $((i % 50)) -eq 0 ] && wait; done; wait
aws application-autoscaling describe-scaling-activities --service-namespace ecs \
  --resource-id "service/$PREFIX/web" --query 'ScalingActivities[:5].[StatusCode,Description]' --output table
```

목표 추적 정책은 CloudWatch 알람 두 개(확장·축소)를 **자동으로** 만들고, 지우면 같이 지워집니다. 알람을 직접 고치지 마세요.

## 6. GCP·Azure에서 같은 일

| 할 일 | GCP (Cloud Run) | Azure (Container Apps) |
| --- | --- | --- |
| 외부 레지스트리 캐시 | Artifact Registry **원격 저장소** | ACR **캐시 규칙**(artifact cache) |
| 비밀값 주입 | Secret Manager → `--set-secrets` (버전 `latest` 또는 고정) | Key Vault 참조 비밀 → `secretref:` |
| 설정값 | 환경 변수 또는 Secret Manager | 환경 변수, App Configuration |
| 부하 분산 | 서비스 URL 기본 제공(외부 LB는 선택) | ingress 기본 제공 |
| 오토스케일 | 동시 요청 수 기준, 0까지 축소 | KEDA 규칙(HTTP·큐 등), 0까지 축소 |
| 실패 배포 되돌림 | 리비전별 트래픽 비율로 이전 리비전 100% | 리비전 모드 multiple + 트래픽 가중치 |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: 원격 저장소 + Secret Manager + Cloud Run
gcloud artifacts repositories create dockerhub-cache --repository-format docker --mode remote-repository \
  --remote-docker-repo DOCKER-HUB --location asia-northeast3
printf 'first-pass' | gcloud secrets create db-password --data-file=-
gcloud run deploy web --image asia-northeast3-docker.pkg.dev/PROJECT_ID/dockerhub-cache/library/nginx:1.29.8 \
  --region asia-northeast3 --port 80 --cpu 1 --memory 512Mi --min-instances 0 --max-instances 4 \
  --set-secrets DB_PASSWORD=db-password:latest --set-env-vars GREETING=hello-v1 --allow-unauthenticated
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: Key Vault 비밀을 Container Apps 비밀로 참조 (관리 ID에 Key Vault Secrets User 역할 필요)
az containerapp create -g efl-lab -n web --environment efl-env --image mcr.microsoft.com/azuredocs/containerapps-helloworld@sha256:e9b3e7c34664c7cffd7144864b0e4eec369bfde80068f9095dc63b37058bec48 \
  --target-port 80 --ingress external --cpu 0.25 --memory 0.5Gi --min-replicas 0 --max-replicas 4 \
  --system-assigned \
  --secrets "db-password=keyvaultref:https://efl-kv.vault.azure.net/secrets/db-password,identityref:system" \
  --env-vars DB_PASSWORD=secretref:db-password GREETING=hello-v1
```

## 7. 정리

18(CodePipeline)에서 이 서비스를 배포 대상으로 씁니다. 이어서 하지 않으면 `bash managed-cloud/aws/labs/cleanup-services.sh`. 수동 순서: 오토스케일 대상 해제 → 서비스 desired 0·삭제 → 클러스터 → ALB·대상 그룹 → SG → 태스크 정의 등록 해제 → ECR 리포지토리·캐시 규칙 → 비밀(`--force-delete-without-recovery`)·파라미터 → KMS 키 삭제 예약(최소 7일) → 실행 역할·로그 그룹.

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 비밀값은 시작 때 한 번 | 값을 바꿔도 실행 중 태스크엔 반영 안 됨 → 재배포 필요. 앱이 SDK로 직접 읽으면 실시간이지만 태스크 역할 권한 필요 |
| 실행 역할 vs 태스크 역할 | 이미지·비밀·로그 = 실행 역할, 앱 API 호출 = 태스크 역할. 섞으면 권한 과다 |
| 사설 서브넷 태스크 | 공인 IP 없으면 NAT 또는 VPC 엔드포인트(ecr.api·ecr.dkr·s3 게이트웨이·logs·secretsmanager·ssm·kms) 필요 |
| 풀스루 캐시 첫 pull | 리포지토리 생성 권한 없으면 `CannotPullContainerError`. 캐시 규칙 접두사와 이미지 경로가 정확히 맞아야 함 |
| Fargate CPU·메모리 조합 | 0.25 vCPU는 0.5/1/2GB만. 잘못된 조합은 등록 실패 |
| 태스크 정의 리비전 | 지우려면 `deregister` 후 `delete-task-definitions`(INACTIVE만) |
| 공인 IPv4 과금 | 태스크마다 공인 IP $0.005/시간. 태스크가 많으면 NAT·엔드포인트가 더 쌀 수 있음 |
| KMS 키 삭제 | 즉시 삭제 불가(7~30일 대기). 대기 중 키를 쓰는 비밀은 복호화 실패 |

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| `ResourceInitializationError: unable to pull secrets` | 실행 역할의 `secretsmanager:GetSecretValue`·`ssm:GetParameters`·`kms:Decrypt`, 태스크가 Secrets Manager 엔드포인트에 닿는지 |
| `CannotPullContainerError` | 이미지 URI·태그, 풀스루 권한, 공인 IP 또는 NAT·엔드포인트 |
| 대상 `unhealthy`, 태스크가 계속 교체됨 | 태스크 SG가 ALB SG 허용, 헬스 체크 경로, `health-check-grace-period` |
| `services-stable` 시간 초과 | `describe-services`의 `events`, 중지된 태스크의 `stoppedReason` (`aws ecs describe-tasks`) |
| 오토스케일이 안 됨 | `describe-scaling-activities`, 자동 생성된 알람 상태, min/max |

## 10. 확인 문제

1. 비밀값 교체를 무중단으로 반영하려면 어떤 배포 설정이 필요한가요? (`minimumHealthyPercent`와 헬스 체크를 생각해 보세요)
2. 사설 서브넷으로 옮길 때 NAT 대신 VPC 엔드포인트를 쓰면 필요한 엔드포인트 목록과 월 비용은?
3. 실행 역할에 `secretsmanager:GetSecretValue`를 `*`로 주면 어떤 위험이 있나요?
