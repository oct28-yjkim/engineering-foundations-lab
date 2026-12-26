# Azure 03. AKS — Free 티어 클러스터·노드 풀·Workload ID·업그레이드·stop/start

[← Azure 02](02-network.md) · [Azure 코스](../README.md) · [공통 강의 03](../../shared/lessons/03-kubernetes.md) · [다음: Azure 04 PostgreSQL →](04-postgresql.md)

AKS 클러스터를 만들면 노드와 디스크는 왜 별도의 리소스 그룹(`MC_*`)에 생길까요? 02강의 사설 서브넷에 Standard_B2s 노드 2대를 배치하고, 노드 수를 바꾸거나 클러스터를 중지·재시작할 때 어떤 자원이 바뀌는지 봅니다. Free 티어에서도 노드 비용은 따로 듭니다.

## 1. Azure에서의 이름

| 공통 개념 | AKS |
| --- | --- |
| control plane 요금 | **Free 티어 $0**(SLA 없음, 10노드 미만 권장) / Standard(SLA) / Premium(LTS) |
| 노드 풀 | Node pool = VM Scale Set. System 풀(필수, CoreDNS 등) / User 풀 |
| 노드 리소스 위치 | **노드 리소스 그룹 `MC_<rg>_<cluster>_<region>`** (VMSS·디스크·LB가 여기) |
| 네트워크 | Azure CNI Overlay(권장: 파드는 오버레이 대역) / Azure CNI(VNet IP) |
| 아웃바운드 | `loadBalancer`(기본) / `userAssignedNATGateway` / `userDefinedRouting` |
| 워크로드 신원 | Workload ID = OIDC 발급자 + 관리 ID의 **페더레이션 자격 증명** |
| 자동 업그레이드 | `--auto-upgrade-channel`(클러스터 버전), `--node-os-upgrade-channel`(노드 OS) + 유지보수 구성 |
| 멈추기 | `az aks stop`(control plane·노드 과금 중단, 상태 보존) |

**그림 3-1. 물리 구조: Microsoft 관리 control plane과 두 리소스 그룹**

```mermaid
flowchart LR
    subgraph MS["Microsoft 관리"]
        CP["AKS control plane (Free 티어)<br/>+ OIDC issuer"]
    end
    subgraph RG["efl...-rg"]
        AKSR["AKS 리소스"]
        MI["관리 ID efl...-mi<br/>(페더레이션: ns/default/sa/net-reader)"]
        NAT["NAT Gateway (02)"]
    end
    subgraph MC["MC_efl...-rg_efl...-aks_eastus"]
        VMSS["VMSS nodepool1<br/>Standard_B2s × 2"]
    end
    VMSS -- "snet-aks 10.40.0.0/20<br/>파드: 192.168.0.0/16 (overlay)" --> CP
    VMSS --> NAT
```

**그림 3-2. 논리 구조: AKS 클러스터를 이루는 객체**

```mermaid
flowchart LR
    AKS["AKS 클러스터<br/>Free 티어"] -->|"가짐"| NP["노드 풀 nodepool1<br/>Standard_B2s × 2"]
    NP -->|"구현"| VMSS["VMSS (MC_ 리소스 그룹)"]
    AKS -->|"네트워크"| CNI["Azure CNI Overlay<br/>파드 192.168.0.0/16"]
    AKS -->|"OIDC issuer"| FED["페더레이션 자격 증명"]
    FED -->|"KSA ns/default/sa/net-reader ↔"| MI["관리 ID efl...-mi"]
    MI -->|"역할 할당"| RBAC["Reader @ RG"]
```

## 2. 실습 비용

