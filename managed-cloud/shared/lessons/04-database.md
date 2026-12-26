# 04. 관리형 DB — 백업·복구·고가용성·유지보수

[← 03 관리형 Kubernetes](03-kubernetes.md) · [학습 순서](../README.md) · [다음: 05 모니터링·로깅 →](05-observability.md)

[용어 사전](../glossary.md#관리형-db) · [3사 비교표](../comparison.md#관리형-db)

관리형 DB에서 자동 백업을 켜도 원하는 시점으로 복구할 수 있는 기간은 정해져 있습니다. RDS, Cloud SQL, Azure Database for PostgreSQL에서 백업을 얼마나 보관할지 정하고, **새 인스턴스**에 복원한 데이터를 확인할 때까지의 절차를 비교합니다.

이 강의를 마치면:

- 자동 백업, 수동 스냅샷, 시점 복구(PITR)의 차이를 설명합니다.
- 단일 존과 HA(다중 존 대기 복제본)의 비용·동작 차이를 압니다.
- PostgreSQL 인스턴스를 만들고, 데이터를 넣고, **특정 시점으로 복구한 새 인스턴스**에서 데이터를 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 인스턴스 | 임대한 DB 서버 한 대 | 사용할 DB 엔진과 버전, 서버 크기, 저장 공간을 지정해 만든 DB 서버입니다. |
| 자동 백업 | 매일 찍는 사진 + 그 사이 녹화 | 일일 스냅샷과 변경 기록(WAL)을 보관해 두고 보존 기간 안의 특정 시점으로 복원할 수 있게 합니다. |
| 수동 스냅샷 | 기념사진 | 사용자가 직접 만든 백업입니다. 인스턴스를 삭제해도 남아 있으면 별도로 삭제할 때까지 비용이 듭니다. |
| PITR | 녹화 되감기 | 보존 기간 안 임의 시각(초 단위)으로 **새 인스턴스** 복원 |
| HA (Multi-AZ / Regional / Zone-redundant) | 옆 건물의 대기 서버 | 다른 존에 동기 복제 대기본. 장애 시 자동 전환, 보통 요금 2배 |
| 읽기 복제본 | 열람 전용 사본 | 비동기 복제. 읽기 분산·재해 복구용. 자동 전환 아님 |
| 유지보수 창 | 정비 시간 | 마이너 패치·OS 패치가 적용될 수 있는 주간 시간대. 재시작 동반 가능 |
| 파라미터 그룹 / 플래그 / 서버 매개변수 | DB 설정 파일 | `postgresql.conf`를 API로 바꾸는 방법. 일부는 재시작 필요 |
| 장애 조치(failover) | 대기 서버로 교대 | 기본 노드가 죽으면 DNS 이름이 대기본을 가리키도록 전환. 연결은 끊김 |

## 2. 구조

**그림 4-1. 물리 구조: 존에 나뉜 DB 노드와 백업 저장소**

```mermaid
flowchart LR
    APP["앱 (K8s 파드)"] -- "DNS 엔드포인트<br/>5432" --> EP["DB 엔드포인트 이름"]
    subgraph AZ1["존 A"]
        P[("기본 노드")]
    end
    subgraph AZ2["존 B"]
        S[("대기 노드<br/>(HA일 때만)")]
    end
    EP --> P
    P -- "동기 복제" --> S
    P -- "스냅샷 + WAL 연속 보관" --> BK[("백업 저장소<br/>(객체 스토리지, 리전 내)")]
    BK -- "PITR = 새 인스턴스" --> NEW[("복원 인스턴스")]
    P -- "비동기" --> RR[("읽기 복제본<br/>(선택)")]
```

**그림 4-2. 논리 구조: 인스턴스·설정·백업·복원 객체**

```mermaid
flowchart LR
    INST["DB 인스턴스<br/>엔진 · 버전 · 크기"] -->|"설정 참조"| PG["파라미터 그룹 · 플래그 · 서버 매개변수"]
    INST -->|"매일 자동"| AUTO["자동 백업<br/>스냅샷 + WAL, 보존 기간"]
    INST -->|"직접 찍음"| MAN["수동 스냅샷<br/>인스턴스 삭제 후에도 남음"]
    AUTO -->|"PITR"| NEWI["새 인스턴스"]
    MAN -->|"복원"| NEWI
    INST -->|"HA 옵션"| STBY["대기본<br/>자동 전환"]
    INST -->|"비동기"| RR["읽기 복제본<br/>자동 전환 아님"]
    MW["유지보수 창"] -.->|"패치 시각 제한"| INST
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class MW ctrl
```

## 3. 동작 흐름 — 실수로 테이블을 지웠을 때 PITR

**그림 4-3. 동작 흐름: 실수로 테이블을 지웠을 때**

```mermaid
sequenceDiagram
    autonumber
    participant O as 운영자
    participant API as DB 관리 API
    participant BK as 백업 저장소
    participant NEW as 새 인스턴스
    participant APP as 앱
    Note over O: 14:05 DROP TABLE 사고 발견 (14:03에 실행됨)
    O->>API: 14:02:30 시점으로 복원 요청 (원본 이름과 다른 새 이름)
    API->>BK: 14:02:30 이전 마지막 스냅샷 찾기
    BK-->>NEW: 스냅샷으로 디스크 생성
    BK-->>NEW: 14:02:30까지 WAL 재생
    NEW-->>O: 사용 가능 (수십 분, DB 크기에 비례)
    O->>NEW: 데이터 확인, 필요한 테이블만 덤프
    O->>APP: (선택 1) 원본에 테이블만 되돌려 넣기
    O->>APP: (선택 2) 앱 연결 대상을 새 인스턴스로 교체
```

PITR은 **원본을 되감지 않습니다.** 새 인스턴스가 생기므로 네트워크·보안 설정·파라미터를 다시 맞춰야 하고, 그 인스턴스도 시간당 과금됩니다.

## 4. 3사 차이

| 항목 | Amazon RDS for PostgreSQL | Cloud SQL for PostgreSQL | Azure Database for PostgreSQL (Flexible Server) |
| --- | --- | --- | --- |
| 가장 작은 실습 크기 | db.t4g.micro (2 vCPU 버스트, 1GiB) | db-f1-micro (공유 코어, SLA 없음) | Burstable B1ms (1 vCore, 2GiB) |
| 무료 혜택 | 신규 계정 크레딧으로 충당 | $300 체험 크레딧 | **12개월간 B1ms 750시간 + 32GB 스토리지 무료** |
| HA 방식 | Multi-AZ (대기 1개) / Multi-AZ 클러스터(읽기 가능 대기 2개) | Regional (다른 존 대기) | Zone-redundant / Same-zone HA (**Burstable은 HA 불가**) |
| HA 요금 | 약 2배 | 2배 | 약 2배 |
| 자동 백업 보존 | 0~35일 (0이면 백업 끔) | 1~365개 백업, 로그 보존 1~7일 | 7~35일 |
| PITR 결과 | 새 인스턴스 | 새 인스턴스 (clone) | 새 서버 |
| 멈추기 | `stop-db-instance` (7일 후 자동 시작) | `activation-policy NEVER` | `flexible-server stop` (7일 후 자동 시작) |
| 관리자 비밀번호 | Secrets Manager 자동 관리 옵션 | 직접 설정 / IAM DB 인증 | 직접 설정 / Entra ID 인증 |
| 강제 장애 조치 | `reboot-db-instance --force-failover` | `gcloud sql instances failover` | `flexible-server restart --failover Forced` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　백업 시각과 보존 기간 → 원하는 시점으로의 복구 가능 여부

1. **Skydive에 요청** “이 실습에서 ‘백업 시각과 보존 기간’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문의 세 환경에서 같은 역할을 하는 항목을 한 줄씩 짝지어 보세요. 계정에 접속할 필요는 없습니다.
3. **결과 확인** ‘원하는 시점으로의 복구 가능 여부’에 해당하는 근거를 각 환경의 설명에서 찾아 표로 정리하세요. 실측이 필요한 칸은 비워 두세요.

**마무리 질문** 자동 백업 보존 7일, 매일 03시 스냅샷인 RDS에서 어제 15:20:10으로 복원하면 내부적으로 무엇이 일어나나요?

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

| 클라우드 | LAB | 실습 1시간 예상 비용 |
| --- | --- | --- |
| AWS | [AWS 04 — RDS PostgreSQL 생성·스냅샷·PITR](../../aws/lessons/04-rds.md) | 약 $0.02 (db.t4g.micro $0.016 + 20GB gp3) + 복원 인스턴스 동안 2배 |
| GCP | [GCP 04 — Cloud SQL 생성·백업·PITR 클론](../../gcp/lessons/04-cloud-sql.md) | 약 $0.015 (db-f1-micro $0.0105 + 10GB SSD) + 클론 동안 2배 |
| Azure | [Azure 04 — Flexible Server 생성·PITR·stop/start](../../azure/lessons/04-postgresql.md) | 무료 계정이면 0원(B1ms 750시간), 아니면 시간당 약 2~3센트 |

세 LAB 공통 시나리오: **인스턴스 생성(공인 접근은 내 IP만) → 테이블에 행 넣기 → 시각 기록 → 테이블 DROP → 기록 시각으로 PITR → 새 인스턴스에서 행 확인 → 둘 다 삭제.** PostgreSQL 내부 동작(WAL·복제)은 [PostgreSQL 코스](../../../databases/postgresql/README.md)에서 로컬로 깊게 다룹니다.

## 6. 제약사항

| 제약 | 내용 |
| --- | --- |
| 복원 시간 | DB 크기·WAL 양에 비례. 수 GB도 10분 이상. RTO 계산에 포함 |
| 삭제 시 백업 | 인스턴스를 지우면 자동 백업도 사라짐(설정에 따라 최종 스냅샷만 남음) → 실습 정리 때 `skip-final-snapshot` 여부를 의식적으로 선택 |
| 메이저 업그레이드 | 다운타임 발생, 되돌릴 수 없음 → 스냅샷 후 진행 |
| 스토리지 축소 불가 | 세 클라우드 모두 늘리기만 가능 |
| 공유 코어 | db-f1-micro·Burstable은 성능 측정·SLA 대상 아님. 학습 전용 |

## 7. 문제 해결

| 증상 | 의심 |
| --- | --- |
| 연결 타임아웃 | 공인 접근 허용 IP, 보안 그룹·방화벽, 사설 전용 인스턴스인데 외부에서 접속 |
| `password authentication failed` | 비밀번호 특수문자 셸 이스케이프, 사용자 이름(Azure는 서버 이름 접미 불필요, 예전 Single Server와 혼동) |
| `too many connections` | 작은 인스턴스는 `max_connections`가 낮음. 커넥션 풀(PgBouncer) |
| 갑자기 느려짐 (Burstable) | CPU 크레딧 소진. 지표 `CPUCreditBalance`(AWS) / CPU credits remaining(Azure) |
| 유지보수 후 재시작 | 이벤트 기록(`describe-events`, `operations list`, Activity log) |

## 8. 확인 문제

1. 자동 백업 보존 7일, 매일 03시 스냅샷인 RDS에서 어제 15:20:10으로 복원하면 내부적으로 무엇이 일어나나요?
2. HA를 켜면 백업이 필요 없나요? 실수로 지운 테이블은 대기본에서도 지워지나요?
3. Azure Burstable 인스턴스로 HA 실습을 할 수 없는 이유와 대안은?

## 참고 자료

- [RDS 백업·PITR](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html) · [RDS Multi-AZ](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZ.html) · [RDS PostgreSQL 요금](https://aws.amazon.com/rds/postgresql/pricing/)
- [Cloud SQL 백업](https://cloud.google.com/sql/docs/postgres/backup-recovery/backups) · [Cloud SQL PITR](https://cloud.google.com/sql/docs/postgres/backup-recovery/pitr) · [Cloud SQL 요금](https://cloud.google.com/sql/pricing)
- [Azure PostgreSQL 백업·복원](https://learn.microsoft.com/azure/postgresql/flexible-server/concepts-backup-restore) · [고가용성](https://learn.microsoft.com/azure/postgresql/flexible-server/concepts-high-availability) · [무료 계정으로 사용](https://learn.microsoft.com/azure/postgresql/flexible-server/how-to-deploy-on-azure-free-account)

## 장애 전환 기록 판독

클라우드 계정 없이 [관리형 DB 전환 연습](../../../databases/shared/db-practice/managed.md)에서 접속 복구와 첫 주문 성공 시간을 각각 계산하고 읽기 주소를 점검합니다.
