# Azure 06. 비용 — Cost Management 쿼리·태그·고아 리소스·Advisor·Retail Prices API

[← Azure 05](05-monitor.md) · [Azure 코스](../README.md) · [공통 강의 06](../../shared/lessons/06-cost.md) · [다음: Azure 07 장애 훈련 →](07-incident-drills.md)

VM을 껐는데도 요금이 나온다면 할당이 해제됐는지, 쓰지 않는 디스크와 공인 IP가 남았는지 살펴봅니다. Cost Management API로 서비스와 태그별 비용을 확인하고, Advisor의 절감 제안과 Retail Prices API의 단가를 대조합니다.

## 1. Azure에서의 이름

| 공통 개념 | Azure |
| --- | --- |
| 비용 조회 | Cost Management (`Microsoft.CostManagement/query` REST) |
| 이름표 | Tag (청구 데이터에 포함, RG 태그 상속은 Cost Management 설정에서 켤 수 있음) |
| 예산·이상 탐지 | Budgets(00), Cost anomaly alerts |
| 권장 사항 | Azure Advisor (Cost) |
| 요금표 | **Retail Prices API** (`prices.azure.com`, 인증 불필요) |
| 상세 내보내기 | Exports → Storage account |

**그림 6-1. 논리 구조: 비용 확인 도구**

```mermaid
flowchart LR
    RES["리소스<br/>labid 태그"] -->|"사용량"| CM["Cost Management query<br/>서비스 · 태그 · RG별"]
    CM -->|"임계값"| BUD["예산 (00) · 이상 경보"]
    RES -->|"분석"| ADV["Advisor 비용 권장"]
    ORPH["붙지 않은 디스크 · 연결 안 된 공인 IP"] -->|"계속 과금"| CM
    CM -.->|"옵션"| EXP["Exports → 스토리지 계정"]
    RP["Retail Prices API"] -->|"단가"| EST["예상 비용"]
```

**그림 6-2. 물리 구조: 비용 API와 요금 API의 위치**

```mermaid
flowchart TB
    PC["작업 PC az · curl"]
    subgraph AZURE["Azure"]
        ARM["management.azure.com<br/>Microsoft.<br/>CostManagement/query"]
        BILL[("청구 데이터<br/>구독 범위")]
        subgraph RG["리소스 그룹 · MC_ 리소스 그룹"]
            ORPH["남은 디스크 · IP · VM"]
        end
    end
    PRICES["prices.azure.com<br/>인증 불필요"]
    PC -->|"POST query"| ARM
    ARM -->|"조회"| BILL
    PC -->|"az disk · network list"| ORPH
    ORPH -.->|"계량"| BILL
    PC -->|"GET"| PRICES
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class PC,ARM,ORPH proc
    class BILL store
    class PRICES ctrl
```

## 2. 실습 비용

