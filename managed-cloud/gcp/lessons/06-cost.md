# GCP 06. 비용 — 라벨·고아 리소스·Recommender·요금 카탈로그

[← GCP 05](05-observability.md) · [GCP 코스](../README.md) · [공통 강의 06](../../shared/lessons/06-cost.md) · [다음: GCP 07 장애 훈련 →](07-incident-drills.md)

실습을 끝낸 프로젝트에 비용이 계속 발생한다면 라벨별로 자원을 모아 보세요. 연결되지 않은 디스크나 예약 IP, 아직 실행 중인 클러스터와 DB를 찾습니다. Cloud Billing Catalog API에서 시간당 단가를 확인하고 BigQuery에 내보낸 청구 데이터로 실제 비용을 분석합니다.

## 1. GCP에서의 이름

| 공통 개념 | GCP |
| --- | --- |
| 비용 조회 | Billing reports(콘솔), **BigQuery 청구 내보내기**(SQL) |
| 이름표 | Label (청구 내보내기의 `labels` 열에 자동 포함) |
| 예산·이상 탐지 | Budgets (00에서 생성), Cost anomaly detection |
| 리소스 검색 | Cloud Asset Inventory (`gcloud asset search-all-resources`) |
| 권장 사항 | Recommender (유휴 VM·디스크·IP, VM 크기 조정, 약정) |
| 요금표 | Cloud Billing Catalog API |

**그림 6-1. 논리 구조: 비용 확인 도구**

```mermaid
flowchart LR
    RES["리소스<br/>labid 라벨"] -->|"검색"| CAI["Cloud Asset Inventory"]
    RES -->|"사용량"| BILL["청구 데이터"]
    BILL -->|"내보내기"| BQ["BigQuery 데이터 세트<br/>labels 열"]
    BILL -->|"임계값"| BUD["예산 (00)"]
    RES -->|"유휴 분석"| REC["Recommender"]
    ORPH["붙지 않은 디스크 · 예약만 된 IP"] -->|"계속 과금"| BILL
    CAT["Billing Catalog API"] -->|"SKU 단가"| EST["예상 비용"]
```

**그림 6-2. 물리 구조: 결제 계정과 내보내기 위치**

```mermaid
flowchart TB
    GC["작업 PC gcloud · curl"]
    subgraph BA["결제 계정"]
        BILL[("청구 데이터")]
    end
    subgraph PROJ["프로젝트"]
        DISK["남은 디스크 · IP · 클러스터 · DB"]
        DS[("BigQuery 데이터 세트<br/>청구 내보내기")]
    end
    CATAPI["cloudbilling.googleapis.com<br/>Catalog API"]
    GC -->|"asset search · disks list"| DISK
    DISK -.->|"계량"| BILL
    BILL -.->|"매일 여러 번 내보내기"| DS
    GC -->|"bq query"| DS
    GC -->|"SKU 조회"| CATAPI
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class GC,DISK proc
    class BILL,DS store
    class CATAPI ctrl
```

## 2. 실습 비용

