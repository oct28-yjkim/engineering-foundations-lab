# AWS 21. CloudFront OAC + S3 + WAF — 비공개 버킷을 CDN으로만 공개하고 엣지에서 막기

[← AWS 20](20-bedrock-sagemaker.md) · [AWS 코스](../README.md) · [대응표: 트래픽 진입·엣지](../../shared/service-map/02-traffic-dns.md#cdn) · [다음: AWS 22 Control Tower →](22-control-tower-landing-zone.md)

같은 파일인데 S3 주소로 요청하면 403, CloudFront 주소로 요청하면 200이 돌아옵니다. S3 버킷은 비공개로 두고 CloudFront가 서명한 요청만 허용하는 **OAC**를 설정한 결과입니다. 이어서 캐시를 갱신하고 WAF 규칙으로 특정 요청을 차단합니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| 배포(distribution) | CloudFront에서 원본 위치와 캐시 규칙 등을 관리하는 단위입니다. `dxxxx.cloudfront.net` 같은 주소가 생깁니다. |
| 오리진 | CloudFront가 원본 파일이나 응답을 가져올 S3 버킷, ALB, HTTP 서버 등입니다. |
| OAC | CloudFront가 요청에 서명해 S3에 접근하도록 하는 설정입니다. 기존 OAI의 후속 기능입니다. |
| 캐시 정책 | 무엇을 캐시 키로 쓰고(경로·쿼리·헤더) 얼마나 보관할지. 관리형 정책 사용 권장 |
| 무효화 | 엣지 캐시에서 특정 경로를 지워 원본을 다시 가져오게 함 |
| Web ACL | WAF 규칙 묶음. CloudFront용은 **us-east-1**에 `CLOUDFRONT` 범위로 만듦 |
| 관리 규칙 그룹 | AWS가 유지하는 규칙 묶음(일반 웹 공격, 알려진 악성 입력 등) |
| 속도 기반 규칙 | IP 등 기준으로 일정 시간 요청 수가 넘으면 차단 |

## 2. 구조

**그림 21-1. 논리 구조: 엣지·WAF·OAC·버킷 정책**

```mermaid
flowchart LR
    U["사용자"] --> EDGE["CloudFront 엣지<br/>WAF Web ACL 평가"]
    EDGE -- "캐시 적중" --> U
    EDGE -- "캐시 없음: SigV4 서명(OAC)" --> S3["S3 버킷<br/>퍼블릭 차단 4종 ON<br/>버킷 정책: 이 배포 ARN만 허용"]
    X["버킷 URL 직접 접근"] -. 403 .-> S3
    EDGE -. "규칙 일치 → 403" .-> U
```

**그림 21-2. 물리 구조: 엣지 로케이션과 원본 리전**

```mermaid
flowchart TB
    USER["사용자 브라우저"]
    subgraph EDGE["CloudFront 전역 네트워크"]
        POP["엣지 로케이션 (가까운 곳)<br/>WAF 평가 + 캐시"]
        REC["리전 엣지 캐시"]
    end
    subgraph REG["원본 리전 us-east-1"]
        S3O[("S3 버킷<br/>퍼블릭 차단")]
    end
    WAFCFG["WAF Web ACL<br/>CLOUDFRONT 범위는 us-east-1에서 관리"]
    USER -->|"HTTPS"| POP
    POP -->|"캐시 없음"| REC
    REC -->|"SigV4 서명 (OAC)"| S3O
    WAFCFG -.->|"규칙 배포"| POP
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class POP,REC proc
    class S3O store
    class WAFCFG ctrl
    class USER ext
```

## 3. 동작 흐름

**그림 21-3. 동작 흐름: 요청 하나의 WAF 평가와 캐시 처리**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant W as WAF (엣지)
    participant C as CloudFront 캐시
    participant S as S3
    U->>W: GET /index.html?q=…
    W->>W: 규칙 우선순위대로: 사용자 규칙 → 속도 제한 → 관리 규칙
    alt 차단 규칙 일치
        W-->>U: 403
    else 통과
        W->>C: 캐시 키(경로 + 정책에 따른 값) 조회
        alt Hit
            C-->>U: 200 (X-Cache: Hit from cloudfront)
        else Miss
            C->>S: GET (OAC SigV4, aws:SourceArn = 배포 ARN)
            S-->>C: 200 → 캐시 저장
            C-->>U: 200 (X-Cache: Miss from cloudfront)
        end
    end
```

## 4. 실습 비용

| 리소스 | 요금 | 공식 요금 |
| --- | --- | --- |
| CloudFront | 상시 무료 한도: 월 데이터 전송 1TB·요청 1,000만 건 → 실습 0원 | [CloudFront 요금](https://aws.amazon.com/cloudfront/pricing/) |
| WAF Web ACL | **월 $5**(시간 비례) | [WAF 요금](https://aws.amazon.com/waf/pricing/) |
| WAF 규칙 3개 | 규칙당 **월 $1**(시간 비례). 관리 규칙 그룹 하나도 규칙 1개로 계산 | 같은 페이지 |
| WAF 요청 | 100만 건당 **$0.60** | 같은 페이지 |
| 무효화 | 월 경로 1,000개 무료 | CloudFront 요금 |

WAF가 시간당 약 $0.011이라 1~2시간이면 **$0.03 미만**입니다. 배포 생성·비활성화·삭제에 각각 몇 분~15분씩 걸리니 시간을 넉넉히 잡으세요. Bot Control·계정 탈취 방지 같은 유료 관리 규칙은 쓰지 않습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　원본 접근 정책 → 배포 주소와 직접 접근의 응답 차이

1. **Skydive에 요청** “이 실습에서 ‘원본 접근 정책’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 21-1. 비공개 버킷과 콘텐츠’입니다.
3. **결과 확인** **배포 주소와 직접 접근의 응답 차이**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** OAC 버킷 정책의 AWS:SourceArn 조건을 빼면 어떤 위험이 생기나요?

실행기 계획 · 기본 제외 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
lab_save SITE_BUCKET "$PREFIX-site-$ACCOUNT_ID"
cf() { aws cloudfront "$@"; }                   # CloudFront는 전역 서비스
wafcf() { local op="$1"; shift; aws wafv2 "$op" --region us-east-1 --scope CLOUDFRONT "$@"; }   # 옵션은 하위 명령 뒤에
```

### LAB 21-1. 비공개 버킷과 콘텐츠

<!-- lab: paid tier=cloud -->
```bash
aws s3api create-bucket --bucket "$SITE_BUCKET" --region us-east-1
aws s3api put-public-access-block --bucket "$SITE_BUCKET" \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-tagging --bucket "$SITE_BUCKET" --tagging "TagSet=[{Key=LabId,Value=$LAB_ID}]"
echo "<h1>site v1</h1>" > "$LAB_DIR/index.html"
aws s3 cp "$LAB_DIR/index.html" "s3://$SITE_BUCKET/index.html" --content-type text/html --cache-control "max-age=300"
```

### LAB 21-2. OAC와 배포

<!-- lab: paid tier=cloud -->
```bash
lab_save OAC_ID "$(cf create-origin-access-control --origin-access-control-config \
  "Name=$PREFIX-oac,SigningProtocol=sigv4,SigningBehavior=always,OriginAccessControlOriginType=s3" \
  --query OriginAccessControl.Id --output text)"

python3 - > "$LAB_DIR/dist.json" <<'EOF'
import json, os, time
e = os.environ
print(json.dumps({"DistributionConfig": {
  "CallerReference": f"{e['PREFIX']}-{int(time.time())}", "Comment": f"{e['PREFIX']} efl lab", "Enabled": True,
  "DefaultRootObject": "index.html", "PriceClass": "PriceClass_100", "HttpVersion": "http2and3",
  "Origins": {"Quantity": 1, "Items": [{"Id": "s3", "DomainName": f"{e['SITE_BUCKET']}.s3.us-east-1.amazonaws.com",
     "S3OriginConfig": {"OriginAccessIdentity": ""}, "OriginAccessControlId": e["OAC_ID"]}]},
  "DefaultCacheBehavior": {"TargetOriginId": "s3", "ViewerProtocolPolicy": "redirect-to-https", "Compress": True,
     "CachePolicyId": "658327ea-f89d-4fab-a63d-7e88639e58f6"}},
  "Tags": {"Items": [{"Key": "LabId", "Value": e["LAB_ID"]}]}}))
EOF
cf create-distribution-with-tags --distribution-config-with-tags "file://$LAB_DIR/dist.json" \
  --query 'Distribution.[Id,DomainName,ARN]' --output text | tee "$LAB_DIR/dist.out"
lab_save DIST_ID "$(cut -f1 "$LAB_DIR/dist.out")"
lab_save DIST_DOMAIN "$(cut -f2 "$LAB_DIR/dist.out")"
lab_save DIST_ARN "$(cut -f3 "$LAB_DIR/dist.out")"

cat > "$LAB_DIR/site-policy.json" <<EOF
{ "Version": "2012-10-17", "Statement": [{ "Sid": "CloudFrontOAC", "Effect": "Allow",
  "Principal": { "Service": "cloudfront.amazonaws.com" }, "Action": "s3:GetObject",
  "Resource": "arn:aws:s3:::$SITE_BUCKET/*",
  "Condition": { "StringEquals": { "AWS:SourceArn": "$DIST_ARN" } } }] }
EOF
aws s3api put-bucket-policy --bucket "$SITE_BUCKET" --policy "file://$LAB_DIR/site-policy.json"
cf wait distribution-deployed --id "$DIST_ID"        # 5~15분
```

`658327ea-…`는 관리형 캐시 정책 **CachingOptimized**(쿼리·쿠키·헤더를 캐시 키에서 제외)의 ID입니다. 퍼블릭 차단 4종이 켜져 있어도 이 버킷 정책은 "특정 서비스 + 특정 배포"만 허용하므로 퍼블릭 정책으로 분류되지 않습니다.

### LAB 21-3. 직접 접근 403, CDN 200, 캐시와 무효화

<!-- lab: paid tier=cloud -->
```bash
curl -s -o /dev/null -w "버킷 직접: %{http_code}\n" "https://$SITE_BUCKET.s3.us-east-1.amazonaws.com/index.html"
for i in 1 2; do curl -s -D - -o /dev/null "https://$DIST_DOMAIN/" | grep -iE '^HTTP|^x-cache|^age'; done

echo "<h1>site v2</h1>" > "$LAB_DIR/index.html"
aws s3 cp "$LAB_DIR/index.html" "s3://$SITE_BUCKET/index.html" --content-type text/html --cache-control "max-age=300"
curl -s "https://$DIST_DOMAIN/index.html"            # 아직 v1 (캐시)
INV=$(cf create-invalidation --distribution-id "$DIST_ID" --paths "/index.html" "/" --query Invalidation.Id --output text)
cf wait invalidation-completed --distribution-id "$DIST_ID" --id "$INV"
curl -s "https://$DIST_DOMAIN/index.html"            # v2
```

배포가 잦은 정적 사이트는 파일 이름에 해시를 넣고(`app.3f9c.js`) `index.html`만 짧게 캐시하면 무효화가 거의 필요 없습니다.

### LAB 21-4. WAF Web ACL (us-east-1, CLOUDFRONT 범위)

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/waf-rules.json" <<'EOF'
[
 { "Name": "block-efl-attack-query", "Priority": 0, "Action": { "Block": {} },
   "Statement": { "ByteMatchStatement": { "SearchString": "efl-attack", "FieldToMatch": { "QueryString": {} },
     "TextTransformations": [{ "Priority": 0, "Type": "URL_DECODE" }], "PositionalConstraint": "CONTAINS" } },
   "VisibilityConfig": { "SampledRequestsEnabled": true, "CloudWatchMetricsEnabled": true, "MetricName": "custom-block" } },
 { "Name": "rate-limit-ip", "Priority": 1, "Action": { "Block": {} },
   "Statement": { "RateBasedStatement": { "Limit": 100, "EvaluationWindowSec": 60, "AggregateKeyType": "IP" } },
   "VisibilityConfig": { "SampledRequestsEnabled": true, "CloudWatchMetricsEnabled": true, "MetricName": "rate-limit" } },
 { "Name": "aws-common", "Priority": 2, "OverrideAction": { "None": {} },
   "Statement": { "ManagedRuleGroupStatement": { "VendorName": "AWS", "Name": "AWSManagedRulesCommonRuleSet" } },
   "VisibilityConfig": { "SampledRequestsEnabled": true, "CloudWatchMetricsEnabled": true, "MetricName": "aws-common" } }
]
EOF
wafcf create-web-acl --name "$PREFIX-cf" --default-action Allow={} --rules "file://$LAB_DIR/waf-rules.json" \
  --visibility-config SampledRequestsEnabled=true,CloudWatchMetricsEnabled=true,MetricName="$PREFIX-cf" \
  --tags "Key=LabId,Value=$LAB_ID" --query 'Summary.[Id,ARN]' --output text | tee "$LAB_DIR/waf.out"
lab_save WAF_ID "$(cut -f1 "$LAB_DIR/waf.out")"; lab_save WAF_ARN "$(cut -f2 "$LAB_DIR/waf.out")"
```

새 규칙은 운영에서 처음엔 `Count`로 걸어 오탐을 확인한 뒤 `Block`으로 바꾸는 것이 안전합니다. 관리 규칙 그룹은 `OverrideAction: {"Count": {}}`로 그룹 전체를 관찰 모드로 둘 수 있습니다.

### LAB 21-5. 배포에 Web ACL 연결하고 차단 확인

<!-- lab: paid tier=cloud -->
```bash
set_waf() {  # set_waf <WebACL ARN 또는 빈 문자열>
  cf get-distribution-config --id "$DIST_ID" > "$LAB_DIR/dc.json"
  python3 - "$LAB_DIR/dc.json" "$1" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1])); d["DistributionConfig"]["WebACLId"] = sys.argv[2]
