# 03. 프로세스·파이프·시그널 — 실행과 종료를 연결하기

[← 02 파일과 FD](02-file-descriptors.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [04 메모리 →](04-memory-resources.md)

부모 프로세스가 자식에게 일을 맡겼습니다. 자식이 출력한 내용은 파이프로 읽고, 정상적으로 끝났는지는 종료 상태로 확인합니다. 시그널 실습에서는 직접 만든 프로세스만 대상으로 삼습니다.

[fork(2)](https://man7.org/linux/man-pages/man2/fork.2.html) · [pipe(7)](https://man7.org/linux/man-pages/man7/pipe.7.html) · [waitpid(2)](https://man7.org/linux/man-pages/man2/waitpid.2.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 프로세스 | 실행 중인 작업 | 실행 중인 프로그램의 메모리와 열린 파일 등을 운영체제가 관리하는 단위 |
| 스레드 | 작업 중인 사람 | 같은 프로세스 안에서 메모리를 공유하면서 각자 코드를 실행하는 단위 |
| `fork` | 실행 상태 복제 | 자식 프로세스를 만드는 함수. 부모 쪽에서는 자식의 PID를, 자식 쪽에서는 0을 돌려줍니다. |
| `exec` | 작업 프로그램 교체 | 기존 프로세스의 프로그램 이미지를 새 프로그램으로 바꿈 |
| 시그널 | 알림 | 프로세스에 전달되는 비동기 사건, `SIGTERM`은 종료 요청 |

## 2. 구조

**물리 구조: 해당 없음** — [같은 VM](00-interfaces.md)에서 두 프로세스의 관계와 FD만 봅니다.

**그림 3-1. 논리 구조: 자식의 표준 출력과 부모의 읽기**

```mermaid
flowchart LR
    Child["자식 · stdout"] --> Write["파이프 쓰기 끝"]
    Write --> Read["파이프 읽기 끝"]
    Read --> Parent["부모 · read"]
```

## 3. 동작 흐름

**그림 3-2. 동작 흐름: fork, exec, 파이프, waitpid**

```mermaid
sequenceDiagram
    participant P as 부모
    participant C as 자식
    P->>P: pipe로 읽기와 쓰기 FD 생성
    P->>C: fork
    C->>C: dup2로 stdout 연결 후 exec
    C-->>P: 파이프에 hello 쓰기
    P->>P: waitpid로 자식 상태 회수
```

파이프의 EOF는 쓰기 끝이 모두 닫혀야 관측됩니다. 부모에게 남은 쓰기 끝도 닫아야 하며, 파이프를 충분히 읽기 전에 큰 출력을 내는 자식을 기다리면 서로 막힐 수 있습니다.

## 4. 기능 한눈에

| 작업 | 인터페이스 | 관찰 |
| --- | --- | --- |
| 생성과 교체 | `fork`, `execlp` | PID, 부모 PID, 실행 명령 |
| 자식 출력 연결 | `pipe`, `dup2` | 읽은 바이트 |
| 상태 회수 | `waitpid` | 정상 종료 여부, 종료 코드 또는 종료 시그널 |
| 종료 요청 | `kill -s TERM`, `wait` | 요청한 PID와 셸 상태 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　파이프의 양 끝과 프로세스 종료 순서 → 읽기가 끝나는 시점과 종료 상태

1. **Skydive에 요청** “이 실습에서 ‘파이프의 양 끝과 프로세스 종료 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `pipe=hello status=0`인지 확인하세요. “**읽기가 끝나는 시점과 종료 상태**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** exec가 성공하면 PID와 프로그램 이미지는 각각 어떻게 되는가?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 2 · [Skydive 사용법](../../preparation.md#skydive)

</details>

```bash
(
    set -euo pipefail
    source foundations/posix-linux/labs/env.sh
    work=$(mktemp -d)
    trap 'rm -f -- "$work/process-demo"; rmdir -- "$work"' EXIT
    posix_build process-demo "$work/process-demo"
    result=$("$work/process-demo")
    test "$result" = 'pipe=hello status=0'
    printf '%s\n' "$result"
)
```

예상 출력

<!-- lab: expect match=exact -->
```text
pipe=hello status=0
```

같은 셸에서 시작한 작업을 종료한 뒤 `wait`가 돌려주는 상태를 기록합니다.

```bash
(
    set -e
    sleep 30 &
    worker=$!
    trap 'if [[ -n $worker ]]; then kill -s TERM "$worker" 2>/dev/null || true; wait "$worker" 2>/dev/null || true; fi' EXIT
    ps -p "$worker" -o pid,ppid,stat
    kill -s TERM "$worker"
    status=0
    wait "$worker" 2>/dev/null || status=$?
    worker=
    test "$status" -eq 143
    printf 'bash-wait-after-SIGTERM=%s\n' "$status"
)
```

스레드가 같은 PID에서 서로 다른 Linux TID를 받는지 확인합니다. 장벽을 한 번 통과한 뒤 작업 스레드는 두 번째 장벽에서 기다리므로, 그 사이에 메인 스레드가 두 TID를 관찰할 수 있습니다.

```bash
python3 - <<'PY'
import os
from pathlib import Path
from threading import Barrier, Thread, get_native_id

barrier = Barrier(2, timeout=3)

def worker():
    barrier.wait()
    barrier.wait()

thread = Thread(target=worker)
thread.start()
barrier.wait()
try:
    tasks = Path("/proc/self/task")
    assert thread.native_id != get_native_id()
    for tid in (get_native_id(), thread.native_id):
        assert (tasks / str(tid)).is_dir()
        print(f"pid={os.getpid()} tid={tid}")
    print("thread-group=shared-pid")
finally:
    barrier.wait()
    thread.join()
PY
```

Linux 스케줄러가 다루는 실행 단위를 확인하려면 `ps -L -p "$$" -o pid,tid,cls,ni,psr,stat,comm`으로 현재 셸의 정책, nice 값, CPU, 상태를 조사합니다. 한 번의 표는 순간 관측이며 전체 실행 시간이나 대기 시간의 분포를 나타내지 않습니다. [sched(7)](https://man7.org/linux/man-pages/man7/sched.7.html)

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| `143`은 이 환경에서 Bash가 보여 주는 값 | Bash가 종료 시그널 번호에 128을 더함 | C에서는 `WIFSIGNALED`와 `WTERMSIG`로 해석 |
| PID는 재사용될 수 있음 | 프로세스 종료 후 번호 회수 | 현재 셸에서 받은 `$!`의 자식만 제어 |
| 프로세스 관측은 순간 상태 | 짧은 작업은 `ps` 사이에 끝남 | 짧은 실행의 확인에는 `wait` 기록 사용 |

## 7. 문제 해결

| 증상 | 가설 | 확인 |
| --- | --- | --- |
| 자식 출력은 있었는데 부모가 계속 대기 | 파이프 쓰기 FD가 남아 있음 | 부모·자식이 닫는 FD를 코드에서 추적 |
| 종료 요청 뒤에도 프로세스가 남음 | 시그널 처리기 또는 잘못된 PID | 요청 대상과 시그널을 확인하고 상태 변화를 관찰 |

## 확인 문제

1. `exec`가 성공하면 PID와 프로그램 이미지는 각각 어떻게 되는가?
2. 파이프의 읽기 끝에서 EOF가 관찰되는 조건은 무엇인가?
3. 셸의 `143`을 애플리케이션의 `exit(143)`과 어떻게 구분할 수 있는가?

<details>
<summary>해설</summary>

1. PID는 유지되고 새 프로그램 이미지가 실행된다.
2. 대기 중인 바이트를 모두 읽고 모든 쓰기 끝이 닫혔을 때다.
3. C의 부모는 `waitpid` 상태에서 정상 종료와 시그널 종료를 구분한다.

</details>
