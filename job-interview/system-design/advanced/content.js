const lessons = [
  [
    "실행 가능한 스레드가 기다리는 이유 / CPU scheduling",
    "코어 하나에서 계산 작업 네 개가 쉬지 않고 돈다. 한 작업이 4 ms를 쓰면 첫 작업이 다시 실행되기 전 다른 셋이 12 ms를 쓴다. 실행 대기와 I/O 수면을 분리해 관측한다.",
    "Four runnable tasks share one core. With equal 4 ms slices, the first waits for three peers. Measure runnable delay separately from blocked time.",
    "3 × 4",
    12,
    "ms",
    "Would more threads help?",
    "I would inspect run-queue delay before adding workers. Four runnable threads already compete for a single core.",
    2
  ],
  [
    "문맥 전환 비용 측정 / Context switches",
    "전환당 5 μs라는 실험값을 초당 전환 수에 곱한다. 캐시 재가열은 별도로 측정한다. 작업량을 고정하고 스레드 수만 바꿔 원인을 좁힌다.",
    "Multiply a measured switch cost by switch frequency. Keep work fixed and vary thread count to isolate additional cache warm-up costs.",
    "20,000 × 5 μs ÷ 1,000",
    100,
    "ms/s",
    "Which counters would you pair?",
    "I compare switches per completed request with runnable delay and cycles per request.",
    2
  ],
  [
    "메모리 접근 순서와 캐시 / Cache locality",
    "64 B 캐시 라인에서 8 B만 쓰는 접근은 유효 비율이 낮다. 같은 데이터를 순차·무작위로 읽고 요청당 마지막 단계 캐시 미스와 시간을 비교한다.",
    "A sparse scan may use just 8 bytes per 64-byte line. Compare last-level misses per request for sequential and randomized layouts of the same data.",
    "8 ÷ 64 × 100",
    12.5,
    "%",
    "Why can CPU time grow with identical work?",
    "Misses stall dependent loads. I would check cycles and misses per lookup while holding the input constant.",
    2
  ],
  [
    "원격 메모리와 NUMA / NUMA placement",
    "로컬 접근 80 ns, 원격 140 ns로 가정한다. 스레드만 이동시키면 이미 할당된 페이지가 이전 노드에 남을 수 있다. CPU와 메모리 배치를 함께 비교한다.",
    "A migrated thread may still read pages on its old node. Compare joint CPU and memory placement with local and remote latencies of 80 and 140 ns.",
    "0.7 × 80 + 0.3 × 140",
    98,
    "ns",
    "Would you always pin workers?",
    "Pinning can improve locality but strands capacity when demand shifts. I would compare remote access ratios and tail latency.",
    2
  ],
  [
    "가상 주소와 물리 메모리 / Virtual memory",
    "예약한 가상 공간의 일부만 실제 페이지에 접근한다. 4 KiB 페이지 8,192개가 상주하면 32 MiB다. 공유 페이지와 익명 메모리를 구분한다.",
    "Only touched pages may become resident. Count resident 4 KiB pages, then distinguish shared pages from private anonymous memory.",
    "8,192 × 4 ÷ 1,024",
    32,
    "MiB",
    "Why is virtual size misleading?",
    "I compare resident memory, shared mappings and major faults before estimating the working set.",
    5
  ],
  [
    "DB 버퍼와 페이지 캐시 / Page cache",
    "DB 버퍼 미스 중 OS가 80%를 처리하면 나머지만 디스크로 간다. 버퍼드 I/O를 가정하고 DB 재시작과 호스트 재시작을 구분한다.",
    "With buffered reads, a database miss can hit the OS cache. A host restart may lose both layers. Assume 1,000 reads/s and a 90% DB hit rate.",
    "1,000 × 0.10 × 0.20",
    20,
    "disk reads/s",
    "How do you isolate a cold cache?",
    "I compare device reads with DB buffer misses before and after warm-up on a test replica.",
    6
  ],
  [
    "멀리 있는 서버와 TCP 전송률 / TCP bandwidth-delay product",
    "1 Gbps 회선에서 왕복에 80 ms가 걸리면 한 왕복 동안 10 MB를 보낼 수 있어야 한다. 송신 혼잡 윈도와 수신 윈도 중 작은 쪽을 확인한다.",
    "A 1 Gbps path with an 80 ms RTT needs enough in-flight bytes to fill the pipe. Check the smaller of congestion and receive windows.",
    "1,000 Mbps × 0.08 s ÷ 8",
    10,
    "MB",
    "Why is the link underused?",
    "I would compare the bandwidth-delay product with the effective window, then inspect retransmissions.",
    4
  ],
  [
    "연결 백만 개와 파일 디스크립터 / Socket budgets",
    "프록시가 클라이언트와 업스트림에 전용 소켓 한 개씩을 쓴다. 프로세스 한도 65,536개 중 2,048개를 남기면 처리 가능한 연결 쌍을 구할 수 있다.",
    "A proxy uses two sockets per client when it opens dedicated upstream connections. Reserve 2,048 descriptors out of 65,536 for other work.",
    "(65,536 − 2,048) ÷ 2",
    31744,
    "pairs",
    "What changes with multiplexing?",
    "Shared upstream sockets lower descriptor demand. I would still budget memory, connection tracking and outbound ports.",
    5
  ],
  [
    "준비 통지와 완료 통지 / epoll and io_uring",
    "epoll은 준비된 파일을 알리고 io_uring은 제출한 작업의 완료를 큐에 넣는다. 64건 단위로 1,024건을 제출할 때 필요한 배치 수를 센다.",
    "epoll reports readiness. io_uring exposes completion entries for submitted operations. Count batches separately from system calls.",
    "ceil(1,024 ÷ 64)",
    16,
    "batches",
    "When can batching hurt?",
    "Waiting for a full batch can hurt sparse traffic. I would bound batch age and measure completion delay.",
    1
  ],
  [
    "IOPS와 전송량 중 먼저 닿는 한계 / Storage I/O",
    "8 KiB 랜덤 읽기를 초당 20,000번 수행하면 약 156 MiB/s가 필요하다. 장치가 125 MiB/s로 제한되면 블록 크기로 나눠 실제 상한을 구한다.",
    "At 8 KiB per operation, a 125 MiB/s device cap can bind before a 20,000 IOPS rating. Take the lower ceiling.",
    "125 × 1,024 ÷ 8",
    16000,
    "IOPS",
    "How do you validate the bottleneck?",
    "I vary block size at a fixed queue depth and compare device latency with both limits.",
    1
  ],
  [
    "커밋은 언제 안전할까? / WAL and fsync",
    "데이터 페이지를 쓰기 전에 변경 로그를 안전하게 기록한다. 동기 커밋에서 4 ms마다 로그를 한 번 비우고 20건씩 묶는 단순 모델로 처리량을 계산한다.",
    "WAL must be durable before dirty data pages reach storage. Model serialized 4 ms flushes with 20 transactions sharing each flush.",
    "1,000 ÷ 4 × 20",
    5000,
    "TPS",
    "Does local flush survive node loss?",
    "It protects local crash recovery under durable storage assumptions. Remote durability requires an explicit replication policy.",
    5
  ],
  [
    "파드를 늘리면 DB 연결이 고갈되는 이유 / Connection pool sizing",
    "DB 한도 500개에서 운영용 50개를 남긴다. 배포 중 새 파드까지 30개라면 파드당 15개까지 가능하다. 실제 동시 점유와 대기 시간을 검증한다.",
    "Reserve 50 of 500 connections for operations. Include rollout surge when dividing the rest among 30 pods. Verify checkout wait under load.",
    "(500 − 50) ÷ 30",
    15,
    "slots/pod",
    "Would you fill every slot?",
    "I start below the ceiling and look for the point where more sessions increase database contention.",
    5
  ],
  [
    "GC 중단과 꼬리 지연 / Garbage collection",
    "초당 2,000건이 도착하는 동안 80 ms 멈추면 160건이 쌓인다. 재개 후 처리 여유가 초당 400건이면 밀린 요청을 비우는 시간은 중단보다 길다.",
    "An 80 ms stop at 2,000 arrivals/s queues 160 requests. Recovery uses only the 400 calls/s of spare capacity after new arrivals.",
    "160 ÷ 400 × 1,000",
    400,
    "ms",
    "How would you prove GC caused the spike?",
    "I align pause times with queue growth, then examine allocation rate and post-pause recovery.",
    1
  ],
  [
    "CPU가 남아도 파드가 멈출 때 / Cgroup CPU throttling",
    "100 ms 구간에 50 ms CPU 예산을 두 스레드가 두 코어에서 동시에 쓰면 25 ms 만에 소진한다. 버스트 허용이 없다면 다음 주기까지 기다릴 수 있다.",
    "Two busy cores can spend a 50 ms quota in 25 ms of a 100 ms period. With no burst credit, the group can then be throttled.",
    "100 − 50 ÷ 2",
    75,
    "ms",
    "Why is the node average low?",
    "A cgroup can exhaust its own quota on an idle node. I correlate throttled periods with request latency.",
    2
  ],
  [
    "NIC에서 파드까지 / Linux packet path",
    "커널 수신 큐에서 처리한 패킷은 라우팅과 네트워크 장치 경로를 거쳐 소켓에 전달된다. 1,500 B 패킷 기준 1.2 Gbps에서 필요한 초당 패킷 수를 구한다.",
    "Trace ingress through receive processing, routing and the pod socket. For 1,500-byte packets, ignore framing and aggregation for a first estimate.",
    "1,200,000,000 ÷ 8 ÷ 1,500",
    100000,
    "packets/s",
    "Where would you look for drops?",
    "I compare NIC counters, kernel backlog and socket drops, then verify the actual CNI path and offloads.",
    4
  ],
  [
    "장바구니에서 내 변경을 다시 읽으려면 / Consistency guarantees",
    "복제 지연이 3초면 초당 200건의 쓰기가 보이지 않을 수 있다. 세션의 마지막 커밋 위치를 전달해 복제본이 따라오거나 기본 DB로 전환하도록 한다.",
    "At 200 writes/s a replica three seconds behind may miss recent changes. Carry a session watermark to provide read-your-writes. Other sessions may see older state.",
    "200 × 3",
    600,
    "writes",
    "Is causal consistency sufficient for stock?",
    "Causal reads preserve dependencies but concurrent buyers still need an atomic reservation.",
    9
  ],
  [
    "분할된 두 리전에서 마지막 한 권 팔기 / CAP during a partition",
    "다섯 노드가 3대와 2대로 갈라진다. 단일 재고 소유권을 다수결로 보호하면 작은 쪽에서 즉시 승인을 보장할 수 없다.",
    "A 3–2 split leaves one majority. Linearizable reservations cannot also guarantee successful service on both sides under this partition.",
    "floor(5 ÷ 2) + 1",
    3,
    "votes",
    "Which operation stays available?",
    "I keep cached descriptions available and return a retryable result for reservations without authority.",
    9
  ],
  [
    "정상일 때도 일관성에 비용이 들까? / PACELC",
    "지역 조회가 5 ms이고 동기 확인에 리전 간 왕복 65 ms가 추가된다. 두 단계를 순차 실행하면 정상 시점의 지연 예산도 달라진다.",
    "PACELC asks about latency versus consistency even without a partition. Add a mandatory 65 ms cross-region round trip to 5 ms of serial work.",
    "5 + 65",
    70,
    "ms",
    "Which path should pay the cost?",
    "I pay the cross-region cost on critical reservations and expose a freshness bound for browsing.",
    12
  ],
  [
    "복제 ACK의 의미 / Replication acknowledgements",
    "수신, 디스크 반영, 조회 가능은 서로 다른 시점이다. 12 MB/s의 WAL이 8초 밀린 비동기 복제본의 미반영 바이트를 계산한다.",
    "Receive, durable flush and replay are separate milestones. Estimate outstanding WAL at 12 MB/s for eight seconds of lag.",
    "12 × 8",
    96,
    "MB",
    "What does semi-synchronous mean here?",
    "I specify the replica count and exact acknowledgement stage before promising durability. Replay lag alone cannot prove data loss.",
    12
  ],
  [
    "읽기와 쓰기가 반드시 만날 조건 / Quorum intersection",
    "고정된 5개 복제본 중 3개에 썼다. 읽기가 임의의 3개를 택하면 최소 하나가 겹친다. 최신 버전을 판별할 규칙도 필요하다.",
    "With a fixed replica set, read and write sets overlap by at least R + W − N when positive. Correct version selection still matters.",
    "max(0, 3 + 3 − 5)",
    1,
    "replica",
    "Does overlap prove linearizability?",
    "No. Concurrent writes, incomplete operations and changing membership require a protocol beyond set overlap.",
    9
  ],
  [
    "Raft가 로그를 확정하는 조건 / Raft commit",
    "현재 임기 항목을 7개 중 과반에 기록해야 한다. 리더 자신도 포함한다. 이전 임기 항목은 단순 복제 수만으로 직접 확정하지 않는다.",
    "A leader commits a current-term entry once a majority stores it, counting itself. Older entries become committed through the log prefix rule.",
    "floor(7 ÷ 2) + 1 − 1",
    3,
    "follower ACKs",
    "Why check the term?",
    "Counting replicas for an old entry alone can be unsafe after leadership changes.",
    8
  ],
  [
    "하트비트가 끊긴 후 / Leader election",
    "마지막 하트비트 뒤 350 ms에 타임아웃이 나고 첫 투표 왕복에 40 ms를 쓴다. 분할 투표가 없다는 가정이다. 임대 기반 읽기는 별도 시계 조건이 필요하다.",
    "Model a 350 ms election timeout followed by a 40 ms successful vote round. A missed heartbeat only raises suspicion. Leases add clock assumptions.",
    "350 + 40",
    390,
    "ms",
    "What if several candidates start together?",
    "I randomize election timeouts and measure split votes against the tail of network delay.",
    8
  ],
  [
    "임대가 끝난 작업자의 늦은 쓰기 / Fencing tokens",
    "작업자가 멈춘 사이 임대가 만료된다. 저장소가 마지막 토큰 42를 보관하면 뒤늦게 도착한 41을 거절해야 한다. 같은 토큰의 중복은 별도 처리한다.",
    "A paused worker can resume after lease expiry. The storage layer atomically rejects older epochs. Duplicate calls in one epoch need separate protection.",
    "last 42 + next increment 1",
    43,
    "token",
    "Where should fencing be enforced?",
    "At the resource that performs the write. A lock service cannot retract a delayed packet.",
    8
  ],
  [
    "벽시계 없이 사건 정렬하기 / Logical clocks",
    "수신자는 로컬 시각과 메시지 시각 중 큰 값에 1을 더한다. 스칼라 시각만으로 인과관계를 역추론할 수 없어 동시 변경 판별에는 벡터를 비교한다.",
    "On receipt, advance past both logical timestamps. A larger Lamport value alone cannot prove causality. Incomparable version vectors reveal concurrency.",
    "max(12, 17) + 1",
    18,
    "ticks",
    "How do you compare vectors (2,1) and (1,2)?",
    "Neither dominates componentwise. I preserve both versions until a domain rule resolves them.",
    9
  ],
  [
    "키를 옮기지 않고 샤드를 늘릴 수 있을까? / Partitioning",
    "균일한 해시 링에 동일 가중치 노드를 4개에서 5개로 늘리면 새 노드 몫만큼 키가 이동한다고 추정한다. 범위 파티션은 연속 조회에 유리하다.",
    "An ideal consistent hash ring moves about the new node’s share when growing from four to five equal nodes. Range partitions preserve ordered scans.",
    "1,000,000 ÷ 5",
    200000,
    "keys",
    "Why can this estimate be wrong?",
    "Uneven tokens and large keys change bytes moved. One hot key can dominate load regardless of key count.",
    10
  ],
  [
    "두 단계 커밋의 대기 비용 / Two-phase commit",
    "참여자 셋이 준비를 기록한 뒤 조정자 결정을 기다린다. 각 단계에서 참여자당 요청과 응답 한 번씩이라 가정하고 재시도는 제외한다.",
    "Three participants durably prepare before the final decision. Count one request and response per participant per phase, with no failures.",
    "3 × 2 × 2",
    12,
    "messages",
    "Can a prepared participant simply abort?",
    "A timeout alone is insufficient. It must learn the decision or use a recovery protocol before releasing protected state.",
    12
  ],
  [
    "실패한 주문을 보상하는 순서 / Saga compensation",
    "재고 예약과 결제 승인이 끝나고 배송 생성이 실패한다. 결제 취소와 재고 해제를 역순으로 실행하고 각 보상 결과를 영속화한다.",
    "After reservation and payment authorization, shipping fails. Void the payment and release stock. Persist each compensation result for retries.",
    "2 completed steps × 1 compensation",
    2,
    "actions",
    "What if compensation fails?",
    "I retain a pending state with retry limits, a reconciliation queue and an operator-visible order ID.",
    7
  ],
  [
    "메시지가 두 번 와도 결과는 한 번 / Delivery semantics",
    "오프셋 저장 직전 중단되면 처리한 메시지도 다시 온다. 100개 중 7개가 한 번씩 재전송된 상황에서 총 전달 횟수와 고유 결과 수를 구분한다.",
    "A crash before offset commit can replay processed events. Separate delivery count from the number of unique effects, especially outside Kafka.",
    "100 + 7",
    107,
    "deliveries",
    "Where does exactly-once stop?",
    "I describe the transaction boundary. External email requires provider support or reconciliation beyond the log transaction.",
    11
  ],
  [
    "리더 두 명이 쓰기를 받는다면 / Split brain",
    "서로 단절된 두 쓰기 노드가 각각 30초간 초당 20건씩 수락했다. 비교할 기록 수를 센다. 데이터 충돌 수는 실제 키를 대조해야 알 수 있다.",
    "Two isolated writers each acknowledge 20 writes/s for 30 seconds. Count records to reconcile separately from conflicting keys.",
    "2 × 20 × 30",
    1200,
    "records",
    "What is the first recovery action?",
    "I fence writers, preserve both logs and establish one authority before replaying divergent changes.",
    8
  ],
  [
    "장바구니 변경 병합과 CRDT / Conflict resolution",
    "증가만 하는 카운터에서 복제본별 최댓값을 취한다. (3,1)과 (2,4)를 병합하면 (3,4)가 된다. 중복 전송에도 값은 유지된다.",
    "Merge grow-only counters by componentwise maximum. Reapplying the same state leaves the result unchanged. A cart that supports removal needs different semantics.",
    "max(3,2) + max(1,4)",
    7,
    "items",
    "Would this protect limited inventory?",
    "No. Convergence alone cannot enforce a global stock limit. I would reserve inventory through a single authority or bounded allocations.",
    9
  ],
  [
    "측정 경계가 다른 Little의 법칙 / Little’s Law",
    "완료율 400 RPS에 평균 체류 150 ms이면 계통 안에 평균 60건이다. 작업 중 20건을 빼면 나머지가 대기 중이다. 장기적으로 쌓이지 않는 구간을 쓴다.",
    "At steady state, multiply completions by mean residence time. Subtract active work to isolate waiting requests. Include the same traffic in both measurements.",
    "400 × 0.15 − 20",
    40,
    "waiting",
    "Can you substitute p99 for the mean?",
    "No. I use time-weighted mean occupancy and the corresponding mean duration over a stable interval.",
    1
  ],
  [
    "사용률 90%에서 지연이 뛰는 이유 / M/M/1",
    "포아송 도착과 지수 서비스, 단일 서버를 가정한다. μ가 200/s, λ가 180/s이면 전체 체류는 50 ms다. 평균 서비스 5 ms를 제외해 대기 시간을 구한다.",
    "For Poisson arrivals and exponential service, mean residence is 1/(μ−λ) when λ is below μ. Remove service time to get queue delay.",
    "1,000 ÷ (200 − 180) − 1,000 ÷ 200",
    45,
    "ms",
    "What happens at 200 arrivals per second?",
    "There is no finite steady-state mean for this unbounded stochastic queue. A deterministic trace can hide that risk.",
    1
  ],
  [
    "워커 두 개와 공동 대기열 / M/M/c",
    "각 워커가 초당 10건을 처리하고 총 유입도 10건이다. 제공 부하 a=1, 사용률 0.5다. Erlang C의 대기 가중치 a²/(2!×(1−0.5))는 1이다. 정규화하면 대기 확률은 1/3이다.",
    "For two identical exponential servers sharing one Poisson stream, the normalization terms are 1, 1 and 1. Divide wait probability by spare capacity to find mean queue time.",
    "(1 ÷ 3) ÷ (20 − 10) × 1,000",
    33.33,
    "ms",
    "Would separate queues behave identically?",
    "Separate lines can leave a worker idle while another queue grows. I would compare pooling with tenant isolation.",
    5
  ],
  [
    "병렬화해도 남는 직렬 구간 / Amdahl’s law",
    "실행 시간의 20%가 단일 커밋을 기다린다. 나머지 80%만 네 배 가속하면 전체 시간은 40%로 줄어든다. 통신 오버헤드는 제외한다.",
    "Keep the workload fixed. Speed up only the parallel portion and leave the serial 20% untouched. Exclude coordination overhead.",
    "1 ÷ (0.2 + 0.8 ÷ 4)",
    2.5,
    "×",
    "What is the infinite-worker limit?",
    "Five times faster in this ideal model. I would profile the commit path before buying more cores.",
    2
  ],
  [
    "노드를 추가했는데 처리량이 떨어진다면 / Universal Scalability Law",
    "상대 처리량을 N/[1+α(N−1)+βN(N−1)]로 적합한다. α는 경합, β는 일관성 유지 비용을 표현하는 계수다. 여러 부하 지점에서 추정하고 별도 표본으로 검증한다.",
    "Fit relative throughput at several worker counts. A positive pairwise term can model declining throughput. The fitted coefficients alone do not identify a root cause.",
    "4 ÷ (1 + 0.1 × 3 + 0.05 × 4 × 3)",
    2.11,
    "×",
    "How would you test a downturn?",
    "I repeat fixed-load trials and correlate residuals with lock waits, network bytes and invalidations.",
    14
  ],
  [
    "팬아웃이 P99를 바꾸는 방식 / Tail amplification",
    "독립 호출 10개가 각각 99% 확률로 기한 안에 끝난다. 전부 기다리면 하나라도 늦을 확률은 전체 성공의 여사건이다.",
    "Ten independent calls each meet a deadline with probability 0.99. A wait-for-all response misses when any child misses.",
    "(1 − 0.99¹⁰) × 100",
    9.56,
    "%",
    "What if delays share a cause?",
    "I would measure joint traces. The independence estimate can mislead when calls share a congested dependency.",
    14
  ],
  [
    "호출 경로에 마감 시간 나누기 / Latency budgets",
    "총 300 ms에서 게이트웨이 30 ms와 응답 준비 20 ms를 남긴다. 검색 100 ms와 가격 150 ms가 병렬이면 긴 쪽이 경로를 결정한다.",
    "Reserve gateway and serialization time. Parallel search and price calls contribute their maximum duration to this example trace, not a sum of percentiles.",
    "300 − 30 − 20 − max(100,150)",
    100,
    "ms",
    "Should retries receive the original timeout?",
    "I propagate the remaining deadline and skip retries that cannot finish in time.",
    7
  ],
  [
    "의존 서비스의 가용성 곱하기 / Availability",
    "필수인 세 의존성이 독립적으로 각각 99.9% 가용하다. 모두 정상이어야 주문이 성공한다. 공통 DNS나 인증 장애가 있으면 독립 가정을 재검토한다.",
    "Three independent dependencies must all work for checkout. Inspect shared DNS and identity paths before applying the product rule.",
    "0.999³ × 100",
    99.7,
    "%",
    "How do you remove a dependency?",
    "I decouple receipt delivery with a durable queue if delayed delivery is acceptable.",
    12
  ],
  [
    "오류 예산은 얼마나 빨리 소진될까? / SLI, SLO and burn rate",
    "요청 기준 목표 99.9%는 실패 예산 0.1%를 허용한다. 관찰 오류율이 2%라면 20배 속도로 소진된다. 장단기 창을 함께 확인한다.",
    "Divide observed error fraction by the allowed fraction. A short window detects active damage while a longer window filters brief spikes.",
    "2 ÷ (100 − 99.9)",
    20,
    "×",
    "What counts as a bad request?",
    "I define eligible user requests and count failed or late responses once, regardless of internal retries.",
    13
  ],
  [
    "세 계층의 재시도 증폭 / Retry amplification",
    "세 계층이 각각 최초 요청과 재시도 두 번을 허용한다. 최하위가 매번 실패하면 한 요청이 27회까지 도달한다. 한 계층에서만 재시도 예산을 관리한다.",
    "Each of three layers makes up to three attempts. Count the full retry tree when every leaf fails. Pick one retry owner.",
    "3 × 3 × 3",
    27,
    "attempts",
    "Why add jitter after limiting retries?",
    "A retry limit caps volume. Jitter spreads synchronized clients over time.",
    7
  ],
  [
    "느린 DB가 API 전체를 막을 때 / Cascading failure",
    "초당 200건의 요청이 연결을 50 ms 대신 500 ms 잡으면 평균 필요량이 10개에서 100개가 된다. 40개 풀의 부족분을 계산한다.",
    "At 200 calls/s, raising connection time from 50 to 500 ms increases offered occupancy tenfold. Compare demand with 40 slots.",
    "200 × 0.5 − 40",
    60,
    "slots",
    "What would you protect first?",
    "I bound connection waits, reserve checkout capacity and shed optional requests before retries pile up.",
    5
  ],
  [
    "대기열의 상한 정하기 / Backpressure",
    "초당 100개 처리하는 워커 앞에 대기 예산 2초를 둔다. 균일 처리 모델에서 대기 200개가 상한이다. 초과 시 발행 속도를 줄인다.",
    "At 100 completions/s, a two-second queue budget holds about 200 waiting items. Slow producers before the oldest item exceeds the deadline.",
    "100 × 2",
    200,
    "items",
    "When would you reject instead of buffer?",
    "I reject work that will expire in the queue and preserve durable jobs with explicit admission limits.",
    11
  ],
  [
    "기능을 줄여 결제 지키기 / Graceful degradation",
    "한 요청의 CPU 10 ms 중 추천이 4 ms다. 추천을 끄면 1코어 80% 예산으로 처리할 수 있는 요청 수가 증가한다. 가격과 재고 검증은 유지한다.",
    "Disable an optional 4 ms recommendation step while keeping price and stock checks. Round down whole requests within the CPU budget.",
    "floor(800 ÷ (10 − 4))",
    133,
    "RPS",
    "When would you restore the feature?",
    "I wait for sustained headroom and restore gradually while watching checkout errors.",
    15
  ],
  [
    "장애 범위는 사용자 수로 측정하기 / Blast radius",
    "테넌트 100곳을 열 개 셀로 나눠도 최대 셀에 전체 요청의 35%가 몰릴 수 있다. 영향받는 요청과 사용자 비율을 구별한다.",
    "Ten equal tenant counts can still yield unequal traffic. Calculate exposed requests from the busiest cell rather than the average.",
    "12,000 × 0.35",
    4200,
    "RPS",
    "What could bypass cell boundaries?",
    "A shared control plane, credential service or rollout can affect every cell simultaneously.",
    10
  ],
  [
    "중단 조건부터 설계하는 장애 실험 / Chaos experiments",
    "가상 환경의 5% 요청에만 지연을 더한다. 해당 그룹의 10%가 기한을 놓치면 전체 추가 실패율은 0.5%다. 기준 초과 시 즉시 정상 모델로 되돌린다.",
    "Inject latency into a simulated 5% cohort with a 10% conditional failure rate. Set an abort threshold before observing the outcome.",
    "0.05 × 0.10 × 100",
    0.5,
    "%",
    "How do you distinguish unrelated failures?",
    "I compare against an untreated cohort and abort if either cohort violates its safety bound.",
    13
  ],
  [
    "초당 10만 건을 처리하는 EKS / 100k RPS Kubernetes",
    "안전 처리량이 파드당 500 RPS라면 200개가 남아야 한다. 세 영역에 100개씩 배치한다. HPA가 목표 수를 올려도 노드와 이미지가 준비될 때까지는 처리량이 그대로다.",
    "At 500 safe RPS per pod, retain 200 after a zone failure. Spread evenly and measure time from pending pod to readiness. Scaling intent cannot serve requests.",
    "ceil(100,000 ÷ 500 ÷ 2) × 3",
    300,
    "pods",
    "What do you test besides CPU?",
    "I replay peak traffic with one zone unavailable and check pod IP capacity, load distribution and downstream connections.",
    3
  ],
  [
    "두 리전에서 주문 받기 / Active-active orders",
    "읽기는 가까운 리전에서 처리하고 주문 키별 쓰기 소유자를 정한다. 전체 6,000 RPS가 한 리전으로 이동할 때 용량 4,500 RPS를 넘는 요청은 우선순위에 따라 제한한다.",
    "Route reads locally and assign a write owner per order key. Fence the old owner before transferring authority. Bound overload on the surviving 4,500 RPS region.",
    "6,000 − 4,500",
    1500,
    "RPS",
    "How do you prevent duplicate orders?",
    "I use global order keys and require a confirmed ownership transition before accepting writes in the new region.",
    12
  ],
  [
    "팀이 공유하는 클러스터 / Multi-tenant EKS",
    "할당 가능한 120코어에서 시스템용 20코어를 제외한다. 팀 5곳에 동일 보장량을 준다. 네임스페이스 쿼터와 네트워크 정책, 전용 노드 격리를 별도로 판단한다.",
    "Reserve 20 of 120 allocatable cores for shared services and divide the rest among five tenants. Namespace quotas cap consumption. Placement determines whether capacity is usable.",
    "(120 − 20) ÷ 5",
    20,
    "cores",
    "When would you split clusters?",
    "I split when trust boundaries or control-plane blast radius require independent administration and upgrades.",
    14
  ],
  [
    "여러 AWS 계정의 경로 격리 / Transit Gateway segmentation",
    "계정 12개를 운영·개발·공통 서비스로 나눈다. 연결에 적용되는 라우팅 테이블과 경로 전파를 구분해 왕복 경로를 검사한다. 요청 80 MB/s와 응답 320 MB/s를 각각 관측한다.",
    "Separate attachment association from route propagation. Trace both directions between application and shared-service networks. Sum directional bytes only for aggregate traffic accounting.",
    "(80 + 320) × 8",
    3200,
    "aggregate Mbps",
    "How do you check isolation?",
    "I test an explicit allowed and denied path per segment, including return routes, after each routing change.",
    4
  ],
  [
    "VPC 엔드포인트를 모을 때 / Centralized interface endpoints",
    "VPC 20곳이 3개 영역에서 서비스 하나를 쓴다. 중앙 VPC로 모을 때 줄어드는 엔드포인트 영역 단위 수와 추가 경유 비용을 비교한다. 사설 DNS 해석 경로도 별도로 검증한다.",
    "For one service across 20 VPCs and three zones, compare endpoint-zone units with centralized transit charges. Validate private DNS from each spoke.",
    "20 × 3 − 3",
    57,
    "endpoint-zone units",
    "What could outweigh fixed savings?",
    "Traffic charges, cross-zone routing and a shared failure domain may outweigh fewer endpoint hours.",
    15
  ],
  [
    "글로벌 API 게이트웨이 / Global API gateway",
    "전체 마감 시간 250 ms에서 인증 40 ms와 라우팅 20 ms, 직렬화 15 ms를 뺀다. 남은 시간을 하위 호출에 전달하고 만료된 작업을 중단한다.",
    "Reserve time for authentication, routing and serialization from a 250 ms deadline. Propagate the remainder and cancel expired downstream work.",
    "250 − 40 − 20 − 15",
    175,
    "ms",
    "Should all gateways retry?",
    "I assign retries to one layer within the remaining deadline and only for operations safe to repeat.",
    7
  ],
  [
    "리전별 요청 한도 배분 / Distributed rate limiting",
    "전체 초당 900개 토큰을 세 곳에 300개씩 배분한다. 한 곳에 600건이 들어오면 타 리전에 남는 용량이 있어도 해당 지역에서 300건이 제한된다.",
    "Split 900 tokens/s equally among three regions. A 600 RPS hot region exhausts its local allocation even when global demand fits.",
    "600 − 900 ÷ 3",
    300,
    "RPS limited",
    "How would you move unused quota?",
    "I lease bounded token batches and reclaim them after expiry. Smaller leases reduce stranded capacity but increase coordination.",
    10
  ],
  [
    "PostgreSQL 장애 조치 / PostgreSQL high availability",
    "감지 12초, 기존 쓰기 차단 8초, 승격 15초, 연결 갱신 10초로 가정한다. 새 기본 노드의 실제 쓰기 성공과 복제 위치를 확인한다.",
    "Budget detection, fencing, promotion and reconnect separately. Verify a committed write and inspect WAL positions before reopening traffic.",
    "12 + 8 + 15 + 10",
    45,
    "s",
    "How do you establish the recovery point?",
    "I compare acknowledged transactions with WAL positions and reconcile uncertain commits using application IDs.",
    12
  ],
  [
    "Redis Cluster에서 인기 키 다루기 / Redis Cluster",
    "키 1개가 전체 50,000 RPS의 40%다. 슬롯을 옮겨도 해당 키의 읽기 부하는 한곳에 남는다. 최신성 허용 시 로컬 캐시를 쓰고 TTL 만료를 분산한다.",
    "A single key receives 40% of 50,000 calls/s. Moving its slot moves the hotspot. Use bounded local caching for stale-tolerant reads and stagger expiry.",
    "50,000 × 0.4",
    20000,
    "hot RPS",
    "Can resharding split this key?",
    "A key maps to one slot. I would change the read strategy or the data model and check consistency requirements.",
    6
  ],
  [
    "Kafka에서 주문 순서 지키기 / Kafka event platform",
    "주문 ID로 키를 정하고 파티션 안에서 순서를 유지한다. 초당 12,000건과 소비자당 초당 800건에 여유 20%를 두면 640건을 목표로 잡는다.",
    "Key by order ID for per-partition order. At 800 events/s per consumer, reserve 20% headroom. Check the hottest partition separately.",
    "ceil(12,000 ÷ 640)",
    19,
    "consumers",
    "How many partitions do you need?",
    "At least 19 for that many active consumers in one group. I would model skew and validate rebalancing delay.",
    11
  ],
  [
    "페타바이트 로그 수집 / Petabyte logging",
    "하루 60 TB를 30일 보관하고 압축 후 40%만 남긴다. 총 사본 두 개의 용량과 색인, 재처리 버퍼를 분리한다. 급증 시 낮은 중요도의 디버그 로그부터 조절한다.",
    "Retain 60 TB/day for 30 days at a stored fraction of 40% with two total copies. Budget index and replay space separately and prioritize audit records.",
    "60 × 30 × 0.4 × 2",
    1440,
    "TB",
    "How would you recover after sink downtime?",
    "I size a durable buffer for the outage window and reserve drain bandwidth above live ingestion.",
    11
  ],
  [
    "분산 추적의 메모리 예산 / Distributed tracing",
    "초당 5,000개 트레이스를 10초간 보류하고 트레이스당 20 kB를 잡는다. 꼬리 샘플링 전에는 버릴 요청도 메모리에 남는다. 동일 trace ID를 같은 판단 노드로 보낸다.",
    "Buffer 5,000 traces/s for ten seconds at 20 kB per trace. Route by trace ID before tail sampling and allow for late spans and memory overhead.",
    "5,000 × 10 × 20 ÷ 1,000",
    1000,
    "MB",
    "What happens during collector scaling?",
    "Rehashing can split in-flight traces. I drain old collectors and track incomplete traces during transitions.",
    1
  ],
  [
    "셀프서비스 Terraform 실행 / Terraform delivery",
    "각 상태 파일에 독립적인 실행 큐를 둔다. 상태 잠금을 지원하는 백엔드에서 같은 상태의 변경은 직렬화한다. 서로 다른 상태 6개가 10분씩 작업할 때 시간당 상한을 구한다.",
    "Use one queue per state and a locking backend. Six independent states each sustain one ten-minute apply. Shared resources may still require coordination.",
    "6 × 60 ÷ 10",
    36,
    "applies/h",
    "When is an approved plan stale?",
    "I re-plan after state or configuration changes and bind approval to the exact reviewed plan.",
    5
  ],
  [
    "여러 팀의 LLM 게이트웨이 / Multi-tenant LLM gateway",
    "초당 5건에 평균 입력 600토큰과 출력 200토큰을 가정한다. 공급자가 두 값을 합산하는 모델에서 분당 예산을 계산한다. 팀별 대기, 첫 토큰 지연과 총 소요 시간을 분리한다.",
    "Assume one combined token quota. At five requests/s, account for 600 input and 200 output tokens per request. Track time to first token separately from total latency.",
    "5 × (600 + 200) × 60",
    240000,
    "tokens/min",
    "How do you handle interrupted streams?",
    "I record partial usage and request IDs, then reconcile provider usage before charging or retrying.",
    7
  ],
  [
    "GPU 메모리가 남는데 왜 대기할까? / GPU scheduling",
    "독립 GPU 네 장에 각각 24 GiB가 남아 있다. 작업 하나가 단일 장치 16 GiB를 요구하고 분할 실행은 지원하지 않는다. 총 여유 용량만으로는 배치 수를 알 수 없다.",
    "Four devices each have 24 GiB free. Each job needs 16 GiB on one GPU and cannot span devices. Count placements per device before summing.",
    "4 × floor(24 ÷ 16)",
    4,
    "jobs",
    "How would you avoid starvation?",
    "I separate interactive and batch queues, age waiting jobs and check supported partition profiles before assigning capacity.",
    5
  ],
  [
    "신간 행사 직전 부하 급증 / Launch-day overload",
    "평시 2,000 RPS에서 8,000 RPS로 뛰고 준비된 용량은 5,000 RPS다. 40초 뒤 증설이 끝난다. 검색과 결제를 구분해 대기 상한과 거절 정책을 제시한다.",
    "Demand jumps from 2,000 to 8,000 RPS against 5,000 ready RPS. New pods take 40 seconds. Estimate the unserved work without shedding, then prioritize checkout.",
    "(8,000 − 5,000) × 40",
    120000,
    "requests",
    "Would you let every user wait?",
    "No. I cap waiting by deadline, serve cached listings and preserve checkout slots. I would pre-scale for scheduled events.",
    3
  ],
  [
    "결제 지연과 연쇄 장애 / Checkout incident",
    "결제 승인 후 일부 응답이 끊긴다. 주문 초당 300건 중 5%가 불명확하며 이 상태가 2분간 지속된다. 재결제 전 대조할 주문 수를 구한다.",
    "Five percent of 300 checkouts/s have an uncertain result for two minutes. Design reconciliation before any resubmission. Separate a declined charge from a lost response.",
    "300 × 0.05 × 120",
    1800,
    "orders",
    "What if a client submits again?",
    "I return the existing pending order, look up the provider reference and only retry with the same supported key.",
    7
  ],
  [
    "리전 복구 목표 협상 / Regional recovery",
    "복구 목표는 90초다. 장애 감지 15초, 승격과 데이터 검증 45초가 걸린다. 남은 시간 내에 라우팅과 실제 사용자 확인을 끝낼 방법을 설명한다.",
    "The recovery target is 90 seconds. Detection takes 15 seconds and promotion with validation takes 45. Budget the remaining routing and client recovery time.",
    "90 − 15 − 45",
    30,
    "s",
    "Is a DNS update proof of recovery?",
    "No. I measure end-to-end order success from multiple clients and account for cached addresses and persistent connections.",
    12
  ],
  [
    "기존 DB를 무중단으로 이전하기 / Live database migration",
    "원본은 초당 40 MB씩 변경된다. 복사 중 60 GB가 밀렸고 변경 적용 속도는 초당 100 MB다. 전환 전 검증과 되돌릴 수 있는 경계를 제시한다.",
    "A 60 GB change backlog grows at 40 MB/s and replays at 100 MB/s. Identify the last safe rollback point and how to reconcile new writes.",
    "60,000 ÷ (100 − 40)",
    1000,
    "s",
    "Can you switch back immediately?",
    "Only before target-only writes or after a verified reverse stream catches up. I compare row totals and sampled business invariants.",
    11
  ],
  [
    "LLM 사용량을 공정하게 배분하기 / LLM quota dispute",
    "세 팀이 분당 90,000토큰을 2대 1대 1로 나눈다. 유휴 할당량 대여와 장시간 스트리밍 종료 후의 정산 규칙을 설명한다.",
    "Share 90,000 tokens/min across three teams with weights 2, 1 and 1. Define borrowing, fairness and settlement after an interrupted stream.",
    "90,000 × 2 ÷ 4",
    45000,
    "tokens/min",
    "How do you avoid noisy neighbors?",
    "I reserve a minimum share and lend idle tokens with short leases. I measure queue time and denied work by team.",
    14
  ],
  [
    "복구 직후 캐시 재가열 / Cold-start stampede",
    "공유 캐시가 비었다. 20개 프로세스마다 동일한 50개 키가 동시에 누락된다. 프로세스별 중복 병합 후 원본 조회 수와 전체 병합의 차이를 설명한다.",
    "Twenty processes simultaneously miss the same 50 keys. Compare per-process coalescing with a shared fill mechanism during recovery.",
    "20 × 50",
    1000,
    "origin calls",
    "What if the shared coordinator fails?",
    "I bound concurrent fills per process, serve safe stale content and preserve the database budget without a coordinator.",
    6
  ],
  [
    "장애 대응 중 비용 절감 요구 / Cost versus resilience",
    "1개 영역 손실 뒤에도 파드 24개가 필요하다. 세 영역에 균등 배치하고 월 단가 50달러를 가정한다. 정상 필요량보다 더 드는 비용을 보고한다.",
    "Retain 24 pods after a zone loss. With three equal zones and $50 per pod-month, calculate the extra spend and compare it with slower recovery.",
    "(36 − 24) × 50",
    600,
    "USD/month",
    "What would you cut first?",
    "I would reduce optional batch headroom before removing immediate checkout failover capacity. I would quantify the exposure in minutes.",
    15
  ],
  [
    "오류 예산과 출시 판단 / Release decision",
    "월간 대상 요청 1,000만 건에 99.95% 목표다. 이미 4,200건이 실패했고 새 배포로 1,000건의 실패가 예상된다. 배포 전 남은 예산부터 계산한다.",
    "A 99.95% target covers ten million monthly requests. There have been 4,200 failures. Estimate remaining budget before a change expected to add 1,000 failures.",
    "10,000,000 × 0.0005 − 4,200",
    800,
    "requests",
    "Would you freeze every release?",
    "I would defer this risky rollout and allow a small, reversible reliability fix with explicit stop conditions.",
    13
  ],
  [
    "실시간 검색과 오래된 결과 / Search freshness",
    "초당 변경 600건 중 420건만 색인된다. 5분 뒤 적체량을 추정하고 오래된 가격이 결제에 반영되지 않도록 설계한다.",
    "Search indexes 420 of 600 changes per second. Estimate the backlog after five minutes and protect checkout from stale indexed prices.",
    "(600 − 420) × 300",
    54000,
    "events",
    "Would you block all reads?",
    "I show freshness on search results, validate current prices at checkout and measure oldest-event age while draining.",
    11
  ],
  [
    "시니어 설계 종합 면접 / End-to-end bookstore defense",
    "초당 조회 10만 건과 주문 1,000건을 세 영역에서 받는다. 조회의 95%는 캐시 적중, 미스마다 SQL 2개, 주문에는 SQL 5개가 필요하다. DB를 보호하면서 영역 장애와 캐시 손실을 함께 다룬다.",
    "Handle 100k reads/s and 1k orders/s across three zones. Reads hit cache 95% of the time. A miss costs two queries and an order costs five. Compute normal QPS and defend the design under simultaneous failures.",
    "100,000 × 0.05 × 2 + 1,000 × 5",
    15000,
    "QPS",
    "What breaks first when the cache disappears?",
    "Demand reaches 205,000 QPS. I reserve 5,000 QPS for orders, cap origin reads, serve stale descriptions and restore cache gradually.",
    6
  ]
]
const guides = [
  [
    "16~35초에 추가 요청이 들어온다. 매초 말에 남은 작업을 센다. 유입과 처리가 같으면 쌓인 대기는 그대로다.",
    "A burst lasts from second 16 through 35. Count unfinished work at each second boundary. Equal rates cannot drain a backlog.",
    "기본값에서 최대 1,600건이 남는다. 처리율을 240으로 올려 60초 시점의 잔량을 비교한다.",
    "The default peak is 1,600. Raise service to 240/s and compare the residual at second 60.",
    "고정 유체 근사라 도착 간격의 분산이나 M/M/1의 평균 대기를 예측하지 않는다.",
    "This deterministic fluid model omits arrival variance and cannot predict M/M/1 mean waits.",
    "0"
  ],
  [
    "16~35 ms에 시작한 전환에만 비용을 부과한다. 처리할 작업이 항상 있다고 가정한다.",
    "Switches triggered in milliseconds 16–35 incur a cost. Tasks stay runnable.",
    "시간 조각 1 ms와 8 ms의 누적 유효 시간을 비교하고 응답성 손실도 설명한다.",
    "Compare useful time for 1 and 8 ms slices. Explain the response-time trade-off.",
    "실제 Linux의 공정 스케줄러를 복제하지 않는다. 캐시 미스 비용은 전환 시간에 포함한 가정이다.",
    "This is round robin with an assumed switch cost, not a Linux scheduler trace.",
    "0"
  ],
  [
    "16~35초에 피크 부하가 들어온다. 5초마다 적체를 10초 안에 해소할 파드를 계산하고 한 번에 한 묶음만 준비한다.",
    "Demand spikes for 20 seconds. Every five seconds the controller sizes one pending batch with a ten-second drain target.",
    "노드 준비 시간을 0초와 12초로 바꿔 최대 적체와 준비된 파드 수를 비교한다.",
    "Compare peak backlog and ready pods with zero and twelve seconds of provisioning delay.",
    "축소, 메트릭 전파, 이미지 풀과 실제 스케줄링은 생략한다. 이 제어 규칙은 실습용이다.",
    "This teaching policy omits scale-in, metric lag, image pulls and scheduling constraints.",
    "3"
  ],
  [
    "16초부터 지정한 간격마다 유효 윈도를 절반으로 줄이고 정상 초마다 8 KiB씩 회복한다.",
    "From second 16, halve the effective window at each loss interval. Restore 8 KiB per healthy second.",
    "RTT를 40 ms에서 80 ms로 늘린 뒤 윈도를 두 배로 바꾼다. 손실 전 상한이 회복되는지 본다.",
    "Double RTT from 40 to 80 ms, then double the window. Check the pre-loss ceiling.",
    "단일 흐름의 교육용 상한이다. 실제 혼잡 제어, 재전송 타이머와 헤더는 생략한다.",
    "One-flow ceiling with synthetic loss, excluding real congestion control, timers and headers.",
    "4"
  ],
  [
    "16~35초에 연결 점유 시간이 길어진다. 연결을 기다리는 호출은 취소되지 않는다.",
    "Calls hold connections longer in seconds 16–35. No caller cancels.",
    "점유 20 ms와 60 ms에서 12개 연결이 초당 몇 건을 처리하는지 비교한다. 연결을 늘릴 때 DB 한도도 검토한다.",
    "Compare 12 slots at 20 and 60 ms. Check the database budget before adding slots.",
    "점유 시간을 독립된 상수로 둔다. 실제로는 DB 경합으로 시간이 더 늘 수 있다.",
    "Fixed hold times omit database contention. The model does not guarantee a safe pool size.",
    "2"
  ],
  [
    "16초에 인기 키가 동시에 만료된다. 한 번 채워지면 실험이 끝날 때까지 유효하다.",
    "Hot keys expire together at second 16. Filled entries remain valid through the run.",
    "병합을 0에서 1로 바꾸고 16초와 17초의 원본 요청 수를 비교한다.",
    "Toggle coalescing from 0 to 1. Compare origin calls at seconds 16 and 17.",
    "단일 공유 병합기가 있고 모든 키가 요청된다고 가정한다. 분산 잠금 실패는 별도다.",
    "Assumes a shared coalescer and demand for each key. Lock failures are out of scope.",
    "3"
  ],
  [
    "16~35초에 처리 한도가 3분의 1로 줄어든다. 신규 요청부터 처리하고 실패 시 대기 시간을 두 배씩 늘린다.",
    "Capacity drops to one third during seconds 16–35. Serve fresh calls first and double the retry delay after each failure.",
    "재시도 0회와 3회의 총 시도 수를 비교한다. 장애 종료 후 남은 재시도도 확인한다.",
    "Compare zero and three retries. Look for attempts scheduled after recovery.",
    "무작위 지연과 취소가 없다. 60초 이후 예정된 재시도는 그래프에 없다.",
    "No jitter or cancellations. Attempts due after second 60 fall outside the chart.",
    "3"
  ],
  [
    "16라운드에 기존 리더를 포함한 일부 노드를 격리한다. 타임아웃 뒤 로그가 동등한 후보 한 명에게 연결된 노드들이 투표한다.",
    "At round 16 the old leader is isolated. After timeout, connected voters support a single equally up-to-date candidate.",
    "5개 노드 중 2개와 3개를 각각 격리한다. 타임아웃이 지나도 리더가 없는 구간을 찾는다.",
    "Isolate two then three of five voters. Identify rounds when the timeout has passed without a leader.",
    "고정 구성, 분할 투표 없음, 재연결 즉시 복구를 가정한다. 실제 로그 복제 프로토콜은 생략한다.",
    "Fixed membership, no split votes and immediate reconnection. This does not implement log replication.",
    "1"
  ],
  [
    "16~35초 동안 일부 복제본이 응답하지 않는다. 읽기와 쓰기를 각각 수행할 수 있는지만 센다.",
    "During seconds 16–35, some replicas stop responding. Count available operation types.",
    "N=5에서 R=2, W=4로 설정한다. 두 노드가 중단되면 어느 연산만 가능한가?",
    "Set N=5, R=2 and W=4. Which operation survives two failures?",
    "응답 집합이 겹쳐도 버전 선택이나 동시 쓰기 규칙이 없으면 강한 일관성을 보장하지 못한다.",
    "Overlapping sets do not establish linearizability without version and concurrency rules.",
    "1"
  ],
  [
    "16~35초에 트래픽 일부가 단일 키로 향한다. 나머지는 균일하게 나눈다.",
    "During seconds 16–35, one key attracts part of the traffic. Spread the remainder evenly.",
    "샤드 수만 두 배로 늘린 경우와 인기 읽기를 두 곳에 분산한 경우를 비교한다.",
    "Compare doubling shards with adding a second read copy for the hot key.",
    "동일 비용의 읽기만 다룬다. 쓰기 순서와 복제 지연은 별도 문제다.",
    "Equal-cost reads only. Replication lag and write order need separate analysis.",
    "0"
  ],
  [
    "16~35초 동안 일부 소비자가 빠진다. 파티션 수보다 많은 소비자는 유휴 상태다.",
    "Some workers leave in seconds 16–35. Workers beyond the partition count stay idle.",
    "소비자 수를 5에서 10으로 바꾼다. 파티션이 8개일 때 추가 자원이 얼마나 쓰이는지 확인한다.",
    "Change five consumers to ten. Check how many can work with eight partitions.",
    "균일한 파티션과 즉시 재배치를 가정한다. 실제 재조정 지연은 지표로 확인한다.",
    "Even partitions and instant rebalancing omit real reassignment delay.",
    "3"
  ],
  [
    "16초에 기본 리전이 중단된다. 감지와 전환을 순차 실행하고 36초에 기본 리전으로 돌아온다.",
    "Primary failure starts at second 16. Detection precedes routing. The primary returns at second 36.",
    "보조 리전 용량을 800에서 1,000으로 올린 뒤 남은 실패가 어느 구간에서 생기는지 찾는다.",
    "Raise standby capacity from 800 to 1,000. Locate failures that still occur before takeover.",
    "요청 재시도와 데이터 복구는 제외한다. 누적 실패 수는 정상화 후에도 줄지 않는다.",
    "No retries or data recovery. Cumulative loss remains after traffic recovers.",
    "1"
  ],
  [
    "60초 전체 요청으로 예산을 먼저 계산한다. 16~35초에 오류율을 높여 매초 예상 실패 수를 뺀다.",
    "Precompute a 60-second request budget. Subtract expected errors each second with elevated failures during the incident.",
    "목표를 99.9%와 99.5%로 바꾸고 잔여량이 음수가 되는 첫 순간을 비교한다.",
    "Compare 99.9% and 99.5% targets. Identify the first negative balance if one occurs.",
    "월간 SLO를 압축한 예제다. 소수점은 기댓값이며 실제 실패 건수와 다를 수 있다.",
    "A short fixed window with fractional expected failures rather than observed monthly counts.",
    "3"
  ],
  [
    "세 노드 중 하나가 16~35초에 느려진다. 각 노드는 독립적으로 대기열을 비운다.",
    "One of three nodes slows during seconds 16–35. Each drains its own queue.",
    "가중치 0과 1을 비교한다. 남은 총 용량보다 요청이 많으면 가중 분산만으로 해결되지 않는다.",
    "Compare equal and weighted routing. If demand exceeds total capacity, both policies build queues.",
    "가중치는 즉시 정확한 용량을 안다고 가정한다. 기존 대기 요청은 이동하지 않는다.",
    "Weights assume perfect capacity information. Existing work cannot migrate.",
    "0"
  ],
  [
    "16~35초 동안 파드가 가장 많은 영역을 잃는다. 남은 파드의 목표 용량을 넘긴 요청만 센다.",
    "Lose the largest zone during seconds 16–35. Count traffic above the remaining safe budget.",
    "파드 20개와 30개의 월 비용과 장애 구간 부족분을 비교한다.",
    "Compare 20 and 30 pods for monthly cost and the shortfall during failure.",
    "균등 배치와 월 720시간 가상 단가를 쓴다. 부족분이 곧 실제 실패는 아니다.",
    "Balanced placement, 720 hours and sample rates. Shortfall is not necessarily dropped traffic.",
    "3"
  ]
]
const cases = [
  [
    "한 영역이 사라지고 이미지 준비 시간이 두 배가 된다. 입장 제어 기준과 예약 비용을 비교한다.",
    "Lose one zone and double image pull time. Compare admission thresholds and the cost of prewarming.",
    "대기 시간 상한, 거절률, 결제 성공률 / Wait bound, rejection rate and checkout success"
  ],
  [
    "승인 성공 직후 DB가 중단된다. 결제 업체와 내부 원장 중 어떤 값으로 재처리를 결정할까?",
    "The database fails after authorization. Which provider and ledger fields guide recovery?",
    "누락·중복 승인 건수, 대조 소요 시간 / Missing and duplicate charges, time to reconcile"
  ],
  [
    "보조 리전 데이터가 2분 늦다. RTO를 맞추면서 데이터 손실을 피할 방법을 선택한다.",
    "The standby is two minutes behind. Choose a policy when recovery time conflicts with durability.",
    "쓰기 차단 시간과 확인된 손실 범위 / Write freeze duration and confirmed loss window"
  ],
  [
    "새 DB가 쓰기를 받은 뒤 구버전 앱이 다시 연결된다. 이중 쓰기의 충돌과 복귀 절차를 설명한다.",
    "An old client reconnects after target writes begin. Explain conflict handling and rollback.",
    "소스·대상 차이, 마지막 동기 위치 / Divergence and last synced position"
  ],
  [
    "가장 큰 팀이 토큰을 예약한 직후 연결을 끊는다. 다른 팀의 기아와 미청구 사용량을 다룬다.",
    "The largest tenant disconnects after reservation. Address starvation and unbilled usage.",
    "팀별 첫 토큰 시간과 예산 오차 / Time to first token and quota drift by tenant"
  ],
  [
    "병합을 담당하는 노드가 사라진다. 원본 한도와 오래된 응답의 허용 범위를 정한다.",
    "The fill coordinator fails. Set an origin cap and a maximum stale age.",
    "동시 원본 조회와 오래된 응답 비율 / Concurrent origin requests and stale response ratio"
  ],
  [
    "재무팀이 상시 비용 20% 삭감을 요구한다. 대체 가능한 트래픽과 보장할 트래픽을 나눈다.",
    "Finance requests a 20% cut. Separate interruptible work from guaranteed traffic.",
    "장애 직후 부족 용량, 정상화 시점 / Immediate shortfall and recovery time"
  ],
  [
    "전체 오류율은 낮지만 한 지역만 실패한다. 중단 조건을 세분화한다.",
    "Global error rates look healthy while a region fails. Refine the stop condition.",
    "지역별 요청량과 오류 예산 소진율 / Per-region volume and burn rate"
  ],
  [
    "인기 키 하나에 지연이 집중된다. 파티션 추가가 효과가 있을지 판별한다.",
    "A single key drives the lag. Predict whether extra partitions help.",
    "가장 오래된 이벤트의 나이와 키별 지연 / Oldest event age and per-key lag"
  ],
  [
    "복구 직후 결제 재시도까지 몰린다. 보호할 데이터와 차단할 기능의 순서를 제시한다.",
    "Payment retries surge during recovery. Rank protected data and features to shed.",
    "최대 DB QPS, 중복 결제, 정상화 시간 / Peak DB QPS, duplicates and time to recovery"
  ]
]
