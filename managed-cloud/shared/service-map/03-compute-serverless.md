# 03 컴퓨트 — ECS · EC2·EBS·ASG · Lambda · API Gateway · EKS · Step Functions · Amplify · ECR

프로그램을 실행할 때 직접 관리할 범위를 정하면 가상 서버, 컨테이너, 함수 중 무엇이 적합한지 좁힐 수 있습니다.

[← 02 트래픽·DNS](02-traffic-dns.md) · [대응표 목록](README.md) · [다음: 04 데이터 →](04-data.md)

●● 많이 씀 · ● 씀 · 표시 없음 = 비교용 참고

| AWS | GCP | Azure | 한 줄 선택 기준 |
| --- | --- | --- | --- |
| ● EKS | GKE | AKS | 컨테이너가 많고 K8s 생태계(GitOps·메시·오퍼레이터)를 쓸 때 |
| ●● ECS(Fargate) | Cloud Run | Container Apps | K8s 없이 컨테이너만 돌릴 때 |
| ●● EC2·EBS·ASG | Compute Engine·PD·MIG | VM·Managed Disk·VMSS | OS를 직접 관리, 노드 그룹의 바탕 |
| ●● Lambda | Cloud Run functions | Azure Functions | 이벤트 하나에 짧은 코드 |
| ●● API Gateway | API Gateway·Apigee | API Management | 공개 API 인증·한도·버전 |
| ● Step Functions | Workflows | Logic Apps·Durable Functions | 여러 단계 작업 순서·재시도 |
| ● Amplify Hosting | Firebase Hosting·App Hosting | Static Web Apps | 프런트엔드 빌드·배포 |
| ●● ECR | Artifact Registry | Container Registry(ACR) | 이미지 저장 |

<a id="eks"></a>

## ● EKS — 관리형 Kubernetes

