# AWS 18. CodeBuild · CodePipeline · ECS 배포 — 소스 → 이미지 → 롤링 배포, 블루/그린 비교

[← AWS 17](17-cloudformation-stacksets.md) · [AWS 코스](../README.md) · [대응표: CI/CD·운영 도구](../../shared/service-map/09-delivery-operations.md#cicd) · [다음: AWS 19 이벤트·메시징 →](19-events-messaging.md)

새 버전의 빌드가 실패해도 14강의 `web` 서비스는 기존 이미지로 계속 실행돼야 합니다. S3에 소스를 올리면 CodePipeline이 빌드와 배포를 차례로 진행합니다. 성공한 빌드와 실패한 빌드를 비교해 어느 단계에서 배포가 멈추는지 확인합니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| 파이프라인 | 소스를 받고(Source), 실행할 이미지를 만들고(Build), 서비스에 배포하는(Deploy) 과정을 자동으로 진행합니다. |
| 액션 | S3에서 소스 받기, CodeBuild 실행, ECS 배포처럼 한 단계 안에서 수행하는 개별 작업입니다. |
| 아티팩트 | 단계 사이에 넘기는 zip. 파이프라인 전용 S3 버킷에 저장 |
| buildspec | CodeBuild가 실행할 명령 목록(YAML) |
| 특권 모드 | CodeBuild 컨테이너 안에서 `docker build`를 하려면 켜야 하는 옵션 |
| imagedefinitions.json | "컨테이너 이름 → 새 이미지 URI" 목록. ECS 배포 액션이 읽음 |
| V2 파이프라인 | 액션 실행 분 단위 과금, 트리거 필터·변수·실행 모드(QUEUED 등) 지원 |
| 블루/그린 | 새 버전의 태스크를 따로 실행한 뒤 요청을 한 번에 또는 단계적으로 새 버전으로 전환합니다. |

## 2. 구조

**그림 18-1. 논리 구조: 파이프라인 단계와 산출물**

```mermaid
flowchart LR
    DEV["나: source.zip 업로드"] --> S3["S3 (버전 관리)<br/>source/source.zip"]
    subgraph CP["CodePipeline V2"]
        SRC["Source<br/>S3"] --> BLD["Build<br/>CodeBuild"] --> DEP["Deploy<br/>Amazon ECS"]
    end
    S3 --> SRC
    BLD -- "docker build·push" --> ECR["ECR $PREFIX-web:커밋 해시"]
    BLD -- "imagedefinitions.json" --> DEP
    DEP -- "새 태스크 정의 리비전<br/>롤링 배포" --> SVC["ECS 서비스 web (AWS 14)"]
    ECR -. pull .-> SVC
```

**그림 18-2. 물리 구조: 각 단계가 실행되는 곳**

```mermaid
flowchart TB
    DEV["작업 PC<br/>aws s3 cp"]
    subgraph REG["리전 us-east-1"]
        SRCB[("S3 소스 버킷<br/>버전 관리")]
        ARTB[("S3 아티팩트 버킷<br/>단계 사이 전달")]
        PIPE["CodePipeline<br/>오케스트레이션만"]
        BUILD["CodeBuild 빌드 컨테이너<br/>AWS 관리, 작업마다 새로"]
        ECR[("ECR 리포지토리")]
        subgraph VPC["AWS 02의 VPC"]
            TASKS["ECS Fargate 태스크<br/>public 서브넷 2개"]
        end
    end
    DEV -->|"업로드"| SRCB
    PIPE -.->|"변경 감지 (EventBridge)"| SRCB
    PIPE -->|"단계 실행"| BUILD
    BUILD -->|"소스 받기 · 결과 올리기"| ARTB
    BUILD -->|"docker push"| ECR
    PIPE -->|"새 리비전 배포"| TASKS
    TASKS -->|"이미지 pull"| ECR
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class PIPE ctrl
    class BUILD,TASKS proc
    class SRCB,ARTB,ECR store
    class DEV ext
```

## 3. 동작 흐름

**그림 18-3a. 동작 흐름: 소스에서 배포할 이미지 만들기**

```mermaid
sequenceDiagram
    autonumber
    participant P as CodePipeline
    participant B as CodeBuild
    participant E as ECR
    P->>P: Source: S3 객체 버전 → 아티팩트
    P->>B: Build 시작 (소스 아티팩트)
    B->>E: 로그인 → 베이스 이미지 pull(풀스루 캐시) → build → push :TAG
    B-->>P: imagedefinitions.json [{"name":"web","imageUri":"…:TAG"}]
```

빌드 결과에 적힌 새 이미지로 태스크를 교체합니다.

**그림 18-3b. 동작 흐름: 새 태스크로 교체하고 안정화 확인**

```mermaid
sequenceDiagram
    autonumber
    participant P as CodePipeline
    participant D as ECS 배포 액션
    participant S as ECS 서비스
    P->>D: Deploy
    D->>S: 현재 태스크 정의 복사 + web 이미지만 교체 → 새 리비전 → update-service
    S->>S: 새 태스크 기동 → ALB 헬스 체크 통과 → 옛 태스크 종료
    D-->>P: 서비스 안정화되면 Succeeded (회로 차단기 롤백이면 Failed)
```

## 4. 실습 비용

| 리소스 | 요금(us-east-1) | 공식 요금 |
| --- | --- | --- |
| CodePipeline V2 | 액션 실행 **분당 $0.002**, 월 100분 무료 | [CodePipeline 요금](https://aws.amazon.com/codepipeline/pricing/) |
| CodeBuild general1.small | **분당 $0.005**, 월 100분 무료 | [CodeBuild 요금](https://aws.amazon.com/codebuild/pricing/) |
| ECR 저장 | GB-월 $0.10 | [ECR 요금](https://aws.amazon.com/ecr/pricing/) |
| S3 아티팩트 | 수 MB → 0원에 가까움 | [S3 요금](https://aws.amazon.com/s3/pricing/) |
| 14의 ECS 서비스·ALB | 시간당 약 $0.07 (계속) | AWS 14 비용 표 |

파이프라인 3번 실행(빌드 약 2분, 배포 약 3분)이면 무료 한도 안이거나 **$0.05 미만**입니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　소스 변경과 빌드 단계 → 산출물과 배포된 버전

1. **Skydive에 요청** “이 실습에서 ‘소스 변경과 빌드 단계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 18-1. ECR 리포지토리 · 아티팩트 버킷 · 소스’입니다.
3. **결과 확인** **산출물과 배포된 버전**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 운영 계정이 따로 있을 때 빌드 계정의 ECR 이미지를 운영 계정 ECS가 pull하려면 무엇이 필요한가요?

실행기 계획 · 기본 제외 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

AWS 14를 먼저 해서 `web` 서비스가 떠 있어야 합니다.

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
echo "cluster=$PREFIX service=web alb=$WEB_DNS base=$IMAGE"
lab_save CICD_BUCKET "$PREFIX-cicd-$ACCOUNT_ID"
```

### LAB 18-1. ECR 리포지토리 · 아티팩트 버킷 · 소스

<!-- lab: paid tier=cloud -->
```bash
lab_save REPO_URI "$(aws ecr create-repository --repository-name "$PREFIX-web" \
  --image-scanning-configuration scanOnPush=true --image-tag-mutability IMMUTABLE \
  --tags "Key=LabId,Value=$LAB_ID" --query repository.repositoryUri --output text)"
cat > "$LAB_DIR/ecr-lifecycle.json" <<'EOF'
{ "rules": [{ "rulePriority": 1, "description": "keep last 5",
  "selection": { "tagStatus": "any", "countType": "imageCountMoreThan", "countNumber": 5 },
  "action": { "type": "expire" } }] }
EOF
aws ecr put-lifecycle-policy --repository-name "$PREFIX-web" --lifecycle-policy-text "file://$LAB_DIR/ecr-lifecycle.json"

aws s3 mb "s3://$CICD_BUCKET"
aws s3api put-bucket-versioning --bucket "$CICD_BUCKET" --versioning-configuration Status=Enabled
aws s3api put-bucket-tagging --bucket "$CICD_BUCKET" --tagging "TagSet=[{Key=LabId,Value=$LAB_ID}]"

mkdir -p "$LAB_DIR/src"
cat > "$LAB_DIR/src/Dockerfile" <<EOF
FROM $IMAGE
COPY index.html /usr/share/nginx/html/index.html
EOF
echo "<h1>v1 from pipeline</h1>" > "$LAB_DIR/src/index.html"
cat > "$LAB_DIR/src/buildspec.yml" <<'EOF'
version: 0.2
phases:
  pre_build:
    commands:
      - REGISTRY=${REPO_URI%%/*}
      - aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY"
      - TAG=$(echo "$CODEBUILD_RESOLVED_SOURCE_VERSION" | cut -c1-12)
      - TAG=${TAG:-$(date +%s)}
  build:
    commands:
      - docker build -t "$REPO_URI:$TAG" .
      - docker push "$REPO_URI:$TAG"
  post_build:
    commands:
      - printf '[{"name":"web","imageUri":"%s"}]' "$REPO_URI:$TAG" > imagedefinitions.json
      - cat imagedefinitions.json
artifacts:
  files: [imagedefinitions.json]
EOF
upload_src() { (cd "$LAB_DIR/src" && python3 -c "import zipfile,os;z=zipfile.ZipFile('../source.zip','w');[z.write(f) for f in os.listdir('.')]"); \
  aws s3 cp "$LAB_DIR/source.zip" "s3://$CICD_BUCKET/source/source.zip" --query VersionId --output text; }
upload_src
```

S3 소스의 `CODEBUILD_RESOLVED_SOURCE_VERSION`은 객체 버전 ID입니다. CodeConnections(GitHub·GitLab)를 소스로 쓰면 커밋 해시가 들어와 태그로 쓰기 좋습니다. 태그 변경 불가(IMMUTABLE) 설정으로 같은 태그를 덮어쓰는 사고를 막습니다.

### LAB 18-2. CodeBuild 역할과 프로젝트

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/cb-trust.json" <<'EOF'
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Principal": { "Service": "codebuild.amazonaws.com" }, "Action": "sts:AssumeRole" }] }
EOF
lab_save CB_ROLE_ARN "$(aws iam create-role --role-name "$PREFIX-codebuild" \
  --assume-role-policy-document "file://$LAB_DIR/cb-trust.json" --tags "Key=LabId,Value=$LAB_ID" --query Role.Arn --output text)"
cat > "$LAB_DIR/cb-policy.json" <<EOF
{ "Version": "2012-10-17", "Statement": [
  { "Effect": "Allow", "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
    "Resource": "arn:aws:logs:$AWS_REGION:$ACCOUNT_ID:log-group:/aws/codebuild/$PREFIX-*" },
  { "Effect": "Allow", "Action": ["s3:GetObject", "s3:GetObjectVersion", "s3:PutObject"], "Resource": "arn:aws:s3:::$CICD_BUCKET/*" },
  { "Effect": "Allow", "Action": "ecr:GetAuthorizationToken", "Resource": "*" },
  { "Effect": "Allow", "Action": ["ecr:BatchCheckLayerAvailability", "ecr:GetDownloadUrlForLayer", "ecr:BatchGetImage",
      "ecr:InitiateLayerUpload", "ecr:UploadLayerPart", "ecr:CompleteLayerUpload", "ecr:PutImage"],
    "Resource": "arn:aws:ecr:$AWS_REGION:$ACCOUNT_ID:repository/$PREFIX-web" },
  { "Effect": "Allow", "Action": ["ecr:BatchCheckLayerAvailability", "ecr:GetDownloadUrlForLayer", "ecr:BatchGetImage", "ecr:BatchImportUpstreamImage"],
    "Resource": "arn:aws:ecr:$AWS_REGION:$ACCOUNT_ID:repository/$PREFIX-pub/*" } ] }
EOF
aws iam put-role-policy --role-name "$PREFIX-codebuild" --policy-name build --policy-document "file://$LAB_DIR/cb-policy.json"
sleep 10

aws codebuild create-project --name "$PREFIX-web" --service-role "$CB_ROLE_ARN" \
  --source type=CODEPIPELINE,buildspec=buildspec.yml --artifacts type=CODEPIPELINE \
  --environment "type=LINUX_CONTAINER,image=aws/codebuild/amazonlinux-x86_64-standard:5.0,computeType=BUILD_GENERAL1_SMALL,privilegedMode=true,environmentVariables=[{name=REPO_URI,value=$REPO_URI}]" \
  --logs-config "cloudWatchLogs={status=ENABLED,groupName=/aws/codebuild/$PREFIX-web}" \
  --timeout-in-minutes 15 --tags "key=LabId,value=$LAB_ID" --query project.arn --output text
```

### LAB 18-3. 파이프라인 역할과 V2 파이프라인

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/cp-trust.json" <<'EOF'
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Principal": { "Service": "codepipeline.amazonaws.com" }, "Action": "sts:AssumeRole" }] }
EOF
lab_save CP_ROLE_ARN "$(aws iam create-role --role-name "$PREFIX-codepipeline" \
  --assume-role-policy-document "file://$LAB_DIR/cp-trust.json" --tags "Key=LabId,Value=$LAB_ID" --query Role.Arn --output text)"
cat > "$LAB_DIR/cp-policy.json" <<EOF
{ "Version": "2012-10-17", "Statement": [
  { "Effect": "Allow", "Action": ["s3:GetObject", "s3:GetObjectVersion", "s3:GetBucketVersioning", "s3:PutObject", "s3:ListBucket"],
    "Resource": ["arn:aws:s3:::$CICD_BUCKET", "arn:aws:s3:::$CICD_BUCKET/*"] },
  { "Effect": "Allow", "Action": ["codebuild:StartBuild", "codebuild:BatchGetBuilds"],
    "Resource": "arn:aws:codebuild:$AWS_REGION:$ACCOUNT_ID:project/$PREFIX-web" },
  { "Effect": "Allow", "Action": ["ecs:DescribeServices", "ecs:DescribeTaskDefinition", "ecs:DescribeTasks", "ecs:ListTasks",
      "ecs:RegisterTaskDefinition", "ecs:TagResource", "ecs:UpdateService"], "Resource": "*" },
  { "Effect": "Allow", "Action": "iam:PassRole", "Resource": "$EXEC_ROLE_ARN",
    "Condition": { "StringEquals": { "iam:PassedToService": "ecs-tasks.amazonaws.com" } } } ] }
EOF
aws iam put-role-policy --role-name "$PREFIX-codepipeline" --policy-name pipeline --policy-document "file://$LAB_DIR/cp-policy.json"
sleep 10

python3 - > "$LAB_DIR/pipeline.json" <<'EOF'
import json, os
e = os.environ
print(json.dumps({"pipeline": {
  "name": f"{e['PREFIX']}-web", "roleArn": e["CP_ROLE_ARN"], "pipelineType": "V2", "executionMode": "SUPERSEDED",
  "artifactStore": {"type": "S3", "location": e["CICD_BUCKET"]},
  "stages": [
    {"name": "Source", "actions": [{"name": "S3Source", "runOrder": 1,
      "actionTypeId": {"category": "Source", "owner": "AWS", "provider": "S3", "version": "1"},
      "configuration": {"S3Bucket": e["CICD_BUCKET"], "S3ObjectKey": "source/source.zip", "PollForSourceChanges": "false"},
      "outputArtifacts": [{"name": "src"}]}]},
    {"name": "Build", "actions": [{"name": "Docker", "runOrder": 1,
      "actionTypeId": {"category": "Build", "owner": "AWS", "provider": "CodeBuild", "version": "1"},
      "configuration": {"ProjectName": f"{e['PREFIX']}-web"},
      "inputArtifacts": [{"name": "src"}], "outputArtifacts": [{"name": "img"}]}]},
    {"name": "Deploy", "actions": [{"name": "EcsRolling", "runOrder": 1,
      "actionTypeId": {"category": "Deploy", "owner": "AWS", "provider": "ECS", "version": "1"},
      "configuration": {"ClusterName": e["PREFIX"], "ServiceName": "web", "FileName": "imagedefinitions.json",
                        "DeploymentTimeout": "15"},
      "inputArtifacts": [{"name": "img"}]}]}]}}, indent=1))
EOF
aws codepipeline create-pipeline --cli-input-json "file://$LAB_DIR/pipeline.json" \
  --tags "key=LabId,value=$LAB_ID" --query pipeline.name --output text
```

`executionMode`: `SUPERSEDED`(기본, 새 실행이 대기 중인 옛 실행을 대체), `QUEUED`(순서대로), `PARALLEL`(독립 실행). 운영 배포는 보통 `QUEUED`로 순서를 보장합니다.

### LAB 18-4. 실행하고 확인

<!-- lab: paid tier=cloud -->
```bash
pipe_status() { aws codepipeline list-pipeline-executions --pipeline-name "$PREFIX-web" --max-items 1 \
  --query 'pipelineExecutionSummaries[0].status' --output text; }
show_stages() { aws codepipeline get-pipeline-state --name "$PREFIX-web" \
  --query 'stageStates[].[stageName,latestExecution.status]' --output text; }
# 파이프라인은 만들면 한 번 자동 실행됩니다
wait_for "파이프라인" Succeeded pipe_status     # 5~8분
show_stages
curl -s "http://$WEB_DNS/"                       # <h1>v1 from pipeline</h1>
aws ecr describe-images --repository-name "$PREFIX-web" --query 'imageDetails[].[imageTags[0],imagePushedAt]' --output text
aws ecs describe-services --cluster "$PREFIX" --services web --query 'services[0].taskDefinition' --output text
```

### LAB 18-5. 소스 수정 → 재배포, 빌드 실패는 운영에 닿지 않음

<!-- lab: paid tier=cloud -->
```bash
echo "<h1>v2 from pipeline</h1>" > "$LAB_DIR/src/index.html"
upload_src
aws codepipeline start-pipeline-execution --name "$PREFIX-web" --query pipelineExecutionId --output text
sleep 20; wait_for "파이프라인" Succeeded pipe_status
curl -s "http://$WEB_DNS/"                       # v2

# 일부러 빌드 깨기: 없는 파일 COPY
echo "COPY no-such-file /tmp/" >> "$LAB_DIR/src/Dockerfile"
upload_src
aws codepipeline start-pipeline-execution --name "$PREFIX-web" --query pipelineExecutionId --output text
sleep 20; wait_for "파이프라인" Failed pipe_status
show_stages                                       # Build Failed, Deploy는 실행 안 됨
curl -s "http://$WEB_DNS/"                       # 여전히 v2
BUILD=$(aws codebuild list-builds-for-project --project-name "$PREFIX-web" --query 'ids[0]' --output text)
aws codebuild batch-get-builds --ids "$BUILD" --query 'builds[0].phases[?phaseStatus==`FAILED`].[phaseType,contexts[0].message]' --output text
sed -i '/no-such-file/d' "$LAB_DIR/src/Dockerfile"
```

실무 트리거: S3 소스는 버킷의 **EventBridge 알림**을 켜고 `Object Created` 규칙의 대상을 파이프라인으로 두거나, CodeConnections 소스의 V2 **트리거 필터**(브랜치·경로·태그)를 씁니다. 운영 단계 앞에 `Manual approval` 액션을 넣으면 승인 전까지 멈춥니다.

## 6. 블루/그린 배포 비교

| 방식 | 어떻게 | 장점 | 제약 |
| --- | --- | --- | --- |
| ECS 롤링(이 실습) | 새 태스크를 띄우며 옛 태스크를 줄임 | 설정이 가장 단순, 추가 비용 없음 | 잠시 두 버전이 섞여 응답, 되돌리기는 재배포 |
| ECS 기본 블루/그린 | 서비스 `deploymentConfiguration.strategy=BLUE_GREEN`, 리스너 규칙·대상 그룹 2개, 수명 주기 훅(Lambda) | CodeDeploy 없이 ECS만으로, 베이크 시간 후 옛 버전 정리 | 대상 그룹 2개·리스너 규칙 준비 필요 |
| CodeDeploy 블루/그린 | 서비스 `deploymentController=CODE_DEPLOY`, AppSpec + 배포 그룹, 카나리·선형 비율 | 10%→100% 같은 단계 전환, 알람 기반 자동 롤백 | 서비스 생성 때만 컨트롤러 지정, 설정 많음 |
| 가중치 DNS(AWS 11) | 레코드 가중치 이동 | 클러스터·리전 단위 교체 | TTL·클라이언트 캐시만큼 느림 |

<!-- lab: paid tier=cloud -->
```bash
# CodeDeploy 블루/그린 서비스는 처음부터 컨트롤러를 지정해야 합니다 (참고용, 실행하지 않아도 됨)
aws ecs create-service --cluster "$PREFIX" --service-name web-bg --task-definition "$TASKDEF_ARN" --desired-count 1 \
  --launch-type FARGATE --deployment-controller type=CODE_DEPLOY \
  --network-configuration "awsvpcConfiguration={subnets=[$PUB_A,$PUB_B],securityGroups=[$SG_TASK],assignPublicIp=ENABLED}" \
  --load-balancers "targetGroupArn=$WEB_TG,containerName=web,containerPort=80" --generate-cli-skeleton input >/dev/null
```

## 7. GCP·Azure에서 같은 일

| 할 일 | GCP | Azure |
| --- | --- | --- |
| 빌드 | **Cloud Build** (`cloudbuild.yaml`) | **Azure Pipelines**, GitHub Actions, ACR Tasks(`az acr build`) |
| 이미지 저장 | Artifact Registry | ACR |
| 배포 파이프라인 | **Cloud Deploy**(대상·승격·승인·카나리), Cloud Build 트리거 | Azure Pipelines 다단계·환경 승인 |
| 블루/그린·카나리 | Cloud Run 트래픽 분할, Cloud Deploy 카나리 | Container Apps 리비전 트래픽 가중치, App Service 슬롯 교체 |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: 빌드·push 후 Cloud Run 새 리비전에 트래픽 10%
gcloud builds submit ./src --tag asia-northeast3-docker.pkg.dev/PROJECT_ID/app/web:v2
gcloud run deploy web --image asia-northeast3-docker.pkg.dev/PROJECT_ID/app/web:v2 --region asia-northeast3 --no-traffic --tag v2
gcloud run services update-traffic web --region asia-northeast3 --to-tags v2=10
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: ACR이 클라우드에서 빌드(로컬 Docker 불필요) → Container Apps 이미지 교체
az acr build -r eflacr -t web:v2 ./src
az containerapp update -g efl-lab -n web --image eflacr.azurecr.io/web:v2
az containerapp ingress traffic set -g efl-lab -n web --revision-weight latest=10 web--v1=90
```

## 8. 정리

14의 서비스까지 함께 지우려면 `bash managed-cloud/aws/labs/cleanup-services.sh`. 이 강의만: 파이프라인 → CodeBuild 프로젝트 → ECR 리포지토리(`--force`) → 버킷(버전 포함 삭제) → 역할.

## 9. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 특권 모드 | 없으면 `Cannot connect to the Docker daemon` |
| Docker Hub 속도 제한 | CodeBuild 공용 IP에서 익명 pull이 자주 막힘 → ECR 풀스루 캐시·ECR Public 사용 |
| ECS 배포 액션은 이미지만 바꿈 | CPU·환경 변수·비밀 변경은 태스크 정의를 따로 등록하거나 `imageDetail.json` + CodeDeploy 사용 |
| 컨테이너 이름 일치 | imagedefinitions의 `name`이 태스크 정의 컨테이너 이름과 다르면 실패 |
| 크로스 리전·계정 | 아티팩트 버킷이 리전마다 필요, 계정 간은 KMS 키·버킷 정책·역할 설정 |
| V1 → V2 | V1은 파이프라인당 월 요금, V2는 실행 분 요금. 오래 걸리는 수동 승인은 과금되지 않음 |

## 10. 문제 해결

| 증상 | 확인 |
| --- | --- |
| Source 실패 `PermissionError` | 파이프라인 역할의 S3 권한, 버킷 버전 관리 활성화 |
| Build `docker login` 실패 | CodeBuild 역할 `ecr:GetAuthorizationToken`, `REPO_URI` 환경 변수 |
| Build `pull access denied` (FROM) | 베이스 이미지 리포지토리 권한(`$PREFIX-pub/*`), 풀스루 규칙 |
| Deploy 시간 초과 | 14의 서비스 이벤트, 태스크 `stoppedReason`, `DeploymentTimeout` |
| Deploy `iam:PassRole` 거부 | 파이프라인 역할의 PassRole 대상이 실행 역할 ARN인지 |

## 11. 확인 문제

1. 빌드는 성공했지만 새 이미지가 헬스 체크에 실패하면 파이프라인과 서비스는 각각 어떤 상태가 되나요? (14의 회로 차단기)
2. 운영 계정이 따로 있을 때 빌드 계정의 ECR 이미지를 운영 계정 ECS가 pull하려면 무엇이 필요한가요?
3. `SUPERSEDED`와 `QUEUED` 실행 모드는 연속 커밋 3개가 들어올 때 각각 어떻게 동작하나요?
