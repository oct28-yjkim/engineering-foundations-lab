# 컨테이너·Kubernetes·다중 GPU 관측

[커리큘럼](curriculum.md) · [지표 사전](metrics.md) · [운영 진단](operations.md)

먼저 [LAB 06](labs/06-sharing.md)에서 현재 GPU의 두 CUDA 프로세스를 실행하고 allocator 제한·MPS·MIG의 차이를 관측합니다. [플랫폼 표](platforms.md)에서 현재 WSL의 성공/실패를 확인합니다.

이 문서는 M11–12의 추가 환경 과제입니다. 단일 GPU만으로 MIG·공유·다중 노드 동작을 검증한 것으로 표시하지 않습니다.

## 1. 컨테이너에서 먼저 확인

호스트 GPU UUID, 컨테이너에 노출된 GPU, runtime의 논리 device index를 연결합니다. 컨테이너의 CUDA device 0이 호스트 index 0과 같다고 가정하지 않습니다. GPU UUID를 기준으로 node·process·모델·장치 관계를 기록하고 restart 후에도 재검산합니다.

CPU quota·RAM limit·shared memory·NUMA·volume I/O가 GPU 앞단 병목을 만들 수 있습니다. container OOMKilled, CUDA OOM, device 불가, 모델 로딩 실패를 각각 다른 사건으로 기록합니다.

## 2. Kubernetes 수집 경로

`GPU/driver → DCGM Exporter DaemonSet → Service/ServiceMonitor → Prometheus → Grafana`를 따라 점검합니다. Prometheus Operator를 쓸 때 ServiceMonitor CRD·selector·namespace·port 이름이 맞아야 합니다. 오브젝트가 존재한다는 것과 target이 발견되고 수집된다는 것은 다릅니다.

1. GPU node와 allocatable 자원·device plugin 상태 확인.
2. 모델 Pod의 requests/limits·실제 할당·pending/restart/readiness 확인.
3. exporter의 GPU 접근·PodResources socket·권한·수집 로그 확인.
4. raw metrics의 UUID·Pod/container label과 실제 할당 관계 확인.
5. Prometheus discovery/target과 relabel 이후 label 확인.
6. 사용자 요청의 model/replica와 장치 귀속을 검산.

기본 절차의 근거는 [NVIDIA GPU telemetry](https://docs.nvidia.com/datacenter/cloud-native/gpu-telemetry/latest/about-telemetry.html)입니다. 전체 GPU activity에 Pod label이 붙었다고 개별 요청의 GPU 시간이 측정된 것은 아닙니다. scrape target의 exporter Pod와 workload Pod label이 충돌/변환되는지도 확인합니다.

## 3. Exclusive·MIG·time-slicing·MPS

| 방식 | 관측할 단위 | 주의할 집계/귀속 |
| --- | --- | --- |
| Exclusive GPU | 물리 UUID와 단일 할당 workload | 별도 host process·모니터링 process 등 실제 공유 여부 확인 |
| MIG | 물리 GPU + GI/CI 및 profile/entity | parent와 instance를 같은 합계에 더하지 않음. field별 지원 범위와 메모리 분모 확인 |
| Time-slicing | 공유 물리 GPU와 여러 workload | replica 수가 물리 GPU 수/성능 배수가 아님. 장치 activity를 각 Pod 전용 사용량으로 배분 금지 |
| MPS | 공유 장치·MPS server/client | 프로세스 통계의 귀속과 자원 제한 의미를 실제 환경에서 검증 |

NVIDIA 문서는 time-slicing의 메모리/장애 격리 한계와, 해당 구성에서 DCGM Exporter의 컨테이너 연계 제한을 명시합니다. 따라서 Pod별 정확한 비용 정산을 장치 지표만으로 자동 계산하지 않습니다. [Time-Slicing GPUs](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-sharing.html)

MIG를 바꾸면 장치 식별/할당·실행 workload에 영향이 있으므로 이 과정에서는 운영 노드 재구성을 자동 수행하지 않습니다. 이미 준비된 별도 MIG 환경에서 entity별 metric을 비교하고 물리 단위 온도/전력과 instance 단위 metric을 구분합니다. [MIG User Guide](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/)

## 4. 장치를 늘리는 두 실험

**Replica 확장:** 같은 모델을 독립 replica로 늘리고 load balancer 분배, 요청 길이 편향, cache hit, replica별 queue와 goodput을 비교합니다. 한 replica의 평균 지연만 보면 전체 tail을 놓칠 수 있습니다.

**Model parallel 확장:** 한 replica의 모델을 TP/PP 등으로 분할합니다. 장치 수·rank별 compute/communication·모델 fit·통신 topology·동기화를 기록합니다. GPU 수가 늘어도 통신과 작은 batch 때문에 latency/GPU당 throughput이 나빠질 수 있다는 가설을 실측합니다.

지원 환경에서 `nvidia-smi topo -m`으로 topology를 기록하고 PCIe/NVLink·CPU NUMA·NIC 경로를 연결합니다. NCCL debug 로그는 필요한 범위/기간에만 사용하고 로그 양과 성능 영향을 확인합니다. [NCCL Troubleshooting](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/troubleshooting.html)

| 증상 | 경쟁 원인 | 구별할 관측 |
| --- | --- | --- |
| 특정 rank만 늦음 | 입력/partition 편향, clock 제한, link 문제 | rank별 구간 시간·온도/clock·통신·작업량 |
| 모든 GPU가 기다림 | CPU 공급 부족, collective 동기화 | CPU trace와 NCCL/copy/kernel 타임라인 |
| GPU 추가 후 효율 하락 | 통신 증가, batch 부족, 배분 불균형 | 같은 총 작업량의 통신 비율·replica/rank queue |
| Pod pending | GPU 재고 부족, resource 이름/profile 불일치 | scheduler event·allocatable·Pod spec |
| 새 replica만 느림 | 모델 로드·compile·cache cold | readiness와 첫 정상 요청·warmup 완료 시각 |

## 5. Autoscaling과 운영 확장

GPU activity 하나만을 확장 신호로 삼지 않습니다. queue·요청 age·도착률·goodput·SLO, cold-start 시간과 GPU 가용 재고를 연결합니다. 확장해도 앞단 CPU/스토리지/벡터 DB 병목은 해결되지 않을 수 있습니다.

실습 산출물은 scale-up 조건, 최대 replica/GPU 예산, warmup/readiness, scale-down cooldown·진행 요청 drain, 실패/rollout 복귀 조건입니다. 실제 autoscaler manifest나 cloud 자원은 제공하지 않습니다. 변경 전후의 동일 workload와 품질을 비교합니다.

## 6. AMD·관리형 GPU 환경의 대체 경로

AMD 환경에서는 AMD SMI/Device Metrics Exporter·ROCm profiling 도구의 공식 계약으로 동일한 계층을 매핑합니다. NVIDIA metric 이름을 그대로 쓰거나 1:1 의미 동일성을 가정하지 않습니다. [AMD Device Metrics Exporter](https://github.com/ROCm/device-metrics-exporter)

관리형 inference/API만 제공받으면 GPU 온도·메모리·kernel을 직접 보지 못할 수 있습니다. provider가 제공하는 지표와 client 측 지연·오류·작업량으로 범위를 제한하고, 내부 GPU 원인은 추론/미확정으로 남깁니다.
