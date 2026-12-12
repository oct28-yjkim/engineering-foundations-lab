# POSIX·Linux 용어 사전

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 시스템 호출 | system call | 사용자 프로그램이 커널에 작업을 요청하는 진입점 | [00](lessons/00-interfaces.md) |
| 표준 입출력 | standard streams | 입력 0, 출력 1, 오류 출력 2로 이어진 기본 통로 | [01](lessons/01-shell-permissions.md) |
| 파일 디스크립터 | file descriptor | 프로세스가 열어 둔 파일·파이프·소켓을 가리키는 작은 정수 | [02](lessons/02-file-descriptors.md) |
| 열린 파일 기술 | open file description | 파일 위치와 상태 플래그를 저장하며 여러 FD가 공유할 수 있는 커널 객체 | [02](lessons/02-file-descriptors.md) |
| 아이노드 | inode | 파일시스템 안에서 파일 객체를 식별하는 번호를 가진 메타데이터 | [02](lessons/02-file-descriptors.md) |
| 파이프 | pipe | 한 프로세스의 쓰기 끝과 다른 프로세스의 읽기 끝을 연결하는 바이트 통로 | [03](lessons/03-processes.md) |
| 시그널 | signal | 프로세스에 종료 요청 등의 사건을 전달하는 운영체제 알림 | [03](lessons/03-processes.md) |
| 상주 집합 크기 | resident set size, RSS | 현재 물리 메모리에 올라온 프로세스 페이지의 크기 | [04](lessons/04-memory-resources.md) |
| 페이지 폴트 | page fault | 현재 주소 변환 상태로는 접근을 마칠 수 없어 커널이 처리해야 하는 사건 | [04](lessons/04-memory-resources.md) |
| 제어 그룹 | control group, cgroup | 프로세스 묶음의 자원을 계측하거나 제한하는 Linux 계층 | [04](lessons/04-memory-resources.md) |
| 리스닝 소켓 | listening socket | 주소와 포트에서 새 연결을 기다리는 소켓 | [05](lessons/05-sockets.md) |
| 유닛 | unit | systemd가 수명을 관리하는 서비스·마운트 등의 단위 | [06](lessons/06-systemd.md) |
| 저널 | journal | 시간·유닛 등의 조건으로 조회할 수 있는 systemd 로그 | [06](lessons/06-systemd.md) |
