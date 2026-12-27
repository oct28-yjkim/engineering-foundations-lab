# Kubernetes 운영 심화 30단계 연습

[과정 안내](README.md) · [직무별 학습 순서](../../platform-engineering/README.md)

먼저 세 강의에서 코드를 실행하세요. 이후 27문제는 가상 서점의 운영 기록을 읽고 푸는 연습입니다. 판단을 바꿀 조건 하나와 확인할 기록을 적고 풀이를 펼쳐 보세요. 수치는 모두 연습용 가정입니다.

## 실행 실습

1. [CPU가 1,800m 남았는데 800m 파드는 왜 대기할까요?](lessons/01-placement.md)
2. [복제본을 여섯 개로 늘렸는데 왜 다섯 개만 실행될까요?](lessons/02-scaling.md)
3. [한 번은 퇴거됐는데 두 번째 파드는 왜 기다릴까요?](lessons/03-drain.md)

## 컨트롤 플레인에서 실행까지

함께 읽기 · [Kubernetes 공통 강의](../../managed-cloud/shared/lessons/03-kubernetes.md) · [컨트롤러](https://kubernetes.io/docs/concepts/architecture/controller/) · [프로세스](../../foundations/posix-linux/lessons/03-processes.md)

### 04. API 서버

요청은 201을 받았고 새 파드의 nodeName은 비어 있습니다. 배포 완료라고 알릴까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>리소스 생성과 실행 준비를 구분합니다. 스케줄링 조건, 노드 배정, Ready 순으로 확인합니다.</p>
</details>

### 05. etcd 정족수

구성원이 3개인 저장소에서 한 대를 점검 중입니다. 한 대 더 내려도 쓰기가 가능할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>과반인 두 대가 필요합니다. 이미 한 대가 멈춘 경우 다음 정비는 복귀를 확인한 뒤 시작합니다.</p>
</details>

### 06. 조정 지연

목표 세대는 12인데 상태가 관찰한 세대는 11입니다. Ready가 참이면 충분할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>이전 세대의 성공일 수 있습니다. 새 세대가 관측된 시각과 준비 조건을 확인합니다.</p>
</details>

### 07. 스케줄러

후보 네 대 중 두 대는 메모리 부족, 나머지는 구역 불일치입니다. 선호 점수를 바꾸면요?

<details>
<summary>풀이와 확인 기준</summary>
<p>필수 조건을 통과한 노드가 없습니다. 점수 조정보다 요청량과 대상 구역의 수용력을 검토합니다.</p>
</details>

### 08. CRI와 containerd

노드가 지정된 뒤 이미지 다운로드에서 멈췄습니다. 어디까지 도달했나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>배치는 끝났습니다. kubelet 이벤트, 런타임의 이미지 요청, 레지스트리 응답을 시간순으로 대조합니다.</p>
</details>

### 09. OCI 이미지

amd64에서 동작하는 이미지가 arm64 노드에서만 시작되지 않습니다. 어떤 두 값을 볼까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>노드 아키텍처와 이미지 인덱스의 플랫폼 목록을 맞춥니다. 실행 파일 형식과 시작 명령도 분리해 봅니다.</p>
</details>

## 실행 자원과 통신

함께 읽기 · [메모리 관리](../../foundations/posix-linux/lessons/04-memory-resources.md) · [네트워크](../../service-network/basics/00-request-path.md) · [자원 요청량](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)

### 10. cgroup v2

평균 CPU는 낮은데 응답이 늦은 순간에만 cpu.stat의 nr_throttled가 늘었습니다. 다음 실험은?

<details>
<summary>풀이와 확인 기준</summary>
<p>같은 부하에서 CPU 상한 한 가지만 바꿔 제한 시간 증가량과 p99를 비교합니다. 평균만으로 원인을 확정하지 않습니다.</p>
</details>

### 11. OOMKilled

메모리 한도 512MiB인 컨테이너의 재시작 전 마지막 수집값은 420MiB입니다. 한도 초과를 배제할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>수집 사이의 급증을 놓쳤을 수 있습니다. 종료 이유, memory.events, 노드 메모리 압력을 대조합니다.</p>
</details>

### 12. 네트워크 네임스페이스

한 파드의 두 컨테이너가 모두 같은 주소의 8080을 열려고 합니다. 왜 두 번째만 실패할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>같은 파드는 네트워크 공간을 공유합니다. 컨테이너별 수신 주소와 포트가 중복되는지 확인합니다.</p>
</details>

### 13. CNI와 IPAM

노드 CPU는 남고 새 파드에 주소가 할당되지 않습니다. 노드 수부터 늘릴까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>샌드박스 생성 이벤트와 사용 가능한 주소 풀을 확인합니다. 공유 서브넷이 고갈됐다면 노드 수만 늘려도 해결되지 않습니다.</p>
</details>

### 14. 서비스 전달 경로

파드 IP는 되는데 서비스 IP는 실패합니다. 두 경로의 첫 차이는?

<details>
<summary>풀이와 확인 기준</summary>
<p>서비스 선택자와 준비된 EndpointSlice, 대상 포트를 확인한 뒤 kube-proxy 또는 사용 중인 대체 구현의 전달 상태를 봅니다.</p>
</details>

### 15. conntrack

기존 연결은 유지되지만 새 연결만 끊깁니다. 시간대별로 어떤 값을 비교하나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>연결 추적 항목 수와 한도, 삽입 실패 증가량, 새 연결률을 대조합니다. 단일 스냅샷만으로 원인을 정하지 않습니다.</p>
</details>

### 16. CoreDNS

서비스의 전체 도메인 이름만 성공하고 짧은 이름은 실패합니다. 먼저 바꿀 것은?

<details>
<summary>풀이와 확인 기준</summary>
<p>호출 파드의 네임스페이스와 검색 도메인을 확인합니다. 다른 네임스페이스라면 명시적인 이름으로 재검사합니다.</p>
</details>

## 배치와 자동 확장

함께 읽기 · [GPU 노드](../../ai-inference/cloud-gpu-serving/lessons/01-eks-gpu-nodes.md) · [Karpenter 중단 관리](https://karpenter.sh/docs/concepts/disruption/) · [HPA](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)

### 17. Taint와 Toleration

특수 노드의 taint를 허용했는데 일반 노드에 배치됐습니다. 오류일까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>허용은 전용 배치 요구가 아닙니다. 필요한 노드 라벨을 필수 조건으로 지정했는지 봅니다.</p>
</details>

### 18. Affinity

같은 호스트에 두 개를 둘 수 없는데 노드는 두 대이고 복제본은 세 개입니다. 최소 부족분은?

<details>
<summary>풀이와 확인 기준</summary>
<p>해당 규칙을 만족하는 호스트 한 대가 더 필요합니다. CPU 합계로 해결할 수 없습니다.</p>
</details>

### 19. Topology Spread

세 구역에 3·2·1개가 있습니다. 모두 적격이고 최대 차이를 1로 맞추려면 다음 파드는 어디로 갈까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>한 개뿐인 구역에 두면 3·2·2가 됩니다. 다른 구역에 두면 최대 차이가 여전히 2 이상입니다.</p>
</details>

### 20. VPA와 HPA

사용량이 300m로 같을 때 CPU 요청을 500m에서 1,000m로 바꾸면 이용률은?

<details>
<summary>풀이와 확인 기준</summary>
<p>60%에서 30%가 됩니다. 요청을 조절하는 기능과 이용률로 개수를 정하는 기능이 상호작용하는 지점을 기록합니다.</p>
</details>

### 21. KEDA

주문 230건을 작업자당 50건씩 배분하면 몇 개가 필요할까요? 최대 4개라면요?

<details>
<summary>풀이와 확인 기준</summary>
<p>올림해 5개가 필요하고 상한에서는 30건이 첫 배분에서 남습니다. 실제 처리 속도와 대기 시간도 봅니다.</p>
</details>

### 22. Karpenter NodePool

허용한 유형의 최대 크기가 CPU 4개인데 단일 파드가 5개를 요구합니다. 노드 열 대로 해결할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>아무 후보에도 들어가지 않습니다. 노드 유형 조건과 시스템 예약량을 포함해 한 대에 들어가는지 검토합니다.</p>
</details>

### 23. 노드 통합

비어 보이는 노드에 지역 디스크를 쓰는 파드 하나가 있습니다. 먼저 무엇을 확인하나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>대체 노드에서 데이터를 다시 얻을 수 있는지, 위치 제약과 중단 예산이 허용되는지 확인합니다.</p>
</details>

## 저장소와 교체 절차

함께 읽기 · [EKS 운영](../../managed-cloud/aws/lessons/03-eks.md) · [종료 신호](../../managed-cloud/gcp-reliability/lessons/09-shutdown.md) · [장애 훈련](../../managed-cloud/aws/lessons/07-incident-drills.md)

### 24. CSI와 PVC

파드는 대기 중이고 PVC도 Pending입니다. 원인은 항상 디스크 부족일까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>바인딩 모드를 확인합니다. 첫 소비자를 기다리는 설정이라면 파드의 배치 이벤트와 함께 읽습니다.</p>
</details>

### 25. EBS 구역

가용 영역 A의 단일 구역 볼륨을 쓰는데 B의 노드만 남았습니다. 먼저 내릴 결정은?

<details>
<summary>풀이와 확인 기준</summary>
<p>A의 수용력을 복구할지, 별도 복구본을 B에 만들지 데이터 시점과 복구 시간 기준으로 고릅니다.</p>
</details>

### 26. StatefulSet

0번 인스턴스를 재생성했는데 새 IP가 생겼습니다. 데이터가 사라졌다고 판단할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>인스턴스의 고정 이름과 연결된 PVC·PV 식별자, 실제 레코드를 대조합니다. IP는 데이터 식별자가 아닙니다.</p>
</details>

### 27. 종료 유예 시간

유예 시간 30초 중 종료 전 훅이 12초, 요청 마무리가 21초라면 여유가 얼마인가요?

<details>
<summary>풀이와 확인 기준</summary>
<p>직렬로 진행한다는 가정에서 3초 부족합니다. 훅 실행과 마지막 응답을 같은 기준 시각으로 기록합니다.</p>
</details>

### 28. 간헐적 502

교체할 때만 기존 연결에서 502가 납니다. 어느 시각 네 개를 맞출까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>대상 제외, 마지막 요청 유입, 프로세스 종료, 프록시 오류 시각을 모읍니다. 새 연결과 기존 연결을 구분합니다.</p>
</details>

### 29. NodeNotReady

단일 노드의 상태 갱신이 끊겼고 같은 구역의 나머지는 정상입니다. 전체 장애로 볼까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>노드의 마지막 Lease 갱신과 kubelet 통신, 같은 노드의 파드 응답을 확인해 영향 범위를 좁힙니다.</p>
</details>

### 30. 업그레이드 중단 기준

시험 노드의 시스템 파드는 정상이지만 주문 실패가 1,000건 중 8건입니다. 허용치 0.5%라면요?

<details>
<summary>풀이와 확인 기준</summary>
<p>실패율 0.8%로 확대를 멈춥니다. 이전 노드 수용력을 유지하고 애드온 호환성과 요청 경로를 확인합니다.</p>
</details>

[운영 판단을 기록하기](../../foundations/templates/design-review.md) · [전체 학습 지도](../../STUDY_GUIDE.md)
