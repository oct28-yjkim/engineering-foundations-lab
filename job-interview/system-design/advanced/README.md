# 심화 시스템 디자인 / Advanced System Design

**70강 · 실험 15개 · 시니어 면접 10세트**

신간 행사로 서점에 주문이 몰립니다. 먼저 수치로 예상하고, 장애를 넣은 그래프와 정상 기준선을 비교한 뒤 설계 결정을 영어로 설명해 보세요.

Predict capacity before a book launch. Compare a failure scenario with a healthy baseline and defend a decision in English.

[기초 30강 / Foundations](../course/README.md) · [첫 강의 / Start](01.md) · [실험실 / Lab](studio.html#lab-1) · [복습 / Retry](studio.html#quiz-1) · [면접 / Interview](studio.html#case-1)

## 처음이라면 / Suggested routes

- **단위와 대기 시간 / Sizing** · [TCP](07.md) → [Little’s Law](31.md) → [M/M/1](32.md) → [연결 풀 / Pools](12.md)
- **EKS 운영 / Operations** · [CPU 제한 / Quota](14.md) → [EKS](46.md) → [장애 비용 / Cost](67.md)
- **데이터 복구 / Recovery** · [WAL](11.md) → [정족수 / Quorum](20.md) → [DB 이전 / Migration](64.md)

진도와 면접 답변은 현재 브라우저에 저장합니다. 기기 간 동기화가 없고 사이트 데이터를 지우면 사라집니다. 민감한 정보는 입력하지 마세요.

Progress and interview drafts stay in this browser. Clearing site data erases them. Use fictional examples only.

## 실험 15개 / Experiments

- [01 · 대기열 / Queue](studio.html#lab-1)
- [02 · CPU 순환 할당 / Round robin](studio.html#lab-2)
- [03 · 자동 확장 / HPA & nodes](studio.html#lab-3)
- [04 · TCP 전송 한계 / TCP window](studio.html#lab-4)
- [05 · 연결 풀 / Connection pool](studio.html#lab-5)
- [06 · 캐시 동시 만료 / Stampede](studio.html#lab-6)
- [07 · 재시도 폭주 / Retry storm](studio.html#lab-7)
- [08 · Raft 선거 / Leader election](studio.html#lab-8)
- [09 · 정족수 / Quorum](studio.html#lab-9)
- [10 · 샤드 편향 / Hot shard](studio.html#lab-10)
- [11 · Kafka 적체 / Consumer lag](studio.html#lab-11)
- [12 · 리전 전환 / Failover](studio.html#lab-12)
- [13 · 오류 예산 / SLO](studio.html#lab-13)
- [14 · 부하 분산 / Balancing](studio.html#lab-14)
- [15 · 여유 용량과 비용 / Headroom](studio.html#lab-15)

## L4 · 시스템 내부 동작 / System internals

- [01 · 실행 가능한 스레드가 기다리는 이유 / CPU scheduling](01.md)
- [02 · 문맥 전환 비용 측정 / Context switches](02.md)
- [03 · 메모리 접근 순서와 캐시 / Cache locality](03.md)
- [04 · 원격 메모리와 NUMA / NUMA placement](04.md)
- [05 · 가상 주소와 물리 메모리 / Virtual memory](05.md)
- [06 · DB 버퍼와 페이지 캐시 / Page cache](06.md)
- [07 · 멀리 있는 서버와 TCP 전송률 / TCP bandwidth-delay product](07.md)
- [08 · 연결 백만 개와 파일 디스크립터 / Socket budgets](08.md)
- [09 · 준비 통지와 완료 통지 / epoll and io_uring](09.md)
- [10 · IOPS와 전송량 중 먼저 닿는 한계 / Storage I/O](10.md)
- [11 · 커밋은 언제 안전할까? / WAL and fsync](11.md)
- [12 · 파드를 늘리면 DB 연결이 고갈되는 이유 / Connection pool sizing](12.md)
- [13 · GC 중단과 꼬리 지연 / Garbage collection](13.md)
- [14 · CPU가 남아도 파드가 멈출 때 / Cgroup CPU throttling](14.md)
- [15 · NIC에서 파드까지 / Linux packet path](15.md)

## L5 · 분산 시스템 / Distributed systems

- [16 · 장바구니에서 내 변경을 다시 읽으려면 / Consistency guarantees](16.md)
- [17 · 분할된 두 리전에서 마지막 한 권 팔기 / CAP during a partition](17.md)
- [18 · 정상일 때도 일관성에 비용이 들까? / PACELC](18.md)
- [19 · 복제 ACK의 의미 / Replication acknowledgements](19.md)
- [20 · 읽기와 쓰기가 반드시 만날 조건 / Quorum intersection](20.md)
- [21 · Raft가 로그를 확정하는 조건 / Raft commit](21.md)
- [22 · 하트비트가 끊긴 후 / Leader election](22.md)
- [23 · 임대가 끝난 작업자의 늦은 쓰기 / Fencing tokens](23.md)
- [24 · 벽시계 없이 사건 정렬하기 / Logical clocks](24.md)
- [25 · 키를 옮기지 않고 샤드를 늘릴 수 있을까? / Partitioning](25.md)
- [26 · 두 단계 커밋의 대기 비용 / Two-phase commit](26.md)
- [27 · 실패한 주문을 보상하는 순서 / Saga compensation](27.md)
- [28 · 메시지가 두 번 와도 결과는 한 번 / Delivery semantics](28.md)
- [29 · 리더 두 명이 쓰기를 받는다면 / Split brain](29.md)
- [30 · 장바구니 변경 병합과 CRDT / Conflict resolution](30.md)

## L6 · 신뢰성 공학 / Reliability

- [31 · 측정 경계가 다른 Little의 법칙 / Little’s Law](31.md)
- [32 · 사용률 90%에서 지연이 뛰는 이유 / M/M/1](32.md)
- [33 · 워커 두 개와 공동 대기열 / M/M/c](33.md)
- [34 · 병렬화해도 남는 직렬 구간 / Amdahl’s law](34.md)
- [35 · 노드를 추가했는데 처리량이 떨어진다면 / Universal Scalability Law](35.md)
- [36 · 팬아웃이 P99를 바꾸는 방식 / Tail amplification](36.md)
- [37 · 호출 경로에 마감 시간 나누기 / Latency budgets](37.md)
- [38 · 의존 서비스의 가용성 곱하기 / Availability](38.md)
- [39 · 오류 예산은 얼마나 빨리 소진될까? / SLI, SLO and burn rate](39.md)
- [40 · 세 계층의 재시도 증폭 / Retry amplification](40.md)
- [41 · 느린 DB가 API 전체를 막을 때 / Cascading failure](41.md)
- [42 · 대기열의 상한 정하기 / Backpressure](42.md)
- [43 · 기능을 줄여 결제 지키기 / Graceful degradation](43.md)
- [44 · 장애 범위는 사용자 수로 측정하기 / Blast radius](44.md)
- [45 · 중단 조건부터 설계하는 장애 실험 / Chaos experiments](45.md)

## L7 · 아키텍처 분석 / Architecture deep dives

- [46 · 초당 10만 건을 처리하는 EKS / 100k RPS Kubernetes](46.md)
- [47 · 두 리전에서 주문 받기 / Active-active orders](47.md)
- [48 · 팀이 공유하는 클러스터 / Multi-tenant EKS](48.md)
- [49 · 여러 AWS 계정의 경로 격리 / Transit Gateway segmentation](49.md)
- [50 · VPC 엔드포인트를 모을 때 / Centralized interface endpoints](50.md)
- [51 · 글로벌 API 게이트웨이 / Global API gateway](51.md)
- [52 · 리전별 요청 한도 배분 / Distributed rate limiting](52.md)
- [53 · PostgreSQL 장애 조치 / PostgreSQL high availability](53.md)
- [54 · Redis Cluster에서 인기 키 다루기 / Redis Cluster](54.md)
- [55 · Kafka에서 주문 순서 지키기 / Kafka event platform](55.md)
- [56 · 페타바이트 로그 수집 / Petabyte logging](56.md)
- [57 · 분산 추적의 메모리 예산 / Distributed tracing](57.md)
- [58 · 셀프서비스 Terraform 실행 / Terraform delivery](58.md)
- [59 · 여러 팀의 LLM 게이트웨이 / Multi-tenant LLM gateway](59.md)
- [60 · GPU 메모리가 남는데 왜 대기할까? / GPU scheduling](60.md)

## L8 · 시니어 면접 / Senior cases

50분 모의 면접 / 50-minute interview · 요구사항 / Scope 5 → 산정 / Sizing 5 → 구조 / Design 10 → 상세 / Deep dive 15 → 장애 / Failure 10 → 대안 / Trade-offs 5

- [61 · 신간 행사 직전 부하 급증 / Launch-day overload](61.md) · [답변 작성 / Write](studio.html#case-1)
- [62 · 결제 지연과 연쇄 장애 / Checkout incident](62.md) · [답변 작성 / Write](studio.html#case-2)
- [63 · 리전 복구 목표 협상 / Regional recovery](63.md) · [답변 작성 / Write](studio.html#case-3)
- [64 · 기존 DB를 무중단으로 이전하기 / Live database migration](64.md) · [답변 작성 / Write](studio.html#case-4)
- [65 · LLM 사용량을 공정하게 배분하기 / LLM quota dispute](65.md) · [답변 작성 / Write](studio.html#case-5)
- [66 · 복구 직후 캐시 재가열 / Cold-start stampede](66.md) · [답변 작성 / Write](studio.html#case-6)
- [67 · 장애 대응 중 비용 절감 요구 / Cost versus resilience](67.md) · [답변 작성 / Write](studio.html#case-7)
- [68 · 오류 예산과 출시 판단 / Release decision](68.md) · [답변 작성 / Write](studio.html#case-8)
- [69 · 실시간 검색과 오래된 결과 / Search freshness](69.md) · [답변 작성 / Write](studio.html#case-9)
- [70 · 시니어 설계 종합 면접 / End-to-end bookstore defense](70.md) · [답변 작성 / Write](studio.html#case-10)

## 장애 회고 원문 / Incident reports

- [Cloudflare · 2019-07-02](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/)
- [GitHub · 2018-10-21](https://github.blog/news-insights/company-news/oct21-post-incident-analysis/)
- [GitLab · 2017-01-31](https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/)
- [Amazon S3 · 2017-02-28](https://aws.amazon.com/message/41926/)
- [Cloudflare · 2022-06-21](https://blog.cloudflare.com/cloudflare-outage-on-june-21-2022/)

[기존 면접 문제 / Interview bank](../README.md) · [가상 서점 장애 진단 / Bookstore incidents](../../systems/README.md)
