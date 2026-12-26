# AWS 12. Flow Logs·Reachability Analyzer로 "통신이 안 돼요" 원인 찾기

[← AWS 11](11-weighted-dns-cutover.md) · [AWS 코스](../README.md) · [대응표: Flow Logs·경로 분석](../../shared/service-map/01-network.md#flow-logs) · [다음: AWS 13 CloudTrail 조사 →](13-cloudtrail-investigation.md)

09~10강에서 잘되던 요청이 시간 초과로 끝납니다. **Flow Logs**로 실제 트래픽이 거부된 지점을 찾고 **Reachability Analyzer**로 어떤 설정이 막았는지 확인합니다. 삭제된 spoke-a 대역을 복구한 뒤 다시 요청합니다. 누가 목록을 바꿨는지는 [AWS 13](13-cloudtrail-investigation.md)에서 조사합니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| Flow Logs | 실제로 관측한 네트워크 통신의 출발지, 목적지, 포트, 허용 여부 등을 요약한 기록입니다. |
| `action` | 보안 그룹과 네트워크 ACL이 통신을 허용했는지(ACCEPT), 거부했는지(REJECT) 나타냅니다. |
| `flow-direction` | 이 ENI 기준 ingress(들어옴) / egress(나감) |
| TGW Flow Logs | TGW를 지나간 트래픽 기록. 계정·VPC 사이 흐름 확인 |
| Logs Insights | CloudWatch Logs를 SQL 비슷한 문법으로 검색 |
| Reachability Analyzer | 현재 네트워크 설정을 분석해 목적지까지 연결할 수 있는지, 어느 설정이 연결을 막는지 알려 줍니다. |
| Prefix List 버전 | 목록을 고칠 때마다 버전이 올라가고, 이전 버전으로 되돌릴 수 있음 |

두 도구는 서로 보완합니다. Flow Logs는 "막혔다"는 사실과 위치를, Reachability Analyzer는 "왜 막혔나(어느 SG·경로)"를 알려 줍니다.

## 2. 구조

**그림 12-1. 물리 구조: 패킷 경로와 흐름 로그가 기록되는 곳**

```mermaid
flowchart LR
    P["probe Lambda<br/>spoke-a 10.31.x"] -- TGW --> NLB["NLB ENI<br/>SG: PL internal"]
    NLB --> ALB["ALB blue"]
    PL["PL internal<br/>10.30 / 10.31 / 10.32"] -.참조.-> NLB
    subgraph Logs["CloudWatch Logs /efl/LAB_ID/flowlogs"]
        F1["shared VPC 흐름"] 
        F2["spoke-a VPC 흐름"]
        F3["TGW 흐름"]
    end
    NLB -.기록.-> F1
    P -.기록.-> F2
```

**그림 12-2. 논리 구조: 흐름 로그와 Reachability Analyzer 객체**

```mermaid
flowchart LR
    FLOW["흐름 로그 설정<br/>대상: VPC · 서브넷 · ENI · TGW"] -->|"전송"| LG[("로그 그룹")]
    LG -->|"ENI마다"| LS[("로그 스트림")]
    LS -->|"한 줄"| REC["레코드<br/>srcaddr · dstaddr · dstport · action ACCEPT/REJECT"]
    PATH["네트워크 경로<br/>출발 ENI → 목적 ENI · 포트"] -->|"실행"| ANA["분석 (analysis)"]
    ANA -->|"막힌 곳"| EXP["설명<br/>보안 그룹 · NACL · 라우팅"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class LG,LS store
```

## 3. 장애 처리 흐름

**그림 12-3. 동작 흐름: 연결이 안 될 때 원인 찾기**

```mermaid
sequenceDiagram
    autonumber
    participant Op as 운영자
    participant FL as Flow Logs(Insights)
    participant RA as Reachability Analyzer
    participant PL as Prefix List
    Op->>Op: 증상: spoke-a → app 타임아웃
    Op->>FL: dstport=80, action=REJECT 검색
    FL-->>Op: NLB ENI에서 src 10.31.x ingress REJECT
    Op->>RA: spoke-a ENI → shared ENI tcp 80 분석
    RA-->>Op: 경로 없음, 막은 곳 = SG(PL 참조)
    Op->>PL: 버전 기록 확인 → 직전 버전에 10.31/16 있음
    Op->>PL: restore-managed-prefix-list-version
    Op->>FL: ACCEPT로 바뀐 것 확인, RA 재분석 → 경로 있음
```

## 4. 실습 비용

| 리소스 | 요금(us-east-1) | 공식 요금 |
| --- | --- | --- |
| Flow Logs → CloudWatch Logs | 수집(vended) **GB당 $0.50**, 저장 GB-월 $0.03 (실습량 수 MB → 1센트 미만) | [CloudWatch 요금](https://aws.amazon.com/cloudwatch/pricing/) |
| Logs Insights | 스캔 GB당 $0.005 | 같은 페이지 |
| Reachability Analyzer | **분석 1회 $0.10** (이 LAB 3~4회) | [VPC 요금](https://aws.amazon.com/vpc/pricing/) |
| 09~11 리소스 | TGW $0.15/시간 + ALB 2·NLB 1 약 $0.07/시간 (계속) | — |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　흐름 로그와 경로 분석 결과 → 실제 거절과 설정상 단절 위치

1. **Skydive에 요청** “이 실습에서 ‘흐름 로그와 경로 분석 결과’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 12-1. Flow Logs 켜기 (VPC 2개 + TGW)’입니다.
3. **결과 확인** **실제 거절과 설정상 단절 위치**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** SG 규칙이 바뀌지 않았는데 통신이 끊겼습니다. 의심할 수 있는 "참조 대상" 두 가지는?

실행기 계획 · 기본 제외 13 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
echo "NLB=$NLB_DNS PL=$PL_INTERNAL TGW=$TGW_ID"
```

### LAB 12-1. Flow Logs 켜기 (VPC 2개 + TGW)

<!-- lab: paid tier=cloud -->
```bash
FLOW_LG="/efl/$LAB_ID/flowlogs"; lab_save FLOW_LG "$FLOW_LG"
aws logs create-log-group --log-group-name "$FLOW_LG" --tags "LabId=$LAB_ID"
aws logs put-retention-policy --log-group-name "$FLOW_LG" --retention-in-days 1     # 보존 기간을 꼭 정하기

cat > "$LAB_DIR/flow-trust.json" <<'EOF'
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Principal": { "Service": "vpc-flow-logs.amazonaws.com" }, "Action": "sts:AssumeRole" }] }
EOF
cat > "$LAB_DIR/flow-perm.json" <<'EOF'
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow",
    "Action": ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogGroups", "logs:DescribeLogStreams"],
    "Resource": "*" }] }
