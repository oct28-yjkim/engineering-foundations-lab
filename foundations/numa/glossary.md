# NUMA 용어 사전

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 비균일 메모리 접근 | non-uniform memory access, NUMA | CPU와 메모리의 물리 배치에 따라 접근 비용이 달라지는 구조 | [00](lessons/00-topology.md) |
| NUMA 노드 | NUMA node | OS가 메모리 위치와 상대적인 접근 비용을 표현하기 위해 사용하는 단위 | [00](lessons/00-topology.md) |
| CPU 친화도 | CPU affinity | 스레드에 실행을 허용한 논리 CPU의 집합 | [00](lessons/00-topology.md) |
| 첫 접근 | first touch | 실제 첫 접근 시 페이지가 준비되는 동작. 실습은 익명 메모리에 처음 쓰는 시점을 관찰 | [01](lessons/01-memory-policy.md) |
| 메모리 정책 | memory policy | 페이지를 어느 메모리 노드에서 우선 또는 강제로 할당할지 정하는 규칙 | [01](lessons/01-memory-policy.md) |
| 로컬·원격 접근 | local and remote access | 실행 CPU의 노드와 페이지의 노드가 같은 접근과 다른 접근 | [02](lessons/02-measurement.md) |
| 실효 허용 범위 | effective CPU and memory masks | 상위 제약과 현재 시스템 상태를 반영한 실제 CPU·메모리 노드 허용 목록 | [03](lessons/03-service-placement.md) |
| 자동 NUMA 균형 | automatic NUMA balancing | 커널이 접근을 샘플링하고 작업이나 페이지의 위치를 조정하는 기능 | [03](lessons/03-service-placement.md) |