json.dump(d["DistributionConfig"], open(sys.argv[1] + ".new", "w"))
open(sys.argv[1] + ".etag", "w").write(d["ETag"])
EOF
  cf update-distribution --id "$DIST_ID" --if-match "$(cat "$LAB_DIR/dc.json.etag")" \
    --distribution-config "file://$LAB_DIR/dc.json.new" --query Distribution.Status --output text
}
set_waf "$WAF_ARN"
cf wait distribution-deployed --id "$DIST_ID"

curl -s -o /dev/null -w "정상: %{http_code}\n" "https://$DIST_DOMAIN/"
curl -s -o /dev/null -w "사용자 규칙: %{http_code}\n" "https://$DIST_DOMAIN/?q=efl-attack"
curl -s -o /dev/null -w "관리 규칙(XSS 흉내): %{http_code}\n" "https://$DIST_DOMAIN/?q=%3Cscript%3Ealert(1)%3C%2Fscript%3E"
for i in $(seq 1 200); do curl -s -o /dev/null "https://$DIST_DOMAIN/"; done
sleep 30; curl -s -o /dev/null -w "속도 제한 후: %{http_code}\n" "https://$DIST_DOMAIN/"     # 몇 분 안에 403

wafcf get-sampled-requests --web-acl-arn "$WAF_ARN" --rule-metric-name custom-block \
  --time-window "StartTime=$(date -u -d '-30 min' +%Y-%m-%dT%H:%M:%SZ),EndTime=$(date -u +%Y-%m-%dT%H:%M:%SZ)" --max-items 5 \
  --query 'SampledRequests[].[Action,Request.URI,Request.ClientIP]' --output text
