# POSIX·Linux LAB 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../preparation.md#skydive)

</details>

2026-12-12에 Ubuntu 24.04.2 LTS WSL2에서 실행했습니다. 커널은 `5.15.167.4-microsoft-standard-WSL2`, glibc 패키지는 `2.39-0ubuntu8.12`, C 컴파일러는 GCC 13 계열입니다.

| 실행 경로 | 실제 확인 |
| --- | --- |
| 공통 러너 `--mode smoke` | `lab_up`, C 예제 빌드·출력 검산, `lab_down` 통과 |
| 00~05의 자동 블록 | 배포판과 커널 조회, 일반 사용자 경로 권한 복구, 열린 FD 읽기, SIGTERM·TID, RSS 관측, HTTP 200·404와 종료 후 연결 실패 확인 |
| 02의 선택 `strace` | strace 6.8에서 `openat`·`dup`과 `ab` 뒤 `cd` 출력 확인 |
| 07 종합 장애 | `Errno 2`·`Errno 13`을 각각 재현. 두 사건 모두 복구 후 HTTP 200과 `linux-lab-ok` 본문을 확인 |
| Ubuntu Server VM | 00의 게스트 부팅·UEFI 관측과 06의 사용자 systemd 유닛·journal·cgroup v2 실행 대기. 검증에 사용한 WSL2는 하이브리드 cgroup 마운트 사용 |
