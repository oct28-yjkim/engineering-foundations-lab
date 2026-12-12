# 선택 실습 · 실제 서비스 경로에서 확인하기

[과정 안내](README.md) · [개념 설명](concepts.md) · [운영 기록지](runbook.md)

기본 08~21강은 이 문서의 명령을 실행하지 않습니다. 아래 A와 B는 같은 Kubernetes 실험의 실행 환경입니다. **한 가지만 고르세요.** C와 D는 이미 실습 전용 자원을 만든 경우에만 진행합니다. 저장소 루트의 Bash에서 실행하세요.

## A. 로컬 kind에서 준비 검사 비교

**비용** · 기존 PC에서 GCP 사용료 0원. Docker, [kind](https://kind.sigs.k8s.io/docs/user/quick-start/), kubectl이 필요합니다. 이미지 다운로드와 기동 시간을 제외하고 약 2~4분입니다.

**구조** · 클러스터 내부에서 요청하므로 외부 IP와 로드 밸런서를 생성하지 않습니다. 실습 전용 이름이 이미 있다면 기존 클러스터를 재사용하거나 삭제하지 마세요. 원래 사용하던 컨텍스트도 기록합니다.

<!-- lab: skip reason="사용자가 새 로컬 클러스터를 만들 때만 실행" -->
```bash
kubectl config current-context
kind get clusters
kind create cluster --name efl-rollout --wait 120s &&
  bash managed-cloud/gcp-reliability/labs/rollout.sh kind
```

실습은 실행할 때마다 임의 이름의 네임스페이스를 만들고 끝나면 해당 공간만 정리합니다. **이번에 직접 만든 클러스터**도 아래 명령으로 정리합니다. 이전 컨텍스트가 있었다면 `kubectl config use-context`로 복귀하세요.

<!-- lab: skip reason="이번 실습에서 생성한 로컬 클러스터만 직접 정리" -->
```bash
kind delete cluster --name efl-rollout
kind get clusters
```

## B. 기본 03강의 GKE를 잠깐 사용하기

[기본 03강](../gcp/lessons/03-gke.md)의 실습 전용 존 클러스터가 살아 있을 때만 실행합니다. 07강에서 프로젝트를 삭제했다면 A로 충분합니다. [비용표](../shared/cost.md#gcp) 기준 두 노드를 30분 더 쓰면 약 $0.042입니다. 관리비 크레딧이 없으면 $0.05가 추가됩니다. 네트워크와 로그는 별도입니다.

<!-- lab: skip reason="실습 전용 GKE와 비용 확인 후 수동 실행" -->
```bash
source managed-cloud/gcp/labs/env.sh
gcloud container clusters get-credentials "$CLUSTER" --project="$PROJECT" --zone="$ZONE" &&
  bash managed-cloud/gcp-reliability/labs/rollout.sh gke
```

실행 스크립트는 00강의 프로젝트 이름과 라벨, 03강의 클러스터 이름, 현재 컨텍스트를 대조합니다. **네임스페이스 정리 후에도 GKE 노드와 NAT의 과금은 계속됩니다.** 다음 강의를 이어서 하지 않는다면 기본 03강의 정리 절차와 [02강 네트워크 정리](../gcp/lessons/02-network.md)를 진행하세요.

## A와 B의 결과 읽기

**그림 K-1. 물리 구조: 실습 전용 네임스페이스**

```mermaid
flowchart LR
    C["observer 파드"] --> S["orders 내부 Service"]
    S --> A["주문 API 1"]
    S --> B["주문 API 2"]
```

[실행 스크립트](labs/rollout.sh)는 [배포 구성](labs/rollout.yaml)을 적용합니다. 앱은 6초 동안 503을 반환한 뒤 200으로 주문 42를 반환합니다. [측정기](labs/observe.py)는 매 요청마다 새 연결을 엽니다. 요청 사이에는 0.2초를 기다리고 연결 제한 시간은 1초입니다. p95는 오류를 포함한 시도 시간입니다.

| 단계 | 바꾸는 조건 | 판정 |
| --- | --- | --- |
| baseline | 두 파드의 준비를 기다림 | v1:42가 200으로 반환되어야 함 |
| unsafe | 준비 검사 제거와 v2 교체 | 초기화 중 503 또는 연결 오류가 나타날 수 있음 |
| rollback | 직전 템플릿 복원 | v1:42, 오류 0건 |
| gated | 준비 검사를 유지하고 v2 교체 | v1과 v2 모두 관찰, 오류 0건이 목표 |
| rollback | 다시 v1으로 복원 | v1:42와 오류 수 재검사 |

unsafe에서 오류가 없었다면 관찰한 요청 수와 버전 분포를 기록하고 재실행하세요. 표본에서 오류를 못 봤을 수 있습니다. gated에서 실패했다면 실행 로그의 이벤트와 종료 시각을 먼저 봅니다. 두 버전을 모두 관찰하지 못하면 검증 실패로 처리합니다. 이미지 준비가 오래 걸리는 경우 관찰 창을 늘리세요.

이 구성의 `preStop`은 종료를 4초 지연합니다. 장기 요청의 완료나 실제 외부 NEG 드레이닝은 검증하지 않습니다. [GKE 외부 경로 진단](https://docs.cloud.google.com/kubernetes-engine/docs/troubleshooting/load-balancing)에서 백엔드 상태와 연결 종료 기록을 대조하세요. `kubectl port-forward`는 [선택한 파드가 종료되면 세션도 닫히므로](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_port-forward/) 이 실험의 관측 경로로 쓰지 않습니다.

중단 시에는 스크립트가 처음 출력한 컨텍스트와 네임스페이스를 확인합니다. 터미널이 강제 종료되어 공간이 남았다면 그 이름과 일치하는 실습 공간만 정리합니다. 클러스터 전체의 자원 삭제 명령은 사용하지 않습니다.

## C. Cloud SQL 복구와 데이터 대조

[기본 04강](../gcp/lessons/04-cloud-sql.md)의 실습 DB와 [07강 D2](../gcp/lessons/07-incident-drills.md)를 사용합니다. 원본의 이름과 실습 프로젝트를 먼저 확인하세요. 다른 DB에 연결된 셸에서는 실행하지 않습니다. 재시작이 실제로 진행되며 최소 사양과 SSD 10GiB의 원본은 시간당 약 $0.013입니다.

1. 04강에서 복구한 주문 100행을 확인합니다. 한 터미널에는 기존 psql 연결을 유지하고 두 번째 터미널에서 D2의 새 연결 결과를 봅니다.
2. 새 연결마다 시각, 성공 여부를 기록합니다. 기존 세션의 첫 오류, 새 쿼리의 첫 성공과 세 번 연속 성공을 구별하세요. 표본 간격과 쿼리 시간이 있으므로 [14강](lessons/14-recovery.md)의 가상 초 단위를 실제 로그에 그대로 적용하지 않습니다.
3. 원복 후 행 수뿐 아니라 ID와 상품명도 비교합니다. 아래는 04강의 합성 주문 전용 쿼리입니다. 100, 1, 100, 0을 기대합니다. ID는 기본 키입니다.

<!-- lab: skip reason="04강의 실습 DB에서 psql로 직접 대조" -->
```sql
SELECT count(*), min(id), max(id),
       count(*) FILTER (WHERE item IS DISTINCT FROM 'item-' || id)
FROM orders;
```

원본과 시점 복구용 클론은 별도 과금됩니다. 복구 대조 뒤 04강의 정리 단계에서 각각 확인하세요. 중지한 인스턴스에도 디스크와 유휴 IPv4 요금이 남을 수 있습니다.

## D. Cloud Run에서 카나리와 원복 확인

[공식 점진 배포 절차](https://docs.cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration)를 사용합니다. 연습용 서비스 하나와 구분 가능한 두 리비전이 있을 때만 진행하세요. 이전 버전이 100%를 처리하는지 확인하고 서비스 이름, 리전, 두 리비전 이름을 기록합니다.

1. 새 리비전에 트래픽을 보내지 않고 배포합니다. 태그가 있는 URL로 응답의 버전과 주문 ID를 확인합니다.
2. 콘솔의 **트래픽 관리**에서 기존 90%, 신규 10%를 지정합니다. 변경 직후에도 이전 요청은 처리 중일 수 있습니다.
3. 각 리비전의 요청 수, 5xx, 지연 시간과 응답 내용을 확인합니다. 신규 요청이 0건이면 결과를 판정하지 않습니다.
4. 이상이 있으면 기록한 이전 리비전으로 100% 복원합니다. 태그로 직접 호출하는 클라이언트와 DB 변경은 별도 확인합니다.
5. 연습용 서비스와 직접 만든 이미지, 로그 보관 설정을 확인하고 정리합니다. [Cloud Run 무료 사용량](https://cloud.google.com/run/pricing)은 결제 계정의 기존 사용량과 과금 방식에 따라 달라집니다. 최소 인스턴스와 빌드, 이미지 저장 비용도 확인하세요.
