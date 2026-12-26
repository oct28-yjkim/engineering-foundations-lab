# POSIX·Linux LAB 실행

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 배포판, 실행 중인 커널, 사용자 프로세스가 각각 무엇을 결정하는지 구분합니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** /etc/os-release와 uname -r에서 서로 다른 정보를 찾아보세요. 부팅·서비스 관리까지 확인하려면 전용 VM을 사용합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../preparation.md#skydive)

</details>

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
