const course = [
  [
    "1 GB와 1 GiB는 왜 다를까? / Decimal and binary units",
    "8 GiB → MiB",
    8192,
    "MiB",
    "GiB × 1,024",
    "GiB × 1,024 = 8192 MiB",
    0
  ],
  [
    "1 Gbps 회선은 초당 몇 MB를 보낼까? / Bits and bytes",
    "1 Gbps · 50 kB → RPS",
    2500,
    "RPS",
    "125,000 kB/s ÷ 50",
    "125,000 kB/s ÷ 50 = 2500 RPS",
    2
  ],
  [
    "50% 늘었다가 50% 줄면 원래대로일까? / Choosing a baseline",
    "2,400 → 1,600 감소율 / decrease (%)",
    33.33,
    "%",
    "(2,400 − 1,600) ÷ 2,400 × 100",
    "(2,400 − 1,600) ÷ 2,400 × 100 = 33.33 %",
    1
  ],
  [
    "하루 1억 건을 초당 요청으로 바꾸면? / Daily traffic and peaks",
    "86,400,000/day × 3 peak → RPS",
    3000,
    "RPS",
    "86,400,000 ÷ 86,400 × 3",
    "86,400,000 ÷ 86,400 × 3 = 3000 RPS",
    1
  ],
  [
    "요청 한 건이 DB에 남기는 일은? / RPS, QPS and TPS",
    "1,200 RPS × 4 SQL → QPS",
    4800,
    "QPS",
    "1,200 × 4",
    "1,200 × 4 = 4800 QPS",
    1
  ],
  [
    "한 코어로 요청 여러 개를 처리하려면? / Concurrency and parallelism",
    "1 core · 8 CPU ms/request → RPS",
    125,
    "RPS",
    "1,000 ÷ 8",
    "1,000 ÷ 8 = 125 RPS",
    4
  ],
  [
    "동시 요청이 쌓이면 왜 느려질까? / Little’s Law",
    "L = 60 · λ = 200/s → W (ms)",
    300,
    "ms",
    "60 ÷ 200 × 1,000",
    "60 ÷ 200 × 1,000 = 300 ms",
    3
  ],
  [
    "평균은 빠른데 일부 독자만 느린 이유는? / Tail latency",
    "95 × 20 ms + 5 × 600 ms → p99 (ms)",
    600,
    "ms",
    "96–100 → 600 ms",
    "96–100 → 600 ms = 600 ms",
    3
  ],
  [
    "한 코어의 처리 한계는? / CPU service demand",
    "2 cores · 60% · 5 ms → RPS",
    240,
    "RPS",
    "2 × 1,000 × 0.6 ÷ 5",
    "2 × 1,000 × 0.6 ÷ 5 = 240 RPS",
    4
  ],
  [
    "독자 100만 명에게 몇 대가 필요할까? / Fleet sizing",
    "3,100 RPS ÷ 400 safe RPS → servers",
    8,
    "servers",
    "ceil(3,100 ÷ 400)",
    "ceil(3,100 ÷ 400) = 8 servers",
    1
  ],
  [
    "파드는 몇 개가 필요할까? / Pod sizing",
    "1,400 RPS ÷ 140 → pods",
    10,
    "pods",
    "1,400 ÷ 140",
    "1,400 ÷ 140 = 10 pods",
    5
  ],
  [
    "가용 영역 하나가 사라지면? / Zone loss",
    "3 AZ · 8 survivors → minimum pods",
    12,
    "pods",
    "ceil(8 ÷ 2) + 8",
    "ceil(8 ÷ 2) + 8 = 12 pods",
    5
  ],
  [
    "캐시가 사라지면 DB는 버틸까? / Cache amplification",
    "95% hit → 0% hit · multiplier",
    20,
    "×",
    "1 ÷ (1 − 0.95)",
    "1 ÷ (1 − 0.95) = 20 ×",
    6
  ],
  [
    "표지 이미지가 회선을 채우는 시점은? / Network capacity",
    "5 Gbps · 250 kB · 80% → RPS",
    2000,
    "RPS",
    "625,000 ÷ 250 × 0.8",
    "625,000 ÷ 250 × 0.8 = 2000 RPS",
    2
  ],
  [
    "로그 한 달치는 몇 TB일까? / Storage planning",
    "200 GB/day × 10 days × 2 copies → TB",
    4,
    "TB",
    "200 × 10 × 2 ÷ 1,000",
    "200 × 10 × 2 ÷ 1,000 = 4 TB",
    8
  ],
  [
    "DB 연결은 몇 개가 필요할까? / Connection pools",
    "800/s × 25 ms → average connections",
    20,
    "connections",
    "800 × 0.025",
    "800 × 0.025 = 20 connections",
    3
  ],
  [
    "Kafka 소비자는 몇 개가 필요할까? / Consumer capacity",
    "12,000 backlog ÷ 100/s spare → seconds",
    120,
    "s",
    "12,000 ÷ 100",
    "12,000 ÷ 100 = 120 s",
    7
  ],
  [
    "트래픽이 열 배면 비용도 열 배일까? / Cost and headroom",
    "30 pods × $0.10/h × 720 h → USD",
    2160,
    "USD",
    "30 × 0.1 × 720",
    "30 × 0.1 × 720 = 2160 USD",
    9
  ],
  [
    "재고를 얼마나 오래 캐시할까? / Cache-aside and freshness",
    "90% hit · 2,000 RPS → origin RPS",
    200,
    "RPS",
    "2,000 × (1 − 0.9)",
    "2,000 × (1 − 0.9) = 200 RPS",
    6
  ],
  [
    "인기 도서 캐시가 동시에 만료되면? / Request coalescing",
    "4 processes · 1 lookup each → calls",
    4,
    "calls",
    "4 × 1",
    "4 × 1 = 4 calls",
    6
  ],
  [
    "요청 제한을 어디에 둘까? / Token buckets",
    "50 initial + 10/s × 3 s → calls",
    80,
    "calls",
    "50 + 10 × 3",
    "50 + 10 × 3 = 80 calls",
    1
  ],
  [
    "복구 직후 재시도가 몰리는 이유는? / Backoff and jitter",
    "100 ms first cap · fourth cap → ms",
    800,
    "ms",
    "100 × 2³",
    "100 × 2³ = 800 ms",
    7
  ],
  [
    "느린 추천 API를 언제 차단할까? / Circuit breaker",
    "18 errors / 60 requests → %",
    30,
    "%",
    "18 ÷ 60 × 100",
    "18 ÷ 60 × 100 = 30 %",
    3
  ],
  [
    "한 팀의 부하가 다른 팀까지 막는 이유는? / Bulkheads and load shedding",
    "80 slots − 25 reserved → shared",
    55,
    "slots",
    "80 − 25",
    "80 − 25 = 55 slots",
    3
  ],
  [
    "큐가 가득 차면 발행자는 무엇을 할까? / Backpressure",
    "6,000 queued · 500/s in · 700/s out → seconds",
    30,
    "s",
    "6,000 ÷ (700 − 500)",
    "6,000 ÷ (700 − 500) = 30 s",
    7
  ],
  [
    "결제 요청이 두 번 도착하면? / Idempotency",
    "12 distinct keys × 3 attempts → unique operations",
    12,
    "operations",
    "count distinct keys",
    "count distinct keys = 12 operations",
    7
  ],
  [
    "주문 저장 후 이벤트가 사라진다면? / Transactional outbox",
    "1,200 pending · 100/s out · 40/s in → seconds",
    20,
    "s",
    "1,200 ÷ (100 − 40)",
    "1,200 ÷ (100 − 40) = 20 s",
    7
  ],
  [
    "읽기 복제본에 방금 산 책이 없다면? / Read your writes",
    "500 writes/s × 3 s → approximate writes behind",
    1500,
    "writes",
    "500 × 3",
    "500 × 3 = 1500 writes",
    6
  ],
  [
    "베스트셀러가 샤드 하나를 채우면? / Hot keys and sharding",
    "8,000 RPS × 75% → hot RPS",
    6000,
    "RPS",
    "8,000 × 0.75",
    "8,000 × 0.75 = 6000 RPS",
    6
  ],
  [
    "복구 훈련은 언제 성공일까? / Recovery objectives",
    "14:00 outage · 14:27 service restored → downtime (min)",
    27,
    "min",
    "14:27 − 14:00",
    "14:27 − 14:00 = 27 min",
    9
  ]
]
const mocks = [
  [
    "신간 행사 / Launch traffic",
    "초당 2,400건, 표지 250 kB입니다. 5 Gbps의 80% 이내로 유지하세요. / Keep 2,400 lookups per second within 80% of a 5 Gbps link. Each cover is 250 kB.",
    "What happens if the CDN cache is cold?",
    "I’d confirm peak duration. Demand is 4.8 Gbps against a 4 Gbps budget. I’d reduce covers to 200 kB for 3.84 Gbps, prewarm the CDN and serve thumbnails during misses. This trades image fidelity for headroom."
  ],
  [
    "영역 장애 / Zone loss",
    "한 영역 장애 후에도 2,400 RPS가 필요합니다. / Maintain 2,400 RPS after losing one of three zones. Each pod handles 200 RPS at saturation, with a 60% target.",
    "Could autoscaling replace the spare capacity?",
    "I’d confirm the allowed interruption. We need 20 survivors at 120 RPS each. Ten pods per zone provide immediate protection. Autoscaling costs less at idle but leaves a startup gap."
  ],
  [
    "캐시 장애 / Cache outage",
    "서점 캐시가 중단됩니다. / Protect a 6,000 QPS database at 80% utilization when 10,000 lookups per second each need three queries.",
    "What do readers see when the limit is reached?",
    "I’d ask how stale a listing can be. The database supports 1,600 lookups per second at target. I’d return cached descriptions where safe and reject excess work early. I’d still verify stock at checkout."
  ],
  [
    "주문 적체 / Order backlog",
    "주문 큐에 12,000건이 대기합니다. / Drain 12,000 orders while 500 arrive per second and workers process 700 per second.",
    "What if a worker crashes after charging the card?",
    "I’d check the delivery deadline. With 200 spare operations per second we need a minute. I’d reconcile the payment key before retrying. Deduplication adds storage but avoids repeated charges."
  ],
  [
    "로그 보존 / Retention",
    "매일 100 GB를 30일 보존하세요. / Retain 100 GB per day for 30 days with three copies and 50% savings from compression.",
    "How would you prove recovery after corruption?",
    "I’d confirm the recovery window. Payload storage is 4.5 TB before indexes. I’d keep independent snapshots and test a point-in-time restore. Colder storage lowers cost but may slow recovery."
  ]
]
