# AWS 11. 가중치 DNS 단계 전환 — 옛 경로(NLB→ALB)에서 새 경로(ALB 직결)로

[← AWS 10](10-nlb-alb.md) · [AWS 코스](../README.md) · [대응표: 가중치 DNS](../../shared/service-map/02-traffic-dns.md#weighted-dns) · [다음: AWS 12 Flow Logs·Reachability →](12-flowlogs-reachability.md)

서비스 주소 `app.lab.internal`은 유지하면서 10강의 기존 경로에서 새 경로로 옮깁니다. Route 53이 두 주소 중 하나를 선택할 가중치를 100/0 → 90/10 → 50/50 → 0/100으로 바꾸고, 단계마다 blue와 green의 실제 응답 비율을 셉니다. 전환을 되돌렸을 때의 응답도 확인합니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| 사설 호스팅 영역 | 연결된 VPC에서 사용할 내부 도메인과 DNS 레코드를 관리합니다. |
| 가중치 레코드 | 같은 이름에 여러 응답을 등록하고 각 응답이 선택될 비율을 가중치로 정합니다. |
| `SetIdentifier` | 같은 도메인의 레코드를 구별하는 값입니다. 여기서는 old와 new로 구분합니다. |
| TTL | 리졸버가 답을 기억하는 시간. 바꾼 가중치는 **TTL이 지나야** 반영 |
| VPC 리졸버 | VPC 안에서 DNS를 물어보는 곳(VPC CIDR +2 주소). 답을 TTL 동안 캐시 |
| 별칭(alias) 레코드 | AWS 리소스(ALB·NLB)를 가리키는 Route 53 전용 레코드. 대상 헬스를 볼 수 있음 |

## 2. 구조

**그림 11-1. 논리 구조: 사설 영역의 가중치 레코드**

```mermaid
flowchart LR
    P["probe Lambda (spoke-a)"] --> R["VPC 리졸버"]
    R --> Z["사설 영역 lab.internal<br/>(spoke-a VPC에 연결)"]
    Z -- "app → old (가중치 W1)" --> NLB["NLB → ALB blue"]
    Z -- "app → new (가중치 W2)" --> G["ALB green"]
```

**그림 11-2. 물리 구조: 쿼리가 오가는 위치**

```mermaid
flowchart TB
    subgraph REGION["리전 us-east-1"]
        subgraph SPA["spoke-a VPC 10.31/16"]
            PROBE["probe Lambda ENI"]
            RES["VPC 리졸버<br/>10.31.0.2 (VPC+2)"]
        end
        subgraph SHV["shared VPC 10.30/16"]
            NLB["NLB → ALB blue<br/>AZ별 IP"]
            ALBG["ALB green"]
        end
    end
    R53["Route 53 사설 호스팅 영역<br/>lab.internal (전역 서비스)"]
    PROBE -->|"DNS 쿼리 UDP 53"| RES
    RES -->|"연결된 영역 조회"| R53
    PROBE -->|"TGW로 HTTP (W1)"| NLB
    PROBE -->|"TGW로 HTTP (W2)"| ALBG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class PROBE,RES,NLB,ALBG proc
    class R53 ctrl
```

## 3. 동작 흐름

**그림 11-3. 동작 흐름: 가중치를 옮기며 전환하기**

```mermaid
sequenceDiagram
    autonumber
    participant P as probe Lambda
    participant R as VPC 리졸버(캐시)
    participant Z as Route 53 사설 영역
    P->>R: app.lab.internal ?
    alt 캐시에 있음(TTL 안)
        R-->>P: 기억해 둔 답 그대로
    else 캐시 없음
        R->>Z: 질의
        Z->>Z: old W1, new W2 → 확률 W/(W1+W2)로 하나 선택
        Z-->>R: CNAME → NLB 또는 ALB green (TTL 5초)
        R-->>P: 답
    end
    P->>P: 받은 이름으로 HTTP 호출 → blue 또는 green
```

같은 리졸버를 쓰는 클라이언트는 TTL 동안 같은 답을 받습니다. 그래서 이 LAB은 TTL을 5초로 짧게 하고 1초 간격으로 여러 번 호출해 비율을 봅니다. 실제 서비스는 클라이언트(파드·노드)가 많아 비율이 더 고르게 나옵니다.

## 4. 실습 비용

| 리소스 | 요금(us-east-1) | 공식 요금 |
| --- | --- | --- |
| 사설 호스팅 영역 | **월 $0.50** (만들고 12시간 안에 지우면 청구 안 됨) | [Route 53 요금](https://aws.amazon.com/route53/pricing/) |
| DNS 쿼리 | 백만 건당 $0.40(실습 수백 건 → 0원에 가까움) | 같은 페이지 |
| ALB green | $0.0225/시간 + LCU | [ELB 요금](https://aws.amazon.com/elasticloadbalancing/pricing/) |
| 09·10 리소스 | TGW $0.15/시간 + ALB·NLB $0.045/시간 (계속) | — |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　레코드 가중치와 캐시 → 여러 번 관측한 응답 분포

1. **Skydive에 요청** “이 실습에서 ‘레코드 가중치와 캐시’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 11-1. 새 경로: ALB green’입니다.
3. **결과 확인** **여러 번 관측한 응답 분포**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** TTL 60초인 레코드를 10%로 바꾼 직후 1분 동안 새 경로 요청이 0건입니다. 정상인가요?

실행기 계획 · 기본 제외 10 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
echo "NLB=$NLB_DNS"         # 10에서 저장
```

### LAB 11-1. 새 경로: ALB green

`mk_backend`·`mk_alb`는 10에서 본 함수로, `net.sh`에 들어 있습니다.

<!-- lab: paid tier=cloud -->
```bash
mk_backend green
mk_alb green
probe "http://$ALB_GREEN_DNS/" 5      # {"counts": {"green": 5}}
```

### LAB 11-2. 사설 호스팅 영역

<!-- lab: paid tier=cloud -->
```bash
ZONE_ID=$(aws route53 create-hosted-zone --name lab.internal --caller-reference "$PREFIX-$(date +%s)" \
  --vpc "VPCRegion=$AWS_REGION,VPCId=$VPC_A" --hosted-zone-config "Comment=efl lab,PrivateZone=true" \
  --query HostedZone.Id --output text | sed 's#/hostedzone/##')
lab_save ZONE_ID "$ZONE_ID"
aws route53 get-hosted-zone --id "$ZONE_ID" --query 'VPCs[].VPCId' --output text
```

다른 VPC(spoke-b, shared)에서도 이 이름을 써야 하면 `aws route53 associate-vpc-with-hosted-zone --hosted-zone-id "$ZONE_ID" --vpc VPCRegion=$AWS_REGION,VPCId=$VPC_B`로 연결합니다. 다른 계정 VPC는 `create-vpc-association-authorization` → 상대 계정에서 연결.

### LAB 11-3. 가중치 레코드와 전환 함수

<!-- lab: paid tier=cloud -->
```bash
set_weights() {  # set_weights 옛경로가중치 새경로가중치
  cat > "$LAB_DIR/weights.json" <<EOF
{ "Comment": "efl cutover old=$1 new=$2",
  "Changes": [
    { "Action": "UPSERT", "ResourceRecordSet": { "Name": "app.lab.internal", "Type": "CNAME",
        "SetIdentifier": "old", "Weight": $1, "TTL": 5, "ResourceRecords": [{ "Value": "$NLB_DNS" }] } },
    { "Action": "UPSERT", "ResourceRecordSet": { "Name": "app.lab.internal", "Type": "CNAME",
        "SetIdentifier": "new", "Weight": $2, "TTL": 5, "ResourceRecords": [{ "Value": "$ALB_GREEN_DNS" }] } } ] }
EOF
  local cid
  cid=$(aws route53 change-resource-record-sets --hosted-zone-id "$ZONE_ID" --change-batch "file://$LAB_DIR/weights.json" \
    --query ChangeInfo.Id --output text)
  aws route53 wait resource-record-sets-changed --id "$cid"
  echo "가중치 old=$1 new=$2 반영(INSYNC). TTL 5초 기다림"; sleep 6
}
show_records() {
  aws route53 list-resource-record-sets --hosted-zone-id "$ZONE_ID" \
    --query "ResourceRecordSets[?Name=='app.lab.internal.'].[SetIdentifier,Weight,TTL,ResourceRecords[0].Value]" --output table
}
```

### LAB 11-4. 단계별 전환

<!-- lab: paid tier=cloud -->
```bash
# 0단계: 새 경로를 가중치 0으로 미리 만들어 둠 → 아무 변화 없음
set_weights 100 0; show_records
probe "http://app.lab.internal/" 20 1        # blue 20

# 1단계: 10%
set_weights 90 10
probe "http://app.lab.internal/" 60 1        # 대략 blue 50~58, green 2~10 (TTL 5초라 답이 약 12번만 바뀜)

# 2단계: 50%
set_weights 50 50
probe "http://app.lab.internal/" 60 1

# 3단계: 전부 새 경로
set_weights 0 100
probe "http://app.lab.internal/" 20 1        # green 20
```

단계 사이에 운영에서 보는 지표: 새 ALB의 `HTTPCode_Target_5XX_Count`·`TargetResponseTime`, 옛 NLB의 `ActiveFlowCount`가 줄어드는지.

<!-- lab: paid tier=cloud -->
```bash
aws cloudwatch get-metric-statistics --namespace AWS/ApplicationELB --metric-name RequestCount \
  --dimensions "Name=LoadBalancer,Value=$(echo "$ALB_GREEN_ARN" | cut -d/ -f2-4)" \
  --start-time "$(date -u -d '-15 min' +%Y-%m-%dT%H:%M:%SZ)" --end-time "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  --period 60 --statistics Sum --query 'sort_by(Datapoints,&Timestamp)[].[Timestamp,Sum]' --output text
```

### LAB 11-5. 롤백

새 경로에서 오류가 났다고 가정하고 되돌립니다. 롤백도 **TTL만큼** 걸린다는 점이 중요합니다. 운영에서 TTL이 300초였다면 롤백에 최대 5분이 걸립니다.

<!-- lab: paid tier=cloud -->
```bash
set_weights 100 0
probe "http://app.lab.internal/" 20 1        # blue 20
```

### 운영 변형: 별칭 레코드와 대상 헬스

CNAME 대신 **별칭(alias) A 레코드**를 쓰면 쿼리 요금이 없고, `EvaluateTargetHealth`로 대상이 모두 비정상인 ALB·NLB를 자동으로 답에서 뺍니다. 대신 TTL은 대상(ALB·NLB)의 60초로 고정됩니다. Route 53 헬스 체커는 인터넷에서 오기 때문에 사설 IP는 직접 검사할 수 없어서, 사설 영역에서는 이 대상 헬스나 CloudWatch 경보 기반 헬스 체크를 씁니다.

```json
{ "Action": "UPSERT", "ResourceRecordSet": { "Name": "app.lab.internal", "Type": "A", "SetIdentifier": "new", "Weight": 10,
    "AliasTarget": { "HostedZoneId": "<ALB의 CanonicalHostedZoneId>", "DNSName": "<ALB DNS 이름>", "EvaluateTargetHealth": true } } }
```

## 6. GCP·Azure에서 같은 일

| 하는 일 | GCP Cloud DNS | Azure |
| --- | --- | --- |
| 사설 영역 가중치 | WRR 정책(가중치 0~1000), 사설 영역 지원 | **사설 DNS는 가중치 없음** |
| 헬스 연동 | 사설 영역에서 내부 LB 헬스 체크 | — |
| 대안 | — | 공개 엔드포인트는 Traffic Manager 가중치, 내부는 Application Gateway·서비스 메시 가중치 |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: 사설 영역 + WRR 레코드 (A 레코드에 내부 LB IP)
gcloud dns managed-zones create lab-internal --dns-name lab.internal. --visibility private \
  --networks spoke-a --description "efl lab"
gcloud dns record-sets create app.lab.internal. --zone lab-internal --type A --ttl 5 \
  --routing-policy-type WRR --routing-policy-data "90=10.30.0.50;10=10.30.0.60"
gcloud dns record-sets update app.lab.internal. --zone lab-internal --type A --ttl 5 \
  --routing-policy-type WRR --routing-policy-data "50=10.30.0.50;50=10.30.0.60"
gcloud dns record-sets describe app.lab.internal. --zone lab-internal --type A
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: 공개 서비스의 가중치 전환은 Traffic Manager (사설 IP 대상 불가)
az network traffic-manager profile create -g efl-lab -n efl-tm --routing-method Weighted \
  --unique-dns-name "efl-$RANDOM" --ttl 30 --protocol HTTP --port 80 --path /
az network traffic-manager endpoint create -g efl-lab --profile-name efl-tm -n old \
  --type externalEndpoints --target old.example.com --weight 90
az network traffic-manager endpoint create -g efl-lab --profile-name efl-tm -n new \
  --type externalEndpoints --target new.example.com --weight 10
az network traffic-manager endpoint update -g efl-lab --profile-name efl-tm -n new --type externalEndpoints --weight 50
```

## 7. 정리

<!-- lab: paid tier=cloud -->
```bash
# 레코드를 지워야 영역을 지울 수 있음 (DELETE는 현재 값과 정확히 같아야 함)
sed 's/"UPSERT"/"DELETE"/g' "$LAB_DIR/weights.json" > "$LAB_DIR/weights-del.json"
aws route53 change-resource-record-sets --hosted-zone-id "$ZONE_ID" --change-batch "file://$LAB_DIR/weights-del.json"
aws route53 delete-hosted-zone --id "$ZONE_ID"
```

ALB green·Lambda는 12를 이어서 하면 남겨 두고, 그만하면 `bash managed-cloud/aws/labs/cleanup-scenarios.sh`.

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| TTL만큼 늦음 | 전환·롤백 모두. 전환 전날 TTL을 낮추고 기존 TTL만큼 기다리기 |
| 오래 붙어 있는 연결 | HTTP keep-alive·gRPC·DB 연결은 DNS를 다시 안 봄 → 옛 경로에 계속 남음. 옛 경로 지표가 0이 될 때까지 유지 |
| JVM 등 자체 DNS 캐시 | 애플리케이션 런타임이 TTL을 무시하고 오래 캐시할 수 있음 |
| 가중치 0 | 모든 레코드가 0이면 균등 분배. 하나만 0이면 그 레코드는 안 나감 |
| 사설 영역 헬스 체크 | Route 53 헬스 체커는 사설 IP에 못 닿음 → 별칭 대상 헬스·경보 기반 |
| 레코드 유형 섞기 | 같은 이름에 가중치 CNAME과 단순 A를 함께 둘 수 없음 |

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| probe가 `ERROR gaierror` | 영역이 spoke-a VPC에 연결됐나, VPC DNS 지원·호스트 이름 속성 |
| 가중치를 바꿨는데 비율이 그대로 | `wait resource-record-sets-changed`, TTL, 호출 간격이 TTL보다 짧은지 |
| green만 `ERROR timeout` | ALB green SG(PL internal), TGW 경로 |

## 10. 확인 문제

1. TTL 60초인 레코드를 10%로 바꾼 직후 1분 동안 새 경로 요청이 0건입니다. 정상인가요?
2. 별칭 레코드 + `EvaluateTargetHealth`가 CNAME 방식보다 롤백에 유리한 상황은?
3. Azure로 같은 내부 서비스를 옮긴다면 단계적 전환을 어디에서 하겠습니까?