| 항목 | 요금 | 공식 |
| --- | --- | --- |
| Asset Inventory 검색, Recommender 조회, Catalog API | 무료 | [Recommender 요금](https://cloud.google.com/recommender/pricing) · [Catalog API](https://cloud.google.com/billing/docs/how-to/get-pricing-information-api) |
| BigQuery 청구 내보내기 | 저장 소액 + 쿼리 스캔량(월 1TiB 무료) | [BigQuery 요금](https://cloud.google.com/bigquery/pricing) |

## 3. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　과금 항목별 사용량 → 비용을 줄일 수 있는 자원

1. **Skydive에 요청** “이 실습에서 ‘과금 항목별 사용량’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 6-1. 라벨로 찾기 (Asset Inventory)’입니다.
3. **결과 확인** **비용을 줄일 수 있는 자원**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** GKE 클러스터를 지운 뒤에도 비용이 나온다면 6-2의 어느 줄을 먼저 보나요?

실행기 계획 · 기본 제외 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/gcp/labs/env.sh
```

### LAB 6-1. 라벨로 찾기 (Asset Inventory)

<!-- lab: paid tier=cloud -->
```bash
gcloud asset search-all-resources --scope="projects/$PROJECT" --query="labels.labid=$LAB_ID" \
  --format='table(assetType.basename(), displayName, location)'
lab_resources                                      # 프로젝트 전체 (서비스·SA 제외)
```

### LAB 6-2. 고아 리소스 찾기

<!-- lab: paid tier=cloud -->
```bash
echo "== 붙지 않은 디스크";   gcloud compute disks list --filter="-users:*" --format='table(name, zone.basename(), sizeGb, type.basename())'
echo "== 예약만 된 외부 IP";  gcloud compute addresses list --filter="status=RESERVED" --format='table(name, region.basename(), address)'
echo "== 스냅샷";            gcloud compute snapshots list --format='table(name, diskSizeGb, creationTimestamp)'
echo "== GKE 클러스터";       gcloud container clusters list --format='table(name, location, currentNodeCount)'
echo "== Cloud SQL";         gcloud sql instances list --format='table(name, settings.tier, state, settings.activationPolicy)'
echo "== VM";                gcloud compute instances list --format='table(name, zone.basename(), status, machineType.basename())'
echo "== 로드 밸런서 전달 규칙"; gcloud compute forwarding-rules list --format='table(name, region.basename(), IPAddress)'
echo "== Cloud NAT";         gcloud compute routers list --format='table(name, region.basename())'
```

GKE에서 `LoadBalancer` Service나 PVC를 지우지 않고 클러스터를 지우면, 전달 규칙과 `pvc-...` 디스크가 여기 남습니다.

### LAB 6-3. Recommender — 유휴 리소스

<!-- lab: paid tier=cloud -->
```bash
for r in google.compute.instance.IdleResourceRecommender google.compute.disk.IdleResourceRecommender \
         google.compute.address.IdleResourceRecommender; do
  echo "== $r"
  for loc in "$ZONE" "$REGION" global; do
    gcloud recommender recommendations list --project="$PROJECT" --location="$loc" --recommender="$r" \
      --format='table(description, primaryImpact.costProjection.cost.units)' 2>/dev/null
  done
done
gcloud recommender recommendations list --project="$PROJECT" --location=global \
  --recommender=google.cloudsql.instance.IdleRecommender --format='table(description)' 2>/dev/null
```

유휴 판정에는 며칠~2주의 관측이 필요합니다. 실습 직후에는 비어 있는 것이 정상입니다. 오래 쓰는 프로젝트에서 주기적으로 확인하는 명령으로 기억해 둡니다.

### LAB 6-4. 요금 카탈로그에서 시간당 단가 조회

<!-- lab: paid tier=cloud -->
```bash
svc_id() { curl -s -H "Authorization: Bearer $(token)" "https://cloudbilling.googleapis.com/v1/services?pageSize=5000" \
  | jq -r --arg n "$1" '.services[] | select(.displayName==$n) | .serviceId'; }
CE=$(svc_id "Compute Engine"); echo "Compute Engine = $CE"

curl -s -H "Authorization: Bearer $(token)" \
  "https://cloudbilling.googleapis.com/v1/services/$CE/skus?currencyCode=USD&pageSize=5000" \
  | jq -r --arg r "$REGION" '.skus[]
      | select((.description|test("^E2 Instance (Core|Ram) running in Americas")) and (.serviceRegions|index($r)))
      | [.description, (.pricingInfo[0].pricingExpression.tieredRates[-1].unitPrice | (.units|tonumber) + .nanos/1e9), .pricingInfo[0].pricingExpression.usageUnit] | @tsv'
```

e2-medium은 vCPU 2 × 코어 단가 + RAM 4GiB × 메모리 단가(공유 코어 비율 적용 전 기준)입니다. 같은 방법으로 `svc_id "Cloud SQL"`, `svc_id "Kubernetes Engine"`의 SKU를 조회합니다. 결과가 여러 페이지면 `nextPageToken`으로 이어 받습니다.

### LAB 6-5. BigQuery 청구 내보내기 (콘솔 설정 + SQL)

내보내기 설정은 콘솔 **결제 → 결제 내보내기 → BigQuery 내보내기**에서 데이터 세트를 지정합니다(CLI 미지원). 하루쯤 지나 데이터가 쌓이면:

<!-- lab: paid tier=cloud -->
```bash
BQ_TABLE="$PROJECT.billing_export.gcp_billing_export_v1_XXXXXX"   # 콘솔에 표시된 테이블 이름
bq query --use_legacy_sql=false "
SELECT service.description AS service, ROUND(SUM(cost),2) AS cost,
       ROUND(SUM((SELECT SUM(amount) FROM UNNEST(credits))),2) AS credits
FROM \`$BQ_TABLE\`
WHERE invoice.month = FORMAT_DATE('%Y%m', CURRENT_DATE())
  AND EXISTS (SELECT 1 FROM UNNEST(labels) l WHERE l.key='labid' AND l.value='$LAB_ID')
GROUP BY service ORDER BY cost DESC"
```

라벨은 프로젝트·리소스 라벨 모두 청구 행에 들어갑니다. GKE는 **클러스터 라벨**이 노드 VM 비용 행에도 붙습니다.

## 4. 정리

이 LAB은 리소스를 만들지 않습니다. 6-2에서 남은 것이 보이면 해당 강의의 정리 명령으로 지웁니다.

## 5. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 청구 지연 | 비용 데이터는 수 시간 늦음 → 남은 리소스는 6-2처럼 목록으로 |
| 무료 크레딧 | 체험 크레딧이 비용을 상쇄해 Billing reports가 0처럼 보일 수 있음 (credits 열 확인) |
| GKE 관리 수수료 크레딧 | 청구서에는 수수료와 크레딧이 같이 표시되어 합계 0 |
| Asset 검색 지연 | 리소스 생성·삭제 후 몇 분 늦게 반영 |

## 6. 확인 문제

1. GKE 클러스터를 지운 뒤에도 비용이 나온다면 6-2의 어느 줄을 먼저 보나요?
2. 라벨을 오늘 붙였을 때 BigQuery 내보내기의 어제 행에도 라벨이 있나요?
