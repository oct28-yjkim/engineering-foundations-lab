# NUMA LAB 실행

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** CPU를 고정했을 때 메모리의 물리적 위치도 함께 고정되는지 알아봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 허용 CPU 목록과 메모리 노드별 페이지 수를 따로 읽습니다. 노드가 하나라면 원격 메모리 성능 비교는 보류합니다. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../preparation.md#skydive)

</details>

**Ubuntu부터 설치한다면** [설치 ISO로 부팅 가능한 디스크 만들기](../platform-build.md)를 먼저 진행합니다. 이미 Ubuntu가 있으면 아래 실습으로 바로 시작하세요.

| 항목 | 내용 |
| --- | --- |
| 목적 | CPU 친화도, 메모리 정책, 실제 위치, 측정 결과를 따로 관찰합니다. |
| 관련 강의 | [4주 과정](../README.md#4주-학습-순서) |
| 구조 | [Ubuntu 단일 실행 환경](../environment.md), 익명 매핑을 읽는 단일 프로세스 |
| 제약 | 예제는 최대 256 MiB와 데이터 읽기 4회로 제한됩니다. 노드 간 물리 성능 비교는 다중 NUMA 장비에서 합니다. |

저장소 루트의 Bash에서 실행합니다. [검증 기록](validation.md)에 환경별 실행 범위가 있습니다.

```bash
source foundations/numa/labs/env.sh
lab_up && lab_check && lab_down
```

OS와 하드웨어 기준선을 수집할 때는 `bash foundations/numa/labs/platform-check.sh`를 실행합니다. [OS 빌드와 하드웨어 제어](../platform-build.md)에서 기록표와 PCI 장치의 검증 절차를 확인하세요.

저장소의 `requirements-lab.txt` 의존성을 설치한 환경에서는 자동 블록을 공통 러너로 실행할 수 있습니다. 강의의 다중 노드·systemd 블록은 문서 조건에 맞는 환경에서 실행합니다.

```bash
python3 scripts/lab_run.py foundations/numa --list
python3 scripts/lab_run.py foundations/numa --mode smoke
python3 scripts/lab_run.py foundations/numa
```
