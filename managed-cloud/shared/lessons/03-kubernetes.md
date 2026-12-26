# 03. 관리형 Kubernetes — EKS·GKE·AKS 운영

[← 02 네트워크](02-network.md) · [학습 순서](../README.md) · [다음: 04 관리형 DB →](04-database.md)

[용어 사전](../glossary.md#관리형-kubernetes) · [3사 비교표](../comparison.md#관리형-kubernetes)

관리형 Kubernetes에서도 버전 지원이 끝나기 전에 업그레이드 일정을 정해야 합니다. 클라우드 업체는 클러스터를 제어하는 **컨트롤 플레인**을 운영합니다. 앱을 실행하는 노드와 네트워크, 접근 권한은 어디까지 직접 관리해야 하는지 서비스별로 살펴봅니다.

이 강의를 마치면:

- EKS·GKE·AKS의 구성 요소를 같은 그림으로 그리고, 각자 "어디까지 클라우드가 하나"를 말합니다.
- 노드 풀 증설·축소, 노드 장애 시 자동 교체를 직접 봅니다.
- 업그레이드 순서(control plane → 애드온 → 노드)와 지원 기간·연장 지원 요금을 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Control plane | 관제탑 | 클러스터 상태를 저장하고 앱을 실행할 노드를 정합니다. 클라우드 업체가 API 서버, etcd, 스케줄러, 컨트롤러를 운영합니다. |
| 노드 풀 / 노드 그룹 | 같은 사양 비행기 편대 | 같은 사양과 설정을 쓰는 노드 묶음입니다. 서비스에 따라 Auto Scaling Group, MIG, VMSS로 관리합니다. |
| 관리형 노드 | 정비사가 딸린 편대 | 생성·교체·업그레이드를 클라우드 API로 요청할 수 있는 노드입니다. OS 패치 시점은 운영자가 관리해야 합니다. |
| Autopilot / Auto Mode / Automatic | 전세기 서비스 | 노드까지 클라우드가 관리. 파드 요청량 기준 과금(GKE Autopilot) 또는 노드 관리 수수료 |
| 애드온 | 기본 장착 장비 | CNI, CoreDNS, kube-proxy, CSI 드라이버 등 클라우드가 버전을 관리하는 구성 요소 |
| 릴리스 채널 | 업데이트 속도 선택 | 새 버전을 얼마나 빨리 받을지 (GKE Rapid/Regular/Stable/Extended, AKS auto-upgrade 채널) |
| 유지보수 창 | 정비 가능 시간대 | 자동 업그레이드가 일어나도 되는 요일·시간 |
| Surge 업그레이드 | 새 비행기 먼저 띄우고 옛 비행기 착륙 | 새 노드를 추가로 만든 뒤 옛 노드를 drain·삭제 |
| 클러스터 오토스케일러 / Karpenter | 승객 수에 맞춰 편대 크기 조절 | Pending 파드가 있으면 노드 추가, 놀면 제거 |

## 2. 구조

**그림 3-1. 물리 구조: 클라우드 계정의 control plane과 고객 계정의 노드**

```mermaid
flowchart TB
    subgraph CP["클라우드 계정 (고객에게 안 보임)"]
        API["kube-apiserver<br/>(엔드포인트: 공인/사설)"]
        ETCD[("etcd")]
        SCH["scheduler / controllers"]
        CCM["클라우드 컨트롤러<br/>(LB·디스크·노드 연동)"]
    end
    subgraph CUST["고객 계정·프로젝트·구독"]
        subgraph NP1["노드 풀 A (ASG / MIG / VMSS)"]
            N1["노드: kubelet + CNI + 파드"]
            N2["노드"]
        end
        LB["클라우드 로드 밸런서"]
        DISK[("블록 디스크 (PV)")]
        IAMR["노드 역할·워크로드 신원"]
    end
    API --- ETCD
    API --> SCH
    N1 -- "kubelet → API (TLS)" --> API
    CCM --> LB
    CCM --> DISK
    N1 -.-> IAMR
```

**그림 3-2. 논리 구조: Kubernetes 객체와 클라우드 리소스의 대응**

```mermaid
flowchart LR
    SVC["Service<br/>type: LoadBalancer"] -->|"클라우드 컨트롤러가 생성"| CLB["클라우드 로드 밸런서"]
    PVC["PVC"] -->|"CSI 드라이버가 생성"| PV["PV"] -->|"대응"| DISK["블록 디스크"]
    SA["ServiceAccount"] -->|"워크로드 신원 연결"| ROLE["클라우드 IAM 역할 · 서비스 계정 · 관리 ID"]
    NODE["Node"] -->|"대응"| VM["VM (노드 풀 구성원)"]
    POOL["노드 풀"] -->|"구현"| GROUP["ASG · MIG · VMSS"]
    GROUP -->|"만듦"| VM
    ADDON["애드온<br/>CNI · CoreDNS · CSI"] -.->|"버전 관리"| NODE
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class ADDON ctrl
```

| 구성 요소 | EKS | GKE | AKS |
| --- | --- | --- | --- |
| 노드 묶음 | Managed node group (ASG) / Karpenter / Auto Mode | Node pool (MIG) / Autopilot | Node pool (VMSS) / Automatic |
| 노드 리소스 위치 | 내 계정의 EC2 | 내 프로젝트의 Compute Engine | **별도 노드 리소스 그룹 `MC_*`** |
| 기본 CNI | Amazon VPC CNI | GKE Dataplane V2(Cilium 기반) | Azure CNI Overlay(Cilium 옵션) |
| 클러스터 접근 권한 | Access entries (IAM → K8s RBAC) | IAM + K8s RBAC | Entra ID + Azure RBAC 또는 K8s RBAC |
| 워크로드 신원 | Pod Identity / IRSA | Workload Identity Federation | Workload ID |
| 오토스케일 | Karpenter·Cluster Autoscaler·Auto Mode | Cluster autoscaler·NAP(노드 자동 프로비저닝) | Cluster autoscaler·NAP(Karpenter 기반) |

## 3. 동작 흐름 — 업그레이드 한 번

**그림 3-3a. 동작 흐름: 제어 영역과 애드온 업그레이드**

```mermaid
sequenceDiagram
    autonumber
    participant O as 운영자
    participant CP as Control plane
    participant AD as 애드온 (CNI·DNS·CSI)
    O->>CP: 1) 사전 점검: 지원 중단 API 사용 여부 (EKS insights / GKE 사용 중단 알림 / AKS 업그레이드 점검)
    O->>CP: 2) control plane 1 minor 올리기 (예: 1.33 → 1.34)
    CP-->>O: 수 분~수십 분, API는 계속 응답 (HA control plane)
    O->>AD: 3) 애드온을 새 버전 호환으로
```

제어 영역과 애드온이 준비되면 워크로드가 실행되는 노드를 교체합니다.

**그림 3-3b. 동작 흐름: 노드를 교체하고 서비스 상태 확인**

```mermaid
sequenceDiagram
    autonumber
    participant O as 운영자
    participant NP as 노드 풀
    participant W as 워크로드 (PDB)
    O->>NP: 4) 노드 풀 업그레이드 (surge)
    NP->>NP: 새 노드 추가 (max surge)
    NP->>W: 옛 노드 cordon + drain (PDB 존중)
    W-->>NP: Pod가 새 노드로 재배치
    NP->>NP: 옛 노드 삭제, 반복
    O->>W: 5) 서비스 지표·오류율 확인
```

- control plane은 **한 번에 minor 1단계**만 올라갑니다. 1.31 → 1.34는 세 번 해야 합니다.
- kubelet(노드)은 control plane보다 **최대 3 minor** 뒤처질 수 있습니다(Kubernetes 1.28 이후 버전 차이 정책). 그 이상 벌어지면 control plane을 못 올립니다.
- PDB(PodDisruptionBudget)가 너무 빡빡하면(`maxUnavailable: 0`) drain이 끝나지 않아 업그레이드가 멈춥니다.

## 4. 지원 기간과 비용

| 항목 | EKS | GKE | AKS |
| --- | --- | --- | --- |
| control plane 요금 | 표준 지원 **$0.10/시간** | **$0.10/시간**, 결제 계정당 월 $74.40 크레딧(존 클러스터·Autopilot 1개분) | **Free 티어 $0**(SLA 없음), Standard·Premium 유료 |
| 표준 지원 기간 | 출시 후 14개월 | 약 14개월 | 커뮤니티 지원 약 12개월 |
| 연장 지원 | 12개월 추가, **$0.60/시간** | Extended 채널, **$0.60/시간**($0.10 + $0.50) | Premium 티어 + LTS, 24개월 |
| 지원 종료 시 | 연장 지원으로 자동 이동 (업그레이드 정책 설정 가능) | 자동 업그레이드 | 지원 버전으로 업그레이드 필요 |
| 노드 | EC2 요금 | Compute Engine 요금 (Autopilot은 파드 요청량) | VM 요금 |

**연장 지원은 6배입니다.** 실습 클러스터를 몇 달 방치하면 control plane 요금만 월 약 $440이 됩니다.

## 5. 운영 작업 한눈에

| 작업 | EKS | GKE | AKS |
| --- | --- | --- | --- |
| 지원 버전 보기 | `aws eks describe-cluster-versions` | `gcloud container get-server-config` | `az aks get-versions` |
| kubeconfig 받기 | `aws eks update-kubeconfig` | `gcloud container clusters get-credentials` | `az aks get-credentials` |
| 노드 수 바꾸기 | `aws eks update-nodegroup-config --scaling-config` | `gcloud container clusters resize` | `az aks nodepool scale` |
| 업그레이드 점검 | `aws eks list-insights` | 사용 중단 API 알림·`gcloud container operations list` | `az aks get-upgrades` |
| control plane 업그레이드 | `aws eks update-cluster-version` | `gcloud container clusters upgrade --master` | `az aks upgrade --control-plane-only` |
| 노드 업그레이드 | `aws eks update-nodegroup-version` | `gcloud container clusters upgrade --node-pool` | `az aks nodepool upgrade` |
| 클러스터 멈추기 | 없음 (노드 0으로 축소해도 control plane 과금) | 없음 | **`az aks stop`** (control plane·노드 과금 중단) |

## 6. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　제어 영역과 작업 노드의 역할 → 버전 변경 시 운영자가 확인할 항목

1. **Skydive에 요청** “이 실습에서 ‘제어 영역과 작업 노드의 역할’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문의 세 환경에서 같은 역할을 하는 항목을 한 줄씩 짝지어 보세요. 계정에 접속할 필요는 없습니다.
3. **결과 확인** ‘버전 변경 시 운영자가 확인할 항목’에 해당하는 근거를 각 환경의 설명에서 찾아 표로 정리하세요. 실측이 필요한 칸은 비워 두세요.

**마무리 질문** EKS에서 노드 그룹을 0대로 줄이면 비용이 0인가요? AKS는 어떤 명령으로 control plane 과금까지 멈출 수 있나요?

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

| 클라우드 | LAB | 실습 1시간 예상 비용(us 리전) |
| --- | --- | --- |
| AWS | [AWS 03 — eksctl로 EKS 만들고 노드 교체·Pod Identity](../../aws/lessons/03-eks.md) | 약 $0.27 (control plane $0.10 + t3.medium 2대 $0.083 + NAT $0.045 + 공인 IPv4·EBS) |
| GCP | [GCP 03 — GKE 존 클러스터·노드 풀·Workload Identity](../../gcp/lessons/03-gke.md) | 약 $0.07 (관리 수수료는 무료 크레딧, e2-medium 2대 + Cloud NAT) |
| Azure | [Azure 03 — AKS Free 티어·노드 풀·Workload ID·stop/start](../../azure/lessons/03-aks.md) | 약 $0.09 (control plane 무료, Standard_B2s 2대 + 디스크 + LB 공인 IP) |

세 LAB 모두 같은 순서입니다. **클러스터 생성 → nginx 배포 → 노드 수 변경 → 노드 하나 강제 삭제 후 자동 교체 관찰 → 워크로드 신원 연결 → 업그레이드 가능 버전 확인 → 삭제.**

## 7. 제약사항

| 제약 | 내용 |
| --- | --- |
| 다운그레이드 불가 | control plane 버전은 되돌릴 수 없음. 새 클러스터로 이전해야 함 |
| 생성 시간 | EKS 10~15분, GKE 5~10분, AKS 5~10분. 실습 시간 계획에 포함 |
| 삭제 순서 | LoadBalancer Service·PVC가 만든 클라우드 LB·디스크는 **Kubernetes에서 먼저 지워야** 깔끔. 클러스터만 지우면 고아 리소스가 남을 수 있음 |
| 공인 API 엔드포인트 | 실습 편의상 공인 엔드포인트를 쓰지만 운영은 사설 + 허용 IP |

## 8. 문제 해결

| 증상 | 의심 |
| --- | --- |
| 노드가 `NotReady` / 클러스터에 안 붙음 | 노드 → API 엔드포인트 경로(사설 서브넷 NAT), 노드 역할 권한, CNI 애드온 |
| 파드 `Pending` | 노드 자원 부족(오토스케일러 로그), 서브넷 IP 부족(EKS), 노드 셀렉터·테인트 |
| `ImagePullBackOff` | NAT/레지스트리 접근, 프라이빗 레지스트리 권한 |
| `kubectl` 401/403 | kubeconfig의 신원이 클러스터 접근 권한에 없음 (EKS access entry, AKS RBAC) |
| 업그레이드가 멈춤 | PDB, 지원 중단 API 사용, 노드 surge용 할당량 부족 |

## 9. 확인 문제

1. EKS에서 노드 그룹을 0대로 줄이면 비용이 0인가요? AKS는 어떤 명령으로 control plane 과금까지 멈출 수 있나요?
2. 1.31 클러스터를 1.34로 올리는 순서를 control plane·노드 기준으로 적으세요. 노드를 1.31에 둔 채 control plane만 1.34로 올릴 수 있나요?
3. 클러스터를 지운 뒤에도 비용이 계속 나온다면 가장 먼저 무엇을 찾나요?

## 참고 자료

- [EKS 요금](https://aws.amazon.com/eks/pricing/) · [EKS 버전 수명 주기](https://docs.aws.amazon.com/eks/latest/userguide/kubernetes-versions.html) · [eksctl](https://eksctl.io/)
- [GKE 요금](https://cloud.google.com/kubernetes-engine/pricing) · [GKE 릴리스 채널](https://cloud.google.com/kubernetes-engine/docs/concepts/release-channels) · [GKE 버전 지원](https://cloud.google.com/kubernetes-engine/versioning)
- [AKS 요금 티어](https://learn.microsoft.com/azure/aks/free-standard-pricing-tiers) · [AKS 지원 버전](https://learn.microsoft.com/azure/aks/supported-kubernetes-versions) · [AKS stop/start](https://learn.microsoft.com/azure/aks/start-stop-cluster)
- [Kubernetes 버전 차이 정책](https://kubernetes.io/releases/version-skew-policy/)
- GPU 노드·추론 서빙은 [AI 추론 카테고리](../../../ai-inference/README.md)의 [클라우드 GPU 서빙](../../../ai-inference/cloud-gpu-serving/README.md) 코스에서 이어집니다.
