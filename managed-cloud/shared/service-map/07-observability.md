# 07 관측 — CloudWatch Logs · 커스텀 지표 · 경보 · 로그 내보내기 · X-Ray

오류가 언제 늘었는지는 지표에서, 당시의 기록은 로그에서, 요청이 지연된 구간은 트레이스에서 찾습니다. 각 자료를 수집하고 조회하는 서비스를 비교합니다.

[← 06 보안·거버넌스](06-security-governance.md) · [대응표 목록](README.md) · [다음: 08 분석 →](08-analytics.md)

●● 많이 씀 · ● 씀 · 표시 없음 = 비교용 참고

| AWS | GCP | Azure | 한 줄 선택 기준 |
| --- | --- | --- | --- |
| ●● CloudWatch Logs | Cloud Logging | Log Analytics 작업 영역 | 로그 수집·검색 |
| ●● CloudWatch 커스텀 지표 | Cloud Monitoring 커스텀 지표 | Azure Monitor 커스텀 지표 | 앱이 직접 올리는 숫자 |
| ●● CloudWatch 경보 | 알림 정책 | 경보 규칙 + 작업 그룹 | 임계값 넘으면 깨우기 |
| ●● 구독 필터 → Firehose → S3 | 로그 라우터 싱크 | 진단 설정 | 로그를 싸게 장기 보관 |
| ●● ALB·CloudFront·WAF 로그 → S3 | LB·Cloud CDN·Cloud Armor 로그 → Cloud Logging | 진단 설정 → 스토리지 | 접근 로그 분석 |
| X-Ray·Application Signals | Cloud Trace | Application Insights | 분산 추적 |
| Managed Prometheus·Grafana | Managed Service for Prometheus | Managed Prometheus·Managed Grafana | K8s 지표 |

<a id="logs"></a>

## ●● CloudWatch Logs

