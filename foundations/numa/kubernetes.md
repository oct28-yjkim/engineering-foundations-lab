# Kubernetes에서 NUMA를 활용하는 경우

[NUMA 학습 순서](README.md) · [OS 빌드와 하드웨어 제어](platform-build.md) · [서비스 배치 강의](lessons/03-service-placement.md)

통신사의 5G 기지국 분산 장치(DU)와 DPDK 기반 사용자 평면은 데이터 처리량과 지연 편차에 영향을 받습니다. 이런 노드에서는 데이터 평면에 전용 CPU를 주고, 패킷용 SR-IOV VF와 버퍼에 쓰는 큰 페이지(hugepage)를 CPU와 같은 NUMA 노드에 배치합니다. OpenShift의 DPDK용 PerformanceProfile은 전용 CPU와 OS 예약 CPU를 나누고, 노드별 큰 페이지와 `single-numa-node` 정책을 구성하는 실례입니다. [OpenShift DPDK·SR-IOV 구성](https://docs.redhat.com/en/documentation/openshift_container_platform/4.20/observability/hardware_networks/using-dpdk-and-rdma) · [OKD 통신사 RAN DU 참조 설계](https://docs.okd.io/4.20/scalability_and_performance/telco-ran-du-rds.html)

## kubelet이 맞추는 자원

| 구성 요소 | 역할 | 현장에서 볼 값 |
| --- | --- | --- |
| CPU Manager `static` | 정수 CPU를 요청한 Guaranteed 컨테이너에 전용 CPU 할당. 지원 환경의 `full-pcpus-only`는 물리 코어 단위로 정렬 | 배정된 CPU ID, SMT 형제 CPU |
| Memory Manager `Static` | Guaranteed 파드의 메모리·큰 페이지 NUMA 힌트와 예약 관리 | 노드별 예약·사용량, cgroup 메모리 노드, 큰 페이지 크기 |
| Device Manager와 장치 플러그인 | 장치 플러그인이 보고한 NUMA 위치를 배치에 반영 | SR-IOV VF의 PCI ID와 NUMA 노드 |
| Topology Manager `single-numa-node` | 각 관리자의 힌트가 한 노드에서 충족되는지 판단. `pod` 범위는 한 파드의 컨테이너들을 함께 고려 | kubelet 승인 여부와 거부 사유 |

Guaranteed 파드를 만들 때는 일반적인 컨테이너 단위 설정에서 각 컨테이너의 CPU·메모리 요청값과 한도값을 각각 같게 지정합니다. 전용 CPU의 정수 요청, Memory Manager의 노드별 예약, 장치 플러그인의 토폴로지 보고 조건을 함께 확인합니다. [CPU Manager](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/) · [Memory Manager](https://kubernetes.io/docs/tasks/administer-cluster/memory-manager/) · [Topology Manager](https://kubernetes.io/docs/tasks/administer-cluster/topology-manager/) · [장치 플러그인](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/)

## 배치 판단 연습

아래는 워커 한 대를 가정한 예시입니다. 파드는 **정수 CPU 4개, RAM 8 GiB, SR-IOV VF 1개**를 요청합니다. CPU·메모리·장치 관리자가 모두 NUMA 힌트를 제공한다고 가정합니다.

| 같은 워커의 NUMA 노드 | 할당 가능한 CPU | RAM | 해당 노드의 여유 VF |
| --- | ---: | ---: | ---: |
| 노드 0 | 6 | 16 GiB | 0 |
| 노드 1 | 2 | 16 GiB | 1 |

1. 워커 전체 기준으로는 CPU 8개와 VF 1개가 있습니다. 워커를 고르는 단계에서 통과할 수 있습니다.
2. `single-numa-node`를 설정한 kubelet은 이 파드를 거부합니다. 노드 0에는 VF가 없고, 노드 1에는 CPU가 2개만 남습니다.
3. 노드 1에서 CPU 4개를 확보하거나, 필요한 자원이 같은 NUMA 노드에 모여 있는 워커를 사용하면 단일 노드 배치 조건을 충족할 수 있습니다.

이 현상을 **NUMA 단위 자원 단편화**라고 부릅니다. 같은 노드 배치는 선택 가능한 배치 수를 줄입니다. 스케줄러 단계에서 이를 고려하려는 환경에는 NUMA 영역별 자원을 입력으로 사용하는 `NodeResourceTopologyMatch` 플러그인이 있습니다. [Topology Manager의 승인 정책](https://kubernetes.io/docs/tasks/administer-cluster/topology-manager/#topology-manager-policies) · [NodeResourceTopologyMatch](https://scheduler-plugins.sigs.k8s.io/docs/plugins/noderesourcetopology/)

## 측정할 항목

실제 장비에서 동일한 패킷 크기와 송신 속도로 두 배치를 비교한다면, **패킷 처리량, 드롭률, p99 지연**을 기록합니다. 독점 CPU 목록, VF의 NUMA 위치, 큰 페이지가 배치된 노드까지 맞아야 실험의 원인을 설명할 수 있습니다. 위 표는 배치 판단 연습이며 클러스터 구축과 성능 측정은 별도 장비에서 수행합니다.

승인에 실패한 경우 `kubectl describe pod`에서 이벤트를 확인합니다. 실행 중인 파드의 배정 결과는 해당 워커의 kubelet **PodResources API**에서 CPU ID·장치·메모리 정보를 조회해 확인할 수 있습니다. [PodResources API](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/#monitoring-device-plugin-resources)
