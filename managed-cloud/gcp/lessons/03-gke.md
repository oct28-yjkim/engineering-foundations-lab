# GCP 03. GKE — 존 클러스터·노드 풀·업그레이드·Workload Identity

[← GCP 02](02-network.md) · [GCP 코스](../README.md) · [공통 강의 03](../../shared/lessons/03-kubernetes.md) · [다음: GCP 04 Cloud SQL →](04-cloud-sql.md)

02강에서 준비한 VPC에 사설 노드 2대(e2-medium)로 GKE Standard 존 클러스터를 만듭니다. 노드 수와 업그레이드 시간을 조정한 뒤 앱이 Google Cloud에 접근할 때 쓸 신원을 설정합니다. 월 $74.40 무료 크레딧은 관리 수수료에 적용됩니다. 노드 요금은 따로 확인하세요.

## 1. GCP에서의 이름

| 공통 개념 | GKE |
| --- | --- |
| 모드 | **Standard**(노드 직접 관리) / **Autopilot**(노드까지 Google, 파드 요청량 과금) |
| 위치 | 존 클러스터(control plane 1개 존) / 리전 클러스터(3개 존, 무료 크레딧 대상 아님) |
| 노드 풀 | Node pool = Managed Instance Group (MIG) |
| 버전 정책 | Release channel (Rapid·Regular·Stable·Extended) + 유지보수 창·제외 기간 |
| 워크로드 신원 | Workload Identity Federation for GKE (`PROJECT.svc.id.goog` 풀) |
| 노드 자동 복구·업그레이드 | 노드 풀 옵션 (기본 켜짐) |

**그림 3-1. 물리 구조: Google 관리 control plane과 내 프로젝트의 노드**

```mermaid
flowchart LR
    subgraph G["Google 관리"]
        CP["control plane (us-central1-a)<br/>공인 엔드포인트"]
    end
    subgraph P["내 프로젝트 · VPC efl...-vpc"]
        subgraph MIG["node pool default-pool (MIG)"]
            N1["e2-medium<br/>노드 IP 10.30.x<br/>파드 IP 10.64.x"]
            N2["e2-medium"]
        end
        NAT["Cloud NAT"]
    end
    N1 & N2 --> CP
    N1 --> NAT
    ME["kubectl (gke-gcloud-auth-plugin)"] --> CP
```

**그림 3-2. 논리 구조: GKE 클러스터를 이루는 객체**

```mermaid
flowchart LR
    CL["GKE 클러스터 (zonal)<br/>릴리스 채널"] -->|"가짐"| NP["노드 풀 default-pool<br/>e2-medium × 2"]
    NP -->|"구현"| MIG["관리형 인스턴스 그룹 (MIG)"]
    CL -->|"VPC-native"| SN["서브넷 + 보조 대역<br/>pods · services"]
    CL -->|"워크로드 아이덴티티 풀"| WI["PROJECT.svc.id.goog"]
    WI -->|"주체 principal://…/ns/default/sa/net-reader"| KSA["K8s 서비스 계정"]
    KSA -->|"IAM 역할 직접 부여"| ROLE["roles/compute.viewer"]
    NP -->|"노드 SA"| NSA["노드 서비스 계정"]
```

## 2. 실습 비용

