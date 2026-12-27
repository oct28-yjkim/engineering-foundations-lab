# 인프라 하드웨어 가속 — 백업이 늦어지는 이유를 찾는 12주

<!-- reading:start -->

<a id="read"></a>

## 백업이 느리면 어떤 가속 장치부터 검토할까?

**Would a faster accelerator shorten the backup?**

**해설 / Reading**　기초 / Basic

백업 100초 중 검사가 10초, 읽기와 전송이 90초라고 합시다. 구간이 겹치지 않으면 검사를 20배 가속해도 전체 시간은 90.5초입니다.

A backup spends 10 seconds checking data and 90 reading and sending it. With no overlap, a 20× faster check cuts the total to 90.5 seconds.

검사 장치로 데이터를 복사하는 데 10초가 더 걸리면 오히려 느려집니다. 같은 파일을 끝까지 처리한 시간을 비교해야 하는 이유입니다.

An extra 10 seconds of copying would erase the gain. Time the entire backup on the same files, including transfers.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

같은 작업의 CPU 시간과 입출력 대기를 비교해 가속을 보류할 조건을 고른다.

Compare CPU time and I/O wait before choosing an accelerator.

[과제 자료 / Exercise material](lessons/07-io.md) · [원리 더 읽기 / Further reading](lessons/00-hardware.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [운영체제](../operating-systems/README.md) · [이전 과정 NUMA](../numa/README.md)

새벽 두 시면 끝나던 백업이 아침 업무와 겹치기 시작했습니다. [NUMA 실습](../numa/lessons/03-service-placement.md)에서 배운 대로 실행 코어와 메모리, 네트워크 카드를 가깝게 배치했습니다. 원격 접근은 줄었는데도 백업 완료 시각은 그대로입니다. 다음에는 어디를 살펴봐야 할까요?

백업 파일 한 조각을 따라가 봅시다. 디스크에서 읽은 데이터를 CPU가 검사하고, 전송할 버퍼로 옮긴 뒤 네트워크 카드가 내보냅니다. 한 조각을 보내는 동안 다음 조각을 읽을 수도 있습니다. 그래서 **검사가 20배 빨라졌을 때 백업 전체가 얼마나 빨라지는지**는 직접 확인해야 합니다.

## 지금 시작할 곳

- **처음부터 OS를 만들어 보고 싶다면** [환경 준비](environment.md) 후 [1주 Ubuntu 이미지 조립](lessons/00-hardware.md)으로 갑니다. 2주에는 직접 빌드한 커널로 그 이미지를 부팅합니다.
- **노트북으로 차이부터 보고 싶다면** [첫 비교 실습](labs/README.md)에서 같은 16MiB를 두 방법으로 검사해 보세요. 별도 가속 카드 없이 시작합니다.
- **장비가 없다면** [세 가지 실측 결과와 해석](labs/validation.md)을 읽습니다. CPU를 나눠 쓴 경우, 검사 속도가 크게 달라진 경우, 두 읽기 방식의 결과가 겹친 경우를 나란히 볼 수 있습니다.

선수 지식은 [Linux에서 프로세스와 파일 다루기](../posix-linux/README.md), [CPU 고정과 메모리 배치](../numa/README.md)입니다. 강의 번호는 저장소 관례대로 00부터, 주차는 1부터 셉니다. 주 3~4시간을 예상하며 커널 컴파일 대기 시간과 장비 준비 시간은 별도입니다.

## 1~4주 · 같은 서버를 다시 만들 수 있을까

두 서버에서 결과가 다르면 무엇이 달랐는지 알아야 합니다. 먼저 부팅할 파일을 직접 만들고, 실행 위치와 메모리 할당이 설정대로 적용됐는지 확인합니다.

| 주 | 강의 | 이번 주에 남길 증거 |
| --- | --- | --- |
| 1 | [두 서버의 차이와 Ubuntu 이미지 조립](lessons/00-hardware.md) | PCIe 장치와 드라이버, 패키지 목록, 부팅용 사용자 공간의 해시 |
| 2 | [내 커널과 모듈로 부팅하기](lessons/01-kernel.md) | 커널 설정과 빌드 결과, QEMU 부팅 로그, 실제 모듈 확인 |
| 3 | [코어를 고정해도 간섭이 남는 이유](lessons/02-cpu.md) | CPU 경합 전후의 실행 시간, 인터럽트를 처리한 CPU |
| 4 | [가까운 메모리와 큰 페이지](lessons/03-memory.md) | 페이지 위치와 크기를 별도로 확인한 기록, 설정 복구 결과 |

## 5~7주 · 파일을 보내는 동안 왜 다른 요청까지 밀릴까

보내는 쪽이 바쁜지, 받는 쪽의 한 코어만 바쁜지부터 분리합니다. 이어서 Kubernetes가 다른 서버로 요청을 넘기는 구간과 5G 코어에서 패킷을 처리하는 구간을 살펴봅니다.

| 주 | 강의 | 이번 주에 남길 증거 |
| --- | --- | --- |
| 5 | [NIC 큐 분산과 TCP 분할](lessons/04-nic.md) | RSS·체크섬·GRO 상태, TSO 사용 전후 수신량과 송신 CPU 비용 |
| 6 | [Cilium의 XDP와 사용자 공간 AF_XDP](lessons/05-xdp.md) | 원격 백엔드로 향하는 요청 경로, 성공률과 긴 지연 |
| 7 | [SR-IOV·VFIO·DPDK와 5G UPF](lessons/06-dpdk.md) | 장치 할당과 실제 사용 경로, 손실 없이 전달한 패킷 수 |

## 8~10주 · 디스크를 기다릴까, 계산과 복사에 시간이 들까

전송 구간이 충분히 빠르다면 데이터를 준비하는 쪽으로 돌아옵니다. 읽기 요청을 겹치는 방법과 계산을 줄이는 방법을 각각 실험합니다.

| 주 | 강의 | 이번 주에 남길 증거 |
| --- | --- | --- |
| 8 | [NVMe·fio·io_uring과 PostgreSQL](lessons/07-io.md) | 동일 파일의 초당 I/O 수, 완료 지연, 해시와 반복 측정 범위 |
| 9 | [SPDK·Longhorn과 원격 NVMe](lessons/08-spdk.md) | 볼륨이 쓰는 경로와 복제 조건, 폴링 코어를 포함한 비용 |
| 10 | [CPU 명령과 전용 가속기 QAT·DSA](lessons/09-accelerators.md) | CRC32C 검사값, 처리량과 CPU 시간, 압축과 복사 구분 |

## 11~12주 · 다른 장비에서도 같은 결론을 내릴 수 있을까

GPU 학습 서버의 체크포인트도 큰 데이터를 쓰고 다시 읽습니다. 클라우드에서는 물리 장치를 직접 볼 수 없는 경우가 많습니다. 각각 어떤 관측값으로 판단할지 연습합니다.

| 주 | 강의 | 이번 주에 남길 증거 |
| --- | --- | --- |
| 11 | [GPU가 통신과 저장을 기다리는 순간](lessons/10-gpu.md) | NCCL 통신과 체크포인트 시간을 나눈 기록, GPUDirect 경로 증거 |
| 12 | [DPU·AWS Nitro와 최종 비교](lessons/11-cloud.md) | 호스트가 제어할 수 있는 범위와 한도 지표, 적용·보류·복구 결정 |

## 마지막에 제출할 것

[도입 판단서](assessment.md) 한 장과 비교 원자료를 제출합니다. 모든 장비를 갖출 필요는 없습니다. 직접 바꾼 조건과 읽기만 한 사례를 표시하고, 비교 결과가 불명확하면 보류한 이유와 다음 실험을 적습니다. 전송이 빨라지지 않아도 같은 양을 더 적은 CPU 시간으로 처리했다면 그 자체가 검토할 결과입니다.

[실습 환경](environment.md) · [용어 사전](glossary.md) · [실습 검증 범위](labs/validation.md)