| | AWS EKS | GCP GKE | Azure AKS |
| --- | --- | --- | --- |
| 기반 | control plane(API 서버·etcd)을 AWS가 운영, 노드는 **관리형 노드 그룹**(ASG)·Karpenter·Fargate·Auto Mode. 파드는 VPC CNI로 **VPC IP를 직접** 받음 | Standard(노드 직접) / **Autopilot**(파드 단위 과금, 노드 관리 없음). VPC 네이티브(별칭 IP) | control plane 무료(Free 티어), 노드 풀은 VMSS. Azure CNI Overlay 또는 파드 서브넷 |
| 제약 | 파드 수가 **인스턴스 ENI·IP 수**에 묶임(접두사 위임으로 완화). 버전 표준 지원 14개월, 이후 연장 지원 시간당 $0.60. 노드 그룹 교체는 새 그룹 생성 → cordon·drain → 옛 그룹 삭제 | 릴리스 채널 자동 업그레이드(유지 보수 창으로 조절). Autopilot은 특권 파드·일부 DaemonSet 제한 | Free 티어는 SLA 없음(Standard 티어 유료). 노드 풀 OS 업그레이드 채널 별도 |
| 사용 사례 | 클러스터 여러 개(환경·팀별), ArgoCD GitOps, Sealed Secrets로 Git에 암호화된 Secret | 운영 부담을 줄이려면 Autopilot | Entra ID 통합 사내 서비스 |
| 요금 | 클러스터 **$0.10/시간** + 노드 | 클러스터 $0.10/시간(존·Autopilot 1개는 월 $74.40 크레딧으로 상쇄) | Free 티어 $0, Standard $0.10/시간 |
| 공식 문서 | [EKS](https://docs.aws.amazon.com/eks/latest/userguide/what-is-eks.html) | [GKE](https://cloud.google.com/kubernetes-engine/docs/concepts/kubernetes-engine-overview) | [AKS](https://learn.microsoft.com/azure/aks/what-is-aks) |

LAB: [AWS 03 EKS](../../aws/lessons/03-eks.md) · [GCP 03 GKE](../../gcp/lessons/03-gke.md) · [Azure 03 AKS](../../azure/lessons/03-aks.md)

<a id="cluster-access"></a>

### ● 클러스터 접근 권한 (kubectl 권한 부여)

| | EKS 액세스 항목 | GKE | AKS |
| --- | --- | --- | --- |
| 기반 | IAM 주체(사용자·역할)를 **액세스 항목**으로 등록하고 액세스 정책(Admin·Edit·View)을 클러스터 또는 네임스페이스 범위로 연결. 옛 `aws-auth` ConfigMap 대체 | IAM 역할(클러스터 수준) + K8s RBAC(네임스페이스 수준), Google 그룹을 RBAC 주체로 | Entra ID 인증 + **Azure RBAC for Kubernetes** 또는 K8s RBAC |
| 제약 | 인증 모드를 `API`로 바꾸면 ConfigMap 방식으로 되돌릴 수 없음 | IAM과 RBAC 중 **하나라도 허용하면** 허용 | 로컬 계정을 끄지 않으면 인증서 기반 관리자 접근이 남음 |
| 사용 사례 | 팀 역할마다 네임스페이스 Edit, 운영 역할만 Admin | 그룹 단위 네임스페이스 권한 | 사내 그룹 기반 권한 |

LAB: [AWS 08 멀티 계정 IAM](../../aws/lessons/08-multi-account-iam.md#lab-8-5-eks-액세스-항목)

<a id="ecs"></a>

## ●● ECS — 컨테이너 오케스트레이션(K8s 없이)

| | AWS ECS(Fargate·EC2) | GCP Cloud Run | Azure Container Apps |
| --- | --- | --- | --- |
| 기반 | 작업 정의(컨테이너 묶음) → 서비스(원하는 개수 유지·ALB 연결). Fargate는 작업마다 격리된 마이크로 VM, `awsvpc` 모드로 작업마다 ENI | 요청 기반 자동 확장(0까지), 요청이 없으면 과금 없음. 작업(Job)도 실행 | KEDA 기반 확장(0까지), Dapr 통합, 내부적으로 K8s |
| 제약 | 작업마다 ENI → 서브넷 IP 소모. Fargate는 GPU 없음·디스크 200GiB 한도 | 요청 타임아웃 최대 60분, 상태 저장 불가 | 환경(VNet) 단위 구성 |
| 사용 사례 | 단순 웹·워커, 로그는 `awslogs` 드라이버로 CloudWatch Logs | HTTP 서비스, 이벤트 처리 | 마이크로서비스, 이벤트 기반 워커 |
| 요금 | ECS 무료, Fargate vCPU·GB 시간 | vCPU·GiB 초 + 요청 수 | vCPU·GiB 초(무료 허용량 있음) |
| 공식 문서 | [ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/Welcome.html) | [Cloud Run](https://cloud.google.com/run/docs/overview/what-is-cloud-run) | [Container Apps](https://learn.microsoft.com/azure/container-apps/overview) |

<a id="ec2"></a>

## ●● EC2 · EBS · 스냅샷 · Auto Scaling · Elastic IP

| | AWS EC2 · EBS · ASG | GCP Compute Engine · PD · MIG | Azure VM · Managed Disk · VMSS |
| --- | --- | --- | --- |
| 기반 | 인스턴스 유형(Graviton Arm은 같은 성능 대비 저렴, t 계열은 **CPU 크레딧**). 디스크는 **EBS**(gp3: 용량과 IOPS·처리량을 따로 지정), 블록 단위 증분 **스냅샷**(S3에 저장, 다른 리전 복사), 시작 템플릿 → **Auto Scaling 그룹**(원하는 수 유지, 정책·예약 확장, 인스턴스 새로 고침), EIP는 계정에 고정된 공인 IPv4 | 머신 유형(C4A Axion·T2A Arm), Persistent Disk·Hyperdisk, 스냅샷, 인스턴스 템플릿 → **관리형 인스턴스 그룹(MIG)** | VM 크기(Cobalt 100 Arm), Managed Disk(Premium SSD v2), 스냅샷, **VMSS** |
| 제약 | EBS 볼륨은 **AZ에 묶임**(다른 AZ로 옮기려면 스냅샷 → 복원). 스냅샷은 지우지 않으면 계속 쌓여 과금 → Data Lifecycle Manager·AWS Backup으로 보존 정책. ASG는 헬스 체크 실패 시 교체, 시작 템플릿 버전 관리. **모든 공인 IPv4는 시간당 $0.005**. arm64 이미지 필요 | PD는 존 단위(리전 PD 선택) | Managed Disk 존 단위(ZRS 선택) |
| 사용 사례 | ECS·EKS 노드 그룹의 바탕(ASG), 배스천·상시 서버, 파트너에 고정 출발 IP 제공(EIP), AMI 갱신 후 인스턴스 새로 고침 | 동일 | 동일 |
| 요금 | 인스턴스 시간(t4g.small 약 $0.0168/시간), gp3 GB-월 $0.08, 스냅샷 GB-월 $0.05 | 머신 시간 + 디스크 GB-월 | VM 시간 + 디스크 |
| 공식 문서 | [EBS](https://docs.aws.amazon.com/ebs/latest/userguide/what-is-ebs.html) · [스냅샷](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-snapshots.html) · [Auto Scaling](https://docs.aws.amazon.com/autoscaling/ec2/userguide/what-is-amazon-ec2-auto-scaling.html) · [공인 IPv4 요금](https://aws.amazon.com/vpc/pricing/) | [MIG](https://cloud.google.com/compute/docs/instance-groups) | [VMSS](https://learn.microsoft.com/azure/virtual-machine-scale-sets/overview) |

<a id="lambda"></a>

## ●● Lambda — 함수 서버리스

| | AWS Lambda | GCP Cloud Run functions | Azure Functions |
| --- | --- | --- | --- |
| 기반 | 이벤트(SQS·S3·EventBridge·ALB·API Gateway)가 오면 실행 환경을 띄워 함수 실행. 메모리에 비례해 CPU 배정. VPC 연결 시 Hyperplane ENI 공유 | Cloud Run 위에서 함수 단위 배포, 이벤트는 Eventarc | Flex Consumption·Premium·전용 플랜, 트리거·바인딩 |
| 제약 | 최대 15분, 메모리 10GB, 동시 실행 리전당 1,000(기본). 콜드 스타트. VPC 함수를 지워도 ENI 정리에 수십 분 | 요청 타임아웃(HTTP 60분) | 플랜별 타임아웃·VNet 통합 차이 |
| 사용 사례 | 큐 소비자(consumer), 파일 업로드 후처리, 운영 자동화, ALB 대상 | 동일 | 동일 |
| 요금 | 요청 백만 건당 $0.20 + GB-초(월 100만 요청·40만 GB-초 무료) | 요청·vCPU·메모리 초 | 실행·GB-초(무료 허용량) |
| 공식 문서 | [Lambda](https://docs.aws.amazon.com/lambda/latest/dg/welcome.html) | [Cloud Run functions](https://cloud.google.com/functions/docs/concepts/overview) | [Functions](https://learn.microsoft.com/azure/azure-functions/functions-overview) |

LAB: [AWS 10](../../aws/lessons/10-nlb-alb.md)에서 ALB 대상과 VPC 안 테스트 클라이언트로 씁니다.

<a id="api-gateway"></a>

## ●● API Gateway

| | AWS API Gateway | GCP API Gateway · Apigee | Azure API Management |
| --- | --- | --- | --- |
| 기반 | REST API(기능 많음: 사용 계획·API 키·요청 검증·사설 API) / HTTP API(저렴·빠름, JWT 인증) / WebSocket. 백엔드: Lambda·HTTP·VPC Link | API Gateway(OpenAPI 기반, 서버리스 백엔드) / Apigee(기업용 API 관리) | 게이트웨이 + 개발자 포털 + 정책(한도·변환·인증) |
| 제약 | 통합 타임아웃 기본 29초(REST는 증설 가능), 페이로드 10MB | Apigee는 비쌈 | 티어별 처리량, Developer 티어 SLA 없음 |
| 사용 사례 | 공개 API 앞 인증·속도 제한, Lambda 앞 HTTP 진입점 | 동일 | 사내·외부 API 통합 관리 |
| 요금 | HTTP API 백만 건당 $1.00(3억 건까지), REST 백만 건당 $3.50 | 호출 수 기준 | 티어별 시간 요금 |
| 공식 문서 | [API Gateway](https://docs.aws.amazon.com/apigateway/latest/developerguide/welcome.html) | [API Gateway](https://cloud.google.com/api-gateway/docs/about-api-gateway) | [API Management](https://learn.microsoft.com/azure/api-management/api-management-key-concepts) |

<a id="step-functions"></a>

## ● Step Functions — 워크플로

| | AWS Step Functions | GCP Workflows | Azure Logic Apps · Durable Functions |
| --- | --- | --- | --- |
| 기반 | 상태 기계(JSON/ASL). 단계마다 재시도·분기·병렬·대기. Standard(최대 1년, 정확히 한 번) / Express(최대 5분, 대량) | YAML 단계 정의, HTTP 호출 중심 | 시각 디자이너·커넥터(Logic Apps), 코드 기반 오케스트레이션(Durable) |
| 제약 | 상태 간 페이로드 256KB, Standard는 전이당 과금이라 반복이 많으면 비쌈 | 단계 수·실행 시간 한도 | 커넥터별 한도 |
| 사용 사례 | 주문 처리·배치 파이프라인·운영 자동화(승인 대기 포함) | 서비스 호출 순서 | 업무 자동화 |
| 요금 | Standard 상태 전이 1,000건당 $0.025(월 4,000건 무료) | 단계 수 기준 | 실행·커넥터 호출 기준 |
| 공식 문서 | [Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/welcome.html) | [Workflows](https://cloud.google.com/workflows/docs/overview) | [Logic Apps](https://learn.microsoft.com/azure/logic-apps/logic-apps-overview) |

<a id="amplify"></a>

## ● Amplify Hosting

| | AWS Amplify Hosting | GCP Firebase Hosting · App Hosting | Azure Static Web Apps |
| --- | --- | --- | --- |
| 기반 | Git 저장소를 연결하면 빌드 → CloudFront 배포까지 자동(SPA·SSR Next.js). 브랜치별 미리보기 환경, 사용자 지정 도메인·인증서 자동 | Firebase Hosting(정적·CDN), App Hosting(SSR) | GitHub·Azure DevOps 연동 빌드·배포, 함수 API |
| 제약 | 빌드 환경·SSR 기능은 프레임워크 버전에 따라 지원 범위가 다름. 세밀한 CloudFront 설정은 직접 구성보다 제한적 | — | — |
| 사용 사례 | 관리 화면·문서 사이트·프런트엔드 미리보기 | 동일 | 동일 |
| 요금 | 빌드 분당 + 호스팅 GB 저장·송신 | 저장·송신 | 무료·Standard 플랜 |
| 공식 문서 | [Amplify Hosting](https://docs.aws.amazon.com/amplify/latest/userguide/welcome.html) | [Firebase Hosting](https://firebase.google.com/docs/hosting) | [Static Web Apps](https://learn.microsoft.com/azure/static-web-apps/overview) |

<a id="registry"></a>

## ●● ECR — 컨테이너 이미지 저장소

| | AWS ECR | GCP Artifact Registry | Azure Container Registry |
| --- | --- | --- | --- |
| 기반 | 리전 사설 레지스트리, IAM으로 접근 제어, 수명 주기 정책(오래된 태그 삭제), 이미지 스캔, 교차 리전·교차 계정 복제, 풀스루 캐시 | 컨테이너 + 언어 패키지(npm·Maven·PyPI), 원격·가상 저장소 | Basic·Standard·Premium(지역 복제·사설 엔드포인트) |
| 제약 | 리포지토리 단위 정책, 다른 계정 노드가 당기려면 리포지토리 정책 필요 | 리전·멀티 리전 위치 선택 후 변경 불가 | 사설 엔드포인트는 Premium만 |
| 사용 사례 | 공유 계정의 ECR을 여러 계정 EKS가 당김 | 동일 | 동일 |
| 요금 | 저장 GB-월 $0.10 + 송신 | 저장 GB-월 + 송신 | 티어별 일 요금 + 저장 |
| 공식 문서 | [ECR](https://docs.aws.amazon.com/AmazonECR/latest/userguide/what-is-ecr.html) | [Artifact Registry](https://cloud.google.com/artifact-registry/docs/overview) | [ACR](https://learn.microsoft.com/azure/container-registry/container-registry-intro) |

## 확인 문제

1. EKS에서 노드는 남는데 파드가 `Pending`이고 이벤트에 IP 할당 실패가 보입니다. 원인과 해결책은?
2. 처리 시간이 20분인 작업을 Lambda로 옮기려 합니다. 무엇으로 바꿔야 하나요?
3. 다른 계정의 EKS가 공유 계정 ECR 이미지를 당기려면 어디에 무엇을 허용해야 하나요?
