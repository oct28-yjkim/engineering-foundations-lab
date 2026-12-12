# NUMA LAB 검증 기록

2026-12-12에 Ubuntu 24.04.2 LTS WSL2에서 실행했습니다. Linux 커널은 `5.15.167.4-microsoft-standard-WSL2`입니다.

| 경로 | 확인 결과 |
| --- | --- |
| 공통 러너 | smoke와 자동 강의 블록 3개 통과 |
| CPU 고정 | 논리 CPU 12개가 보였고, CPU 0으로 실행한 프로세스의 `Cpus_allowed_list`가 `0`으로 표시됨 |
| C 예제 | 8 MiB와 64 MiB의 첫 쓰기·4회 순차 읽기·체크섬 검산 성공. 범위를 초과한 257 MiB 입력 거부 |
| OS·하드웨어 상태 확인 | Ubuntu WSL2에서 CPU·HugeTLB 상태와 PCI 장치의 드라이버를 조회. 가상 PCI 장치의 MSI IRQ에서 요청 CPU 범위 `0-11`과 실효 CPU `1` 또는 `2`를 구분해 출력. 잘못된 PCI 주소 입력을 거부함 |
| 두 노드의 페이지 위치와 대역폭 | 검증 대기. WSL2의 `NODE`는 `-`, `numa_maps`는 노출되지 않음 |
| OS 빌드·하드웨어 제어 확장 | 새 ISO를 사용한 Autoinstall, 커널 패키지 빌드, 노드별 HugeTLB 예약, SR-IOV VF 생성·DPDK 바인딩 실측 대기 |
| 서비스 경로 | cgroup v2가 설정된 다중 노드 Ubuntu Server에서 실행 대기 |
| Kubernetes | 공식 문서 기반 배치 판단 연습. 실제 파드 배치·패킷 성능을 측정하는 과정은 별도 장비에서 수행 |
