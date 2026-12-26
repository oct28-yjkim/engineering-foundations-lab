# AWS 16. Route 53 Resolver — DNS Firewall · 쿼리 로그 · 전달 규칙 · 규칙 공유

[← AWS 15](15-glue-athena.md) · [AWS 코스](../README.md) · [대응표: 네트워크](../../shared/service-map/01-network.md#route53-resolver) · [다음: AWS 17 StackSet →](17-cloudformation-stacksets.md)

09강의 VPC 3개를 이용해 spoke-a에서 사내 도메인 `corp.internal`을 조회합니다. DNS 요청을 어느 서버로 보낼지는 **전달 규칙**으로, 어떤 도메인을 차단할지는 **DNS Firewall**로 정합니다. 쿼리 로그에서 정상 응답과 차단 결과를 구분합니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| Resolver (.2 주소) | VPC의 기본 DNS 서버입니다. VPC 주소 대역의 시작 주소에 2를 더한 주소로 사설·공개 도메인을 조회합니다. |
| DNS Firewall | 조회한 도메인이 목록에 있으면 요청을 차단하거나(BLOCK) 기록만 남길 수 있습니다(ALERT). |
| 도메인 목록 | 막을 도메인 모음. 직접 만들거나 AWS 관리 목록(악성 도메인 등) 사용 |
| 쿼리 로그 | VPC에서 어떤 이름을 조회했고 어떤 응답을 받았는지 기록합니다. CloudWatch Logs, S3, Firehose로 보낼 수 있습니다. |
| 아웃바운드 엔드포인트 | VPC에서 **밖의 DNS 서버로** 물어보러 나가는 ENI(2개 이상) |
| 인바운드 엔드포인트 | 밖(온프레미스)에서 **VPC의 사설 존을** 물어보러 들어오는 ENI |
| 전달(FORWARD) 규칙 | "이 도메인은 저 IP의 DNS 서버에 물어봐라". VPC에 연결해야 적용 |
| RAM 공유 | 전달 규칙·방화벽 규칙 그룹을 다른 계정(또는 OU)에 나눠 줌. 엔드포인트는 소유 계정에 하나만 |

## 2. 구조

**그림 16-1. 물리 구조: VPC 3개에 놓인 리졸버 엔드포인트**

```mermaid
flowchart LR
    subgraph A["spoke-a VPC 10.31/16"]
        P["probe Lambda"] --> RA["Resolver 10.31.0.2"]
        RA --> FW["DNS Firewall<br/>example.org → NXDOMAIN<br/>AWS 악성 목록 → ALERT"]
    end
    subgraph SH["shared VPC 10.30/16"]
        OUT["아웃바운드 엔드포인트<br/>ENI 2개"]
    end
    subgraph B["spoke-b VPC 10.32/16 ('사내 DNS' 역할)"]
        IN["인바운드 엔드포인트<br/>ENI 2개"] --> PHZ["사설 존 corp.internal<br/>app → 10.32.0.10"]
    end
    RA -- "규칙: corp.internal → IN의 IP" --> OUT -- "TGW" --> IN
    RA -. 쿼리 로그 .-> CW["CloudWatch Logs"]
    RULE["전달 규칙"] -. "RAM 공유" .-> OTHER["다른 계정 VPC"]
```

**그림 16-2a. 논리 구조: corp.internal 요청의 전달 규칙**

```mermaid
flowchart TB
    R["전달 규칙<br/>corp.internal"] -->|"연결"| V["spoke-a VPC"]
    R -->|"보낼 곳"| OUT["아웃바운드 엔드포인트"]
    R -->|"대상 IP"| IN["인바운드 엔드포인트 IP"]
```

다른 계정에서도 이 규칙을 쓰려면 RAM으로 공유합니다.

**그림 16-2b. 논리 구조: VPC에 연결하는 필터와 로그**

```mermaid
flowchart TB
    F["DNS Firewall 규칙 그룹"] -->|"연결"| V["spoke-a VPC"]
    L["쿼리 로그 설정"] -->|"연결"| V
    F -->|"검사 대상"| D["직접 만든 도메인 목록<br/>또는 AWS 관리 목록"]
```

규칙에 따라 요청을 차단하고 `NXDOMAIN`을 돌려주거나, `ALERT`로 기록만 남깁니다.

실무에서 `IN` 자리는 Site-to-Site VPN·Direct Connect 너머의 사내 DNS 서버(AD DNS 등)입니다. 실습에서는 비용과 장비 없이 같은 흐름을 보려고 다른 VPC의 인바운드 엔드포인트를 씁니다.

## 3. 동작 흐름

**그림 16-3. 동작 흐름: corp.internal 쿼리가 전달되는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant P as probe (spoke-a)
    participant R as Resolver (spoke-a)
    participant F as DNS Firewall
    participant O as 아웃바운드 EP (shared)
    participant I as 인바운드 EP (spoke-b)
    P->>R: example.org ?
    R->>F: 규칙 그룹 우선순위대로 확인
    F-->>P: BLOCK → NXDOMAIN (쿼리 로그에 기록)
    P->>R: app.corp.internal ?
    R->>F: 통과
    R->>R: 연결된 전달 규칙 중 가장 긴 일치 = corp.internal
    R->>O: 아웃바운드 EP로 보냄
    O->>I: UDP 53 (TGW 경유)
    I-->>O: 10.32.0.10 (spoke-b의 사설 존)
    O-->>P: 10.32.0.10
```

## 4. 실습 비용

| 리소스 | 요금(us-east-1) | 공식 요금 |
| --- | --- | --- |
| Resolver 엔드포인트 ENI 4개(아웃 2 + 인 2) | ENI당 **$0.125/시간** → **$0.50/시간** | [Route 53 요금](https://aws.amazon.com/route53/pricing/) |
| 엔드포인트 경유 쿼리 | 100만 건당 $0.40 | 같은 페이지 |
| DNS Firewall | 쿼리 100만 건당 **$0.60**, 도메인 목록 도메인-월당 $0.0005 | 같은 페이지 |
| 쿼리 로그 → CloudWatch Logs | 수집 GB당 $0.50 (실습량은 1센트 미만) | [CloudWatch 요금](https://aws.amazon.com/cloudwatch/pricing/) |
| 사설 호스팅 존 | 월 $0.50 (12시간 안에 지우면 무료) | Route 53 요금 |
| 09의 TGW attachment 3개 | $0.15/시간 (계속) | [TGW 요금](https://aws.amazon.com/transit-gateway/pricing/) |

엔드포인트가 가장 비쌉니다. 16-3~16-4는 **한 번에 30분 안에** 끝내고 바로 지우세요(약 $0.40). 방화벽·쿼리 로그 부분만 하면 거의 무료입니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　도메인 전달 규칙 → 질의 방향별 이름 해석 결과

1. **Skydive에 요청** “이 실습에서 ‘도메인 전달 규칙’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 16-1. 쿼리 로그 켜기’입니다.
3. **결과 확인** **질의 방향별 이름 해석 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 계정 20개에 같은 사내 DNS 전달을 넣을 때, 계정마다 엔드포인트를 만드는 경우와 공유 계정 한 벌 + RAM 공유의 월 비용 차이는?

실행기 계획 · 기본 제외 11 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

09(VPC·TGW)와 10(probe Lambda)을 먼저 해야 합니다.

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
echo "a=$VPC_A shared=$VPC_SHARED b=$VPC_B"
probe "http://example.org/" 2 | python3 -m json.tool     # 막기 전: resolved에 IP가 있음 (인터넷 경로가 없어 본문은 오류)
```

### LAB 16-1. 쿼리 로그 켜기

<!-- lab: paid tier=cloud -->
```bash
aws logs create-log-group --log-group-name "/efl/dns/$PREFIX" --tags "LabId=$LAB_ID"
aws logs put-retention-policy --log-group-name "/efl/dns/$PREFIX" --retention-in-days 1
QLC=$(aws route53resolver create-resolver-query-log-config --name "$PREFIX-qlog" \
  --destination-arn "arn:aws:logs:$AWS_REGION:$ACCOUNT_ID:log-group:/efl/dns/$PREFIX" \
  --creator-request-id "$PREFIX-qlog-$(date +%s)" --tags "Key=LabId,Value=$LAB_ID" \
  --query ResolverQueryLogConfig.Id --output text)
aws route53resolver associate-resolver-query-log-config --resolver-query-log-config-id "$QLC" --resource-id "$VPC_A"
lab_save QLC "$QLC"
```

### LAB 16-2. DNS Firewall: 직접 만든 목록은 BLOCK, AWS 관리 목록은 ALERT

<!-- lab: paid tier=cloud -->
```bash
DL=$(aws route53resolver create-firewall-domain-list --name "$PREFIX-deny" \
  --creator-request-id "$PREFIX-dl-$(date +%s)" --tags "Key=LabId,Value=$LAB_ID" \
  --query FirewallDomainList.Id --output text)
aws route53resolver update-firewall-domains --firewall-domain-list-id "$DL" --operation ADD \
  --domains example.org "*.example.org"
MANAGED=$(aws route53resolver list-firewall-domain-lists \
  --query "FirewallDomainLists[?Name=='AWSManagedDomainsMalwareDomainList'].Id | [0]" --output text)

FRG=$(aws route53resolver create-firewall-rule-group --name "$PREFIX-frg" \
  --creator-request-id "$PREFIX-frg-$(date +%s)" --tags "Key=LabId,Value=$LAB_ID" \
  --query FirewallRuleGroup.Id --output text)
aws route53resolver create-firewall-rule --name block-deny-list --firewall-rule-group-id "$FRG" \
  --firewall-domain-list-id "$DL" --priority 100 --action BLOCK --block-response NXDOMAIN \
  --creator-request-id "$PREFIX-r1-$(date +%s)"
aws route53resolver create-firewall-rule --name alert-malware --firewall-rule-group-id "$FRG" \
  --firewall-domain-list-id "$MANAGED" --priority 200 --action ALERT \
  --creator-request-id "$PREFIX-r2-$(date +%s)"

FRGA=$(aws route53resolver associate-firewall-rule-group --name "$PREFIX-frga" \
  --firewall-rule-group-id "$FRG" --vpc-id "$VPC_A" --priority 101 --mutation-protection DISABLED \
  --creator-request-id "$PREFIX-frga-$(date +%s)" --query FirewallRuleGroupAssociation.Id --output text)
lab_save DL "$DL"; lab_save FRG "$FRG"; lab_save FRGA "$FRGA"
frga_state() { aws route53resolver get-firewall-rule-group-association --firewall-rule-group-association-id "$1" \
  --query FirewallRuleGroupAssociation.Status --output text; }
wait_for "방화벽 연결" COMPLETE frga_state "$FRGA"

probe "http://example.org/" 2 | python3 -m json.tool       # counts: ERROR gaierror, resolved: {}
probe "http://example.com/" 2 | python3 -m json.tool       # 목록에 없음 → resolved에 IP
```

연결 우선순위(`--priority`)는 100보다 크고 9900보다 작아야 합니다. 여러 규칙 그룹(조직 공통 → 계정별)을 한 VPC에 붙이면 숫자가 작은 쪽부터 평가됩니다.

<!-- lab: paid tier=cloud -->
```bash
sleep 60    # 쿼리 로그 전달 지연
Q=$(aws logs start-query --log-group-name "/efl/dns/$PREFIX" --start-time $(( $(date +%s) - 1800 )) --end-time "$(date +%s)" \
  --query-string 'fields @timestamp, query_name, rcode, firewall_rule_action, srcaddr | filter query_name like /example/ | sort @timestamp desc | limit 20' \
  --query queryId --output text)
sleep 5; aws logs get-query-results --query-id "$Q" --query 'results[][?field!=`@ptr`].value' --output text
```

`example.org.`은 `firewall_rule_action=BLOCK`·`rcode=NXDOMAIN`, `example.com.`은 액션 없이 `NOERROR`로 보입니다.

### LAB 16-3. "사내 DNS" 만들기: spoke-b 사설 존 + 인바운드 엔드포인트

<!-- lab: paid tier=cloud -->
```bash
CORP_ZONE=$(aws route53 create-hosted-zone --name corp.internal --caller-reference "$PREFIX-corp-$(date +%s)" \
  --vpc "VPCRegion=$AWS_REGION,VPCId=$VPC_B" --hosted-zone-config Comment="efl lab corp dns",PrivateZone=true \
  --query HostedZone.Id --output text)
lab_save CORP_ZONE "${CORP_ZONE##*/}"
cat > "$LAB_DIR/corp-a.json" <<'EOF'
{ "Changes": [{ "Action": "UPSERT", "ResourceRecordSet": {
  "Name": "app.corp.internal", "Type": "A", "TTL": 60, "ResourceRecords": [{ "Value": "10.32.0.10" }] } }] }
EOF
aws route53 change-resource-record-sets --hosted-zone-id "$CORP_ZONE" --change-batch "file://$LAB_DIR/corp-a.json"

SG_DNS_IN=$(aws ec2 create-security-group --group-name "$PREFIX-dns-in" --description "resolver inbound" --vpc-id "$VPC_B" \
  --tag-specifications "$(tagspec security-group "$PREFIX-dns-in")" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$SG_DNS_IN" \
  --ip-permissions "IpProtocol=udp,FromPort=53,ToPort=53,PrefixListIds=[{PrefixListId=$PL_INTERNAL}]" \
                   "IpProtocol=tcp,FromPort=53,ToPort=53,PrefixListIds=[{PrefixListId=$PL_INTERNAL}]"
lab_save SG_DNS_IN "$SG_DNS_IN"
EP_IN=$(aws route53resolver create-resolver-endpoint --name "$PREFIX-in" --direction INBOUND \
  --security-group-ids "$SG_DNS_IN" --ip-addresses "SubnetId=$SUB_B_A" "SubnetId=$SUB_B_B" \
  --creator-request-id "$PREFIX-in-$(date +%s)" --tags "Key=LabId,Value=$LAB_ID" \
  --query ResolverEndpoint.Id --output text)
lab_save EP_IN "$EP_IN"
```

### LAB 16-4. shared VPC 아웃바운드 엔드포인트 + 전달 규칙 + spoke-a 연결

<!-- lab: paid tier=cloud -->
```bash
SG_DNS_OUT=$(aws ec2 create-security-group --group-name "$PREFIX-dns-out" --description "resolver outbound" --vpc-id "$VPC_SHARED" \
  --tag-specifications "$(tagspec security-group "$PREFIX-dns-out")" --query GroupId --output text)
lab_save SG_DNS_OUT "$SG_DNS_OUT"     # 기본 아웃바운드 전체 허용 규칙을 그대로 씀
EP_OUT=$(aws route53resolver create-resolver-endpoint --name "$PREFIX-out" --direction OUTBOUND \
  --security-group-ids "$SG_DNS_OUT" --ip-addresses "SubnetId=$SUB_SHARED_A" "SubnetId=$SUB_SHARED_B" \
  --creator-request-id "$PREFIX-out-$(date +%s)" --tags "Key=LabId,Value=$LAB_ID" \
  --query ResolverEndpoint.Id --output text)
lab_save EP_OUT "$EP_OUT"
ep_state() { aws route53resolver get-resolver-endpoint --resolver-endpoint-id "$1" --query ResolverEndpoint.Status --output text; }
wait_for "인바운드 EP" OPERATIONAL ep_state "$EP_IN"
wait_for "아웃바운드 EP" OPERATIONAL ep_state "$EP_OUT"

TARGETS=$(aws route53resolver list-resolver-endpoint-ip-addresses --resolver-endpoint-id "$EP_IN" \
  --query 'IpAddresses[].Ip' --output text | tr '\t' '\n' | sed 's/.*/Ip=&,Port=53/' | tr '\n' ' ')
echo "전달 대상: $TARGETS"
RULE=$(aws route53resolver create-resolver-rule --name "$PREFIX-corp" --rule-type FORWARD \
  --domain-name corp.internal --resolver-endpoint-id "$EP_OUT" --target-ips $TARGETS \
  --creator-request-id "$PREFIX-rule-$(date +%s)" --tags "Key=LabId,Value=$LAB_ID" \
  --query ResolverRule.Id --output text)
lab_save RULE "$RULE"
lab_save RULE_ASSOC "$(aws route53resolver associate-resolver-rule --resolver-rule-id "$RULE" --vpc-id "$VPC_A" \
  --name "$PREFIX-corp-a" --query ResolverRuleAssociation.Id --output text)"
sleep 30
probe "http://app.corp.internal/" 1 | python3 -m json.tool     # resolved: {"10.32.0.10": 1}
```

spoke-a에는 `corp.internal` 존이 연결돼 있지 않은데도 풀립니다. 경로는 spoke-a Resolver → 규칙 → shared의 아웃바운드 ENI → TGW → spoke-b 인바운드 ENI → spoke-b 사설 존입니다. 09의 TGW 경로와 SG(PL internal) 중 하나라도 빠지면 `gaierror`가 납니다.

### LAB 16-5. 규칙 공유 (선택, 다른 계정이 있을 때)

<!-- lab: paid tier=cloud -->
```bash
# OTHER_ACCOUNT_ID에 같은 조직의 다른 계정 ID를 넣고 실행. 받은 계정은 RAM 초대 수락(조직 내 공유 활성화 시 자동) 후 자기 VPC에 연결
if [ -n "${OTHER_ACCOUNT_ID:-}" ]; then
  SHARE=$(aws ram create-resource-share --name "$PREFIX-dns-rules" \
    --resource-arns "arn:aws:route53resolver:$AWS_REGION:$ACCOUNT_ID:resolver-rule/$RULE" \
    --principals "$OTHER_ACCOUNT_ID" --tags "key=LabId,value=$LAB_ID" \
    --query resourceShare.resourceShareArn --output text)
  lab_save RAM_SHARE "$SHARE"
  echo "받는 계정에서: aws route53resolver associate-resolver-rule --resolver-rule-id $RULE --vpc-id <그 계정 VPC>"
fi
aws route53resolver get-resolver-rule --resolver-rule-id "$RULE" --query 'ResolverRule.[ShareStatus,OwnerId]' --output text
```

방화벽 규칙 그룹도 같은 방식으로 RAM 공유합니다. 조직 전체에 강제하려면 **Firewall Manager** 정책(DNS Firewall 유형)이 계정·VPC가 새로 생길 때도 자동으로 연결해 줍니다.

### LAB 16-6. 엔드포인트 먼저 지우기 (비용이 큰 순서)

<!-- lab: paid tier=cloud -->
```bash
aws route53resolver disassociate-resolver-rule --resolver-rule-id "$RULE" --vpc-id "$VPC_A"
sleep 20
aws route53resolver delete-resolver-rule --resolver-rule-id "$RULE"
aws route53resolver delete-resolver-endpoint --resolver-endpoint-id "$EP_OUT"
aws route53resolver delete-resolver-endpoint --resolver-endpoint-id "$EP_IN"
```

## 6. GCP·Azure에서 같은 일

| 할 일 | GCP Cloud DNS | Azure |
| --- | --- | --- |
| 밖으로 전달 | **전달 존**(forwarding zone) — 엔드포인트 ENI 없이 존 설정만, 출발 IP는 35.199.192.0/19 | **DNS Private Resolver** 아웃바운드 엔드포인트 + 전달 규칙 집합 |
| 안으로 받기 | **인바운드 서버 정책**(서브넷마다 IP 하나) | Private Resolver 인바운드 엔드포인트 |
| 도메인 차단 | **응답 정책**(response policy) 규칙으로 덮어쓰기 | **DNS 보안 정책**(DNS security policy), 도메인 목록 BLOCK/ALERT |
| 쿼리 로그 | 네트워크 DNS 정책 `--enable-logging` → Cloud Logging | DNS 보안 정책 진단 설정 → Log Analytics |
| 여러 VPC·프로젝트 공유 | 존을 여러 네트워크에 연결, **DNS 피어링 존** | 전달 규칙 집합을 여러 VNet에 연결(구독 간 가능) |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: 전달 존 + 인바운드 정책 + 응답 정책(차단 흉내: 0.0.0.0으로 덮어쓰기)
gcloud dns managed-zones create corp --dns-name corp.internal. --description "to corp dns" \
  --visibility private --networks shared --forwarding-targets 10.80.0.53
gcloud dns policies create inbound --description "accept from on-prem" --networks shared \
  --enable-inbound-forwarding --enable-logging
gcloud dns response-policies create deny --networks shared --description "deny list"
gcloud dns response-policies rules create example-org --response-policy deny --dns-name example.org. \
  --local-data name="example.org.",type="A",ttl=300,rrdatas="0.0.0.0"
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: Private Resolver (dns-resolver 확장 필요)
az extension add --name dns-resolver --upgrade
az dns-resolver create -g efl-lab -n efl-resolver -l koreacentral \
  --id "/subscriptions/SUB_ID/resourceGroups/efl-lab/providers/Microsoft.Network/virtualNetworks/hub"
az dns-resolver outbound-endpoint create -g efl-lab --dns-resolver-name efl-resolver -n out -l koreacentral \
  --id "/subscriptions/SUB_ID/resourceGroups/efl-lab/providers/Microsoft.Network/virtualNetworks/hub/subnets/dns-out"
az dns-resolver forwarding-ruleset create -g efl-lab -n corp-rules -l koreacentral \
  --outbound-endpoints '[{id:"/subscriptions/SUB_ID/resourceGroups/efl-lab/providers/Microsoft.Network/dnsResolvers/efl-resolver/outboundEndpoints/out"}]'
az dns-resolver forwarding-rule create -g efl-lab --ruleset-name corp-rules -n corp --domain-name corp.internal. \
  --forwarding-rule-state Enabled --target-dns-servers '[{ip-address:"10.80.0.53",port:53}]'
```

GCP 전달 존은 시간 요금이 없고 쿼리량으로만 과금되는 반면, AWS·Azure는 엔드포인트가 시간 단위로 과금됩니다. 그래서 AWS에서는 엔드포인트를 **공유 네트워크 계정에 한 벌만** 두고 규칙을 RAM으로 나눠 주는 구조가 일반적입니다.

## 7. 정리

<!-- lab: paid tier=cloud -->
```bash
bash managed-cloud/aws/labs/cleanup-services.sh    # 16의 방화벽·쿼리 로그·존·SG 포함
```

수동 순서: 방화벽 연결 해제 → 규칙 삭제 → 규칙 그룹·도메인 목록 → 쿼리 로그 연결 해제·설정 삭제 → 사설 존 레코드·존 → SG.

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 엔드포인트 ENI 최소 2개 | AZ 2개 이상, ENI당 $0.125/시간. 공유 계정에 한 벌 두고 규칙만 공유 |
| 규칙은 VPC에 연결해야 적용 | 공유받은 규칙도 받은 계정이 자기 VPC에 연결해야 함 |
| 같은 도메인 겹침 | 전달 규칙과 사설 존이 같은 이름이면 **전달 규칙이 이김**. 가장 긴 일치가 우선 |
| `.2` Resolver만 대상 | EC2에서 DNS 서버를 직접 바꾸면(DHCP 옵션 세트 등) 방화벽·쿼리 로그·규칙을 우회 |
| 방화벽 fail-open/closed | 방화벽 서비스 장애 시 기본은 막음(fail-closed). VPC 설정 `firewall-fail-open`으로 변경 |
| 와일드카드 | `example.org`와 `*.example.org`는 따로 넣어야 둘 다 막힘 |
| 인바운드 SG | UDP와 TCP 53 둘 다 열어야 함(큰 응답·DNSSEC는 TCP) |
| 엔드포인트 삭제 순서 | 규칙이 연결된 아웃바운드 엔드포인트는 삭제 불가 → 규칙 연결 해제·삭제 먼저 |

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| `corp.internal`이 안 풀림 | 규칙이 spoke-a에 연결됐는지, 아웃바운드 → 인바운드 TGW 경로·인바운드 SG(UDP/TCP 53), 엔드포인트 `OPERATIONAL` |
| 막았는데 풀림 | 방화벽 연결 `COMPLETE`, 와일드카드 누락, 클라이언트 DNS 캐시(TTL), `.2`를 쓰지 않는 클라이언트 |
| 쿼리 로그가 비어 있음 | 쿼리 로그 설정이 해당 VPC에 연결됐는지, 로그 그룹 리소스 정책(자동 생성 실패 시) |
| 공유 규칙이 안 보임 | RAM 초대 상태, 조직 내 공유 활성화(`aws ram enable-sharing-with-aws-organization`) |

## 10. 확인 문제

1. 계정 20개에 같은 사내 DNS 전달을 넣을 때, 계정마다 엔드포인트를 만드는 경우와 공유 계정 한 벌 + RAM 공유의 월 비용 차이는?
2. 사설 존 `corp.internal`과 전달 규칙 `corp.internal`이 같은 VPC에 함께 있으면 어떤 답이 나오나요?
3. DNS Firewall을 fail-open으로 바꾸면 얻는 것과 잃는 것은?
