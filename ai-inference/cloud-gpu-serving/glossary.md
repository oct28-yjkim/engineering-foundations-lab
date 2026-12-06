# 용어 사전

[코스 홈](README.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| EKS Auto Mode | — | 노드 관리까지 맡긴 쿠버네티스 · AWS가 Karpenter·노드 AMI(드라이버 포함)·디바이스 플러그인을 관리 | [01](lessons/01-eks-gpu-nodes.md) |
| NodePool | — | 노드 주문서 · 인스턴스 타입·구매 방식·최대 GPU 수·삭제 시점을 정한 Karpenter 리소스 | [01](lessons/01-eks-gpu-nodes.md) |
| NodeClaim | — | 주문 접수증 · NodePool이 실제로 띄운 노드 한 대의 기록 | [01](lessons/01-eks-gpu-nodes.md) |
| taint / toleration | — | 출입 제한 / 출입증 · GPU 노드에 아무 파드나 올라오지 못하게 막고, GPU 파드만 허용 | [01](lessons/01-eks-gpu-nodes.md) |
| GPU Operator | — | GPU 설치 자동화 · 드라이버·컨테이너 툴킷·디바이스 플러그인·DCGM을 DaemonSet으로 깔아 주는 NVIDIA operator | [01](lessons/01-eks-gpu-nodes.md) |
| 디바이스 플러그인 | device plugin | GPU 등록 창구 · 노드의 GPU를 `nvidia.com/gpu` 자원으로 kubelet에 알림 | [01](lessons/01-eks-gpu-nodes.md) |
| 포화점 | saturation point | 줄이 생기기 시작하는 지점 · RPS를 올릴 때 대기열이 0 근처에서 갑자기 늘어나는 부하 | [02](lessons/02-autoscaling.md) |
| `vllm:num_requests_waiting` | — | 대기 줄 길이 · vLLM 스케줄러가 아직 배치에 넣지 못한 요청 수 | [02](lessons/02-autoscaling.md) |
| KEDA | Kubernetes Event-driven Autoscaling | 지표 보고 늘리는 장치 · Prometheus 쿼리 등을 HPA 외부 지표로 바꿔 replica를 조절. 0까지 줄일 수 있음 | [02](lessons/02-autoscaling.md) |
| ScaledObject | — | KEDA 설정서 · 대상 Deployment, 최소·최대 replica, 트리거(쿼리·임계값) | [02](lessons/02-autoscaling.md) |
| activationThreshold | — | 깨우는 기준 · 이 값을 넘어야 스케일을 시작. 순간 스파이크 무시 | [02](lessons/02-autoscaling.md) |
| prefix caching | — | 앞부분 재사용 · 앞선 요청과 같은 토큰으로 시작하면 그 KV 블록을 다시 계산하지 않음 | [03](lessons/03-dynamo-kv-routing.md) |
| KV event | — | 캐시 변동 알림 · 워커가 "이 블록 저장/삭제했다"고 라우터에 보내는 메시지 | [03](lessons/03-dynamo-kv-routing.md) |
| KV-aware 라우터 | KV-aware router | 기억하는 직원에게 배정 · 프롬프트 블록이 가장 많이 캐시된 워커와 부하를 함께 따져 고름 | [03](lessons/03-dynamo-kv-routing.md) |
| overlap credit | — | 캐시 가산점 · 캐시된 블록 하나를 prefill 비용에서 몇 배로 빼 줄지 | [03](lessons/03-dynamo-kv-routing.md) |
| TTFT | Time To First Token | 첫 글자까지 · 요청부터 첫 토큰까지 시간. prefill 시간이 대부분 | [02](lessons/02-autoscaling.md), [03](lessons/03-dynamo-kv-routing.md) |