EOF
FLOW_ROLE_ARN=$(aws iam create-role --role-name "$PREFIX-flowlogs" --assume-role-policy-document "file://$LAB_DIR/flow-trust.json" \
  --tags "Key=LabId,Value=$LAB_ID" --query Role.Arn --output text)
aws iam put-role-policy --role-name "$PREFIX-flowlogs" --policy-name deliver --policy-document "file://$LAB_DIR/flow-perm.json"
lab_save FLOW_ROLE_ARN "$FLOW_ROLE_ARN"
sleep 10

# 사용자 형식: 판단에 필요한 필드만, 순서를 고정해 두면 검색이 쉬움
FMT='${interface-id} ${srcaddr} ${dstaddr} ${srcport} ${dstport} ${protocol} ${packets} ${action} ${flow-direction} ${log-status}'
aws ec2 create-flow-logs --resource-type VPC --resource-ids "$VPC_SHARED" "$VPC_A" --traffic-type ALL \
  --log-destination-type cloud-watch-logs --log-group-name "$FLOW_LG" --deliver-logs-permission-arn "$FLOW_ROLE_ARN" \
  --log-format "$FMT" --max-aggregation-interval 60 --tag-specifications "$(tagspec vpc-flow-log)"
aws ec2 create-flow-logs --resource-type TransitGateway --resource-ids "$TGW_ID" \
  --log-destination-type cloud-watch-logs --log-group-name "$FLOW_LG" --deliver-logs-permission-arn "$FLOW_ROLE_ARN" \
  --max-aggregation-interval 60 --tag-specifications "$(tagspec vpc-flow-log)"