```

속도 기반 규칙은 집계 지연이 있어 한도를 넘은 뒤 수십 초~몇 분 후에 차단이 시작되고, 요청이 줄면 자동으로 풀립니다. 전체 로그가 필요하면 WAF 로깅(이름이 `aws-waf-logs-`로 시작하는 CloudWatch 로그 그룹·S3·Firehose)을 켭니다.

## 6. GCP·Azure에서 같은 일

| 할 일 | GCP | Azure |
| --- | --- | --- |
| CDN | **Cloud CDN**(외부 애플리케이션 LB에 붙임) | **Front Door** Standard/Premium |
| 비공개 원본 | 백엔드 버킷 + 비공개 버킷 서명 요청(HMAC 키) | Premium의 **Private Link 원본**(스토리지·App Service) |
| 엣지 WAF | **Cloud Armor** 보안 정책(백엔드·엣지 정책), 사전 구성 WAF 규칙 | Front Door **WAF 정책**(관리 규칙 집합, 속도 제한) |
| 캐시 무효화 | `gcloud compute url-maps invalidate-cdn-cache` | `az afd endpoint purge` |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: 백엔드 버킷(CDN) + Cloud Armor 정책
gcloud compute backend-buckets create site-bb --gcs-bucket-name BUCKET --enable-cdn --cache-mode CACHE_ALL_STATIC
gcloud compute security-policies create site-armor --description "edge waf"
gcloud compute security-policies rules create 1000 --security-policy site-armor \
  --expression "evaluatePreconfiguredExpr('xss-v33-stable')" --action deny-403
gcloud compute security-policies rules create 2000 --security-policy site-armor --src-ip-ranges "*" \
  --action throttle --rate-limit-threshold-count 100 --rate-limit-threshold-interval-sec 60 \
  --conform-action allow --exceed-action deny-429 --enforce-on-key IP
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: Front Door 프로필·엔드포인트, 캐시 비우기 (az afd는 cdn 확장, CLI 2.85 이상)
az extension add --name cdn --upgrade
az afd profile create -g efl-lab --profile-name efl-fd --sku Premium_AzureFrontDoor
az afd endpoint create -g efl-lab --profile-name efl-fd --endpoint-name efl-site --enabled-state Enabled
az afd endpoint purge -g efl-lab --profile-name efl-fd --endpoint-name efl-site --content-paths "/index.html"
```

