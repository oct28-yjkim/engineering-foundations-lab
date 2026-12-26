# 06. systemd와 서비스 운영 — 프로세스에서 유닛으로

[← 05 소켓](05-sockets.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [07 장애 실습 →](07-incident-lab.md)

HTTP 서버를 재시작한 뒤 같은 주소로 요청을 보내면 어느 프로세스가 답할까요? 사용자 계정에서 systemd로 서버를 관리하고 재시작 전후의 프로세스 번호와 포트, 로그를 대조합니다.

[systemd-run](https://www.freedesktop.org/software/systemd/man/latest/systemd-run.html) · [systemd.resource-control](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 서비스 유닛 | 작업 관리 항목 | systemd가 어떤 프로그램을 어떻게 시작하고 멈출지 정한 관리 단위 |
| 사용자 관리자 | 로그인 사용자의 작업 관리자 | 사용자 계정별로 서비스를 관리하는 systemd 프로세스 |
| 저널 | 실행 이력 | 시각이나 서비스 이름으로 검색할 수 있는 시스템과 프로그램의 실행 기록 |
| `MemoryMax` | 메모리 사용 한도 | 유닛의 cgroup에 적용하는 메모리 상한 |

## 2. 구조

**그림 6-1. 물리 구조: 한 대의 VM과 콘솔 세션**

```mermaid
flowchart LR
    VM["Ubuntu Server VM"] --> Session["일반 사용자 콘솔"]
    Session --> Probe["루프백 HTTP 검사"]
```

**그림 6-2. 논리 구조: 사용자 유닛의 상태·로그·제한**

```mermaid
flowchart LR
    Manager["systemd 사용자 관리자"] --> Unit["임시 서비스 유닛"]
    Unit --> App["Python 프로세스"]
    Unit --> Group["cgroup v2"]
    App --> Journal["journal"]
    App --> HTTP["127.0.0.1 리스너"]
```

## 3. 동작 흐름

**그림 6-3. 동작 흐름: 유닛 시작에서 응답 확인까지**

```mermaid
sequenceDiagram
    participant T as 터미널
    participant M as systemd 사용자 관리자
    participant A as 앱
    T->>M: 임시 유닛 시작 요청
    M->>A: 제한을 적용하고 실행
    A->>A: 설정 읽기, bind, 준비 파일 기록
    T->>A: 루프백 HTTP 검사
    T->>M: 유닛 상태와 journal 조회
```

`active` 상태와 실제 HTTP 준비는 별개로 관찰합니다. 이 프로세스는 리스너를 준비한 뒤 임시 포트를 파일에 기록합니다.

## 4. 기능 한눈에

| 작업 | 명령 | 확인할 값 |
| --- | --- | --- |
| 관리자의 서비스 상태 확인 | `systemctl --user show` | `MainPID`, `ControlGroup`, 상태 |
| 최근 단서 찾기 | `journalctl --user -u` | 설정 읽기 오류, 시작·종료 로그 |
| 패키지 정보 확인 | `dpkg-query -W systemd`, `apt-cache policy systemd` | 설치 버전, 후보 버전 |
| 자원 상한 확인 | `cat .../memory.max .../pids.max` | 바이트, 태스크 수 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　서비스의 시작 조건과 종료 원인 → 서비스 상태와 로그의 마지막 사건

1. **Skydive에 요청** “이 실습에서 ‘서비스의 시작 조건과 종료 원인’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 절차에서 필요한 도구와 터미널을 확인하세요. 전용 실습 환경에서 한 단계씩 직접 수행하고 단계별 상태를 적으세요.
3. **결과 확인** **서비스 상태와 로그의 마지막 사건**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 유닛의 active와 애플리케이션의 준비 완료는 각각 무엇을 확인하는가?

실행기 계획 · 기본 제외 2 · [Skydive 사용법](../../preparation.md#skydive)

</details>

Ubuntu Server VM의 일반 사용자 콘솔에서 실행합니다. 두 준비 명령에서 사용자 관리자와 `cgroup2`가 보이는지 확인하세요. 서비스는 최대 120초 후 종료됩니다. 블록은 종료 시 임시 유닛을 멈추고 파일을 정리합니다.

<!-- lab: skip reason="VM 일반 사용자 로그인 세션과 cgroup v2 위임 확인" -->
```bash
systemctl --user list-units --no-pager
findmnt -n -o FSTYPE /sys/fs/cgroup
```

<!-- lab: skip reason="Ubuntu Server VM에서 사용자 systemd 유닛·journal·cgroup 수동 검사" -->
```bash
(
    set -euo pipefail
    source foundations/posix-linux/labs/env.sh
    test "$(findmnt -n -o FSTYPE /sys/fs/cgroup)" = cgroup2
    work=$(mktemp -d)
    unit="efl-linux-$(basename "$work")"
    trap 'systemctl --user stop "$unit.service" 2>/dev/null || true; rm -f -- "$work/config" "$work/http.ready" "$work/http.tmp" "$work/body"; rmdir -- "$work"' EXIT
    printf 'linux-lab-service\n' > "$work/config"

    check_http() {
        local attempt port code
        for ((attempt = 0; attempt < 50; attempt++)); do
            if [[ -s "$work/http.ready" ]]; then
                read -r port < "$work/http.ready"
                code=$(curl -q --noproxy '*' -fsS --max-time 3 -o "$work/body" \
                    -w '%{http_code}' "http://127.0.0.1:$port/health")
                test "$code" = 200
                cmp "$work/config" "$work/body"
                return
            fi
            sleep 0.1
        done
        journalctl --user -u "$unit.service" -n 15 --no-pager
        return 1
    }

    systemd-run --user --unit="$unit" --collect \
        -p RuntimeMaxSec=120s -p MemoryMax=64M -p TasksMax=8 \
        /usr/bin/python3 "$POSIX_LAB_DIR/fixtures/http-demo.py" \
        --config "$work/config" --ready-file "$work/http.ready"
    check_http
    systemctl --user show "$unit.service" -p MainPID -p ActiveState -p ControlGroup
    group=$(systemctl --user show "$unit.service" -p ControlGroup --value)
    test -n "$group"
    for field in memory.current memory.max memory.events pids.max; do
        printf '%s\n' "$field"
        cat "/sys/fs/cgroup$group/$field"
    done
    test "$(cat "/sys/fs/cgroup$group/memory.max")" = 67108864
    test "$(cat "/sys/fs/cgroup$group/pids.max")" = 8

    rm -- "$work/http.ready"
    systemctl --user restart "$unit.service"
    check_http
    journalctl --user -u "$unit.service" -n 20 --no-pager
    printf 'http-after-restart=%s\n' "$(cat "$work/body")"
)
```

정상 기록에 두 번의 응답 본문, 유닛 상태, cgroup 경로와 상한을 적습니다. 자원 제한은 읽기로 검산합니다. 메모리 상한까지 밀어 올리는 부하는 이 단계에 필요하지 않습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 사용자 관리자는 로그인 세션을 요구 | 사용자 D-Bus와 런타임 디렉터리가 필요 | 일반 사용자로 VM 콘솔에 로그인 |
| 리소스 파일은 컨트롤러 위임에 따라 보임 | 부모 cgroup의 설정을 상속 | `cgroup.controllers`와 `ControlGroup`을 확인 |
| 임시 유닛은 재부팅 설치를 검증하지 않음 | 런타임에만 등록 | 재부팅 뒤 자동 시작은 별도 유닛 파일 과제로 다룸 |

## 7. 문제 해결

| 증상 | 확인 | 조치 |
| --- | --- | --- |
| 사용자 버스 접속 실패 | `systemctl --user`와 로그인 세션 | VM 사용자 콘솔에서 재시도 |
| 유닛은 active인데 HTTP 실패 | 준비 파일, 리스너, journal | 앱 시작·연결·응답 단계 중 실패 위치 좁히기 |
| `memory.max`가 없음 | 마운트 유형과 메모리 컨트롤러 | 기준 Ubuntu Server VM에서 해당 파일 확인 |

## 확인 문제

1. 유닛의 `active`와 애플리케이션의 준비 완료는 각각 무엇을 확인하는가?
2. `MemoryMax=64M`을 커널에서 어떤 값과 비교하는가?
3. 실행 중 설정 파일을 수정한 뒤 언제 새 메시지가 반영되는가?

<details>
<summary>해설</summary>

1. 관리자의 수명 상태와 앱의 정상 요청 처리 결과를 각각 확인한다.
2. 유닛 cgroup의 `memory.max`에 적힌 67,108,864바이트와 비교한다.
3. 이 예제는 시작 시 읽으므로 새 설정으로 다시 시작했을 때 반영된다.

</details>
