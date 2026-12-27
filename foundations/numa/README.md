# NUMA — CPU와 메모리의 위치로 성능 설명하기

<!-- reading:start -->

<a id="read"></a>

## CPU를 고정하면 메모리도 가까워질까?

**Does pinning a thread also pin its memory?**

**해설 / Reading**　기초 / Basic

0번 노드에서 메모리를 할당한 뒤 스레드만 1번 노드로 옮겼습니다. CPU 고정은 실행 위치를 제한하지만 이미 사용 중인 메모리 페이지까지 자동으로 옮긴다는 보장은 없습니다.

A thread allocates memory on node 0 and moves to node 1. CPU affinity restricts where it runs. Existing pages may stay behind.

허용된 CPU 목록만 보면 두 배치가 같아 보입니다. 페이지가 놓인 노드도 비교해야 합니다. 노드가 하나인 가상 머신에서는 원격 접근 비용을 비교할 수 없습니다.

Check page placement as well as the allowed CPU list. A single-node VM cannot show the cost of remote memory access.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

배치만 바꾼 두 측정에서 CPU 위치와 메모리 위치를 대조한다.

Hold the workload constant and compare CPU and page placement.

[과제 자료 / Exercise material](lessons/02-measurement.md) · [원리 더 읽기 / Further reading](lessons/00-topology.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [운영체제](../operating-systems/README.md) · [이전 과정 POSIX·Linux](../posix-linux/README.md) · [다음 과정 하드웨어 가속](../acceleration/README.md)

이 과정에서는 **성능을 비교할 수 있도록 OS를 구성하고, CPU·메모리·NIC의 배치를 제어한 뒤, 실제 적용 결과를 읽는 것**을 익힙니다. 같은 작업이 어떻게 달라지는지 설명하려면 무엇을 빌드했고, 어디에서 실행했고, 페이지와 장치가 어디에 있었는지 함께 기록해야 합니다.

예를 들어 CPU 0이 노드 0에 있다면 그 CPU에서 노드 0의 RAM을 읽는 경우가 로컬 접근입니다. 같은 CPU가 노드 1의 RAM을 읽으면 원격 접근입니다. 프로그램과 가상 주소를 그대로 두고 페이지의 위치만 바꿔 두 경우를 비교할 수 있습니다. [Linux NUMA 메모리 정책](https://docs.kernel.org/admin-guide/mm/numa_memory_policy.html)

## 4주 학습 순서

주 3~4시간 기준입니다. [POSIX·Linux 04. 가상 메모리와 자원](../posix-linux/lessons/04-memory-resources.md)에서 가상 주소, 페이지와 RSS를 익힌 뒤 시작합니다. [Ubuntu 디스크 빌드](platform-build.md)에서 설치 ISO로 가상 디스크를 만들고 단독 부팅을 확인한 뒤, [환경 준비](environment.md)에서 실행 가능한 실습을 고르세요.

| 주 | 강의 | 실습 | 통과 기준 |
| --- | --- | --- | --- |
| 1 | [OS 빌드와 하드웨어 제어](platform-build.md) → [00. 토폴로지와 CPU 고정](lessons/00-topology.md) | Ubuntu 24.04 설치·단독 부팅 후 CPU·RAM·PCIe 토폴로지 수집. 작업을 논리 CPU 하나에 고정 | OS 설치 기준선과 실효 CPU·메모리 노드 목록 제출 |
| 2 | [01. 첫 접근과 메모리 정책](lessons/01-memory-policy.md) | 매핑 직후와 첫 쓰기 뒤를 관측하고 `membind`·`preferred`·`interleave` 비교. 전용 VM에서 노드별 HugeTLB 예약 실습 | 예약 정책, 할당 가능한 노드, 실제 페이지 위치를 구분 |
| 3 | [02. 로컬·원격 비교](lessons/02-measurement.md) | 같은 CPU·같은 데이터로 노드만 바꿔 순차 읽기 대역폭을 반복 측정 | 원자료, 조건별 중앙값, 페이지 배치 증거와 해석 범위를 제출 |
| 4 | [03. 서비스 배치와 복구](lessons/03-service-placement.md) | 원격 RAM 배치를 복구하고 NIC의 PCI 주소·NUMA 위치·드라이버 확인. [Kubernetes 사례](kubernetes.md)에서 CPU·RAM·NIC 정렬 조건을 판단 | 요청 정책, 실효 허용 범위, 실제 페이지·장치 위치와 복구 결과 설명 |

처음에는 00에서 그림으로 경로를 설명하고, 01부터 같은 C 예제로 페이지를 배치하고 읽습니다. WSL2에서 노드가 노출되지 않으면 CPU 고정과 예제 실행까지 진행한 뒤, 다중 노드 실습은 노드가 보이는 환경에서 수행합니다.

## 최종 과제

**서비스 처리량이 떨어졌을 때 NUMA 원격 접근과 CPU 경쟁을 어떻게 구분할 것인가?** 실제 워크로드나 [제공된 메모리 예제](labs/fixtures/numa-demo.c) 하나로 아래 네 가지 증거를 제출합니다.

1. ISO·스냅샷·부팅 커널·패키지 목록과 CPU·메모리·PCIe 기준선
2. 실효 허용 범위, 첫 접근 뒤 로컬·원격 페이지 수, 작업 결과의 동일성
3. 변경한 변수, 반복 순서, 대역폭 원자료와 중앙값. 패킷 실험에서는 무손실 처리량·드롭·p99도 기록
4. 배치 조건을 수정한 뒤의 페이지 위치와 재측정 결과

[실습 실행](labs/README.md) · [용어 사전](glossary.md) · [실험 보고서 양식](../templates/experiment-report.md)

## 배치를 맞췄는데 백업이 여전히 늦다면

CPU와 메모리가 가까워졌어도 파일을 읽고, 검사하고, 보내는 데는 시간이 듭니다. 이어지는 [인프라 하드웨어 가속 12주 과정](../acceleration/README.md)에서 같은 Ubuntu 환경을 다시 만들고 어느 구간을 바꿀 때 작업이 빨라지는지 실험합니다. [세 가지 실측 결과](../acceleration/labs/validation.md)를 먼저 읽어도 좋습니다.
