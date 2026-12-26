# 02. 파일과 디스크립터 — 이름이 지워져도 읽히는 이유

[← 01 셸과 권한](01-shell-permissions.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [03 프로세스 →](03-processes.md)

파일 이름을 지워도 이미 열어 둔 프로그램은 내용을 계속 읽을 수 있습니다. 프로그램이 열린 파일을 가리키는 번호인 **파일 디스크립터**로 같은 데이터를 다시 읽어 봅니다.

[open(2)](https://man7.org/linux/man-pages/man2/open.2.html) · [dup(2)](https://man7.org/linux/man-pages/man2/dup.2.html) · [unlink(2)](https://man7.org/linux/man-pages/man2/unlink.2.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 경로 | 주소 | 디렉터리를 따라가며 파일을 찾을 때 쓰는 이름의 순서 |
| 아이노드 | 내부 식별표 | 파일의 종류, 소유자, 권한 등 파일 자체의 정보를 담는 자료 구조 |
| 파일 디스크립터 | 접수 번호 | 프로그램이 열어 둔 파일이나 소켓을 가리키는 번호 |
| 열린 파일 기술 | 읽던 위치를 적은 카드 | 파일의 현재 읽기·쓰기 위치와 상태를 기록하는 커널 객체. 복제한 디스크립터는 이 객체를 공유합니다. |

## 2. 구조

**물리 구조: 해당 없음** — 파일 이름과 열린 참조의 수명을 관찰합니다. 디스크 연결은 [00 강의](00-interfaces.md)를 참고합니다.

**그림 2-1. 논리 구조: 경로 두 개와 공유 열린 파일 기술**

```mermaid
flowchart LR
    PathA["경로 A"] --> I["같은 아이노드"]
    PathB["경로 B"] --> I
    FD3["FD 3"] --> O["열린 파일 기술 · 오프셋"]
    FD4["FD 4"] --> O
    O --> I
```

## 3. 동작 흐름

**그림 2-2. 동작 흐름: 열린 파일 기술을 공유한 두 FD**

```mermaid
sequenceDiagram
    participant P as 프로세스
    participant K as 커널
    P->>K: open(path)
    K-->>P: 원래 FD
    P->>K: dup(원래 FD)
    K-->>P: 새 FD
    P->>K: read(원래 FD, 2)
    K-->>P: ab, 공유 오프셋 2
    P->>K: read(새 FD, 2)
    K-->>P: cd, 공유 오프셋 4
```

## 4. 기능 한눈에

| 작업 | 인터페이스 | 관찰 |
| --- | --- | --- |
| 이름으로 열기 | `open` | 반환 FD와 오류 |
| 읽기·닫기 | `read`, `close` | 읽은 바이트·EOF |
| FD 복제 | `dup` | 공유 오프셋 |
| 이름 추가·제거 | `link`, `unlink` | GNU `stat`의 inode와 링크 수 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　파일 이름과 열린 디스크립터 → 이름이 사라진 뒤에도 읽을 수 있는 내용

1. **Skydive에 요청** “이 실습에서 ‘파일 이름과 열린 디스크립터’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요.
3. **결과 확인** **이름이 사라진 뒤에도 읽을 수 있는 내용**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 마지막 하드 링크를 지운 뒤 열린 FD에서 왜 읽을 수 있는가?

실행기 계획 · 출력 대조 1 / 기본 제외 1 · [Skydive 사용법](../../preparation.md#skydive)

</details>

저장소 루트에서 실행합니다. 열린 FD는 서브셸 안에서만 씁니다.

```bash
(
    set -euo pipefail
    source foundations/posix-linux/labs/env.sh
    work=$(mktemp -d)
    trap 'rm -f -- "$work/input" "$work/alias" "$work/fd-demo"; rmdir -- "$work"' EXIT
    printf 'abcdef' > "$work/input"
    ln "$work/input" "$work/alias"
    stat -c 'inode=%i links=%h name=%n' "$work/input" "$work/alias"
    test "$(stat -c %i "$work/input")" = "$(stat -c %i "$work/alias")"
    test "$(stat -c %h "$work/input")" = 2

    posix_build fd-demo "$work/fd-demo"
    observed=$("$work/fd-demo" "$work/input")
    test "$observed" = 'offset=shared original=ab duplicate=cd'
    printf '%s\n' "$observed"

    exec 3< "$work/input"
    rm -- "$work/input" "$work/alias"
    test ! -e "$work/input"
    test ! -e "$work/alias"
    readlink "/proc/$BASHPID/fd/3"
    test "$(cat <&3)" = 'abcdef'
    exec 3<&-
    printf 'read-after-unlink=abcdef\n'
)
```

예상 출력

<!-- lab: expect -->
```text
links=2
links=2
offset=shared original=ab duplicate=cd
/input (deleted)
read-after-unlink=abcdef
```

`dup()`이 반환한 번호와 원래 번호는 다르지만 `read` 결과가 `ab` 다음 `cd`입니다. 같은 경로를 `open()`으로 새로 열면 각 호출은 독립적인 열린 파일 기술을 만듭니다. 두 이름을 삭제한 뒤 읽은 바이트도 함께 기록합니다.

원하면 `strace`를 설치하고 `fd-demo`를 실행하는 줄을 아래처럼 감싸서 사용자 영역 호출과 시스템 호출 이름을 비교합니다. 앞 블록 안에서 바이너리를 호출할 때 적용합니다.

<!-- lab: skip reason="앞 블록의 임시 바이너리를 실행할 때 선택 적용" -->
```bash
strace -e trace=openat,read,dup,close "$work/fd-demo" "$work/input"
```

확장 질문으로 `write` 직후 전원이 끊겨도 데이터가 남는지 조사합니다. `write()`의 성공과 `fsync()`의 영속성 요청을 비교하고, 새 파일 이름이나 이름 변경까지 보존해야 할 때 디렉터리 동기화가 의미하는 바를 읽어 보세요. [fsync(2)](https://man7.org/linux/man-pages/man2/fsync.2.html)

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| inode 번호는 파일시스템 범위에서 비교 | 다른 볼륨에 같은 번호가 있을 수 있음 | 파일시스템 식별 정보와 함께 해석 |
| `strace`에서 `openat`가 보일 수 있음 | glibc가 `open`을 내부적으로 구현하는 방식 | 소스·라이브러리·커널 호출 이름을 구분 |
| 파일이 큰 실험에는 다른 병목이 있음 | 저장 장치·캐시가 개입 | 이 실습은 6바이트의 정확성을 우선 |

## 7. 문제 해결

| 증상 | 가설 | 확인 |
| --- | --- | --- |
| 두 번째 읽기 결과가 다시 `ab` | `dup` 대신 다시 열었음 | FD를 만든 호출과 각 오프셋 확인 |
| 삭제 후 사용량이 줄지 않음 | 다른 프로세스가 열린 참조를 보유 | `/proc/<pid>/fd`의 대상과 프로세스 수명 확인 |

## 확인 문제

1. 마지막 하드 링크를 지운 뒤 열린 FD에서 왜 읽을 수 있는가?
2. 하드 링크의 두 경로가 공유하는 것은 무엇인가?
3. 되감기 없이 각각 첫 두 바이트를 읽으려면 어떤 방식으로 여는가?

<details>
<summary>해설</summary>

1. 열린 파일 기술이 객체를 계속 참조한다.
2. 같은 파일시스템의 파일 객체를 공유한다.
3. `open()`으로 두 번 열면 각각 독립적인 오프셋을 얻는다.

</details>
