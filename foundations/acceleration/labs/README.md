# 첫 비교 실습 — 같은 파일을 검사하는 두 방법

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 내가 줄인 계산 시간이 전체 작업 시간에서 차지하는 비중을 알아봅니다.

1. **Skydive에 요청** “이 과정에서 첫 실습의 준비물과 실행 위치를 화면에서 짚어 줘. 내가 확인하면 한 단계씩 진행해 줘.”
2. **직접 실습** 아래에서 실습 하나를 고르고 환경과 권한을 확인하세요. 첫 단계만 진행한 뒤 결과 한 줄을 남기세요.
3. **결과 확인** 같은 입력과 출력으로 계산 시간, I/O 대기, 전체 시간을 비교합니다. 제공된 장비 기록과 내 실측을 구분하세요. Skydive에 관찰값과 예측이 갈린 지점을 찾아 달라고 하세요.

[Skydive 사용법](../../preparation.md#skydive)

</details>

| 항목 | 안내 |
| --- | --- |
| 목적 | 같은 데이터를 검사할 때 CPU 명령 사용 전후의 결과와 비용을 대조합니다. |
| 관련 강의 | [10주 계산과 복사](../lessons/09-accelerators.md) · [12주 도입 결정](../lessons/11-cloud.md) |
| 구조 | [실습 환경](../environment.md)의 Linux 프로세스 한 개가 같은 CPU에서 메모리 16MiB를 읽습니다. |
| 제약 | 직접 비교에는 x86-64와 SSE4.2가 필요합니다. 저장된 자료는 Python 3만 있으면 읽을 수 있습니다. |

백업이 끝나면 파일에 오류가 없는지 검사합니다. 파일을 이미 메모리에 올려 두고 검사 방법만 바꾸면 디스크 속도가 끼어들 여지가 줄어듭니다. **두 방법이 같은 검사값을 돌려줬는지**부터 확인합니다.

## 1. 내 CPU에서 측정하기

[환경 준비](../environment.md)를 마친 뒤 저장소 루트에서 실행하세요. Bash에서 `mktemp`가 만든 빈 폴더 안에 새 결과를 남깁니다. 관리자 권한은 필요 없습니다.

```bash
out=$(mktemp -d)
python3 foundations/acceleration/labs/compare.py --save "$out/crc"
```

프로그램이 첫 번째 허용 CPU를 고르고, 같은 [C 소스](crc32c.c)에서 컴파일한 두 함수를 한 프로세스에서 실행합니다. 준비 시간과 메모리를 처음 채우는 시간은 제외합니다.

- `known_answers=ok`면 빈 입력, 0으로 채운 32바이트, 문자열 `123456789`의 정답을 통과했습니다.
- `pairs=6`과 `crc32c=f38c05f0 verified`가 보이면 두 경로의 12회 결과가 모두 일치합니다. `table`은 바이트별 표 조회, `sse42`는 CPU의 CRC32 명령을 사용한 구현입니다.
- `SKIP`이 나오면 가속 비교값이 없습니다. 바로 다음 절의 저장 자료로 진행하세요.

각 경로를 한 번씩 예열한 뒤 표 조회부터 시작하는 쌍과 CPU 명령부터 시작하는 쌍을 번갈아 실행합니다. `wall_ms`는 경과 시간의 중앙값, `range`는 최솟값과 최댓값입니다. `MiB/s`는 초당 처리량, `cpu_s/GiB`는 1GiB당 프로세스 CPU 시간입니다.

## 2. 측정 원자료에서 다시 계산하기

자신의 자료는 `"$out/crc/runs.csv"`로 바꾸세요. 예시 자료를 분석하는 명령은 새 성능 측정을 하지 않습니다.

```bash
python3 foundations/acceleration/labs/compare.py --replay foundations/acceleration/labs/evidence/crc/runs.csv
```

[원자료](evidence/crc/runs.csv)의 첫 두 줄에서 `bytes`와 `crc32c`를 비교하고 `wall_ns`를 100만으로 나눠 밀리초를 구하세요. 첫 쌍에서 구한 값이 여섯 쌍의 중앙값과 얼마나 다른지 [검증 기록](validation.md)에서 대조합니다. [분석 코드](compare.py)는 측정이 빠졌거나 순서·바이트·검사값이 바뀌면 집계를 거부합니다.

## 3. 백업 전체에서 차이가 날까

이번에는 [8주 파일 읽기](../lessons/07-io.md)에서 같은 파일의 읽기 경로를 바꿉니다. 전용 NIC가 있으면 [5주 송신 비교](../lessons/04-nic.md)도 수행합니다. 각 실험의 분모는 각각 검사한 바이트, 디스크 요청, 수신 완료 바이트입니다. 세 처리량을 더하거나 곱해 백업 시간을 예측할 수 없습니다. 마지막에는 [도입 판단서](../assessment.md)로 결론을 정리합니다.

## 자동 검증 범위

```bash
source foundations/acceleration/labs/env.sh
lab_up && lab_check && lab_down
```

공통 러너를 설치한 환경에서는 다음 순서로 실행합니다. 목록에서 수동 표시를 먼저 확인합니다. 전체 모드도 VM을 생성하거나 장치 설정을 변경하거나 외부 트래픽을 발생시키지 않습니다.

```bash
python3 scripts/lab_run.py foundations/acceleration --list
python3 scripts/lab_run.py foundations/acceleration --mode smoke
python3 scripts/lab_run.py foundations/acceleration --mode unit
python3 scripts/lab_run.py foundations/acceleration
```

자동 검증용 바이너리는 프로세스 종료 때 정리됩니다. `--save`로 지정한 원자료는 보관되며 같은 폴더에는 덮어쓰지 않습니다. 수동으로 시작한 VM, 서버, 장치 설정은 해당 강의의 복구 절차를 따릅니다.
