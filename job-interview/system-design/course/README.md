# 시스템 디자인 기초와 실습 / System Design Lab

[심화 시스템 디자인 70강 / Advanced System Design](../advanced/README.md) · [장애 실험 15개 / Labs](../advanced/studio.html) · [시니어 면접 10세트 / Cases](../advanced/studio.html#case-1)

서점의 표지 한 장이 회선을 얼마나 쓰는지 계산하고, 영역 하나가 중단된 뒤에도 주문을 받을 수 있는지 검증해 보세요.

Size a bookstore from a single image response to a zone outage. Predict the result, change one input and explain your decision in English.

[첫 강의 / Start](01.md) · [계산 실습 / Labs](studio.html) · [오답 복습 / Quiz](studio.html#quiz-1) · [영어 면접 / Mock](studio.html#mock-1) · [기존 면접 문제 / Interview bank](../README.md)

숫자는 연습용 가정입니다. 퀴즈와 면접 메모는 현재 브라우저에만 저장되며 사이트 데이터를 지우면 사라집니다. 공용 기기에는 민감한 내용을 입력하지 마세요.

These are illustrative models. Clearing browser data erases your local progress and mock notes. Avoid sensitive details on shared devices.

## 기초 8편 / Fundamentals

- [01. 1 GB와 1 GiB는 왜 다를까? / Decimal and binary units](01.md)
- [02. 1 Gbps 회선은 초당 몇 MB를 보낼까? / Bits and bytes](02.md)
- [03. 50% 늘었다가 50% 줄면 원래대로일까? / Choosing a baseline](03.md)
- [04. 하루 1억 건을 초당 요청으로 바꾸면? / Daily traffic and peaks](04.md)
- [05. 요청 한 건이 DB에 남기는 일은? / RPS, QPS and TPS](05.md)
- [06. 한 코어로 요청 여러 개를 처리하려면? / Concurrency and parallelism](06.md)
- [07. 동시 요청이 쌓이면 왜 느려질까? / Little’s Law](07.md)
- [08. 평균은 빠른데 일부 독자만 느린 이유는? / Tail latency](08.md)

## 용량 산정 10편 / Capacity planning

- [09. 한 코어의 처리 한계는? / CPU service demand](09.md)
- [10. 독자 100만 명에게 몇 대가 필요할까? / Fleet sizing](10.md)
- [11. 파드는 몇 개가 필요할까? / Pod sizing](11.md)
- [12. 가용 영역 하나가 사라지면? / Zone loss](12.md)
- [13. 캐시가 사라지면 DB는 버틸까? / Cache amplification](13.md)
- [14. 표지 이미지가 회선을 채우는 시점은? / Network capacity](14.md)
- [15. 로그 한 달치는 몇 TB일까? / Storage planning](15.md)
- [16. DB 연결은 몇 개가 필요할까? / Connection pools](16.md)
- [17. Kafka 소비자는 몇 개가 필요할까? / Consumer capacity](17.md)
- [18. 트래픽이 열 배면 비용도 열 배일까? / Cost and headroom](18.md)

## 설계 패턴 12편 / Design patterns

- [19. 재고를 얼마나 오래 캐시할까? / Cache-aside and freshness](19.md)
- [20. 인기 도서 캐시가 동시에 만료되면? / Request coalescing](20.md)
- [21. 요청 제한을 어디에 둘까? / Token buckets](21.md)
- [22. 복구 직후 재시도가 몰리는 이유는? / Backoff and jitter](22.md)
- [23. 느린 추천 API를 언제 차단할까? / Circuit breaker](23.md)
- [24. 한 팀의 부하가 다른 팀까지 막는 이유는? / Bulkheads and load shedding](24.md)
- [25. 큐가 가득 차면 발행자는 무엇을 할까? / Backpressure](25.md)
- [26. 결제 요청이 두 번 도착하면? / Idempotency](26.md)
- [27. 주문 저장 후 이벤트가 사라진다면? / Transactional outbox](27.md)
- [28. 읽기 복제본에 방금 산 책이 없다면? / Read your writes](28.md)
- [29. 베스트셀러가 샤드 하나를 채우면? / Hot keys and sharding](29.md)
- [30. 복구 훈련은 언제 성공일까? / Recovery objectives](30.md)

## 브라우저 실습 / Interactive labs

- [단위 변환 / Units](studio.html#lab-1)
- [요청과 쿼리 / Traffic](studio.html#lab-2)
- [네트워크 / Bandwidth](studio.html#lab-3)
- [동시성 / Little’s Law](studio.html#lab-4)
- [CPU 포화 / Saturation](studio.html#lab-5)
- [파드와 영역 / Zone failure](studio.html#lab-6)
- [캐시 장애 / Cache](studio.html#lab-7)
- [대기열 / Queue](studio.html#lab-8)
- [저장 용량 / Storage](studio.html#lab-9)
- [다중 영역 비용 / Cost](studio.html#lab-10)

## 영어 면접 / Mock interviews

요구사항 5분, 계산 5분, 구조 10분, 상세 15분, 장애 10분, 대안 5분으로 연습하세요. 답변 후 다섯 항목을 직접 평가합니다.

Spend 50 minutes on scope, sizing, architecture, a deep dive, failure and trade-offs. Write your answer and check all five criteria.

- [신간 행사 / Launch traffic](studio.html#mock-1)
- [영역 장애 / Zone loss](studio.html#mock-2)
- [캐시 장애 / Cache outage](studio.html#mock-3)
- [주문 적체 / Order backlog](studio.html#mock-4)
- [로그 보존 / Retention](studio.html#mock-5)

## 기존 면접 20문제에 적용하기 / Apply the lessons

- [02. 개발자 500명의 빌드 대기열](../posts/02-runners.md) · [관련 강의 / Lesson](17.md)
- [03. 클러스터 100곳의 공통 변경](../posts/03-clusters.md) · [관련 강의 / Lesson](12.md)
- [04. 하루 10TB의 로그 수집](../posts/04-logs.md) · [관련 강의 / Lesson](15.md)
- [05. 여러 AWS 계정의 통합 로그인](../posts/05-accounts.md) · [관련 강의 / Lesson](24.md)
- [06. 두 리전의 주문 접수](../posts/06-regions.md) · [관련 강의 / Lesson](30.md)
- [07. 전사 비밀값 교체](../posts/07-secrets.md) · [관련 강의 / Lesson](22.md)
- [08. 개발자 셀프서비스 포털](../posts/08-portal.md) · [관련 강의 / Lesson](10.md)
- [09. 기능 플래그 배포](../posts/09-flags.md) · [관련 강의 / Lesson](23.md)
- [10. 공용 LLM 게이트웨이](../posts/10-gateway.md) · [관련 강의 / Lesson](13.md)
- [11. GPU 클러스터 할당](../posts/11-gpus.md) · [관련 강의 / Lesson](09.md)
- [12. 여러 팀이 함께 쓰는 오퍼레이터](../posts/12-operator.md) · [관련 강의 / Lesson](29.md)
- [13. 야간 장애 알림 라우팅](../posts/13-alerts.md) · [관련 강의 / Lesson](22.md)
- [14. 공유 클러스터의 자원 격리](../posts/14-tenants.md) · [관련 강의 / Lesson](24.md)
- [15. 복구 훈련 자동화](../posts/15-restore.md) · [관련 강의 / Lesson](30.md)
- [16. 빌드 캐시 설계](../posts/16-buildcache.md) · [관련 강의 / Lesson](19.md)
- [17. 분산 추적 수집망](../posts/17-traces.md) · [관련 강의 / Lesson](08.md)
- [18. 여러 팀의 MCP 도구 등록소](../posts/18-mcp.md) · [관련 강의 / Lesson](21.md)
- [19. 비용을 팀별로 정산하는 원장](../posts/19-cost.md) · [관련 강의 / Lesson](27.md)
- [20. PR마다 만드는 개발 환경](../posts/20-preview.md) · [관련 강의 / Lesson](10.md)
- [21. 여러 리전의 API 사용량 제한](../posts/21-edge.md) · [관련 강의 / Lesson](21.md)