aws ec2 describe-flow-logs --filter "Name=log-group-name,Values=$FLOW_LG" \
  --query 'FlowLogs[].[ResourceId,FlowLogStatus,DeliverLogsStatus]' --output text
```

### LAB 12-2. 정상 상태 기록

<!-- lab: paid tier=cloud -->
```bash
probe "http://$NLB_DNS/" 20 1        # blue 20
NLB_IPS=$(aws ec2 describe-network-interfaces --filters "Name=description,Values=ELB net/$PREFIX-nlb/*" \
  --query 'NetworkInterfaces[].PrivateIpAddress' --output text); echo "NLB IP: $NLB_IPS"
PL_GOOD=$(pl_version "$PL_INTERNAL"); lab_save PL_GOOD "$PL_GOOD"; echo "정상 버전: $PL_GOOD"
```

### LAB 12-3. 장애 만들기: 대역 목록에서 spoke-a 삭제

"안 쓰는 대역 정리" 같은 작업 중 실수로 한 줄이 지워졌다고 가정합니다.

<!-- lab: paid tier=cloud -->
```bash
aws ec2 modify-managed-prefix-list --prefix-list-id "$PL_INTERNAL" --current-version "$PL_GOOD" \
  --remove-entries Cidr=10.31.0.0/16
sleep 15
probe "http://$NLB_DNS/" 10 1        # ERROR timeout 10
probe "http://$ALB_GREEN_DNS/" 5     # ALB도 같은 목록을 참조 → 함께 실패
```

### LAB 12-4. Flow Logs로 막힌 위치 찾기

Flow Logs는 집계 간격(60초) + 전달 지연으로 **2~5분 뒤**에 보입니다.

<!-- lab: paid tier=cloud -->
```bash
sleep 180
insights() {  # insights "쿼리" [분] : 최근 N분(기본 15) Logs Insights 결과
  local qid
  qid=$(aws logs start-query --log-group-name "$FLOW_LG" \
    --start-time $(( $(date +%s) - ${2:-15} * 60 )) --end-time "$(date +%s)" --query-string "$1" --query queryId --output text)
  sleep 10
  aws logs get-query-results --query-id "$qid" --query 'results[].[*][].value' --output text
}
# VPC 흐름은 사용자 형식, TGW 흐름은 기본 형식이라 스트림 이름으로 구분
insights 'filter @logStream like /^eni-/
| parse @message "* * * * * * * * * *" as eni, src, dst, sport, dport, proto, pkts, action, dir, st
| filter dport = "80" and action = "REJECT"
| stats count(*) as n by eni, src, dst, dir | sort n desc | limit 10'
```

결과에 `src`가 10.31.x(probe Lambda), `dst`가 NLB IP, `dir`가 ingress인 REJECT가 보입니다. 그 ENI가 누구인지 확인합니다.

<!-- lab: paid tier=cloud -->
```bash
BAD_ENI=eni-여기에결과값
aws ec2 describe-network-interfaces --network-interface-ids "$BAD_ENI" \
  --query 'NetworkInterfaces[0].[Description,InterfaceType,Groups[].GroupId]' --output text   # ELB net/...-nlb/..., SG_NLB
