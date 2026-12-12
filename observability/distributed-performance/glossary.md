# 분산 시스템 성능 분석 용어 사전

[분산 시스템 성능 분석](README.md) · [첫 주문](lessons/00-orders.md) · [Linux 용어 사전](../linux-monitoring/glossary.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 종단 간 지연 | end-to-end latency | 정한 시작점에서 최종 응답까지 흐른 시간 | [00](lessons/00-orders.md) |
| 병렬 호출 | parallel calls | 앞 호출의 완료를 기다리지 않고 다른 작업을 시작하는 방식 | [00](lessons/00-orders.md) |
| 합류 | join | 필요한 결과가 갖춰져야 다음 작업을 시작하는 지점 | [00](lessons/00-orders.md) |
| 서비스 수준 지표(SLI) | service level indicator | 사용자가 경험한 품질을 수치로 나타낸 것 | [01](lessons/01-slo.md) |
| 서비스 수준 목표(SLO) | service level objective | 특정 기간에 지표가 만족해야 할 기준 | [01](lessons/01-slo.md) |
| 오류 예산 | error budget | 목표가 허용하는 나쁜 요청의 양 | [01](lessons/01-slo.md) |
| RED | rate, errors, duration | 서비스별 요청률·오류·소요 시간 분포 | [02](lessons/02-red-use.md) |
| USE | utilization, saturation, errors | 자원별 사용률·포화·오류를 확인하는 방법 | [02](lessons/02-red-use.md) |
| 포화 | saturation | 자원이 바로 처리하지 못한 일의 정도 | [02](lessons/02-red-use.md) |
| 백분위 | percentile | 정렬된 분포에서 정한 비율에 해당하는 경곗값 | [03](lessons/03-histograms.md) |
| 히스토그램 | histogram | 구간별 관측 수로 나타낸 분포 | [03](lessons/03-histograms.md) |
| 누적 버킷 | cumulative bucket | 해당 상한 이하의 모든 관측을 포함하는 계수기 | [03](lessons/03-histograms.md) |
| 트레이스 | trace | 인과관계로 연결된 작업 기록의 모음 | [04](lessons/04-context.md) |
| 스팬 | span | 시작·종료 시각과 속성 등을 가진 작업 단위 | [04](lessons/04-context.md) |
| 문맥 전파 | context propagation | 통신 또는 작업 경계를 넘어 현재 추적 정보를 전달하는 과정 | [04](lessons/04-context.md) |
| 메트릭 | metric | 시간에 따라 수집한 수치 | [05](lessons/05-traces.md) |
| 구조화 로그 | structured log | 이름이 있는 필드로 기록한 사건 | [05](lessons/05-traces.md) |
| 연결 풀 | connection pool | 여러 요청이 재사용하는 DB 연결의 집합 | [05](lessons/05-traces.md) |
| 임계 경로 | critical path | 전체 완료 시각을 결정하는 의존 작업의 경로 | [06](lessons/06-critical-path.md) |
| 여유 시간 | slack | 다른 조건이 같을 때 전체 일정을 늦추지 않고 지연될 수 있는 시간 | [06](lessons/06-critical-path.md) |
| 경과 시간 | wall time | 계산과 대기를 포함해 관측 경계에서 흐른 시간 | [06](lessons/06-critical-path.md) |
| 팬아웃 | fan-out | 한 요청이 여러 하위 호출로 나뉘는 구조 | [07](lessons/07-tail.md) |
| 꼬리 지연 | tail latency | 지연 분포에서 큰 값에 해당하는 부분 | [07](lessons/07-tail.md) |
| 독립성 | independence | 한 사건의 발생이 다른 사건의 확률을 바꾸지 않는 조건 | [07](lessons/07-tail.md) |
| 로드 밸런서 | load balancer | 여러 처리 대상 중 요청을 보낼 곳을 정하는 구성 요소 | [08](lessons/08-balancing.md) |
| 라운드 로빈 | round robin | 대상을 순환해 배정하는 방식 | [08](lessons/08-balancing.md) |
| 가중치 | weight | 대상 사이의 상대적인 배정 비중 | [08](lessons/08-balancing.md) |
| 연결 획득 대기 | connection acquisition time | 애플리케이션이 사용할 DB 연결을 얻는 데 걸린 시간 | [09](lessons/09-database.md) |
| WAL 위치 | write-ahead log position | PostgreSQL 변경 로그의 특정 위치를 나타내는 LSN | [09](lessons/09-database.md) |
| 재생 위치 | replay position | 대기 서버가 실제로 적용한 로그 위치 | [09](lessons/09-database.md) |
| 오프셋 | offset | 파티션 내부에서 레코드의 위치를 가리키는 값 | [10](lessons/10-kafka.md) |
| 커밋 위치 | committed offset | 소비자 그룹이 저장한 다음 읽기 위치 | [10](lessons/10-kafka.md) |
| 소비 지연 | consumer lag | 이 예에서 로그 끝 위치와 커밋 위치의 차이 | [10](lessons/10-kafka.md) |
| 타임아웃 | timeout | 정해진 작업을 기다리다 중단하는 제한 | [11](lessons/11-retries.md) |
| 백오프 | backoff | 연속 실패 때 재시도 사이에 두는 대기 | [11](lessons/11-retries.md) |
| 멱등성 | idempotency | 동일 요청을 반복해도 의도한 효과가 한 번과 같은 성질 | [11](lessons/11-retries.md) |
| 역압 | backpressure | 수신 측 처리 여력에 따라 상위 작업의 유입 속도를 조절하는 방식 | [12](lessons/12-backpressure.md) |
| 부하 차단 | load shedding | 과부하 때 일부 작업을 일찍 거부해 나머지를 보호하는 방식 | [12](lessons/12-backpressure.md) |
| 도착률 | arrival rate | 단위 시간에 도착하는 새 작업 수 | [12](lessons/12-backpressure.md) |
| CPU 요청량 | CPU request | 스케줄러가 배치할 때 고려하는 CPU 양 | [13](lessons/13-kubernetes.md) |
| CPU 한도 | CPU limit | 주어진 기간에 사용할 수 있는 CPU 시간의 상한 | [13](lessons/13-kubernetes.md) |
| 스로틀링 | CPU throttling | 할당량 소진 등으로 실행이 제한되는 현상 | [13](lessons/13-kubernetes.md) |
| 스레드 ID | thread ID | 커널이 스레드를 구분하는 식별자 TID | [14](lessons/14-ebpf.md) |
| 실행 대기 | run queue latency | 실행 가능한 상태에서 실제 CPU를 받기까지의 시간 | [14](lessons/14-ebpf.md) |
| 오프 CPU 시간 | off-CPU time | 해당 스레드가 CPU에서 실행되지 않은 구간 | [14](lessons/14-ebpf.md) |
| 기준선 | baseline | 효과를 비교할 출발 조건의 측정값 | [15](lessons/15-incident.md) |
| 대조 실험 | controlled experiment | 다른 조건을 맞춘 상태에서 가설을 비교하는 방법 | [15](lessons/15-incident.md) |
| 원복 | rollback | 변경을 제거해 이전 조건으로 돌아가는 작업 | [15](lessons/15-incident.md) |
