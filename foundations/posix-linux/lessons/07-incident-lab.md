# 07. 종합 장애 실습 — 설정 누락과 읽기 실패 구분하기

[← 06 systemd](06-systemd.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [사건 기록 양식](../../templates/incident-report.md)

설정 파일이 없어도, 파일은 있지만 읽을 권한이 없어도 서비스 시작에 실패합니다. 오류 기록으로 두 경우를 구분하고 원인을 하나씩 고친 뒤 같은 요청에 정상 응답이 오는지 확인합니다.

[errno(3)](https://man7.org/linux/man-pages/man3/errno.3.html) · [open(2)](https://man7.org/linux/man-pages/man2/open.2.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 기준선 | 정상 시점의 사진 | 문제가 생겼을 때 비교할 수 있도록 미리 기록한 정상 입력과 응답, 포트 상태 |
| 경쟁 가설 | 다른 용의자 | 같은 증상을 설명할 수 있는 여러 원인 후보 |
| `ENOENT` | 주소에 물건이 없음 | 경로 구성 요소 또는 대상이 없음 |
| `EACCES` | 접근 자격이 부족 | 자격 증명과 파일·디렉터리 권한으로 접근이 거부됨 |

## 2. 구조

**그림 7-1. 물리 구조: VM과 임시 실습 파일**

```mermaid
flowchart LR
    VM["Ubuntu VM"] --> Work["개별 /tmp 디렉터리"]
    VM --> Loop["loopback 검사"]
```

**그림 7-2. 논리 구조: 시작 전 설정 검사와 소켓 생성**

```mermaid
flowchart LR
    Proc["실행 사용자와 서비스"] --> Config["설정 파일 open"]
    Config -->|성공| Listen["리스너와 HTTP"]
    Config -->|실패| Log["오류 로그와 종료"]
```

## 3. 동작 흐름

**그림 7-3. 동작 흐름: 기준선, 사건, 단일 조치**

```mermaid
sequenceDiagram
    participant T as 실습 터미널
    participant A as 서비스
    T->>A: 유효한 설정으로 시작
    A-->>T: 정상 HTTP 본문
    T->>A: 조건 하나를 바꾸어 시작
    A-->>T: 설정 오류 로그, 프로세스 종료
    T->>A: 해당 조건만 고친 뒤 새로 시작
    A-->>T: 같은 HTTP 본문
```

## 4. 기능 한눈에

| 후보 원인 | 첫 증거 | 다음 검산 |
| --- | --- | --- |
| 설정이 없어 시작 실패 | 설정 로그의 `ENOENT` | `stat`과 상위 경로 |
| 설정은 있으나 읽기 실패 | 설정 로그의 `EACCES` | 실행 UID, `namei -l`, 파일 모드 |
| 포트·경로 오류 | 리스너 또는 HTTP 응답 | `ss`로 주소 확인, 지정된 URL과 응답 상태 비교 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　장애가 나타나기 전의 정상 요청 → 원인을 구분하는 증거와 복구 후 같은 요청의 결과

1. **Skydive에 요청** “이 실습에서 ‘장애가 나타나기 전의 정상 요청’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요.
3. **결과 확인** **원인을 구분하는 증거와 복구 후 같은 요청의 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 두 사건에서 동일하게 실패한 작업은 무엇인가?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../preparation.md#skydive)

</details>

블록을 한 번 실행해 전체 순서를 확인합니다. 포트는 재시작마다 바뀔 수 있으므로 기다리는 대상은 준비 파일에 적힌 현재 포트입니다. 사건별 로그와 경로 증거는 터미널에 남고, 임시 파일은 종료 시 정리합니다.

```bash
(
    set -euo pipefail
    source foundations/posix-linux/labs/env.sh
    lab_up
    work=$(mktemp -d)
    trap 'posix_http_stop; rm -f -- "$work/config" "$work/config.saved" "$work/http.ready" "$work/http.tmp" "$work/http.log" "$work/body" "$work/expected"; rmdir -- "$work"' EXIT
    printf 'linux-lab-ok\n' > "$work/expected"
    cp -- "$work/expected" "$work/config"

    check_recovery() {
        local label=$1 code
        posix_http_start "$work"
        code=$(curl -q --noproxy '*' -fsS --max-time 3 \
            -o "$work/body" -w '%{http_code}' "http://127.0.0.1:$POSIX_HTTP_PORT/health")
        test "$code" = 200
        cmp "$work/expected" "$work/body"
        printf '%s=%s\n' "$label" "$(cat "$work/body")"
        posix_http_stop
    }

    check_failed_start() {
        local errno=$1
        if posix_http_start "$work"; then
            printf 'FAIL: 설정 오류가 발생해야 합니다.\n' >&2
            return 1
        fi
        test ! -e "$work/http.ready"
        grep -F "config: [Errno $errno]" "$work/http.log"
    }

    check_recovery baseline

    mv -- "$work/config" "$work/config.saved"
    test ! -e "$work/config"
    check_failed_start 2
    mv -- "$work/config.saved" "$work/config"
    check_recovery recovered-missing-config

    chmod 000 "$work/config"
    test -f "$work/config"
    stat -c 'config-mode=%a owner=%u' "$work/config"
    id -u
    check_failed_start 13
    chmod 600 "$work/config"
    check_recovery recovered-config-permission
)
```

예상 출력

<!-- lab: expect -->
```text
baseline=linux-lab-ok
config: [Errno 2]
recovered-missing-config=linux-lab-ok
config-mode=0
config: [Errno 13]
recovered-config-permission=linux-lab-ok
```

보고서에서는 처음에 `설정 누락`, `설정 권한`, `포트 불일치` 중 두 가지 이상을 경쟁 가설로 적습니다. 사건마다 준비 파일과 설정 로그를 보고 어떤 가설이 남는지 설명합니다. 복구 판정에 정상 본문 대조를 포함합니다. 같은 사건을 [06 유닛](06-systemd.md)으로 확장했다면 journal에서 재시작 전후의 로그와 `MainPID`도 기록합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 두 사건에서 같은 HTTP 증상이 가능 | 설정을 읽기 전에 응답할 소켓이 없음 | 시작 로그와 파일 상태로 분기 |
| 일반 사용자 권한이 핵심 | 특권 실행 시 모드 비트와 관찰 결과가 달라짐 | UID를 기록하고 Linux의 `/tmp`에서 실행 |
| errno는 원인 범위를 알려 줌 | 누락이나 접근 실패 경로는 여러 구성 요소의 결과 | 전체 경로와 실제 실행 사용자를 확인 |

## 7. 문제 해결

| 증상 | 결정적 관측 | 복구 확인 |
| --- | --- | --- |
| 설정 파일을 찾을 수 없음 | 파일이 없고 `Errno 2` 노출 | 파일을 원래 이름에 복원 후 본문 대조 |
| 설정 파일을 읽을 수 없음 | 파일 존재, 모드 `000`, `Errno 13` | 소유자 읽기 권한 복원 후 본문 대조 |
| 서비스가 시작되지만 다른 본문 반환 | 정상 시작과 다른 데이터가 동시에 관측됨 | 독립 기준 파일과 `cmp` 검사 |

## 확인 문제

1. 두 사건에서 동일하게 실패한 작업은 무엇인가?
2. 경로 누락과 권한 실패를 어떤 관측 조합으로 구분하는가?
3. 재시작 명령이 성공한 것 외에 무엇을 확인해야 수료 기준을 충족하는가?

<details>
<summary>해설</summary>

1. 서비스가 시작 시 설정 파일을 여는 작업이다.
2. 같은 실행 사용자에서 파일 존재·모드와 `ENOENT`·`EACCES`를 함께 확인한다.
3. 같은 요청이 정상 상태를 반환하고 응답 본문이 독립 기준과 일치해야 한다. 사건마다 실패 전후 증거와 조치를 기록한다.

</details>
