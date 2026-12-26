# 06. 비용 관리 — 돈이 어디로 새는지 찾고 막기

[← 05 모니터링·로깅](05-observability.md) · [학습 순서](../README.md) · [다음: 07 장애 대응 →](07-incident-response.md)

[용어 사전](../glossary.md#비용) · [3사 비교표](../comparison.md#비용) · [이 코스 실습 비용 총정리](../cost.md)

실습을 마치고 서버까지 지웠는데 다음 날에도 요금이 늘어납니다. 청구 내역에서 비용이 발생한 서비스를 찾고 태그로 남은 자원을 확인합니다. 예산 알림을 어디에 설정하고 어떤 자원부터 정리하면 좋을지도 살펴봅니다.

이 강의를 마치면:

- 시간당 요금 표를 읽고 LAB 하나의 비용을 미리 계산합니다.
- 서비스별·태그별 비용을 CLI로 조회합니다.
- 고아 리소스(붙지 않은 디스크·공인 IP·NAT·스냅샷)를 찾는 명령을 실행합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 온디맨드 요금 | 택시 미터기 | 장기 약정 없이 사용한 초나 시간만큼 비용을 내는 방식입니다. 이 실습의 기본 요금제입니다. |
| 약정 할인 | 월 정기권 | Savings Plans·Reserved Instances / Committed Use Discounts / Reservations·Savings Plan. 1~3년 약정 |
| Spot / Preemptible | 빈 좌석 할인 | 클라우드가 회수할 수 있는 대신 60~90% 저렴 |
| 비용 할당 태그 | 영수증 분류 스티커 | 청구서에서 태그별로 나눠 보기. **AWS는 태그를 따로 활성화해야 청구 데이터에 나옴** |
| 예산 (Budget) | 월 한도 문자 알림 | 실제 비용이나 예상 비용이 정한 금액을 넘을 때 알림을 받기 위한 기준입니다. |
| 이상 탐지 | 카드사 이상 거래 알림 | 평소 패턴과 다른 지출을 자동 감지 |
| 고아 리소스 | 이사 가고 남은 짐 | 주인(VM·클러스터)이 사라졌는데 남은 디스크·IP·스냅샷·LB |
| 청구 내보내기 | 영수증 엑셀 다운로드 | 상세 사용량을 S3(CUR)·BigQuery·스토리지로 내보내 SQL로 분석 |

## 2. 구조

**그림 6-1. 논리 구조: 사용량이 청구 데이터와 알림이 되는 경로**

```mermaid
flowchart LR
    R["리소스 (태그·라벨 포함)"] -- "사용량 계량" --> METER["과금 엔진"]
    METER -- "몇 시간 지연" --> BILL[("청구 데이터")]
    BILL --> EXP["비용 탐색기 / 보고서"]
    BILL --> EXPORT["상세 내보내기<br/>CUR·BigQuery·Storage"]
    BILL --> BUD["예산 규칙"]
    BILL --> ANO["이상 탐지"]
    BUD --> MAIL["이메일 / 알림"]
    ANO --> MAIL
    REC["권장 사항 엔진<br/>Compute Optimizer · Recommender · Advisor"] --> R
```

**그림 6-2. 물리 구조: 청구 데이터가 모이고 내보내지는 곳**

```mermaid
flowchart TB
    subgraph PAYER["결제 경계: AWS 관리 계정 · GCP 결제 계정 · Azure 청구 계정"]
        METER["과금 엔진<br/>클라우드 내부"]
        BILL[("청구 데이터<br/>몇 시간 지연")]
    end
    subgraph WORK["작업 계정·프로젝트·구독"]
        RES["리소스<br/>태그·라벨"]
    end
    subgraph EXPORT["내보내기 위치 (고객 소유)"]
        S3[("S3 버킷 (CUR)")]
        BQ[("BigQuery 데이터 세트")]
        BLOB[("Storage 컨테이너")]
    end
    MAIL["예산·이상 알림<br/>이메일"]
    RES -->|"사용량 계량"| METER
    METER -->|"집계"| BILL
    BILL -.->|"주기적 내보내기"| S3
    BILL -.->|"주기적 내보내기"| BQ
    BILL -.->|"주기적 내보내기"| BLOB
    BILL -->|"임계값 초과"| MAIL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class METER,RES proc
    class BILL,S3,BQ,BLOB store
    class MAIL ext
```

| 기능 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 비용 조회 | Cost Explorer (`aws ce get-cost-and-usage`, **요청당 $0.01**) | Billing reports (콘솔), BigQuery export(SQL) | Cost Management (`Microsoft.CostManagement/query` API) |
| 예산 | AWS Budgets (처음 2개 무료) | Cloud Billing budgets (무료) | Cost Management budgets (무료) |
| 이상 탐지 | Cost Anomaly Detection (무료) | 비용 이상 탐지 (무료, 기본 켜짐) | Cost anomaly alerts (무료) |
| 상세 내보내기 | CUR 2.0 / Data Exports → S3 | BigQuery 청구 내보내기 | Exports → Storage account |
| 권장 사항 | Compute Optimizer, Trusted Advisor | Recommender (유휴 VM·디스크·IP) | Advisor (Cost 카테고리) |
| 태그/라벨 | 태그 + 비용 할당 태그 활성화 | 라벨 (자동으로 청구 데이터에 포함) | 태그 (청구 데이터에 포함, 상속은 설정) |

## 3. 동작 흐름 — "이번 달 왜 $30이 나왔지?"

**그림 6-3. 동작 흐름: "이번 달 왜 $30이 나왔지?" 추적**

```mermaid
sequenceDiagram
    autonumber
    participant O as 운영자
    participant CE as 비용 조회
    participant INV as 리소스 목록 (태그 검색)
    participant AUD as 감사 로그
    O->>CE: 서비스별 이번 달 비용
    CE-->>O: EC2-Other $18, EKS $7, ...
    O->>CE: EC2-Other를 사용 유형별로
    CE-->>O: NatGateway-Hours $12, EBS:VolumeUsage $5
    O->>INV: 태그 Project=efl-lab인 NAT·볼륨 목록
    INV-->>O: nat-0abc (3주 전 생성, 아직 available)
    O->>AUD: 누가 만들었나 (CreateNatGateway)
    O->>O: 삭제 + 재발 방지(정리 스크립트에 추가)
```

## 4. 실습자가 자주 내는 비용 TOP 7

| 리소스 | 왜 남나 | 대략 요금(미국 리전) | 찾는 법 |
| --- | --- | --- | --- |
| NAT 게이트웨이 | VPC를 지워야 같이 지워진다고 착각 | AWS·Azure $0.045/시간 ≈ 월 $33 | 06 LAB의 고아 리소스 명령 |
| EKS·GKE(지역) control plane | 노드만 지움 | $0.10/시간 ≈ 월 $73 | `aws eks list-clusters` 등 |
| 연장 지원 클러스터 | 몇 달 방치 | $0.60/시간 ≈ 월 $438 | 클러스터 버전 확인 |
| 공인 IPv4 | VM 삭제 후 고정 IP 남음 | AWS $0.005/시간 ≈ 월 $3.6 (사용 중이어도 과금) | 할당 안 된 주소 목록 |
| 블록 디스크·스냅샷 | PVC·최종 스냅샷 | GB당 월 $0.05~0.12 | 붙지 않은 디스크 목록 |
| 관리형 DB | stop 후 7일 뒤 자동 시작 (RDS·Azure) | 인스턴스 크기별 | DB 목록 |
| 로그 수집·보존 | 디버그 로그, 보존 무기한 | GB당 $0.50~2.30 | 로그 그룹별 저장 바이트 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　서버 종료 후 남은 자원 → 계속 과금되는 항목과 소유자

1. **Skydive에 요청** “이 실습에서 ‘서버 종료 후 남은 자원’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문의 세 환경에서 같은 역할을 하는 항목을 한 줄씩 짝지어 보세요. 계정에 접속할 필요는 없습니다.
3. **결과 확인** ‘계속 과금되는 항목과 소유자’에 해당하는 근거를 각 환경의 설명에서 찾아 표로 정리하세요. 실측이 필요한 칸은 비워 두세요.

**마무리 질문** 03 LAB의 EKS 클러스터를 2시간 켜 두면 대략 얼마일까요? GKE 존 클러스터(무료 크레딧 적용)는?

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

| 클라우드 | LAB | 비용 |
| --- | --- | --- |
| AWS | [AWS 06 — Cost Explorer·태그 활성화·고아 리소스·요금 CSV 조회](../../aws/lessons/06-cost.md) | Cost Explorer API 요청당 $0.01 (LAB 전체 약 $0.05) |
| GCP | [GCP 06 — 라벨·Recommender·자산 검색·요금 카탈로그 API](../../gcp/lessons/06-cost.md) | 0원 |
| Azure | [Azure 06 — Cost Management 쿼리·Advisor·고아 리소스·Retail Prices API](../../azure/lessons/06-cost.md) | 0원 |

## 6. 제약사항

| 제약 | 내용 |
| --- | --- |
| 청구 지연 | 비용 데이터는 보통 8~24시간 늦음. 방금 만든 리소스는 비용 조회에 안 보임 → **리소스 목록으로 확인** |
| 태그 소급 없음 | AWS 비용 할당 태그는 활성화 이후 데이터에만 반영 |
| 예산은 차단 아님 | 예산 초과 시 자동 중지는 직접 구성(AWS Budgets actions, GCP는 Pub/Sub + 함수로 결제 해제) |
| 무료 크레딧 소진 | 크레딧이 남아 있어도 대상 외 서비스는 과금될 수 있음 |

## 7. 확인 문제

1. 03 LAB의 EKS 클러스터를 2시간 켜 두면 대략 얼마일까요? GKE 존 클러스터(무료 크레딧 적용)는?
2. AWS에서 태그를 붙였는데 Cost Explorer에서 태그별로 안 보입니다. 무엇을 빠뜨렸나요?
3. 비용 조회에 아무것도 안 나오는데 리소스가 실제로 남아 있을 수 있는 이유는?

## 참고 자료

- [AWS Cost Explorer API 요금](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/) · [비용 할당 태그](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/cost-alloc-tags.html) · [Price List API](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/price-changes.html)
- [GCP 예산과 알림](https://cloud.google.com/billing/docs/how-to/budgets) · [BigQuery 청구 내보내기](https://cloud.google.com/billing/docs/how-to/export-data-bigquery) · [Recommender](https://cloud.google.com/recommender/docs/overview) · [Cloud Billing Catalog API](https://cloud.google.com/billing/docs/how-to/get-pricing-information-api)
- [Azure Cost Management](https://learn.microsoft.com/azure/cost-management-billing/costs/overview-cost-management) · [Retail Prices API](https://learn.microsoft.com/rest/api/cost-management/retail-prices/azure-retail-prices) · [Advisor 비용 권장](https://learn.microsoft.com/azure/advisor/advisor-cost-recommendations)