| 리소스 | 요금(us-central1) | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| 클러스터 관리 수수료 | $0.10/시간 (연장 지원 $0.60) | **결제 계정당 월 $74.40 크레딧** = 존 클러스터 1개 상시 | [GKE 요금](https://cloud.google.com/kubernetes-engine/pricing) |
| 노드 e2-medium × 2 | 약 $0.0335/시간 × 2 | 체험 크레딧 | [VM 요금](https://cloud.google.com/compute/vm-instance-pricing) |
| 노드 부팅 디스크 pd-balanced 30GB × 2 | GB당 월 $0.10 → 시간당 약 $0.008 | — | [디스크 요금](https://cloud.google.com/compute/disks-image-pricing) |
| Cloud NAT | 노드 2대 × $0.0014/시간 + 외부 IP 1개 $0.005/시간 + $0.045/GiB | — | [Cloud NAT 요금](https://cloud.google.com/nat/pricing) |

**고정분 약 $0.083/시간**입니다. 관리비 크레딧을 소진하면 시간당 $0.10가 추가됩니다. NAT 처리량, 전송, 로그, 업그레이드 중 임시 노드는 별도입니다.

## 3. 준비

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/gcp/labs/env.sh
echo "$VPC $SUBNET"                                     # 02에서 만든 값
gke-gcloud-auth-plugin --version && kubectl version --client   # 환경 준비 문서 참고
CLUSTER="$PREFIX-gke"; lab_save CLUSTER "$CLUSTER"
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　노드와 파드의 배치 조건 → 준비 상태와 서비스 응답

1. **Skydive에 요청** “이 실습에서 ‘노드와 파드의 배치 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 3-1. 채널의 버전 보고, 기본보다 낮은 버전으로 만들기’입니다.
3. **결과 확인** **준비 상태와 서비스 응답**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 이 클러스터를 리전 클러스터로 만들었다면 한 달 관리 수수료는 얼마이고, 왜 크레딧이 적용되지 않나요?

실행기 계획 · 기본 제외 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 3-1. 채널의 버전 보고, 기본보다 낮은 버전으로 만들기

<!-- lab: paid tier=cloud -->
```bash
gcloud container get-server-config --zone="$ZONE" --flatten=channels \
  --filter="channels.channel=REGULAR" --format="yaml(channels.channel, channels.defaultVersion, channels.validVersions)"
K_DEFAULT=$(gcloud container get-server-config --zone="$ZONE" --flatten=channels \
  --filter="channels.channel=REGULAR" --format="value(channels.defaultVersion)")
K_OLD=$(gcloud container get-server-config --zone="$ZONE" --flatten=channels \
  --filter="channels.channel=REGULAR" --format="value(channels.validVersions)" \
  | tr ';,' '\n\n' | sort -V | awk -v d="$K_DEFAULT" '$0 < d' | tail -1)
echo "기본 $K_DEFAULT / 생성 ${K_OLD:-$K_DEFAULT}"

gcloud container clusters create "$CLUSTER" --zone="$ZONE" \
  --release-channel=regular --cluster-version="${K_OLD:-$K_DEFAULT}" \
  --network="$VPC" --subnetwork="$SUBNET" --enable-ip-alias \
  --cluster-secondary-range-name=pods --services-secondary-range-name=services \
  --enable-private-nodes --master-ipv4-cidr=172.16.0.32/28 \
  --num-nodes=2 --machine-type=e2-medium --disk-type=pd-balanced --disk-size=30 \
  --workload-pool="$PROJECT.svc.id.goog" \
  --labels="$LABELS"                                      # 5~10분
```

`--enable-private-nodes`: 노드에 외부 IP가 없고, 02의 Cloud NAT로 나갑니다. control plane 엔드포인트는 공인으로 남아 내 PC에서 `kubectl`이 됩니다.

### LAB 3-2. 무엇이 만들어졌나

<!-- lab: paid tier=cloud -->
```bash
gcloud container clusters describe "$CLUSTER" --zone="$ZONE" \
  --format='yaml(currentMasterVersion, currentNodeVersion, releaseChannel, location, ipAllocationPolicy.clusterSecondaryRangeName, workloadIdentityConfig, privateClusterConfig.enablePrivateNodes)'
gcloud container node-pools list --cluster="$CLUSTER" --zone="$ZONE"
gcloud compute instance-groups managed list --filter="name~gke-$CLUSTER"   # 노드 풀 = MIG
gcloud container clusters get-credentials "$CLUSTER" --zone="$ZONE"

kubectl get nodes -o wide                                # INTERNAL-IP 10.30.x, EXTERNAL-IP <none>
kubectl get pods -A -o wide | head                       # Pod IP 10.64.x (보조 대역)
```

### LAB 3-3. 워크로드와 노드 풀 크기 조정

파드의 Ready 개수와 실제 요청 성공을 구분하세요. [08강 준비 검사](../../gcp-reliability/lessons/08-rollout.md)와 [선택 실습](../../gcp-reliability/practice.md)에서 변경 도중 요청을 계속 보낼 수 있습니다. [10강](../../gcp-reliability/lessons/10-node-upgrade.md)에서 퇴거와 노드 소실도 비교합니다.

<!-- lab: paid tier=cloud -->
```bash
kubectl create deployment web --image=nginx:1.29.8 --replicas=4
kubectl wait --for=condition=available deploy/web --timeout=180s
kubectl get pods -o wide

gcloud container clusters resize "$CLUSTER" --node-pool=default-pool --num-nodes=3 --zone="$ZONE" --quiet
kubectl get nodes
gcloud container clusters resize "$CLUSTER" --node-pool=default-pool --num-nodes=2 --zone="$ZONE" --quiet
gcloud container operations list --zone="$ZONE" --limit=5 --sort-by=~startTime \
  --format='table(name, operationType, status, startTime)'
```

오토스케일러를 켜려면 `gcloud container node-pools update default-pool --cluster="$CLUSTER" --zone="$ZONE" --enable-autoscaling --min-nodes=1 --max-nodes=3`입니다.

### LAB 3-4. Workload Identity Federation — K8s SA에 GCP 권한 주기

GKE는 K8s 서비스 계정을 **그대로 IAM principal**로 쓸 수 있습니다. GCP 서비스 계정을 따로 만들 필요가 없습니다.

<!-- lab: paid tier=cloud -->
```bash
kubectl create serviceaccount net-reader
gcloud projects add-iam-policy-binding "$PROJECT" --role=roles/compute.viewer --condition=None \
  --member="principal://iam.googleapis.com/projects/$PROJECT_NUMBER/locations/global/workloadIdentityPools/$PROJECT.svc.id.goog/subject/ns/default/sa/net-reader"

kubectl run wi-test --rm -i --restart=Never --image=google/cloud-sdk:594.0.1-slim \
  --overrides='{"spec":{"serviceAccountName":"net-reader"}}' -- \
  gcloud compute networks list --project="$PROJECT"            # 성공
kubectl run wi-test2 --rm -i --restart=Never --image=google/cloud-sdk:594.0.1-slim -- \
  gcloud compute networks list --project="$PROJECT" 2>&1 | tail -2   # default SA: 거부
```

파드 안에서 메타데이터 서버(`169.254.169.254`)를 부르면 GKE 메타데이터 서버가 가로채 K8s SA에 해당하는 토큰을 줍니다. 노드의 Compute SA 권한은 파드에 노출되지 않습니다.

### LAB 3-5. 유지보수 창, 서지 설정, control plane 업그레이드

<!-- lab: paid tier=cloud -->
```bash
gcloud container clusters update "$CLUSTER" --zone="$ZONE" \
  --maintenance-window-start=2026-01-03T18:00:00Z --maintenance-window-end=2026-01-03T22:00:00Z \
  --maintenance-window-recurrence="FREQ=WEEKLY;BYDAY=SA,SU"
gcloud container node-pools update default-pool --cluster="$CLUSTER" --zone="$ZONE" \
  --max-surge-upgrade=1 --max-unavailable-upgrade=0

gcloud container clusters upgrade "$CLUSTER" --zone="$ZONE" --master --cluster-version="$K_DEFAULT" --quiet   # 5~10분
kubectl version | tail -1
gcloud container clusters upgrade "$CLUSTER" --zone="$ZONE" --node-pool=default-pool --quiet               # 노드 교체 10분+
kubectl get nodes
```

유지보수 창 시각은 UTC입니다(토·일 18~22시 UTC = 일·월 03~07시 KST). 릴리스 채널에 등록된 클러스터는 이 창 안에서 **자동 업그레이드**됩니다. 수동 업그레이드는 창과 무관하게 즉시 실행됩니다.

## 5. 정리

07 장애 훈련을 이어서 하면 남겨 둡니다.

<!-- lab: paid tier=cloud -->
```bash
kubectl delete deployment web --ignore-not-found
gcloud projects remove-iam-policy-binding "$PROJECT" --role=roles/compute.viewer --condition=None \
  --member="principal://iam.googleapis.com/projects/$PROJECT_NUMBER/locations/global/workloadIdentityPools/$PROJECT.svc.id.goog/subject/ns/default/sa/net-reader"
gcloud container clusters delete "$CLUSTER" --zone="$ZONE" --quiet     # 5분 안팎
gcloud container clusters list
gcloud compute disks list --filter="name~pvc-"           # PVC가 남긴 디스크가 있으면 삭제
```

## 6. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 리전 클러스터 | 무료 크레딧 대상 아님. 실습은 존 클러스터 |
| 사설 노드 + NAT 없음 | 노드가 이미지를 못 받음 (02 Cloud NAT 필수) |
| 기본 노드 디스크 | 지정하지 않으면 100GB → 비용 3배 |
| `--cluster-version` 범위 | 채널의 `validVersions` 밖은 거부 |
| Autopilot 비교 | 노드 관리가 없는 대신 파드 요청량 과금, DaemonSet·특권 파드 제약 |

## 7. 문제 해결

| 증상 | 확인 |
| --- | --- |
| `gke-gcloud-auth-plugin not found` | 환경 준비 문서의 플러그인 설치 |
| 노드 풀 생성 실패 `IP_SPACE_EXHAUSTED` | 보조 대역 크기 |
| 파드 `ImagePullBackOff` (docker.io) | Cloud NAT, 방화벽 egress 거부 규칙 |
| WI 테스트가 노드 SA로 동작 | 노드 풀 `workloadMetadataConfig.mode=GKE_METADATA` 확인 |

## 8. 확인 문제

1. 이 클러스터를 리전 클러스터로 만들었다면 한 달 관리 수수료는 얼마이고, 왜 크레딧이 적용되지 않나요?
2. Workload Identity 없이 파드가 GCP API를 호출하면 어떤 신원으로 호출되나요?