| | AWS CloudWatch Logs | GCP Cloud Logging | Azure Log Analytics |
| --- | --- | --- | --- |
| 기반 | 로그 그룹 → 로그 스트림. 보존 기간을 그룹마다 지정(기본 무기한!). Logs Insights 쿼리, 지표 필터(로그 패턴 → 지표), 구독 필터(실시간 전달). 로그 클래스 Standard / Infrequent Access | 로그 버킷(`_Default` 30일, `_Required` 400일), 로그 라우터, Logs Explorer·Log Analytics(SQL) | 작업 영역 테이블, KQL 쿼리, 테이블별 보존·Basic/Auxiliary 로그 |
| 제약 | **보존 기간을 안 정하면 영원히 쌓여 과금**. 수집 지연 수 초~수 분. 이벤트 256KB. Insights는 스캔 GB당 과금 | 수집 후 `_Default` 버킷 30일 초과 보존은 유료 | 수집 GB당 비용이 큼 → 커밋 계층·Basic 로그 |
| 사용 사례 | ECS `awslogs`, EKS Fluent Bit, Lambda 로그, VPC Flow Logs 대상 | 동일 | 동일 |
| 요금 | 수집 Standard **GB당 $0.50**, 보관 GB-월 $0.03, Insights 스캔 GB당 $0.005 | 수집 GiB당(월 50GiB 무료) | 수집 GB당(분석 로그) |
| 공식 문서 | [CloudWatch Logs](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/WhatIsCloudWatchLogs.html) · [요금](https://aws.amazon.com/cloudwatch/pricing/) | [Cloud Logging](https://cloud.google.com/logging/docs/overview) | [Log Analytics](https://learn.microsoft.com/azure/azure-monitor/logs/log-analytics-overview) |

<a id="custom-metrics"></a>

## ●● 커스텀 지표 · 경보

| | AWS CloudWatch | GCP Cloud Monitoring | Azure Monitor |
| --- | --- | --- | --- |
| 기반 | 네임스페이스·지표 이름·**차원** 조합이 지표 하나. 앱이 `PutMetricData`나 **EMF**(로그에 JSON으로 쓰면 지표로 추출)로 올림. 경보: 지표·수식·이상 탐지 → SNS·Auto Scaling·EC2 작업. 복합 경보로 소음 줄이기 | 커스텀 지표 `timeSeries.create`, OpenTelemetry. 알림 정책 → 알림 채널 | 커스텀 지표 API·Application Insights, 경보 규칙 → 작업 그룹 |
| 제약 | 차원 값이 다르면 **지표가 따로 과금**(사용자 ID를 차원에 넣으면 폭발). 고해상도(1초) 지표는 더 비쌈. 지표 15개월 보존(해상도 낮아짐) | 시계열 카디널리티 한도 | 커스텀 지표 차원 한도 |
| 사용 사례 | 큐 적체·결제 실패 수·배치 소요 시간 지표 → 경보 → SNS → 채팅 | 동일 | 동일 |
| 요금 | 커스텀 지표 **월 $0.30**(첫 1만 개), API 1,000건당 $0.01, 표준 경보 지표당 월 $0.10 | 수집 MiB·샘플 수 기준 | 시계열 수 기준 |
| 공식 문서 | [커스텀 지표](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/publishingMetrics.html) · [경보](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html) | [커스텀 지표](https://cloud.google.com/monitoring/custom-metrics) | [Azure Monitor 지표](https://learn.microsoft.com/azure/azure-monitor/essentials/metrics-custom-overview) |

LAB: [AWS 05 CloudWatch](../../aws/lessons/05-cloudwatch.md)

<a id="log-export"></a>

## ●● 로그 내보내기 · 접근 로그를 S3로

| | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | **구독 필터**(로그 그룹당 2개) → Firehose → S3(버퍼링·압축·파티션). **ALB 접근 로그**: LB 속성으로 S3에 5분 단위. **CloudFront 표준 로그**(v2: S3·CloudWatch·Firehose). **WAF 로그**: 버킷 이름이 `aws-waf-logs-`로 시작해야 함 | 로그 라우터 **싱크**(포함·제외 필터) → Cloud Storage·BigQuery·Pub/Sub·다른 프로젝트 | **진단 설정**(리소스마다) → 스토리지·Event Hubs·Log Analytics |
| 제약 | ALB 로그 버킷은 리전 ELB 서비스 주체에 쓰기 허용 필요, 접근 로그는 최선 노력(누락 가능). 구독 필터는 로그 그룹당 2개 | 싱크 대상 권한(서비스 계정)을 따로 부여 | 리소스마다 설정해야 함 → Azure Policy로 일괄 |
| 사용 사례 | 로그를 S3에 쌓고 Athena로 조회, 수명 주기로 보관·삭제 | BigQuery로 SQL 분석 | 스토리지 장기 보관 |
| 요금 | Vended 로그 S3 전달 GB당(첫 10TB $0.25), Firehose 수집 GB당, S3 저장 | 싱크 자체 무료(대상 요금) | 내보내기 GB당 |
| 공식 문서 | [구독 필터](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/SubscriptionFilters.html) · [ALB 접근 로그](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/enable-access-logging.html) · [WAF 로그](https://docs.aws.amazon.com/waf/latest/developerguide/logging-s3.html) | [로그 라우팅](https://cloud.google.com/logging/docs/routing/overview) | [진단 설정](https://learn.microsoft.com/azure/azure-monitor/essentials/diagnostic-settings) |

<a id="tracing"></a>

## X-Ray · 관리형 Prometheus

| | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | X-Ray(분산 추적) → CloudWatch Application Signals로 통합, OpenTelemetry(ADOT). Amazon Managed Service for Prometheus(워크스페이스, remote write) + Managed Grafana | Cloud Trace, Managed Service for Prometheus(GKE 기본 수집) | Application Insights, Azure Monitor managed Prometheus + Managed Grafana |
| 제약 | 샘플링 비율로 비용 조절, Prometheus 수집 샘플당 과금 | — | — |
| 사용 사례 | 지연 원인 서비스 찾기, K8s 지표 장기 보관 | 동일 | 동일 |
| 공식 문서 | [Application Signals](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-Application-Monitoring-Sections.html) · [AMP](https://docs.aws.amazon.com/prometheus/latest/userguide/what-is-Amazon-Managed-Service-Prometheus.html) | [Managed Prometheus](https://cloud.google.com/stackdriver/docs/managed-prometheus) | [Managed Prometheus](https://learn.microsoft.com/azure/azure-monitor/metrics/prometheus-metrics-overview) |

앱 오류·커널 관측은 [관측 카테고리](../../../observability/README.md)에 있습니다.

## 확인 문제

1. CloudWatch 커스텀 지표 비용이 갑자기 100배 늘었습니다. 가장 먼저 의심할 것은?
2. 로그 그룹 보존 기간을 정하지 않으면 어떻게 되나요?
3. WAF 로그를 S3로 보내려는데 버킷 선택이 안 됩니다. 원인은?
