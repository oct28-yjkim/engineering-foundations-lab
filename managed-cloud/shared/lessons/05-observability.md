# 05. 모니터링·로깅·감사 — 무엇을 보고 언제 깨우나

[← 04 관리형 DB](04-database.md) · [학습 순서](../README.md) · [다음: 06 비용 관리 →](06-cost.md)

[용어 사전](../glossary.md#모니터링로깅) · [3사 비교표](../comparison.md#모니터링로깅)

DB가 느려졌다면 **지표**에서 지연 시간이 늘어난 시각을 찾습니다. 그때 어떤 오류가 났는지는 **로그**에, 누가 설정을 바꿨는지는 **감사 로그**에 남습니다. 서비스별로 어떤 기록을 미리 켜야 하는지와 보관 비용을 확인합니다.

이 강의를 마치면:

- 세 클라우드의 지표·로그·감사 서비스를 이름으로 대응시킵니다.
- DB CPU 지표로 경보를 만들고 이메일 알림까지 연결합니다.
- 감사 로그에서 "누가 이 리소스를 지웠나"를 찾습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 지표 (metric) | 체온계 기록 | CPU 사용률, 연결 수, 응답 시간처럼 시간에 따라 측정한 수치입니다. |
| 로그 (log) | 일기 | 앱이나 DB, Kubernetes의 제어 구성 요소에서 일어난 일을 시각과 함께 문장이나 JSON으로 기록합니다. |
| 감사 로그 | CCTV + 출입 기록 | 누가 언제 어떤 API를 호출했는지 남기는 기록입니다. AWS CloudTrail, GCP Cloud Audit Logs, Azure Activity log에서 확인합니다. |
| 경보 (alarm / alert) | 화재 경보기 | 지표가 조건을 일정 시간 넘으면 상태 전환 + 알림 |
| 알림 경로 | 경보기와 연결된 전화 | SNS 토픽 / Notification channel / Action group |
| 로그 쿼리 언어 | 일기 검색 | CloudWatch Logs Insights, Logging query language(+ Log Analytics SQL), **KQL** |
| 진단 설정 | 녹화 켜기 | Azure 리소스의 로그·지표를 Log Analytics로 보내는 설정. AWS·GCP도 서비스별로 로그 활성화 필요 |
| 보존 기간 | 녹화 보관 기간 | 길수록 비쌈. 기본값이 "무기한"인 곳도 있음(CloudWatch Logs) |

## 2. 구조

**그림 5-1. 논리 구조: 신호의 출처와 저장·경보 경로**

```mermaid
flowchart LR
    subgraph SRC["관리형 리소스"]
        K8S["K8s control plane"]
        DB["관리형 DB"]
        VM["노드·VM·앱"]
    end
    subgraph SINK["관측 서비스"]
        MET[("지표 저장소")]
        LOG[("로그 저장소")]
        AUD[("감사 로그")]
    end
    ALR["경보 규칙"]
    NOTI["알림: 이메일·Slack·PagerDuty"]
    API["클라우드 API"] -- "모든 변경 호출" --> AUD
    DB -- "기본 제공" --> MET
    K8S -- "켜야 함 (과금)" --> LOG
    DB -- "켜야 함" --> LOG
    VM -- "에이전트 설치" --> LOG
    VM -- "에이전트 / 기본 지표" --> MET
    MET --> ALR --> NOTI
    LOG -- "로그 기반 지표" --> MET
```

**그림 5-2a. 물리 구조: 지표에서 경보까지**

```mermaid
flowchart TB
    N["고객 VPC<br/>노드·VM 에이전트"] -->|"HTTPS"| M[("리전별 지표 저장소")]
    D["관리형 DB"] -->|"기본 지표"| M
    M -->|"경보 조건 충족"| A["이메일 · Slack · PagerDuty"]
```

노드에는 CloudWatch, Ops 또는 Azure Monitor 에이전트를 둡니다. 관리형 DB의 기본 지표는 클라우드가 수집합니다.

**그림 5-2b. 물리 구조: 애플리케이션 로그와 감사 로그**

```mermaid
flowchart TB
    N["노드·VM 에이전트"] -->|"HTTPS"| L[("리전별 로그 저장소")]
    K["Kubernetes 제어 영역"] -.->|"수집을 켜면 전송"| L
```

제어 영역 로그를 켜면 비용이 발생할 수 있습니다. 리전별 로그는 로그 그룹·버킷·작업 영역에서 찾고, 계정이나 전역 단위의 감사 로그는 별도로 버킷에 내보낼 수 있습니다.

| 역할 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 지표 | CloudWatch Metrics | Cloud Monitoring | Azure Monitor Metrics |
| 로그 | CloudWatch Logs | Cloud Logging | Log Analytics workspace (Azure Monitor Logs) |
| 로그 쿼리 | Logs Insights | Logging query language / Log Analytics(SQL) | KQL |
| 감사 | CloudTrail (이벤트 기록 90일 무료) | Admin Activity 감사 로그(무료, 400일) | Activity log (90일 무료) |
| 경보 → 알림 | Alarm → SNS topic | Alerting policy → Notification channel | Metric alert → Action group |
| K8s 컨테이너 관측 | Container Insights | GKE 기본 시스템 지표·로그 | Container insights / Managed Prometheus |
| 관리형 Prometheus | Amazon Managed Service for Prometheus | Managed Service for Prometheus | Azure Monitor managed Prometheus |

## 3. 동작 흐름 — DB CPU 경보가 울리기까지

**그림 5-3. 동작 흐름: DB CPU 경보가 울리기까지**

```mermaid
sequenceDiagram
    autonumber
    participant DB as 관리형 DB
    participant M as 지표 저장소
    participant A as 경보 규칙 (CPU > 80%, 5분 중 3번)
    participant N as 알림 경로
    participant O as 운영자
    loop 1분마다
        DB->>M: CPUUtilization 기록
    end
    M->>A: 평가 (데이터 포인트 3/5 초과)
    A->>A: 상태 OK → ALARM
    A->>N: 알림 발송
    N->>O: 이메일 (구독 확인을 해 뒀다면)
    O->>M: 대시보드에서 같은 시간대 연결 수·IOPS 확인
    O->>O: 감사 로그에서 직전 변경(파라미터·크기) 확인
```

알림이 안 오는 가장 흔한 이유는 **이메일 구독 확인 링크를 누르지 않은 것**(SNS, GCP 이메일 채널은 확인 불필요, Azure Action group은 즉시)입니다.

## 4. 무엇을 경보로 만들까 — 최소 세트

| 대상 | 지표 | 왜 |
| --- | --- | --- |
| 관리형 DB | CPU, 남은 스토리지, 연결 수, (Burstable) CPU 크레딧 | 스토리지 가득 = 쓰기 중단 |
| Kubernetes | 노드 NotReady 수, Pending 파드 수, API 서버 5xx | 용량·업그레이드 문제 조기 발견 |
| NAT | 처리 바이트, 포트 할당 실패 | 비용 폭주·연결 실패 |
| 비용 | 예산 80%, 이상 탐지 | 06 강의 |
| 감사 | 루트/소유자 로그인, IAM 정책 변경, 로그 비활성화 | 보안 사고 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　장애 발생과 설정 변경 시각 → 지표·로그·감사 기록에 남는 단서

1. **Skydive에 요청** “이 실습에서 ‘장애 발생과 설정 변경 시각’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문의 세 환경에서 같은 역할을 하는 항목을 한 줄씩 짝지어 보세요. 계정에 접속할 필요는 없습니다.
3. **결과 확인** ‘지표·로그·감사 기록에 남는 단서’에 해당하는 근거를 각 환경의 설명에서 찾아 표로 정리하세요. 실측이 필요한 칸은 비워 두세요.

**마무리 질문** "누가 DB를 지웠나"는 지표·로그·감사 로그 중 어디서 찾나요? 세 클라우드에서 각각 서비스 이름은?

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

| 클라우드 | LAB | 비용 |
| --- | --- | --- |
| AWS | [AWS 05 — CloudWatch 경보·Logs Insights·CloudTrail](../../aws/lessons/05-cloudwatch.md) | 경보 $0.10/월(비례), 로그 수집 $0.50/GB, 실습량이면 수 센트 |
| GCP | [GCP 05 — Cloud Logging 쿼리·로그 기반 지표·알림 정책·감사 로그](../../gcp/lessons/05-observability.md) | 로그 월 50GiB 무료, 무료 지표 기반 경보는 실습량 무료 수준 |
| Azure | [Azure 05 — Log Analytics·진단 설정·KQL·Metric alert·Activity log](../../azure/lessons/05-monitor.md) | Log Analytics 수집 GB당 과금(월 첫 5GB 무료 범위), 실습량이면 수 센트 |

## 6. 제약사항

| 제약 | 내용 |
| --- | --- |
| 수집 지연 | 지표 1~5분, 로그 수십 초~수 분, 감사 로그 최대 15분(CloudTrail). LAB에서 바로 안 보여도 기다림 |
| 기본 보존 | CloudWatch Logs 기본 **무기한** → 보존 기간 설정 필수. Log Analytics 기본 30일, GCP `_Default` 버킷 30일 |
| 데이터 이벤트 | S3 객체 읽기 같은 데이터 접근 감사는 기본 꺼짐, 켜면 비쌈 |
| 지표 해상도 | 기본 1분/5분. 초 단위는 사용자 지정 지표·추가 요금 |

## 7. 문제 해결

| 증상 | 의심 |
| --- | --- |
| 경보가 `INSUFFICIENT_DATA`에 머묾 | 지표 이름·차원(인스턴스 ID) 오타, 지표가 아직 없음 |
| 알림이 안 옴 | 구독 미확인, 스팸함, 알림 경로가 경보에 연결 안 됨 |
| 로그가 비어 있음 | 서비스 로그 활성화·진단 설정 누락, 권한(로그 쓰기 역할) |
| 로그 비용 급증 | 디버그 로그 레벨, K8s audit 로그 전부 수집, 보존 무기한 |

## 8. 확인 문제

1. "누가 DB를 지웠나"는 지표·로그·감사 로그 중 어디서 찾나요? 세 클라우드에서 각각 서비스 이름은?
2. CloudWatch Logs 그룹을 보존 기간 설정 없이 만들면 어떤 일이 생기나요?
3. 경보 조건을 "1분 중 1번 초과"로 두면 운영에서 어떤 문제가 생기나요?

## 참고 자료

- [CloudWatch 요금](https://aws.amazon.com/cloudwatch/pricing/) · [CloudTrail 이벤트 기록](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html) · [Logs Insights 쿼리 문법](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html)
- [Cloud Logging 쿼리 언어](https://cloud.google.com/logging/docs/view/logging-query-language) · [Cloud Audit Logs](https://cloud.google.com/logging/docs/audit) · [Observability 요금](https://cloud.google.com/stackdriver/pricing)
- [Azure Monitor 개요](https://learn.microsoft.com/azure/azure-monitor/overview) · [KQL 개요](https://learn.microsoft.com/kusto/query/) · [Azure Monitor 요금](https://azure.microsoft.com/pricing/details/monitor/)
- 오류·trace·커널 관측은 [관측 카테고리](../../../observability/README.md) (Sentry·eBPF)에서 이어집니다.
- 관리형 서비스 없이 같은 일을 직접 구성하는 방법(Prometheus·Loki·Tempo·Alertmanager·Thanos, 서비스별 대응표)은 [온프레미스 모니터링](../../../observability/onprem-monitoring/README.md#클라우드-관리형과-무엇이-다른가)에 있습니다.
