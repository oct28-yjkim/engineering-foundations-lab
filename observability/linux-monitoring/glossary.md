# Linux 모니터링 용어 사전

[Linux 모니터링](README.md) · [첫 조회](lessons/00-first-request.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 기준선 | baseline | 같은 입력을 평소에 실행해 둔 비교값 | [00](lessons/00-first-request.md) |
| 경과 시간 | wall time | 작업을 시작하고 끝날 때까지 흐른 시간 | [00](lessons/00-first-request.md) |
| CPU 시간 | CPU time | 프로세스가 실제로 CPU에서 실행된 시간 | [00](lessons/00-first-request.md) |
| 중앙값 | median | 크기순으로 정렬한 값 중 가운데 값 | [00](lessons/00-first-request.md) |
| 루프백 | loopback | 자기 컴퓨터 안으로 돌아오는 통신 경로 | [00](lessons/00-first-request.md) |
| 프로세스 | process | 실행 중인 프로그램 | [01](lessons/01-cpu.md) |
| 프로세스 번호 | process ID (PID) | 실행 중인 프로세스를 가리키는 번호 | [01](lessons/01-cpu.md) |
| 실행 큐 | run queue | CPU에서 실행할 수 있는 작업을 관리하는 대기열 | [01](lessons/01-cpu.md) |
| 부하 평균 | load average | 실행 가능 작업과 중단 불가 대기 작업 수를 시간에 따라 반영한 값 | [01](lessons/01-cpu.md) |
| 페이지 캐시 | page cache | 파일을 다시 읽을 때 쓸 수 있도록 보관한 메모리 | [02](lessons/02-memory.md) |
| 가용 메모리 | available memory | 스왑 없이 추가로 쓸 수 있으리라 추정한 메모리 | [02](lessons/02-memory.md) |
| 상주 메모리 | resident set size (RSS) | 프로세스가 쓰는 페이지 중 현재 물리 메모리에 있는 양 | [02](lessons/02-memory.md) |
| 스왑 | swap | 메모리에서 일부 페이지를 옮겨 두는 공간 | [02](lessons/02-memory.md) |
| 파일시스템 | file system | 파일과 저장 공간을 관리하는 구조 | [03](lessons/03-storage.md) |
| 아이노드 | inode | 파일의 속성과 데이터 위치 등을 기록하는 구조 | [03](lessons/03-storage.md) |
| 동기화 | fsync | 수정한 파일의 저장을 요청하고 완료를 기다리는 호출 | [03](lessons/03-storage.md) |
| 평균 입출력 지연 | await | 장치 요청의 대기와 처리를 합한 평균 시간 | [03](lessons/03-storage.md) |
| 소켓 | socket | 프로그램이 통신에 사용하는 끝점 | [04](lessons/04-network.md) |
| 포트 | port | 주소와 함께 통신할 곳을 구분하는 번호 | [04](lessons/04-network.md) |
| TCP | Transmission Control Protocol | 바이트 순서와 재전송을 관리하는 연결 기반 통신 방식 | [04](lessons/04-network.md) |
| LISTEN / ESTAB | listening / established | 연결을 기다리는 상태와 연결이 성립된 상태 | [04](lessons/04-network.md) |
| 제어 그룹 | control group (cgroup) | 자원 사용을 모아 보거나 제한할 프로세스 묶음 | [05](lessons/05-pressure.md) |
| CPU 제한 | CPU throttling | 배정량을 소진해 당장 실행할 수 없는 상태 | [05](lessons/05-pressure.md) |
| 자원 압박 | Pressure Stall Information (PSI) | 자원을 기다리느라 지체되는 시간에 관한 통계 | [05](lessons/05-pressure.md) |
| 메모리 부족 | out of memory (OOM) | 추가 메모리 확보가 어려운 상황 | [05](lessons/05-pressure.md) |
| 로그 | log | 시각과 함께 남긴 사건 기록 | [06](lessons/06-timeline.md) |
| 시계열 | time series | 같은 지표를 시간 순으로 늘어놓은 값 | [06](lessons/06-timeline.md) |
| 카운터 | counter | 초기화되기 전까지 쌓이는 값 | [06](lessons/06-timeline.md) |
| 게이지 | gauge | 위아래로 달라지는 현재 상태 | [06](lessons/06-timeline.md) |
| 수집 | scrape | 대상에서 지표를 읽어 오는 일 | [06](lessons/06-timeline.md) |
| 경쟁 가설 | competing hypotheses | 같은 증상을 설명할 서로 다른 후보 | [07](lessons/07-drill.md) |
| 반증 | counterevidence | 처음 세운 설명에 어긋나는 증거 | [07](lessons/07-drill.md) |
| 회복 확인 | recovery verification | 같은 조건에서 정답과 관측값이 함께 돌아왔는지 확인하는 일 | [07](lessons/07-drill.md) |
| USE 방법 | Utilization, Saturation, Errors | 자원마다 얼마나 썼는지, 일이 밀렸는지, 실패가 있었는지 묻는 방법 | [08](lessons/08-use.md) |
| CPU 할당량 | CPU quota | 한 주기에 그룹이 쓸 수 있는 CPU 시간의 상한 | [08](lessons/08-use.md) |
| 스레드 | thread | 운영체제가 CPU에 배치하는 실행 단위 | [09](lessons/09-thread.md) |
| 오프 CPU | off-CPU | 스레드가 CPU에서 내려온 뒤 다시 실행되기까지의 시간 | [09](lessons/09-thread.md) |
| 블로킹 | blocking | 어떤 조건이 충족될 때까지 실행하지 못하는 상태 | [09](lessons/09-thread.md) |
| 호출 스택 | call stack | 현재 함수에 이르기까지 쌓인 함수 호출 경로 | [10](lessons/10-profile.md) |
| 표본 | sample | 관측한 순간의 실행 위치 같은 기록 한 건 | [10](lessons/10-profile.md) |
| 포함 표본 | inclusive samples | 스택에서 해당 함수가 보이는 표본 | [10](lessons/10-profile.md) |
| 자체 표본 | self samples | 해당 함수가 스택 끝에 있는 표본 | [10](lessons/10-profile.md) |
| 플레임 그래프 | flame graph | 호출 깊이와 경로별 표본의 비중을 높이와 폭으로 표현한 그림 | [10](lessons/10-profile.md) |
| 메모리 매핑 | memory mapping | 파일 등을 가상 주소로 접근할 수 있게 하는 연결 | [11](lessons/11-cache.md) |
| 페이지 폴트 | page fault | 메모리 접근을 처리하려고 커널이 개입한 사건 | [11](lessons/11-cache.md) |
| 체크섬 | checksum | 데이터의 변화를 대조하는 검사값 | [11](lessons/11-cache.md) |
| 왕복 시간 | round-trip time (RTT) | 전송한 데이터의 확인이 돌아오기까지 걸린 시간 | [12](lessons/12-cloud.md) |
| 스틸 시간 | steal time | 가상화 계층 때문에 게스트가 실행 기회를 얻지 못한 것으로 집계한 시간 | [12](lessons/12-cloud.md) |
| 벤치마크 | benchmark | 고정한 조건으로 성능을 비교하는 실험 | [13](lessons/13-benchmark.md) |
| 99백분위수 | 99th percentile (p99) | 이 실습에서는 값 100개를 작은 순서로 정렬한 뒤의 99번째 값 | [13](lessons/13-benchmark.md) |
| 꼬리 지연 | tail latency | 지연 시간 분포에서 큰 값 쪽에 나타나는 지연 | [13](lessons/13-benchmark.md) |
| 트레이스포인트 | tracepoint | 커널에서 특정 사건을 관측할 수 있도록 마련한 위치 | [14](lessons/14-scheduler.md) |
| Ftrace | Ftrace | Linux 커널의 함수와 사건을 추적하는 기능 | [14](lessons/14-scheduler.md) |
| BPF 맵 | BPF map | BPF가 사건 사이에서 상태나 집계를 보관하는 자료구조 | [14](lessons/14-scheduler.md) |
| 원복 | rollback | 변경 전 상태로 되돌린 뒤 결과를 다시 확인하는 일 | [15](lessons/15-investigation.md) |
| 용량 계획 | capacity planning | 목표 성능을 유지하는 데 필요한 자원의 양을 추정하는 과정 | [15](lessons/15-investigation.md) |