| 리소스 | 요금(미국 동부) | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| AKS control plane (Free 티어) | **$0** | — | [AKS 요금](https://azure.microsoft.com/pricing/details/kubernetes-service/) · [요금 티어](https://learn.microsoft.com/azure/aks/free-standard-pricing-tiers) |
| 노드 Standard_B2s × 2 | 약 $0.042/시간 × 2 | 무료 계정 크레딧 | [Linux VM 요금](https://azure.microsoft.com/pricing/details/virtual-machines/linux/) |
| OS 디스크 30GB 관리 디스크 × 2 | 디스크당 월 약 $5 → 시간당 약 $0.014 | — | [관리 디스크 요금](https://azure.microsoft.com/pricing/details/managed-disks/) |
| NAT Gateway + 공인 IP (02) | 약 $0.05/시간 | — | [NAT Gateway 요금](https://azure.microsoft.com/pricing/details/azure-nat-gateway/) |

**합계 약 $0.15/시간.** `az aks stop` 하면 노드 VM 요금이 멈추고 디스크·NAT만 남습니다. Standard 티어로 바꾸면 control plane에 클러스터당 시간 요금이 붙습니다(요금 페이지 확인).

## 3. 준비

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/azure/labs/env.sh
echo "$VNET $MI_CLIENT"                                     # 02·01에서 만든 값
kubectl version --client || az aks install-cli               # kubectl·kubelogin 설치
CLUSTER="$PREFIX-aks"; lab_save CLUSTER "$CLUSTER"
SUBNET_ID=$(az network vnet subnet show -g "$RG" --vnet-name "$VNET" -n snet-aks --query id -o tsv)
az vm list-usage --location "$LOCATION" --query "[?contains(name.value,'standardBSFamily') || name.value=='cores'].{name:localName, used:currentValue, limit:limit}" -o table
```

무료 계정은 리전 vCPU 한도가 작습니다(보통 4). B2s 2대 = 4 vCPU라 한도가 4면 노드를 더 늘릴 수 없습니다. 07 D4에서 이 한도를 일부러 넘겨 봅니다.

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　파드 요구량과 노드 상태 → 배치 결과와 서비스 응답

1. **Skydive에 요청** “이 실습에서 ‘파드 요구량과 노드 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 3-1. 버전 보고, 한 단계 낮은 버전으로 만들기’입니다.
3. **결과 확인** **배치 결과와 서비스 응답**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** AKS를 지우면 MC&#95; 리소스 그룹은 어떻게 되나요? 실습 RG만 지우면?

실행기 계획 · 기본 제외 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 3-1. 버전 보고, 한 단계 낮은 버전으로 만들기

<!-- lab: paid tier=cloud -->
```bash
az aks get-versions --location "$LOCATION" -o table
K_OLD=$(az aks get-versions --location "$LOCATION" --query "values[?isPreview!=\`true\`].version" -o tsv | sort -V | tail -2 | head -1)
echo "생성 버전: $K_OLD"

az aks create -g "$RG" -n "$CLUSTER" --location "$LOCATION" --tier free \
  --kubernetes-version "$K_OLD" \
  --node-count 2 --node-vm-size Standard_B2s --node-osdisk-size 30 --node-osdisk-type Managed \
  --network-plugin azure --network-plugin-mode overlay --pod-cidr 192.168.0.0/16 \
  --vnet-subnet-id "$SUBNET_ID" --outbound-type userAssignedNATGateway \
  --enable-oidc-issuer --enable-workload-identity \
  --auto-upgrade-channel none --node-os-upgrade-channel NodeImage \
  --generate-ssh-keys --tags $TAGS                           # 5~10분
```

`--outbound-type userAssignedNATGateway`: 노드가 02의 NAT로 나갑니다. 클러스터가 아웃바운드용 공인 IP·LB를 따로 만들지 않습니다.

### LAB 3-2. 무엇이 만들어졌나

<!-- lab: paid tier=cloud -->
```bash
az aks show -g "$RG" -n "$CLUSTER" \
  --query '{ver:kubernetesVersion, tier:sku.tier, nodeRg:nodeResourceGroup, outbound:networkProfile.outboundType, plugin:networkProfile.networkPluginMode, oidc:oidcIssuerProfile.issuerUrl, power:powerState.code}' -o json
NODE_RG=$(az aks show -g "$RG" -n "$CLUSTER" --query nodeResourceGroup -o tsv); lab_save NODE_RG "$NODE_RG"
az resource list -g "$NODE_RG" --query '[].{name:name, type:type}' -o table   # VMSS, NIC 없음(VMSS 안), NSG, 관리 ID 등
az aks nodepool list -g "$RG" --cluster-name "$CLUSTER" --query '[].{name:name, mode:mode, count:count, vm:vmSize, ver:orchestratorVersion}' -o table

az aks get-credentials -g "$RG" -n "$CLUSTER" --overwrite-existing
kubectl get nodes -o wide                                  # INTERNAL-IP 10.40.x
kubectl get pods -A -o wide | head                         # Pod IP 192.168.x (오버레이)
```

### LAB 3-3. 워크로드와 노드 풀 조정·오토스케일러

<!-- lab: paid tier=cloud -->
```bash
kubectl create deployment web --image=nginx:1.29.8 --replicas=4
kubectl wait --for=condition=available deploy/web --timeout=180s
kubectl get pods -o wide

az aks nodepool scale -g "$RG" --cluster-name "$CLUSTER" -n nodepool1 --node-count 1
kubectl get nodes; kubectl get pods -o wide                # 4개 Pod가 1대로 몰림
az aks nodepool update -g "$RG" --cluster-name "$CLUSTER" -n nodepool1 \
  --enable-cluster-autoscaler --min-count 1 --max-count 2
kubectl scale deploy/web --replicas=20                     # 일부 Pending → 오토스케일러가 1대 추가
sleep 180; kubectl get nodes
kubectl get events -A --field-selector reason=TriggeredScaleUp | tail -3
kubectl scale deploy/web --replicas=4
```

### LAB 3-4. Workload ID — K8s SA를 01의 관리 ID에 연결

<!-- lab: paid tier=cloud -->
```bash
OIDC=$(az aks show -g "$RG" -n "$CLUSTER" --query oidcIssuerProfile.issuerUrl -o tsv)
az identity federated-credential create --name "$PREFIX-fic" --identity-name "$PREFIX-mi" -g "$RG" \
  --issuer "$OIDC" --subject system:serviceaccount:default:net-reader --audiences api://AzureADTokenExchange

kubectl create serviceaccount net-reader
kubectl annotate serviceaccount net-reader azure.workload.identity/client-id="$MI_CLIENT"
TENANT=$(az account show --query tenantId -o tsv)

cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: wi-test
  labels: { azure.workload.identity/use: "true" }
spec:
  serviceAccountName: net-reader
  restartPolicy: Never
  containers:
  - name: az
    image: mcr.microsoft.com/azure-cli:2.94.0
    command: ["bash","-c"]
    args:
    - az login --service-principal -u "\$AZURE_CLIENT_ID" -t "\$AZURE_TENANT_ID"
        --federated-token "\$(cat \$AZURE_FEDERATED_TOKEN_FILE)" -o none &&
      az network vnet list -g $RG --query '[].name' -o tsv &&
      az network vnet create -g $RG -n should-fail --address-prefixes 10.98.0.0/16 2>&1 | tail -1
EOF
kubectl wait --for=jsonpath='{.status.phase}'=Succeeded pod/wi-test --timeout=180s
kubectl logs wi-test                                       # VNet 이름 출력 후 AuthorizationFailed
kubectl get pod wi-test -o jsonpath='{.spec.containers[0].env[*].name}'; echo   # 웹훅이 주입한 AZURE_* 변수
```

웹훅이 레이블 `azure.workload.identity/use: "true"`가 있는 파드에 `AZURE_CLIENT_ID`·`AZURE_TENANT_ID`·`AZURE_FEDERATED_TOKEN_FILE`을 넣습니다. 파드는 K8s SA 토큰을 Entra ID 토큰으로 교환하고, 관리 ID에 준 **RG Reader** 권한만큼만 할 수 있습니다.

### LAB 3-5. 유지보수 구성과 업그레이드

<!-- lab: paid tier=cloud -->
```bash
az aks maintenanceconfiguration add -g "$RG" --cluster-name "$CLUSTER" -n aksManagedAutoUpgradeSchedule \
  --schedule-type Weekly --day-of-week Saturday --interval-weeks 1 --start-time 18:00 --duration 4 --utc-offset +00:00
az aks get-upgrades -g "$RG" -n "$CLUSTER" -o table

K_NEW=$(az aks get-upgrades -g "$RG" -n "$CLUSTER" --query 'controlPlaneProfile.upgrades[?isPreview!=`true`].kubernetesVersion' -o tsv | sort -V | tail -1)
az aks upgrade -g "$RG" -n "$CLUSTER" --kubernetes-version "$K_NEW" --control-plane-only --yes     # 5~10분
kubectl version | tail -1
az aks nodepool upgrade -g "$RG" --cluster-name "$CLUSTER" -n nodepool1 --kubernetes-version "$K_NEW" \
  --max-surge 1 --yes                                     # 노드 교체 10분+
kubectl get nodes
az aks update -g "$RG" -n "$CLUSTER" --auto-upgrade-channel patch    # 이후 패치는 유지보수 창에서 자동
```

### LAB 3-6. 클러스터 멈추고 다시 켜기

<!-- lab: paid tier=cloud -->
```bash
az aks stop -g "$RG" -n "$CLUSTER"                         # 수 분
az aks show -g "$RG" -n "$CLUSTER" --query powerState.code -o tsv   # Stopped
az vmss list -g "$NODE_RG" --query '[].{name:name, capacity:sku.capacity}' -o table   # 0
kubectl get nodes 2>&1 | tail -1                           # API 서버 접속 불가
az aks start -g "$RG" -n "$CLUSTER"                        # 5분 안팎, 워크로드 정의 보존
kubectl get deploy web
```

## 5. 정리

07 장애 훈련을 이어서 하면 남겨 두거나 `az aks stop`만 합니다.

<!-- lab: paid tier=cloud -->
```bash
kubectl delete pod wi-test --ignore-not-found; kubectl delete deployment web --ignore-not-found
az identity federated-credential delete --name "$PREFIX-fic" --identity-name "$PREFIX-mi" -g "$RG" --yes
az aks delete -g "$RG" -n "$CLUSTER" --yes                 # MC_ 리소스 그룹도 함께 삭제, 5~10분
az group show -n "$NODE_RG" 2>&1 | tail -1                 # ResourceGroupNotFound 이면 끝
```

## 6. 제약·함정

| 함정 | 설명 |
| --- | --- |
| `MC_` 리소스 그룹 직접 수정 | VMSS·NSG를 손으로 바꾸면 AKS 상태와 어긋남. 지원되지 않는 작업 |
| Free 티어 | SLA 없음. 운영은 Standard |
| stop 상태 30일 | 오래 멈춰 두면 지원 버전에서 밀려 start 시 업그레이드 필요 |
| B 시리즈 | 버스트형이라 지속 부하에서 느려짐. 실습 전용 |
| 서브넷 크기 | Overlay는 노드 IP만 VNet에서 씀. Azure CNI(비 overlay)는 파드 수만큼 IP 필요 |

## 7. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 생성 실패 `OperationNotAllowed ... quota` | `az vm list-usage`, 다른 VM 크기·리전 |
| 노드 `NotReady`, 이미지 못 받음 | 서브넷 NAT 연결(02), NSG 아웃바운드 |
| `kubectl` 인증 오류 | `az aks get-credentials --overwrite-existing`, Entra 통합이면 `kubelogin` |
| Workload ID 테스트 `AADSTS70021` | 페더레이션 subject(`system:serviceaccount:ns:sa`)·issuer 불일치 |

## 8. 확인 문제

1. AKS를 지우면 `MC_` 리소스 그룹은 어떻게 되나요? 실습 RG만 지우면?
2. `az aks stop`과 노드 풀 0대 축소는 비용·복구 측면에서 어떻게 다른가요?
