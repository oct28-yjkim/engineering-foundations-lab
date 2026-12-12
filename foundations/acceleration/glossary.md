# 가속 실습 용어 사전

[학습 순서](README.md) · [NUMA 용어 사전](../numa/glossary.md) · [비교 실습](labs/README.md)

백업을 **만들고, 읽고, 검사하고, 보내는** 과정에서 용어가 처음 필요한 곳을 찾는 표입니다. 마지막 열은 강의 번호입니다.

## 부팅하고 자리를 정할 때

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 루트 파일시스템 | root filesystem | 리눅스가 `/`부터 보는 디렉터리와 파일 | [00](lessons/00-hardware.md) |
| 초기 램 파일시스템 | initramfs | 부팅 때 커널이 메모리에 풀어 첫 프로그램을 실행하는 파일 묶음 | [00](lessons/00-hardware.md) |
| PCIe | Peripheral Component Interconnect Express | 확장 장치를 서버에 연결하는 통로 | [00](lessons/00-hardware.md) |
| DMA | Direct Memory Access | CPU가 각 바이트를 복사하지 않아도 장치가 메모리와 데이터를 주고받는 방식 | [00](lessons/00-hardware.md) |
| IOMMU | I/O Memory Management Unit | 장치가 쓰는 메모리 주소를 변환하고 접근 범위를 제한하는 장치 | [00](lessons/00-hardware.md) |
| 커널 모듈 | kernel module | 실행 중인 커널에 추가할 수 있는 코드 묶음 | [01](lessons/01-kernel.md) |
| QEMU | QEMU | 이번 실습에서 만든 커널과 파일 묶음을 따로 부팅하는 프로그램 | [01](lessons/01-kernel.md) |
| CPU 친화도 | CPU affinity | 작업이 실행될 수 있는 논리 CPU의 범위 | [02](lessons/02-cpu.md) |
| IRQ | interrupt request | 장치 등이 처리를 요청하는 인터럽트 | [02](lessons/02-cpu.md) |
| CPU 시간 | CPU time | 작업이 실제 CPU를 쓴 시간. 동시에 돌면 합계가 경과 시간보다 클 수 있음 | [02](lessons/02-cpu.md) |
| NUMA | Non-Uniform Memory Access | CPU와 메모리의 위치에 따라 접근 비용이 다를 수 있는 구조 | [03](lessons/03-memory.md) |
| HugeTLB | HugeTLB pages | 미리 확보한 큰 페이지를 명시적으로 사용하는 방식 | [03](lessons/03-memory.md) |
| THP | Transparent Huge Pages | 커널이 적합한 메모리 영역에 큰 페이지를 자동으로 적용하는 기능 | [03](lessons/03-memory.md) |

## 패킷을 보낼 때

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| NIC | Network Interface Card | 서버가 통신하는 네트워크 장치 | [04](lessons/04-nic.md) |
| RSS | Receive Side Scaling | 여러 연결의 수신 패킷을 NIC 큐에 나누는 기능 | [04](lessons/04-nic.md) |
| TSO | TCP Segmentation Offload | 큰 TCP 데이터의 패킷 분할을 NIC에 맡기는 기능 | [04](lessons/04-nic.md) |
| GRO | Generic Receive Offload | 수신 데이터를 커널이 묶어서 처리하는 기능 | [04](lessons/04-nic.md) |
| XDP | eXpress Data Path | 수신 초기 단계에서 프로그램이 패킷 처리 방향을 결정하는 기능 | [05](lessons/05-xdp.md) |
| AF_XDP | address family XDP | 선택한 패킷을 사용자 공간의 버퍼로 전달할 수 있는 소켓 방식 | [05](lessons/05-xdp.md) |
| p99 | 99th percentile | 측정한 요청 중 약 99%가 이 시간 안에 끝났음을 나타내는 지연 값 | [05](lessons/05-xdp.md) |
| SR-IOV | Single Root I/O Virtualization | 하나의 PCIe 장치가 여러 가상 기능을 제공하는 방식 | [06](lessons/06-dpdk.md) |
| PF·VF | Physical Function · Virtual Function | 장치를 관리하는 물리 기능과 할당 가능한 가상 기능 | [06](lessons/06-dpdk.md) |
| VFIO | Virtual Function I/O | 사용자 공간 프로그램에 장치 접근을 제공하는 Linux 프레임워크 | [06](lessons/06-dpdk.md) |
| DPDK | Data Plane Development Kit | 애플리케이션이 패킷을 빠르게 처리하도록 돕는 라이브러리 모음 | [06](lessons/06-dpdk.md) |
| UPF | User Plane Function | 5G 코어에서 가입자 데이터 패킷 전달을 맡는 기능 | [06](lessons/06-dpdk.md) |

## 파일을 읽고 계산을 맡길 때

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| NVMe | Non-Volatile Memory Express | 저장 장치에 명령을 주고받는 규약 | [07](lessons/07-io.md) |
| fio | Flexible I/O Tester | 읽기 크기와 요청 패턴을 정해 I/O를 측정하는 도구 | [07](lessons/07-io.md) |
| IOPS | I/O operations per second | 1초에 완료한 I/O 작업 수 | [07](lessons/07-io.md) |
| 큐 깊이 | queue depth | 완료를 기다리는 동시 요청 수 | [07](lessons/07-io.md) |
| io_uring | io_uring | 요청과 완료 정보를 공유 링으로 교환하는 Linux 비동기 I/O 인터페이스 | [07](lessons/07-io.md) |
| SPDK | Storage Performance Development Kit | 사용자 공간에서 스토리지 처리 경로를 구현하는 도구 모음 | [08](lessons/08-spdk.md) |
| 폴링 | polling | 일이 끝났는지 반복해서 직접 확인하는 방식 | [08](lessons/08-spdk.md) |
| RDMA | Remote Direct Memory Access | 네트워크 장치가 등록된 메모리 사이의 전송을 지원하는 기술 | [08](lessons/08-spdk.md) |
| CRC32C | Castagnoli CRC-32 | 데이터 오류 검출에 쓰는 32비트 검사값 | [09](lessons/09-accelerators.md) |
| SSE4.2 | Streaming SIMD Extensions 4.2 | 이번 실험에서 CRC32 명령의 사용 가능 여부를 판단하는 x86 기능 | [09](lessons/09-accelerators.md) |
| QAT | QuickAssist Technology | 압축이나 암호 연산을 맡는 가속 기술 | [09](lessons/09-accelerators.md) |
| DSA | Data Streaming Accelerator | 버퍼 복사 등을 맡는 가속기 | [09](lessons/09-accelerators.md) |
| NCCL | NVIDIA Collective Communications Library | 여러 GPU 사이의 집단 통신을 지원하는 라이브러리 | [10](lessons/10-gpu.md) |
| GPUDirect RDMA | GPUDirect RDMA | GPU 메모리와 지원 NIC 간 직접 전송 경로 | [10](lessons/10-gpu.md) |
| GDS | GPUDirect Storage | 지원 스토리지와 GPU 메모리 사이의 직접 전송 경로 | [10](lessons/10-gpu.md) |
| DPU | Data Processing Unit | 가상 스위치 등 인프라 기능을 처리할 수 있는 전용 장치 | [11](lessons/11-cloud.md) |
| ENA | Elastic Network Adapter | EC2에서 네트워크와 한도 지표를 관측하는 장치 | [11](lessons/11-cloud.md) |
| EBS | Elastic Block Store | EC2 인스턴스에 연결할 수 있는 블록 스토리지 서비스 | [11](lessons/11-cloud.md) |
