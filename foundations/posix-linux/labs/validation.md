# POSIX·Linux LAB 검증 기록

2026-12-12에 Ubuntu 24.04.2 LTS WSL2에서 실행했습니다. 커널은 `5.15.167.4-microsoft-standard-WSL2`, glibc 패키지는 `2.39-0ubuntu8.12`, C 컴파일러는 GCC 13 계열입니다.

| 실행 경로 | 실제 확인 |
| --- | --- |
| 공통 러너 `--mode smoke` | `lab_up`, C 예제 빌드·출력 검산, `lab_down` 통과 |
| 00~05의 자동 블록 | 배포판과 커널 조회, 일반 사용자 경로 권한 복구, 열린 FD 읽기, SIGTERM·TID, RSS 관측, HTTP 200·404와 종료 후 연결 실패 확인 |
| 02의 선택 `strace` | strace 6.8에서 `openat`·`dup`과 `ab` 뒤 `cd` 출력 확인 |
| 07 종합 장애 | `Errno 2`·`Errno 13`을 각각 재현. 두 사건 모두 복구 후 HTTP 200과 `linux-lab-ok` 본문을 확인 |
| Ubuntu Server VM | 00의 게스트 부팅·UEFI 관측과 06의 사용자 systemd 유닛·journal·cgroup v2 실행 대기. 검증에 사용한 WSL2는 하이브리드 cgroup 마운트 사용 |