```

TGW 흐름에는 패킷이 TGW를 **통과했다는** 기록이 남습니다. 즉 경로(09)는 살아 있고 목적지 SG에서 막혔다는 뜻입니다.

<!-- lab: paid tier=cloud -->
```bash
insights 'filter @logStream like /tgw/ | filter @message like /10\.31\./ | limit 5'
```

### LAB 12-5. Reachability Analyzer로 막은 설정 찾기

<!-- lab: paid tier=cloud -->
```bash
reach broken-a-to-shared "$ENI_A" "$ENI_SHARED" 80
# 경로 있음=False, 막힌 이유: 목적지 SG(SG_SHARED)가 출발지 10.31.x를 허용하지 않음

reach broken-a-to-nlb "$ENI_A" "$(echo "$NLB_IPS" | cut -f1)" 80
# 목적지를 IP로 지정. 경로상 구성 요소와 막힌 SG(SG_NLB) 확인
```

SG 규칙 자체는 바뀌지 않았는데(여전히 "PL internal에서 TCP 80 허용") 막혔다면, **참조하는 목록의 내용**이 바뀐 것입니다. 목록 버전 기록을 봅니다.

<!-- lab: paid tier=cloud -->
```bash
aws ec2 describe-managed-prefix-lists --prefix-list-ids "$PL_INTERNAL" --query 'PrefixLists[0].[Version,StateMessage]' --output text
aws ec2 get-managed-prefix-list-entries --prefix-list-id "$PL_INTERNAL" --query 'Entries[].Cidr' --output text
aws ec2 get-managed-prefix-list-entries --prefix-list-id "$PL_INTERNAL" --target-version "$PL_GOOD" --query 'Entries[].Cidr' --output text
# 어느 SG·라우팅 표가 이 목록을 참조하나 = 영향 범위
aws ec2 get-managed-prefix-list-associations --prefix-list-id "$PL_INTERNAL" --query 'PrefixListAssociations[].ResourceId' --output text
```

### LAB 12-6. 복구와 재확인

<!-- lab: paid tier=cloud -->
```bash
aws ec2 restore-managed-prefix-list-version --prefix-list-id "$PL_INTERNAL" \
  --previous-version "$PL_GOOD" --current-version "$(pl_version "$PL_INTERNAL")"
sleep 15
probe "http://$NLB_DNS/" 10 1               # blue 10
reach fixed-a-to-shared "$ENI_A" "$ENI_SHARED" 80     # 경로 있음=True
```

복구 후 5분쯤 지나 12-4 쿼리의 `action = "REJECT"`를 `"ACCEPT"`로 바꿔 실행하면 같은 출발지의 ACCEPT가 보입니다.

### 장애 보고에 남길 것

| 항목 | 이 LAB의 값 |
| --- | --- |
| 증상·시작 시각 | 12-3 시각, spoke-a → app 타임아웃 |
| 영향 범위 | `get-managed-prefix-list-associations` 결과(SG·라우팅 표 목록) |
| 원인 | PL internal 버전 N에서 10.31/16 삭제 |
| 근거 | Flow Logs REJECT(NLB ENI), Reachability 설명, 목록 버전 비교 |
| 복구 | 버전 복원, 시각 |
| 누가·왜 | [AWS 13](13-cloudtrail-investigation.md)의 CloudTrail `ModifyManagedPrefixList` 이벤트 |
| 재발 방지 | 목록 변경을 Terraform PR로만, 변경 전 Reachability 분석, SCP·IAM으로 콘솔 직접 수정 제한 |

## 6. GCP·Azure에서 같은 일

| 하는 일 | GCP | Azure |
| --- | --- | --- |
| 흐름 기록 | 서브넷 Flow Logs(샘플링) → Cloud Logging | VNet 흐름 로그 → 스토리지 계정, Traffic Analytics |
| 설정 분석 | Connectivity Tests(재실행 가능) | IP 흐름 확인·다음 홉·연결 문제 해결 |
| 목록 롤백 | 주소 그룹은 버전 없음 → IaC로 | IP 그룹 버전 없음 → IaC로 |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: 서브넷 흐름 로그 켜기, 거부 흐름 검색, 연결 테스트 재실행
gcloud compute networks subnets update shared-a --region asia-northeast3 --enable-flow-logs \
  --logging-flow-sampling 1.0 --logging-aggregation-interval interval-5-sec --logging-metadata include-all
gcloud logging read 'logName:"compute.googleapis.com%2Fvpc_flows" AND jsonPayload.connection.dest_port=80' \
  --freshness 15m --limit 5 --format 'table(timestamp,jsonPayload.connection.src_ip,jsonPayload.connection.dest_ip)'
gcloud network-management connectivity-tests rerun a-to-shared
gcloud network-management connectivity-tests describe a-to-shared --format 'value(reachabilityDetails.result)'
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: VNet 흐름 로그, NSG가 허용하는지(IP 흐름 확인), 다음 홉
az network watcher flow-log create -g efl-lab -n hub-flow --location koreacentral --vnet hub \
  --storage-account eflflowlogs --enabled true --retention 1
az network watcher test-ip-flow -g efl-lab --vm efl-vm --direction Inbound --protocol TCP \
  --local 10.40.0.4:80 --remote 10.41.0.4:50000
az network watcher show-next-hop -g efl-lab --vm efl-vm --source-ip 10.40.0.4 --dest-ip 10.41.0.4
```

