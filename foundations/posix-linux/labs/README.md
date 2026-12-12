# POSIX·Linux LAB 실행

| 항목 | 내용 |
| --- | --- |
| 목적 | Linux에서 파일·프로세스·메모리·소켓을 관측하고 로컬 서비스 오류를 진단합니다. |
| 관련 강의 | [주차별 실습](../README.md#시작하기) |
| 구조 | [단일 Ubuntu VM](../environment.md), 일반 사용자 프로세스와 루프백 HTTP |
| 제약 | 메모리 실습은 16 MiB 매핑, HTTP는 임시 포트, systemd 실습은 VM 사용자 세션에서 진행합니다. |

저장소 루트에서 기본 환경과 C 예제를 확인합니다.

```bash
source foundations/posix-linux/labs/env.sh
lab_up && lab_check && lab_down
```

공통 러너를 쓰려면 `requirements-lab.txt`의 Python 의존성을 설치한 뒤 실행합니다.

```bash
python3 scripts/lab_run.py foundations/posix-linux --list
python3 scripts/lab_run.py foundations/posix-linux --mode smoke
python3 scripts/lab_run.py foundations/posix-linux
```

명령 블록 앞의 표시로 자동 실행과 수동 관측 단계를 구분합니다. 학습 기록에는 VM/WSL2 여부, 커널·패키지 버전, 예측, 실제 결과, 정리 여부를 적습니다. [검증 기록](validation.md) · [LAB 표준](../../lab-standard.md)
