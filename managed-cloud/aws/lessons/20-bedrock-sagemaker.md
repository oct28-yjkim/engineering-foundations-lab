# AWS 20. Bedrock · SageMaker — 관리형 LLM 호출과 내 모델 학습·서버리스 추론

[← AWS 19](19-events-messaging.md) · [AWS 코스](../README.md) · [대응표: AI](../../shared/service-map/10-ai.md#managed-llm) · [다음: AWS 21 CloudFront·WAF →](21-cloudfront-waf.md)

이미 학습된 모델을 호출할 때와 직접 모델을 학습시킬 때 필요한 작업이 다릅니다. Bedrock에서는 `converse` API로 Claude Haiku에 요청을 보내고 토큰 사용량을 확인합니다. SageMaker에서는 작은 분류 모델을 학습한 뒤 서버리스 환경에 배포해 호출합니다. 두 실습 모두 GPU를 직접 쓰지 않습니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| Bedrock | 여러 회사의 기반 모델을 API로 호출하는 서비스입니다. 이 실습에서는 서버를 직접 관리하지 않고 사용한 토큰에 따라 비용을 냅니다. |
| 추론 프로필 | 모델 + 처리할 리전 묶음. `us.`·`global.` 접두사 프로필은 여러 리전에 요청을 나눠 처리(교차 리전 추론) |
| Converse API | 모델에 같은 형식으로 메시지와 설정을 보내는 API입니다. messages, system, toolConfig 같은 항목을 씁니다. |
| 모델 호출 로깅 | 프롬프트·응답·토큰 수를 CloudWatch Logs·S3에 남기는 계정·리전 단위 설정 |
| SageMaker 학습 잡 | 지정한 인스턴스를 잠깐 띄워 컨테이너로 학습하고 결과(model.tar.gz)를 S3에 저장한 뒤 종료 |
| 스크립트 모드 | AWS가 만든 프레임워크 컨테이너(scikit-learn·PyTorch 등)에 내 `train.py`만 얹어 실행 |
| 서버리스 추론 | 요청에 따라 실행 환경을 준비해 모델의 예측 결과를 반환합니다. 이 실습에서는 CPU와 메모리 1~6GB를 쓰며 처리 시간에 따라 비용이 듭니다. |
| 실시간 엔드포인트 | 인스턴스를 계속 띄워 두는 엔드포인트. GPU 가능, 켜 둔 시간만큼 과금 |

## 2. 구조

**그림 20-1. 논리 구조: Bedrock 호출 경로와 SageMaker 학습·배포 경로**

```mermaid
flowchart LR
    subgraph BR["Bedrock (관리형 LLM)"]
        CLI1["aws bedrock-runtime converse"] --> IP["추론 프로필<br/>us.anthropic.claude-haiku-…"]
        IP --> M["Claude 모델 (AWS 관리)"]
        IP -. 호출 로깅 .-> CWL["CloudWatch Logs"]
        LLM["LiteLLM 프록시<br/>(ai-inference/litellm)"] --> IP
    end
    subgraph SM["SageMaker (내 모델)"]
        S3D["S3 train/data.csv<br/>code/sourcedir.tar.gz"] --> TJ["학습 잡<br/>ml.m5.large 몇 분"]
        TJ --> MA["S3 model.tar.gz"]
        MA --> EP["서버리스 엔드포인트<br/>메모리 2GB"]
        CLI2["sagemaker-runtime invoke-endpoint"] --> EP
    end
```

**그림 20-2. 물리 구조: 요청이 처리되는 리전과 계정**

```mermaid
flowchart TB
    PC["작업 PC 또는 EKS 파드<br/>aws CLI · LiteLLM"]
    subgraph HOME["리전 us-east-1 (내 계정)"]
        BRT["bedrock-runtime 엔드포인트"]
        LOGS[("CloudWatch Logs<br/>호출 로깅")]
        S3B[("S3 학습 데이터·모델")]
        SMAPI["SageMaker API"]
    end
    subgraph USREG["미국 리전들 (us. 프로필이 나눔)"]
        MODEL["Claude 모델 용량<br/>us-east-1 · us-east-2 · us-west-2"]
    end
    subgraph SMACC["SageMaker 서비스 계정 (보이지 않음)"]
        TRAIN["학습 인스턴스<br/>ml.m5.large, 잡 동안만"]
        SLESS["서버리스 엔드포인트<br/>메모리 2GB"]
    end
    PC -->|"converse"| BRT
    BRT -->|"교차 리전 추론"| MODEL
    BRT -.->|"기록"| LOGS
    PC -->|"create-training-job"| SMAPI
    SMAPI -->|"인스턴스 띄움"| TRAIN
    TRAIN -->|"model.tar.gz 쓰기"| S3B
    SLESS -->|"모델 읽기"| S3B
    PC -->|"invoke-endpoint"| SLESS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class BRT,MODEL,SMAPI,TRAIN,SLESS proc
    class LOGS,S3B store
    class PC ext
```

## 3. 동작 흐름

**그림 20-3. 동작 흐름: 학습 잡에서 엔드포인트 호출까지**

```mermaid
sequenceDiagram
    autonumber
    participant U as 나
    participant T as 학습 잡
    participant S as S3
    participant E as 서버리스 엔드포인트
    U->>T: create-training-job (이미지 sklearn 1.2-1, train.py)
    T->>S: train/ 채널 다운로드 → /opt/ml/input/data/train
    T->>T: train.py 실행 → /opt/ml/model/model.joblib
    T->>S: output/…/model.tar.gz 업로드, 인스턴스 종료
    U->>E: create-model → endpoint-config(ServerlessConfig) → endpoint
    U->>E: invoke-endpoint [[…특징 4개…]]
    E->>E: (콜드 스타트) 컨테이너 기동, model_fn으로 모델 로드
    E-->>U: 클래스별 확률
```

## 4. 실습 비용

| 리소스 | 요금(us-east-1) | 공식 요금 |
| --- | --- | --- |
| Bedrock Claude Haiku 호출 10번(짧은 질문) | 입력·출력 토큰 단가 × 사용량 → **1센트 미만**. 참고로 Anthropic API 정가는 Haiku 5.5 입력 100만 토큰당 $0.10·출력 $0.50, Bedrock 단가는 요금 페이지에서 확인 | [Bedrock 요금](https://aws.amazon.com/bedrock/pricing/) |
| 모델 호출 로깅 → CloudWatch Logs | 수집 GB당 $0.50 → 0원에 가까움 | [CloudWatch 요금](https://aws.amazon.com/cloudwatch/pricing/) |
| SageMaker 학습 ml.m5.large | **$0.115/시간**, 초 단위 → 3~5분이면 약 $0.01 | [SageMaker 요금](https://aws.amazon.com/sagemaker/ai/pricing/) |
| 서버리스 추론 메모리 2GB | 처리 시간 **초당 $0.00004** + 처리 데이터 GB당 $0.016 → 호출 몇 번은 0원에 가까움 | 같은 페이지 |
| S3 | 수 KB | [S3 요금](https://aws.amazon.com/s3/pricing/) |

전체 **$0.05 미만**입니다. 실시간 엔드포인트(예: ml.c5.large $0.102/시간)나 노트북 인스턴스를 만들고 잊으면 계속 과금되니, 이 실습은 서버리스만 씁니다. 프로비저닝된 동시성(Provisioned Concurrency)을 켜면 요청이 없어도 과금됩니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　모델 호출 방식과 배포 방식 → 응답을 위해 유지할 자원

1. **Skydive에 요청** “이 실습에서 ‘모델 호출 방식과 배포 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 20-1. Bedrock: 쓸 수 있는 Haiku 추론 프로필 고르기’입니다.
3. **결과 확인** **응답을 위해 유지할 자원**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 추론 프로필 us.와 global.을 고를 때 어떤 규정·지연 요건을 확인해야 하나요?

실행기 계획 · 기본 제외 13 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
lab_save ML_BUCKET "$PREFIX-ml-$ACCOUNT_ID"
```

### LAB 20-1. Bedrock: 쓸 수 있는 Haiku 추론 프로필 고르기

모델 ID를 강의에 박아 두면 모델이 바뀔 때마다 깨지므로, 계정에서 보이는 프로필 중 가장 최신 Haiku를 고릅니다.

<!-- lab: paid tier=cloud -->
```bash
aws bedrock list-foundation-models --by-provider anthropic \
  --query 'modelSummaries[].[modelId,modelLifecycle.status,join(`,`,inferenceTypesSupported)]' --output table
lab_save BR_PROFILE "$(aws bedrock list-inference-profiles --type-equals SYSTEM_DEFINED \
  --query "inferenceProfileSummaries[?contains(inferenceProfileId,'anthropic') && contains(inferenceProfileId,'haiku')].inferenceProfileId" \
  --output text | tr '\t' '\n' | sort | tail -1)"
echo "사용할 프로필: $BR_PROFILE"
aws bedrock get-inference-profile --inference-profile-identifier "$BR_PROFILE" --query 'models[].modelArn' --output text
```

`us.` 프로필은 미국 리전 여러 곳에, `global.` 프로필은 전 세계 리전에 요청을 나눕니다. 데이터가 처리되는 리전 범위가 규정상 중요하면 접두사를 확인하세요. Anthropic 모델은 계정에서 처음 쓸 때 사용 사례 양식 제출이 한 번 필요할 수 있습니다(콘솔 Bedrock → 모델 카탈로그).

### LAB 20-2. Converse API 호출과 토큰 사용량

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/br-msg.json" <<'EOF'
[{ "role": "user", "content": [{ "text": "SQS 표준 큐와 FIFO 큐의 차이를 한국어 세 줄로 설명해 줘." }] }]
EOF
aws bedrock-runtime converse --model-id "$BR_PROFILE" --messages "file://$LAB_DIR/br-msg.json" \
  --system '[{"text":"너는 AWS 운영 강사다. 짧고 정확하게 답한다."}]' \
  --inference-config maxTokens=300 \
  --query '{text: output.message.content[0].text, stop: stopReason, usage: usage, ms: metrics.latencyMs}' --output json
```

`usage.inputTokens`·`outputTokens`에 요금표 단가를 곱하면 호출 비용입니다. `stopReason`이 `max_tokens`면 답이 잘린 것이니 `maxTokens`를 늘립니다.

### LAB 20-3. 모델 호출 로깅 (계정·리전 단위 설정)

<!-- lab: paid tier=cloud -->
```bash
EXISTING=$(aws bedrock get-model-invocation-logging-configuration --query 'loggingConfig.cloudWatchConfig.logGroupName' --output text 2>/dev/null)
if [ -n "$EXISTING" ] && [ "$EXISTING" != "None" ] && [ "$EXISTING" != "dummy" ]; then
  echo "이미 로깅 설정이 있습니다($EXISTING). 덮어쓰지 않고 건너뜁니다."
else
  aws logs create-log-group --log-group-name "/efl/bedrock/$PREFIX" --tags "LabId=$LAB_ID"
  aws logs put-retention-policy --log-group-name "/efl/bedrock/$PREFIX" --retention-in-days 1
  cat > "$LAB_DIR/br-log-trust.json" <<EOF
{ "Version": "2012-10-17", "Statement": [{ "Effect": "Allow", "Principal": { "Service": "bedrock.amazonaws.com" },
  "Action": "sts:AssumeRole", "Condition": { "StringEquals": { "aws:SourceAccount": "$ACCOUNT_ID" } } }] }
EOF
  lab_save BR_LOG_ROLE_ARN "$(aws iam create-role --role-name "$PREFIX-bedrock-log" \
    --assume-role-policy-document "file://$LAB_DIR/br-log-trust.json" --tags "Key=LabId,Value=$LAB_ID" --query Role.Arn --output text)"
  cat > "$LAB_DIR/br-log-policy.json" <<EOF
{ "Version": "2012-10-17", "Statement": [{ "Effect": "Allow", "Action": ["logs:CreateLogStream", "logs:PutLogEvents"],
  "Resource": "arn:aws:logs:$AWS_REGION:$ACCOUNT_ID:log-group:/efl/bedrock/$PREFIX:*" }] }
EOF
  aws iam put-role-policy --role-name "$PREFIX-bedrock-log" --policy-name logs --policy-document "file://$LAB_DIR/br-log-policy.json"
  sleep 10
  aws bedrock put-model-invocation-logging-configuration --logging-config \
    "{\"cloudWatchConfig\":{\"logGroupName\":\"/efl/bedrock/$PREFIX\",\"roleArn\":\"$BR_LOG_ROLE_ARN\"},\"textDataDeliveryEnabled\":true,\"imageDataDeliveryEnabled\":false,\"embeddingDataDeliveryEnabled\":false}"
  lab_save BR_LOGGING_BY_LAB 1
fi

aws bedrock-runtime converse --model-id "$BR_PROFILE" --inference-config maxTokens=50 \
  --messages '[{"role":"user","content":[{"text":"ping"}]}]' --query usage --output text
sleep 30
logtail "/efl/bedrock/$PREFIX" 5 | cut -c1-300 | head -5
```

로그에는 프롬프트·응답 **원문**이 남습니다. 개인정보가 들어가는 서비스라면 로그 그룹 KMS 암호화·보존 기간·접근 권한을 함께 설계하세요. 토큰 수·지연만 필요하면 CloudWatch 지표(`AWS/Bedrock`의 `InputTokenCount`·`Invocations`·`InvocationLatency`)로 충분합니다.

<!-- lab: paid tier=cloud -->
```bash
aws cloudwatch get-metric-statistics --namespace AWS/Bedrock --metric-name Invocations \
  --dimensions "Name=ModelId,Value=$BR_PROFILE" --start-time "$(date -u -d '-30 min' +%Y-%m-%dT%H:%M:%SZ)" \
  --end-time "$(date -u +%Y-%m-%dT%H:%M:%SZ)" --period 300 --statistics Sum --query 'Datapoints[].Sum' --output text
```

### LAB 20-4. LiteLLM 백엔드로 연결 (설정만)

여러 팀이 같은 Bedrock 계정을 쓸 때는 앞에 LiteLLM 프록시를 두고 가상 키·예산·폴백을 겁니다. [LiteLLM 코스](../../../ai-inference/litellm/README.md)의 [프록시 설정](../../../ai-inference/litellm/lessons/02-proxy-config.md)에 아래 항목을 추가하면 됩니다.

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/litellm-bedrock.yaml" <<EOF
model_list:
  - model_name: haiku
    litellm_params:
      model: bedrock/$BR_PROFILE
      aws_region_name: $AWS_REGION
EOF
cat "$LAB_DIR/litellm-bedrock.yaml"
```

EKS 위 LiteLLM 파드는 IRSA·EKS Pod Identity로 `bedrock:InvokeModel`·`bedrock:InvokeModelWithResponseStream` 권한만 가진 역할을 받는 것이 기본입니다. 추론 프로필을 쓰면 정책 `Resource`에 **프로필 ARN과 실제 처리 리전들의 모델 ARN**을 모두 넣어야 합니다.

### LAB 20-5. SageMaker: 데이터·학습 코드 준비

<!-- lab: paid tier=cloud -->
```bash
aws s3 mb "s3://$ML_BUCKET"
aws s3api put-bucket-tagging --bucket "$ML_BUCKET" --tagging "TagSet=[{Key=LabId,Value=$LAB_ID}]"
mkdir -p "$LAB_DIR/ml/code" "$LAB_DIR/ml/train"

python3 - "$LAB_DIR/ml/train/data.csv" <<'EOF'
import random, sys
random.seed(1)
with open(sys.argv[1], "w") as f:        # 라벨, 특징 4개 (클래스마다 중심이 다른 가짜 데이터)
    for i in range(600):
        c = i % 3
        f.write(",".join([str(c)] + [f"{random.gauss(c * 1.5 + k * 0.3, 0.6):.3f}" for k in range(4)]) + "\n")
EOF
cat > "$LAB_DIR/ml/code/train.py" <<'EOF'
import os
import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression

def model_fn(model_dir):                       # 추론 컨테이너가 모델을 읽을 때 호출
    return joblib.load(os.path.join(model_dir, "model.joblib"))

def predict_fn(x, model):                      # 입력(JSON 2차원 배열) → 클래스별 확률
    return model.predict_proba(x)

if __name__ == "__main__":                     # 학습 잡에서만 실행
    df = pd.read_csv(os.path.join(os.environ["SM_CHANNEL_TRAIN"], "data.csv"), header=None)
    y, X = df[0], df.drop(columns=[0])
    model = LogisticRegression(max_iter=500).fit(X, y)
    print(f"train_accuracy={model.score(X, y):.3f}")
    joblib.dump(model, os.path.join(os.environ["SM_MODEL_DIR"], "model.joblib"))
EOF
tar -czf "$LAB_DIR/ml/sourcedir.tar.gz" -C "$LAB_DIR/ml/code" train.py
aws s3 cp "$LAB_DIR/ml/train/data.csv" "s3://$ML_BUCKET/train/data.csv"
aws s3 cp "$LAB_DIR/ml/sourcedir.tar.gz" "s3://$ML_BUCKET/code/sourcedir.tar.gz"

# scikit-learn 프레임워크 이미지 (리전마다 계정 번호가 다름. us-east-1 = 683313688378)
lab_save SK_IMAGE "683313688378.dkr.ecr.us-east-1.amazonaws.com/sagemaker-scikit-learn:1.2-1-cpu-py3"
```

다른 리전의 이미지 주소는 [SageMaker Docker 레지스트리 경로](https://docs.aws.amazon.com/sagemaker/latest/dg-ecr-paths/sagemaker-algo-docker-registry-paths.html) 표에서 찾습니다. Python SDK를 쓰면 `sagemaker.image_uris.retrieve("sklearn", region, version="1.2-1")`가 같은 값을 돌려줍니다.

### LAB 20-6. SageMaker 실행 역할과 학습 잡

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/sm-trust.json" <<'EOF'
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Principal": { "Service": "sagemaker.amazonaws.com" }, "Action": "sts:AssumeRole" }] }
EOF
lab_save SM_ROLE_ARN "$(aws iam create-role --role-name "$PREFIX-sagemaker" \
  --assume-role-policy-document "file://$LAB_DIR/sm-trust.json" --tags "Key=LabId,Value=$LAB_ID" --query Role.Arn --output text)"
cat > "$LAB_DIR/sm-policy.json" <<EOF
{ "Version": "2012-10-17", "Statement": [
  { "Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject"], "Resource": "arn:aws:s3:::$ML_BUCKET/*" },
  { "Effect": "Allow", "Action": "s3:ListBucket", "Resource": "arn:aws:s3:::$ML_BUCKET" },
  { "Effect": "Allow", "Action": ["ecr:GetAuthorizationToken", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer",
      "logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogStreams",
      "cloudwatch:PutMetricData"], "Resource": "*" } ] }
EOF
aws iam put-role-policy --role-name "$PREFIX-sagemaker" --policy-name lab --policy-document "file://$LAB_DIR/sm-policy.json"
sleep 10

lab_save SM_JOB "$PREFIX-sk-$(date +%m%d%H%M)"
aws sagemaker create-training-job --training-job-name "$SM_JOB" --role-arn "$SM_ROLE_ARN" \
  --algorithm-specification "TrainingImage=$SK_IMAGE,TrainingInputMode=File" \
  --hyper-parameters "{\"sagemaker_program\":\"\\\"train.py\\\"\",\"sagemaker_submit_directory\":\"\\\"s3://$ML_BUCKET/code/sourcedir.tar.gz\\\"\"}" \
  --input-data-config "[{\"ChannelName\":\"train\",\"ContentType\":\"text/csv\",\"DataSource\":{\"S3DataSource\":{\"S3DataType\":\"S3Prefix\",\"S3Uri\":\"s3://$ML_BUCKET/train/\",\"S3DataDistributionType\":\"FullyReplicated\"}}}]" \
  --output-data-config "S3OutputPath=s3://$ML_BUCKET/output/" \
  --resource-config InstanceType=ml.m5.large,InstanceCount=1,VolumeSizeInGB=5 \
  --stopping-condition MaxRuntimeInSeconds=900 --tags "Key=LabId,Value=$LAB_ID" --query TrainingJobArn --output text
aws sagemaker wait training-job-completed-or-stopped --training-job-name "$SM_JOB"     # 3~6분
aws sagemaker describe-training-job --training-job-name "$SM_JOB" \
  --query '[TrainingJobStatus,FailureReason,BillableTimeInSeconds,ModelArtifacts.S3ModelArtifacts]' --output text
logtail /aws/sagemaker/TrainingJobs 30 "$SM_JOB" | grep train_accuracy
lab_save SM_MODEL_DATA "$(aws sagemaker describe-training-job --training-job-name "$SM_JOB" \
  --query ModelArtifacts.S3ModelArtifacts --output text)"
```

하이퍼파라미터 값은 **JSON 문자열로 한 번 더 감싼** 형태(`"\"train.py\""`)여야 프레임워크 컨테이너가 읽습니다. Python SDK가 자동으로 해 주는 일입니다. `BillableTimeInSeconds`가 과금 기준이며, `--enable-managed-spot-training`을 쓰면 최대 90% 싸지는 대신 중단될 수 있습니다.

### LAB 20-7. 서버리스 추론 엔드포인트 배포·호출

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/sm-model.json" <<EOF
{ "Image": "$SK_IMAGE", "ModelDataUrl": "$SM_MODEL_DATA",
  "Environment": { "SAGEMAKER_PROGRAM": "train.py", "SAGEMAKER_SUBMIT_DIRECTORY": "s3://$ML_BUCKET/code/sourcedir.tar.gz",
                   "SAGEMAKER_REGION": "$AWS_REGION" } }
EOF
aws sagemaker create-model --model-name "$PREFIX-sk" --execution-role-arn "$SM_ROLE_ARN" \
  --primary-container "file://$LAB_DIR/sm-model.json" --tags "Key=LabId,Value=$LAB_ID" --query ModelArn --output text
aws sagemaker create-endpoint-config --endpoint-config-name "$PREFIX-sk-serverless" \
  --production-variants "[{\"VariantName\":\"AllTraffic\",\"ModelName\":\"$PREFIX-sk\",\"ServerlessConfig\":{\"MemorySizeInMB\":2048,\"MaxConcurrency\":2}}]" \
  --tags "Key=LabId,Value=$LAB_ID" --query EndpointConfigArn --output text
aws sagemaker create-endpoint --endpoint-name "$PREFIX-sk" --endpoint-config-name "$PREFIX-sk-serverless" \
  --tags "Key=LabId,Value=$LAB_ID" --query EndpointArn --output text
aws sagemaker wait endpoint-in-service --endpoint-name "$PREFIX-sk"     # 3~5분

echo '[[0.2,0.5,0.8,1.1],[3.1,3.3,3.6,3.9]]' > "$LAB_DIR/sm-req.json"
time aws sagemaker-runtime invoke-endpoint --endpoint-name "$PREFIX-sk" --content-type application/json \
  --accept application/json --body "fileb://$LAB_DIR/sm-req.json" "$LAB_DIR/sm-out.json" --query InvokedProductionVariant --output text
cat "$LAB_DIR/sm-out.json"; echo
time aws sagemaker-runtime invoke-endpoint --endpoint-name "$PREFIX-sk" --content-type application/json \
  --accept application/json --body "fileb://$LAB_DIR/sm-req.json" "$LAB_DIR/sm-out.json" --query InvokedProductionVariant --output text
```

기대 결과: 첫 행은 클래스 0, 둘째 행은 클래스 2 확률이 가장 큼. 첫 호출은 **콜드 스타트**로 수 초~수십 초, 두 번째는 1초 안쪽입니다. 콜드 스타트가 문제면 프로비저닝된 동시성이나 실시간 엔드포인트로 바꿉니다.

### LAB 20-8. 엔드포인트부터 지우기

<!-- lab: paid tier=cloud -->
```bash
aws sagemaker delete-endpoint --endpoint-name "$PREFIX-sk"
aws sagemaker delete-endpoint-config --endpoint-config-name "$PREFIX-sk-serverless"
aws sagemaker delete-model --model-name "$PREFIX-sk"
```

## 6. Bedrock과 SageMaker 중 무엇을 쓰나

| 상황 | 선택 |
| --- | --- |
| 범용 LLM(요약·분류·대화·에이전트)을 바로 | **Bedrock** — 서버 없음, 토큰 과금 |
| 사내 데이터로 검색 증강(RAG) | Bedrock Knowledge Bases 또는 자체 구성(EKS 위 LiteLLM·Qdrant·TEI, [ai-inference](../../../ai-inference/README.md)) |
| 내 데이터로 학습한 표 데이터·추천·이상 탐지 모델 | **SageMaker** 학습 잡 + 엔드포인트·배치 변환 |
| 공개 가중치 LLM을 내 설정으로 서빙 | SageMaker 실시간 엔드포인트(GPU, LMI 컨테이너) 또는 EKS + vLLM ([GPU 용량 계획](../../../ai-mlops/gpu-capacity-planning/README.md)) |
| 학습 파이프라인·실험 관리 | SageMaker Pipelines·MLflow, 또는 [Kubeflow](../../../ai-mlops/kubeflow/README.md) |
| 대규모 분산 학습 | SageMaker HyperPod 또는 [분산 학습 코스](../../../ai-mlops/distributed-training/README.md)의 Slurm·KubeRay |

## 7. GCP·Azure에서 같은 일

| 할 일 | GCP | Azure |
| --- | --- | --- |
| 관리형 LLM 호출 | **Vertex AI** Model Garden(Gemini, Claude 등 파트너 모델) | **Azure AI Foundry** 모델(Azure OpenAI, Claude 등) |
| 호출 로깅 | Vertex AI 요청·응답 로깅(BigQuery) | 진단 설정 → Log Analytics |
| 커스텀 학습 | Vertex AI Custom Training (사전 빌드 컨테이너 + 스크립트) | Azure ML 명령 작업(command job) |
| 서버리스에 가까운 추론 | Vertex AI 엔드포인트(최소 1노드), Cloud Run GPU | Azure ML 관리형 온라인 엔드포인트, 서버리스 API(MaaS) |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: Vertex AI에서 Claude 호출 (REST, 사용 가능한 리전·모델 ID는 Model Garden에서 확인)
gcloud services enable aiplatform.googleapis.com
curl -s -X POST -H "Authorization: Bearer $(gcloud auth print-access-token)" -H "Content-Type: application/json" \
  "https://aiplatform.googleapis.com/v1/projects/PROJECT_ID/locations/global/publishers/anthropic/models/claude-haiku-5-5:rawPredict" \
  -d '{"anthropic_version":"vertex-2023-10-16","max_tokens":200,"messages":[{"role":"user","content":"ping"}]}'
# GCP: 사전 빌드 scikit-learn 컨테이너로 커스텀 학습
gcloud ai custom-jobs create --region asia-northeast3 --display-name sk-train \
  --worker-pool-spec=machine-type=n2-standard-4,replica-count=1,executor-image-uri=us-docker.pkg.dev/vertex-ai/training/sklearn-cpu.1-3:latest,local-package-path=./code,script=train.py
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: AI Foundry(AI Services) 리소스와 모델 배포, Azure ML 학습 작업
az cognitiveservices account create -g efl-lab -n efl-ai --kind AIServices --sku S0 -l eastus2 --custom-domain efl-ai
az cognitiveservices account list-models -g efl-lab -n efl-ai --query "[].{name:name,version:version,format:format}" -o table
az cognitiveservices account deployment create -g efl-lab -n efl-ai --deployment-name chat \
  --model-name MODEL_NAME --model-version MODEL_VERSION --model-format OpenAI --sku-name GlobalStandard --sku-capacity 10
az ml job create -g efl-lab -w efl-ml --file job.yml     # ml 확장 필요, command 작업 정의 파일
```

## 8. 정리

<!-- lab: paid tier=cloud -->
```bash
bash managed-cloud/aws/labs/cleanup-services.sh    # 호출 로깅 설정(이 실습이 만든 경우만)·역할·버킷까지
```

## 9. 제약·함정

| 함정 | 설명 |
| --- | --- |
| Bedrock 할당량 | 모델·리전별 분당 요청·토큰 한도. 넘으면 `ThrottlingException` → 교차 리전 프로필, 재시도, 할당량 증가 요청 |
| 추론 프로필 IAM | 프로필 ARN만 허용하면 실패할 수 있음. 프로필이 보내는 리전의 모델 ARN도 허용 |
| 호출 로깅은 계정·리전 전체 | 다른 팀 설정을 덮어쓸 수 있음(이 실습은 기존 설정이 있으면 건너뜀) |
| 서버리스 추론 | GPU 불가, 메모리 최대 6GB, 이미지 10GB 이하, 콜드 스타트, 동시성 상한 |
| 학습 하이퍼파라미터 | 스크립트 모드 값은 JSON 문자열로 감싸야 함 |
| 잊힌 리소스 | 실시간 엔드포인트·노트북·Studio 앱은 켜 둔 시간 과금. 태그·예산 알람 필수(AWS 06) |
| 데이터 경로 | VPC 모드 학습·엔드포인트는 S3·ECR VPC 엔드포인트 필요 |

## 10. 문제 해결

| 증상 | 확인 |
| --- | --- |
| `AccessDeniedException ... model access` | 콘솔에서 모델 접근·사용 사례 양식, SCP의 리전 제한, IAM `bedrock:InvokeModel` |
| `ValidationException: on-demand throughput isn’t supported` | 모델 ID 대신 추론 프로필 ID 사용 |
| 학습 잡 `AlgorithmError` | CloudWatch `/aws/sagemaker/TrainingJobs` 로그, `SM_CHANNEL_TRAIN` 경로, 하이퍼파라미터 따옴표 |
| 엔드포인트 `Failed` | `describe-endpoint`의 `FailureReason`, `/aws/sagemaker/Endpoints/…` 로그, `SAGEMAKER_SUBMIT_DIRECTORY` |
| 호출 `ModelError` | 입력 형식(2차원 배열·content-type), `model_fn` 파일 이름 |

**로컬에서 이어서 실습하기** · [RAG 평가 · 반품 규정과 챗봇의 답변 비교](../../../ai-agents/rag-evaluation/lessons/00-retrieval-and-answer.md) → [Knowledge Bases 필터 · 적용할 규정 버전 찾기](../../../ai-agents/rag-evaluation/lessons/01-metadata.md)

## 11. 확인 문제

[Bedrock 학습 지도](../../bedrock/README.md) · [AgentCore Browser로 주문 조회하기](../../../ai-agents/agentcore-browser/lessons/01-first-lookup.md) · [원격 브라우저 세션 연결](../../../ai-agents/agentcore-browser/lessons/02-remote-session.md)

1. 하루 10만 건의 짧은 분류 요청이 있을 때 Bedrock Haiku 호출과 SageMaker 실시간 엔드포인트(ml.c5.large 2대)의 월 비용을 비교해 보세요.
2. 추론 프로필 `us.`와 `global.`을 고를 때 어떤 규정·지연 요건을 확인해야 하나요?
3. 모델 호출 로그에 개인정보가 남지 않게 하려면 어떤 방법들이 있나요?
