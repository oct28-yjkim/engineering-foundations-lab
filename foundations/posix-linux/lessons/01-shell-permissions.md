# 01. POSIX 셸과 권한 — 같은 입력을 확실하게 전달하기

[← 00 OS 계층](00-interfaces.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [02 파일과 FD →](02-file-descriptors.md)

경로에 공백이 들어가면 셸이 파일 이름 하나를 여러 인수로 나눌 수 있습니다. 경로를 따옴표로 감싸고도 파일이 열리지 않으면 오류 메시지와 상위 디렉터리의 접근 권한을 확인합니다.

[POSIX 셸 명세](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html) · [path_resolution(7)](https://man7.org/linux/man-pages/man7/path_resolution.7.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 인용 | 봉투 | 공백이 있는 경로나 변수 값을 한 인수로 전달하기 위해 따옴표로 감싸는 방법 |
| 리다이렉션 | 통로 변경 | 명령이 입력을 읽거나 출력을 보내는 곳을 파일 등으로 바꾸는 방법 |
| 종료 상태 | 작업 결과표 | 명령이 종료할 때 돌려주는 수. 셸에서는 0을 성공으로 봅니다. |
| 탐색 권한 | 통과 카드 | 해당 디렉터리에서 이름을 찾아 다음 단계로 이동할 수 있는 실행 비트 |

## 2. 구조

**물리 구조: 해당 없음** — 동일 VM 안의 셸과 파일 접근 규칙을 다룹니다. 실행 위치는 [00 강의](00-interfaces.md)를 참고합니다.

**그림 1-1. 논리 구조: 한 명령의 기본 입출력**

```mermaid
flowchart LR
    In["stdin · FD 0"] --> App["명령"]
    App --> Out["stdout · FD 1"]
    App --> Err["stderr · FD 2"]
```

## 3. 동작 흐름

**그림 1-2. 동작 흐름: 인수 준비부터 종료 상태까지**

```mermaid
sequenceDiagram
    participant S as 셸
    participant P as 명령
    participant K as 커널
    S->>S: 변수 확장, 인용 처리, 리다이렉션
    S->>P: 준비한 인수와 입출력으로 실행
    P->>K: 경로 열기 요청
    K-->>P: 파일 또는 접근 오류
    P-->>S: 종료 상태
```

## 4. 기능 한눈에

| 작업 | 대표 문법 |
| --- | --- |
| 변수 값을 인수 하나로 넘기기 | `"$path"` |
| 정상·오류 출력을 각각 저장 | `>out 2>err` |
| 정상 출력의 현재 목적지를 오류 출력에도 적용 | `>out 2>&1` |
| 권한과 생성 기본값 확인 | `ls -ld`, `umask`, `chmod` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　명령 인수와 리다이렉션 순서 → 출력과 오류가 각각 도달한 곳

1. **Skydive에 요청** “이 실습에서 ‘명령 인수와 리다이렉션 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `stdout=data-ok stderr=notice`인지 확인하세요. “**출력과 오류가 각각 도달한 곳**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 2&gt;&amp;1 &gt;out과 &gt;out 2&gt;&amp;1은 stderr를 각각 어디로 보내는가?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../preparation.md#skydive)

</details>

`dash`에서 실행하는 안쪽 스크립트는 POSIX 문법으로 작성되어 있습니다. 바깥 Bash는 임시 디렉터리를 준비하고 결과를 대조합니다.

```bash
(
    set -e
    work=$(mktemp -d)
    mkdir "$work/course data"
    trap 'chmod u+x "$work/course data"; rm -f -- "$work/course data/input file" "$work/out" "$work/err"; rmdir -- "$work/course data" "$work"' EXIT
    printf 'data-ok\n' > "$work/course data/input file"

    dash -c 'cat "$1"; printf "notice\n" >&2' sh "$work/course data/input file" \
        > "$work/out" 2> "$work/err"
    test "$(cat "$work/out")" = data-ok
    test "$(cat "$work/err")" = notice
    printf 'stdout=%s stderr=%s\n' "$(cat "$work/out")" "$(cat "$work/err")"

    chmod 600 "$work/course data"
    if cat "$work/course data/input file" > "$work/out" 2> "$work/err"; then
        printf '권한 실험은 일반 사용자와 Linux 파일시스템에서 실행합니다.\n' >&2
        exit 1
    fi
    stat -c 'directory-mode=%a' "$work/course data"
    chmod 700 "$work/course data"
    test "$(cat "$work/course data/input file")" = data-ok
    printf 'directory-search=restored\n'
)
```

예상 출력

<!-- lab: expect match=exact -->
```text
stdout=data-ok stderr=notice
directory-mode=600
directory-search=restored
```

탐색 비트를 빼기 전후의 접근 결과를 비교합니다. 파일 자체의 모드는 고정한 채 디렉터리의 `x` 비트만 바꾸었는지 확인하세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| Bash 전용 문법은 셸별 차이가 있음 | 배열, `[[ ... ]]`, `pipefail`은 Ubuntu의 `dash` 실행 기준과 다름 | 이식용 코드는 `dash`와 대상 셸에서 실행 |
| 특권 사용자·Windows 마운트에서 권한 관측이 달라질 수 있음 | 자격 증명과 마운트 규칙 차이 | 일반 사용자와 Linux의 `/tmp` 사용 |
| 오류 메시지는 언어마다 다름 | 로케일과 구현 차이 | 정상 본문과 종료 상태를 우선 대조 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 |
| --- | --- | --- |
| 공백 있는 경로를 찾지 못함 | 인용 누락으로 인수 분리 | `printf '<%s>\n' "$path"` |
| 파일 모드는 읽기 가능인데 접근 실패 | 상위 디렉터리 탐색 비트 부족 | `namei -l "$path"` |
| 로그 파일에 오류가 섞임 | 리다이렉션 순서·대상 혼동 | `>out 2>err`로 분리해 재실행 |

## 확인 문제

1. `2>&1 >out`과 `>out 2>&1`은 stderr를 각각 어디로 보내는가?
2. 파일 `644`, 상위 디렉터리 `600`인 일반 사용자에게 어떤 현상이 나타나는가?
3. 여러 인수를 원형 그대로 넘길 때 어떤 확장을 쓰는가?

<details>
<summary>해설</summary>

1. 전자는 리다이렉션 전 stdout으로, 후자는 `out`으로 보낸다.
2. 디렉터리의 탐색 비트가 없어 그 경로로 파일을 열 수 없다.
3. `"$@"`는 인수 각각의 경계를 유지한다.

</details>