| 항목 | 요금 | 공식 |
| --- | --- | --- |
| Cost Management 조회·예산·Advisor | 무료 | [Cost Management](https://learn.microsoft.com/azure/cost-management-billing/costs/overview-cost-management) |
| Retail Prices API | 무료, 인증 불필요 | [Retail Prices API](https://learn.microsoft.com/rest/api/cost-management/retail-prices/azure-retail-prices) |

## 3. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　자원별 사용량 → 비용이 집중된 항목

1. **Skydive에 요청** “이 실습에서 ‘자원별 사용량’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 6-1. 이번 달 서비스별 비용’입니다.
3. **결과 확인** **비용이 집중된 항목**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** AKS 비용을 RG별로 보면 왜 두 RG로 나뉘나요?

실행기 계획 · 기본 제외 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/azure/labs/env.sh
```

### LAB 6-1. 이번 달 서비스별 비용

<!-- lab: paid tier=cloud -->
```bash
cat > /tmp/q-service.json <<'EOF'
{"type":"ActualCost","timeframe":"MonthToDate",
 "dataset":{"granularity":"None",
   "aggregation":{"total":{"name":"Cost","function":"Sum"}},
   "grouping":[{"type":"Dimension","name":"ServiceName"}]}}
EOF
az rest --method post \
  --url "https://management.azure.com/subscriptions/$SUB_ID/providers/Microsoft.CostManagement/query?api-version=2023-11-01" \
  --body @/tmp/q-service.json --query 'properties.rows' -o tsv | sort -k1 -gr | head -15
```

행은 `[비용, 서비스 이름, 통화]`입니다. 무료 계정은 크레딧이 비용을 상쇄해도 여기서는 **크레딧 적용 전 비용**이 보입니다.

### LAB 6-2. 태그별·리소스 그룹별 비용

<!-- lab: paid tier=cloud -->
```bash
sed 's/"name":"ServiceName"/"name":"ResourceGroupName"/' /tmp/q-service.json > /tmp/q-rg.json
az rest --method post \
  --url "https://management.azure.com/subscriptions/$SUB_ID/providers/Microsoft.CostManagement/query?api-version=2023-11-01" \
  --body @/tmp/q-rg.json --query 'properties.rows' -o tsv | sort -k1 -gr | head

cat > /tmp/q-tag.json <<'EOF'
{"type":"ActualCost","timeframe":"MonthToDate",
 "dataset":{"granularity":"Daily",
   "aggregation":{"total":{"name":"Cost","function":"Sum"}},
   "grouping":[{"type":"TagKey","name":"labid"}]}}
EOF
az rest --method post \
  --url "https://management.azure.com/subscriptions/$SUB_ID/providers/Microsoft.CostManagement/query?api-version=2023-11-01" \
  --body @/tmp/q-tag.json --query 'properties.rows' -o tsv | tail -5
```

AKS 노드는 `MC_...` 리소스 그룹에 있어 RG별 비용에서 따로 보입니다. AKS가 만든 노드 리소스에도 클러스터 태그가 전파되어 태그별 집계에 포함됩니다.

### LAB 6-3. 고아 리소스 찾기

<!-- lab: paid tier=cloud -->
```bash
echo "== 붙지 않은 관리 디스크 (구독 전체)"
az rest --method get --url "https://management.azure.com/subscriptions/$SUB_ID/providers/Microsoft.Compute/disks?api-version=2024-03-02" \
  --query "value[?properties.diskState=='Unattached'].{name:name, gb:properties.diskSizeGB, sku:sku.name, id:id}" -o table
echo "== 연결 안 된 공인 IP"
az network public-ip list --query "[?ipConfiguration==null && natGateway==null].{name:name, rg:resourceGroup, ip:ipAddress}" -o table
echo "== 할당 해제 안 된 '중지' VM (계속 과금)"
az vm list -d --query "[?powerState=='VM stopped'].{name:name, rg:resourceGroup}" -o table
echo "== 아무 데도 안 붙은 NIC"
az network nic list --query "[?virtualMachine==null && privateEndpoint==null].{name:name, rg:resourceGroup}" -o table
echo "== 스냅샷";        az snapshot list --query '[].{name:name, rg:resourceGroup, gb:diskSizeGb}' -o table
echo "== AKS";           az aks list --query '[].{name:name, rg:resourceGroup, power:powerState.code}' -o table
echo "== PostgreSQL";    az postgres flexible-server list --query '[].{name:name, rg:resourceGroup, state:state}' -o table
echo "== NAT Gateway";   az network nat gateway list --query '[].{name:name, rg:resourceGroup}' -o table
echo "== Network Watcher flow log"; az network watcher flow-log list --location "$LOCATION" -o table 2>/dev/null
```

Azure VM의 **"중지됨(VM stopped)"은 컴퓨트 요금이 계속 나갑니다.** OS 안에서 종료했거나 `az vm stop`만 한 상태입니다. 요금을 멈추려면 `az vm deallocate`("중지됨(할당 취소됨)")를 해야 합니다.

### LAB 6-4. Advisor 비용 권장

<!-- lab: paid tier=cloud -->
```bash
az advisor recommendation list --category Cost \
  --query '[].{impact:impact, problem:shortDescription.problem, resource:impactedValue}' -o table
```

권장은 며칠~2주 사용 기록을 보고 만들어집니다. 새 구독은 비어 있는 것이 정상입니다.

### LAB 6-5. Retail Prices API로 단가 조회 (인증 불필요)

<!-- lab: paid tier=cloud -->
```bash
az_price() {   # az_price "<OData 필터>"
  curl -s -G "https://prices.azure.com/api/retail/prices" --data-urlencode "\$filter=$1" \
    | jq -r '.Items[] | select(.type=="Consumption") | [.productName, .skuName, .meterName, .retailPrice, .unitOfMeasure] | @tsv' \
    | grep -v -e Spot -e "Low Priority" -e Windows | sort -u
}
az_price "armRegionName eq '$LOCATION' and armSkuName eq 'Standard_B2s' and priceType eq 'Consumption'"
az_price "armRegionName eq '$LOCATION' and serviceName eq 'NAT Gateway'"
az_price "armRegionName eq '$LOCATION' and productName eq 'Azure Database for PostgreSQL Flexible Server Burstable BS Series Compute'"
az_price "armRegionName eq '$LOCATION' and serviceName eq 'Azure Kubernetes Service'"
az_price "armRegionName eq 'koreacentral' and armSkuName eq 'Standard_B2s' and priceType eq 'Consumption'"   # 서울과 비교
```

`retailPrice`는 할인 전 정가(USD)입니다. 강의의 "약 $" 값은 이 API로 다시 확인할 수 있습니다.

## 4. 정리

이 LAB은 리소스를 만들지 않습니다. 6-3에서 남은 것이 보이면 해당 강의의 정리 명령으로 지웁니다.

## 5. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 비용 지연 | Cost Management 데이터는 8~24시간 늦음 → 남은 리소스는 6-3처럼 목록으로 |
| 구독 유형 | 일부 구독(스폰서십 등)은 Cost Management API 제한 |
| 쿼리 API 호출 한도 | 짧은 시간에 많이 부르면 429 → 잠시 후 재시도 |
| VM stopped vs deallocated | 위 6-3 설명 |

## 6. 확인 문제

1. AKS 비용을 RG별로 보면 왜 두 RG로 나뉘나요?
2. 포털에서 "중지됨"으로 보이는 VM이 비용을 내고 있다면 어떤 명령으로 멈추나요?
