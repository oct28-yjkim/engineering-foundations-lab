# AWS 운영 심화 용어 사전

[과정 안내](README.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 캐시 | cache | 최근 조회한 값을 키로 찾아 다시 쓰는 저장소입니다. | [23](lessons/23-cache.md) |
| 적중과 미적중 | hit / miss | 앱이 처음 캐시를 확인한 순간에 구분합니다. | [23](lessons/23-cache.md) |
| 요청 병합 | request coalescing | 같은 키를 조회 중이면 진행 중인 작업의 결과를 기다립니다. | [23](lessons/23-cache.md) |
| 캐시 스탬피드 | cache stampede | 인기 키가 비거나 만료된 순간 여러 요청이 원본에 몰리는 현상입니다. | [23](lessons/23-cache.md) |
| 워커 | worker | 대기 중인 주문을 가져와 처리하는 프로그램입니다. | [24](lessons/24-backlog.md) |
| 적체량 | backlog | 이 모형에서 아직 처리를 마치지 못한 주문 수입니다. | [24](lessons/24-backlog.md) |
| 순감소량 | net drain rate | 밀린 주문이 있는 동안 초당 완료 수에서 유입 수를 뺀 값입니다. | [24](lessons/24-backlog.md) |
| 역압 | backpressure | 처리 한계에 맞춰 앞단의 유입을 늦추는 방식입니다. | [24](lessons/24-backlog.md) |
| 객체 키 | object key | 버킷 안에서 객체를 찾는 문자열입니다. | [25](lessons/25-s3-versions.md) |
| 버전 ID | version ID | 버전 관리가 켜진 버킷에서 특정 객체 버전을 가리킵니다. | [25](lessons/25-s3-versions.md) |
| 재처리 | reprocessing | 같은 입력을 다시 실행합니다. 결과를 구분할 기준이 필요합니다. | [25](lessons/25-s3-versions.md) |
| 트랜잭션 | transaction | 여러 변경을 한꺼번에 반영하거나 모두 취소합니다. | [26](lessons/26-outbox.md) |
| 아웃박스 | transactional outbox | 업무 데이터를 바꿀 때 발행할 이벤트도 같은 트랜잭션에 기록하는 표입니다. | [26](lessons/26-outbox.md) |
| 릴레이 | relay | 미발송 행을 읽어 외부에 보내고 전송 상태를 갱신합니다. | [26](lessons/26-outbox.md) |
| 멱등성 | idempotency | 같은 이벤트를 다시 처리해도 업무 결과가 더 늘지 않는 성질입니다. | [26](lessons/26-outbox.md) |
| 이벤트 ID | event ID | 여러 기록에서 같은 업무 사건을 구분하는 값입니다. | [27](lessons/27-async-traces.md) |
| 트레이스 | trace | 여러 작업의 연결 관계와 소요 시간을 보여 줍니다. | [27](lessons/27-async-traces.md) |
| 스팬 | span | 시작과 끝을 기록하는 작업 단위입니다. | [27](lessons/27-async-traces.md) |
| 스팬 링크 | span link | 관련 스팬의 컨텍스트를 참조해 연결을 남깁니다. | [27](lessons/27-async-traces.md) |
| 테넌트 | tenant | 자원을 함께 쓰지만 작업을 따로 구별하는 고객 단위입니다. | [28](lessons/28-fair-queues.md) |
| 선입선출 | first in, first out | 먼저 넣은 작업을 먼저 꺼내는 비교 기준입니다. | [28](lessons/28-fair-queues.md) |
| 라운드 로빈 | round robin | 남은 작업이 있는 가게를 번갈아 선택합니다. | [28](lessons/28-fair-queues.md) |
| p95 | 95th percentile | 작은 값부터 정렬하고 개수의 95%를 올림한 순번에서 값을 읽습니다. | [28](lessons/28-fair-queues.md) |
| 조건부 쓰기 | conditional write | 조건을 충족한 시점에만 데이터를 갱신합니다. | [29](lessons/29-stock.md) |
| 보상 작업 | compensation | 이미 확정한 작업의 효과를 되돌리는 별도 작업입니다. | [30](lessons/30-saga.md) |
| 계약 테스트 | contract test | 이벤트를 받은 프로그램이 약속한 결과를 내는지 확인합니다. | [31](lessons/31-contract.md) |
| 합성 | synthesis | 인프라 코드를 배포 템플릿으로 변환합니다. | [32](lessons/32-cdk.md) |
