# 07. 장애 대응 — 클라우드 문제인가, 내 설정 문제인가

[← 06 비용 관리](06-cost.md) · [학습 순서](../README.md) · [코스 목차](../../README.md)

[용어 사전](../glossary.md#장애-대응) · [3사 비교표](../comparison.md#장애-대응) · [사건 기록 양식](../../../foundations/templates/incident-report.md)

장애가 발생한 첫 5분에는 **어디까지 영향을 받았는지** 확인합니다. 클라우드 상태 공지와 내 자원의 상태를 대조하고 감사 로그에서 최근 변경을 찾습니다. 오류 메시지로 한도·권한·네트워크 문제를 구분한 뒤 노드 교체나 DB 복원이 필요한지 판단합니다.

이 강의를 마치면:

- 세 클라우드의 상태 확인 도구(전역 상태 페이지 vs 내 계정 맞춤 상태)를 구분합니다.
- 노드 강제 삭제, DB 재시작·장애 조치, 권한 회수, 할당량 초과를 직접 일으키고 회복합니다.
- 사건 기록을 "증상 → 범위 → 가설 → 증거 → 조치 → 회복 확인"으로 씁니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 전역 상태 페이지 | 지하철 운행 정보 전광판 | 서비스와 리전별로 발생한 장애를 클라우드 업체가 공개적으로 알리는 페이지입니다. |
| 맞춤 상태 (Personal/Service/Resource Health) | 내 열차 지연 문자 | 공지된 장애가 내 계정에서 사용하는 자원에도 영향을 주는지 보여 줍니다. |
| 할당량 (quota) | 동시 대출 권수 한도 | 리전별로 사용할 수 있는 vCPU, IP, 클러스터 등의 최대 수입니다. 한도를 넘기면 새 자원을 만들 수 없습니다. |
| 용량 부족 | 매진 | 할당량은 남았는데 그 존에 해당 VM 재고가 없음 |
| RTO / RPO | 복구까지 걸리는 시간 / 잃어도 되는 데이터 양 | 복구 목표 시간 / 복구 목표 시점 |
| Runbook | 비상 매뉴얼 | 증상별로 확인할 명령과 조치 순서 |
| 사후 검토 (postmortem) | 사고 보고서 | 비난 없이 원인·재발 방지 기록 |

## 2. 구조 — 첫 5분 분기

**그림 7-1. 논리 구조: 첫 5분 분기**

```mermaid
flowchart TB
    S["증상: 서비스 오류율 급증"] --> H{"클라우드 상태<br/>(맞춤 상태) 이상?"}
    H -- "예" --> CL["클라우드 장애 대응<br/>다른 존/리전으로 우회, 공지 구독"]
    H -- "아니요" --> C{"최근 변경?<br/>(감사 로그 1시간)"}
    C -- "예" --> RB["변경 되돌리기 / 영향 확인"]
    C -- "아니요" --> E{"오류 문구"}
    E -- "AccessDenied·403" --> IAM["IAM·조직 정책"]
    E -- "Quota·LimitExceeded" --> Q["할당량 증설 요청·다른 리전"]
    E -- "Insufficient capacity" --> CAP["다른 존·다른 VM 종류"]
    E -- "Timeout" --> NET["네트워크·보안 규칙·NAT"]
    E -- "노드/인스턴스 비정상" --> REP["노드 교체·DB 장애 조치·PITR"]
```

**그림 7-2. 물리 구조: 장애가 어느 경계에서 났는지 보는 지도**

```mermaid
flowchart TB
    STATUS["전역 상태 페이지<br/>서비스·리전 공지"]
    HEALTH["맞춤 상태<br/>내 계정 리소스 영향"]
    subgraph ACCOUNT["계정·프로젝트·구독 (할당량 경계)"]
        subgraph REGION["리전 (리전 장애면 다른 리전으로)"]
            subgraph AZA["가용 영역 A (존 장애·용량 부족)"]
                NA["노드 · DB 기본"]
            end
            subgraph AZB["가용 영역 B"]
                NB["노드 · DB 대기"]
            end
            NAT["NAT · LB (네트워크 경로)"]
        end
    end
    STATUS -.->|"공지"| REGION
    HEALTH -.->|"영향 알림"| NA
    NA -->|"나가는 연결"| NAT
    NB -->|"나가는 연결"| NAT
    NA -.->|"장애 조치"| NB
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class STATUS,HEALTH ctrl
    class NA,NB,NAT proc
```

| 도구 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 전역 상태 | AWS Health Dashboard (공개) | Google Cloud Service Health (공개) | Azure status |
| 내 계정 맞춤 | AWS Health 계정 이벤트 (콘솔 무료, **API는 Business 이상 지원 플랜**) | Personalized Service Health (콘솔·API) | Service Health·**Resource Health** (무료 API) |
| 감사 로그 | CloudTrail | Cloud Audit Logs | Activity log |
| 할당량 | Service Quotas | Cloud Quotas (`gcloud compute regions describe`) | `az vm list-usage`, Quotas |
| 노드 자동 교체 | ASG 헬스 체크 | MIG 자동 복구·GKE 노드 자동 복구 | VMSS·AKS 노드 자동 복구 |

## 3. 동작 흐름 — Kubernetes 노드 하나가 사라질 때

**그림 7-3. 동작 흐름: Kubernetes 노드 하나가 죽었을 때**

```mermaid
sequenceDiagram
    autonumber
    participant VM as 노드 VM
    participant G as 노드 그룹 (ASG/MIG/VMSS)
    participant K as K8s control plane
    participant P as Pod (Deployment replicas=3)
    VM-xVM: 강제 종료 (하드웨어 장애 / 실수로 삭제)
    K->>K: kubelet 하트비트 끊김 → 약 40초 후 NotReady
    K->>P: 일정 시간 후 그 노드의 Pod 축출, 다른 노드에 재생성
    G->>G: 원하는 노드 수(2) < 실제(1) 감지
    G->>VM: 새 VM 생성 (수 분)
    VM->>K: 새 노드 Join → Ready
    K->>P: 이후 새 Pod는 새 노드에도 배치
```

- Deployment가 replicas 1이면 노드 장애 = 서비스 중단입니다. **replicas ≥ 2 + 여러 존 분산 + PDB**가 기본입니다.
- 사라진 노드의 로컬 데이터(emptyDir)는 복구되지 않습니다. PV는 다른 노드에 다시 붙지만 **같은 존**이어야 합니다.

## 4. 훈련 시나리오 (세 클라우드 공통)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　장애 직전의 변경 이력 → 원인 후보를 구분하는 첫 관측값

1. **Skydive에 요청** “이 실습에서 ‘장애 직전의 변경 이력’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문의 세 환경에서 같은 역할을 하는 항목을 한 줄씩 짝지어 보세요. 계정에 접속할 필요는 없습니다.
3. **결과 확인** ‘원인 후보를 구분하는 첫 관측값’에 해당하는 근거를 각 환경의 설명에서 찾아 표로 정리하세요. 실측이 필요한 칸은 비워 두세요.

**마무리 질문** 오류율이 올랐을 때 상태 페이지보다 감사 로그를 먼저 보는 경우는 언제인가요?

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

| 번호 | 일으키는 장애 | 관찰 | 회복 확인 |
| --- | --- | --- | --- |
| D1 | K8s 노드 VM 강제 삭제 | NotReady → 파드 재배치 → 새 노드 Join | Ready 노드 수, 파드 전부 Running |
| D2 | 관리형 DB 재시작(HA면 강제 장애 조치) | 연결 끊김 시간, 이벤트 기록 | 같은 엔드포인트로 재연결 |
| D3 | 권한 회수 | 앱/CLI의 거부 오류 문구 | 감사 로그에서 회수 이벤트 찾기, 권한 복구 |
| D4 | 할당량 초과 시도 (노드 수를 한도 이상으로) | 오류 문구 | 할당량 조회 명령으로 원인 확인 |
| D5 | 리소스 삭제 범인 찾기 | — | 감사 로그에서 Delete 이벤트의 주체·시각 |

각 클라우드 LAB:

| 클라우드 | LAB | 비용 |
| --- | --- | --- |
| AWS | [AWS 07 — 장애 훈련 D1~D5](../../aws/lessons/07-incident-drills.md) | 03·04 리소스를 쓰는 동안의 시간당 비용(약 $0.30/시간) |
| GCP | [GCP 07 — 장애 훈련 D1~D5](../../gcp/lessons/07-incident-drills.md) | 약 $0.09/시간 |
| Azure | [Azure 07 — 장애 훈련 D1~D5](../../azure/lessons/07-incident-drills.md) | 약 $0.10/시간 |

## 5. 제약사항

| 제약 | 내용 |
| --- | --- |
| 단일 존 실습 | 실습 클러스터·DB는 비용 때문에 단일 존. 존 장애 훈련은 설계로만 다룸 |
| HA 장애 조치 | 진짜 장애 조치는 HA 인스턴스에서만 가능(요금 2배). 단일 인스턴스는 재시작으로 대신 관찰 |
| 상태 API 권한 | AWS Health API는 Business·Enterprise 지원 플랜 필요. 실습은 콘솔 또는 공개 RSS |
| 지연 | 감사 로그는 수 분 늦게 보일 수 있음 |

## 6. 확인 문제

1. 오류율이 올랐을 때 상태 페이지보다 감사 로그를 먼저 보는 경우는 언제인가요?
2. `InsufficientInstanceCapacity`와 `VcpuLimitExceeded`는 대응이 어떻게 다른가요?
3. replicas=1인 Deployment가 있는 노드를 지우면 무엇이 일어나고, 무엇으로 예방하나요?

## 참고 자료

- [AWS Health](https://docs.aws.amazon.com/health/latest/ug/what-is-aws-health.html) · [Service Quotas](https://docs.aws.amazon.com/servicequotas/latest/userguide/intro.html)
- [Personalized Service Health](https://cloud.google.com/service-health/docs/overview) · [GKE 노드 자동 복구](https://cloud.google.com/kubernetes-engine/docs/how-to/node-auto-repair) · [Cloud Quotas](https://cloud.google.com/docs/quotas/overview)
- [Azure Service Health](https://learn.microsoft.com/azure/service-health/overview) · [Resource Health](https://learn.microsoft.com/azure/service-health/resource-health-overview) · [AKS 노드 자동 복구](https://learn.microsoft.com/azure/aks/node-auto-repair)
- 사설 클라우드 장애 훈련 비교: [OpenStack 07 운영·장애 훈련](../../../provisioning/openstack/lessons/07-operations.md)