## 7. 정리

배포는 **비활성화 → 배포 완료 대기 → 삭제** 순서라 15~30분 걸립니다. `cleanup-services.sh`가 이 순서를 처리합니다. 수동으로 할 때:

<!-- lab: paid tier=cloud -->
```bash
set_waf ""; cf wait distribution-deployed --id "$DIST_ID"
LOCK=$(wafcf get-web-acl --name "$PREFIX-cf" --id "$WAF_ID" --query LockToken --output text)
wafcf delete-web-acl --name "$PREFIX-cf" --id "$WAF_ID" --lock-token "$LOCK"
cf get-distribution-config --id "$DIST_ID" > "$LAB_DIR/dc.json"
python3 -c "import json,sys;d=json.load(open('$LAB_DIR/dc.json'));c=d['DistributionConfig'];c['Enabled']=False;json.dump(c,open('$LAB_DIR/dc-off.json','w'));print(d['ETag'])" > "$LAB_DIR/etag"
cf update-distribution --id "$DIST_ID" --if-match "$(cat "$LAB_DIR/etag")" --distribution-config "file://$LAB_DIR/dc-off.json" >/dev/null
cf wait distribution-deployed --id "$DIST_ID"
cf delete-distribution --id "$DIST_ID" --if-match "$(cf get-distribution --id "$DIST_ID" --query ETag --output text)"
cf delete-origin-access-control --id "$OAC_ID" --if-match "$(cf get-origin-access-control --id "$OAC_ID" --query ETag --output text)"
aws s3 rb "s3://$SITE_BUCKET" --force
```

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| WAF 리전 | CloudFront용 Web ACL은 us-east-1·`CLOUDFRONT` 범위만. ALB·API Gateway용은 해당 리전·`REGIONAL` |
| ACM 인증서 리전 | 사용자 도메인용 인증서도 **us-east-1**에서 발급해야 CloudFront에 붙음 |
| OAC와 KMS | SSE-KMS 버킷이면 KMS 키 정책에 `cloudfront.amazonaws.com` + 배포 ARN 조건 추가 |
| 버킷 정책 순서 | 배포 ARN이 있어야 정책을 쓸 수 있음 → 배포 생성 후 정책 적용 |
| 정적 웹 사이트 엔드포인트 | S3 웹 사이트 엔드포인트(`s3-website`)는 OAC 미지원(커스텀 오리진) |
| 삭제 시간 | 비활성화·전파 대기 후에만 삭제 가능 |
| 오탐 | 관리 규칙이 정상 요청(큰 본문, 특정 쿼리)을 막을 수 있음 → Count로 관찰, 규칙별 `RuleActionOverrides` |

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| CDN도 403 `AccessDenied` | 버킷 정책의 `AWS:SourceArn`(배포 ARN), 오리진 도메인이 리전 엔드포인트인지, OAC ID 연결 |
| 루트(`/`)만 403 | `DefaultRootObject` 누락 |
| 바뀐 내용이 안 보임 | `x-cache: Hit`, `Cache-Control` 값, 무효화 상태 |
| WAF가 안 막음 | 배포의 `WebACLId`, 배포 상태 `Deployed`, 규칙 우선순위, Count 모드 여부 |
| 속도 제한이 안 걸림 | 한도·평가 창, 집계 지연, NAT 뒤 여러 사용자가 한 IP로 보이는 경우(반대로 과차단) |

## 10. 확인 문제

1. OAC 버킷 정책의 `AWS:SourceArn` 조건을 빼면 어떤 위험이 생기나요?
2. ALB 앞에 CloudFront를 둘 때 사용자가 ALB에 직접 접근하지 못하게 하는 방법 두 가지는? (관리형 접두사 목록, 사용자 지정 헤더 + ALB 규칙, VPC 오리진)
3. 같은 WAF 규칙을 ALB에도 쓰려면 Web ACL을 어떻게 만들어야 하나요?