Azure의 IP 흐름 확인·다음 홉은 **VM이 있어야** 분석할 수 있습니다(ENI만으로 분석하는 AWS와 다름).

## 7. 정리

13을 이어서 하면 남겨 둡니다. 그만하면 `bash managed-cloud/aws/labs/cleanup-scenarios.sh`. Flow Logs만 끄려면:

<!-- lab: paid tier=cloud -->
```bash
for f in $(aws ec2 describe-flow-logs --filter "Name=log-group-name,Values=$FLOW_LG" --query 'FlowLogs[].FlowLogId' --output text); do
  aws ec2 delete-flow-logs --flow-log-ids "$f"; done
aws logs delete-log-group --log-group-name "$FLOW_LG"
```

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 실시간 아님 | 집계 1분 + 전달 지연. 장애 직후 바로 안 보여도 기다리기 |
| 형식은 생성 후 못 바꿈 | 필드를 추가하려면 새 Flow Log를 만들고 옛 것을 삭제 |
| 기록 안 되는 트래픽 | VPC 리졸버(DNS), 메타데이터(169.254.169.254), DHCP, Windows 라이선스 활성화 |
| SG는 상태 저장 | 응답 패킷은 별도 규칙 없이 허용 → REJECT는 대부분 요청 방향 |
| 보존 기간 | 로그 그룹 기본은 무기한 → 반드시 `put-retention-policy` |
| Reachability 비용 | 분석 1회 $0.10. 자동화로 수백 번 돌리면 비용 확인 |

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 로그 그룹에 스트림이 안 생김 | `DeliverLogsStatus`, 역할 신뢰 정책(`vpc-flow-logs.amazonaws.com`)·권한 |
| Insights 결과가 비어 있음 | 시간 범위, 형식(parse 필드 수가 사용자 형식과 같은지), 스트림 필터 |
| REJECT가 없는데 타임아웃 | 경로 문제(블랙홀) → TGW 흐름·라우팅 표, 또는 NACL |

## 10. 확인 문제

1. SG 규칙이 바뀌지 않았는데 통신이 끊겼습니다. 의심할 수 있는 "참조 대상" 두 가지는?
2. Flow Logs에서 TGW 흐름은 보이는데 목적지 ENI에 REJECT가 있다면 원인은 어느 계층인가요?
3. Prefix List 변경 사고를 막기 위해 변경 전에 할 수 있는 검증은?
