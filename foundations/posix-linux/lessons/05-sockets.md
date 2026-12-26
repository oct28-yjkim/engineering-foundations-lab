# 05. 소켓과 로컬 HTTP — 연결 오류와 응답 오류 읽기

[← 04 메모리](04-memory-resources.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [06 systemd →](06-systemd.md)

연결 거부와 HTTP 404는 모두 페이지를 열 수 없다는 증상으로 나타납니다. 연결 거부는 TCP 연결 단계에서 발생하고, 404는 연결된 서버가 요청한 대상을 찾지 못했다고 응답한 결과입니다.

[socket(7)](https://man7.org/linux/man-pages/man7/socket.7.html) · [tcp(7)](https://man7.org/linux/man-pages/man7/tcp.7.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 소켓 | 통신 손잡이 | 프로그램이 네트워크로 데이터를 주고받을 때 사용하는 통신 지점 |
| 바인드 | 접수처 주소 등록 | 소켓에 이 컴퓨터의 주소와 포트를 지정하는 일 |
| 리슨 | 접수 대기 | 서버 소켓이 새 TCP 연결 요청을 받을 수 있게 된 상태 |
| 루프백 | 같은 시스템 안의 길 | 네트워크 네임스페이스 내부의 자기 주소 |

## 2. 구조

**그림 5-1. 물리 구조: Ubuntu VM 안의 루프백 통신**

```mermaid
flowchart LR
    VM["Ubuntu VM"] --> Client["curl"]
    VM --> Server["Python HTTP 서버"]
    Client --> Loop["lo · 127.0.0.1"]
    Loop --> Server
```

**그림 5-2. 논리 구조: TCP 연결 위의 HTTP 요청**

```mermaid
flowchart LR
    Addr["IP와 포트"] --> TCP["TCP 연결"]
    TCP --> HTTP["HTTP 경로와 상태"]
    HTTP --> Body["본문"]
```

## 3. 동작 흐름

**그림 5-3. 동작 흐름: 소켓이 준비된 다음 HTTP 메시지 전달**

```mermaid
sequenceDiagram
    participant C as curl
    participant K as 커널
    participant S as HTTP 서버
    S->>K: bind와 listen
    C->>K: connect
    K-->>S: 새 연결
    C->>S: GET /health
    S-->>C: HTTP 200과 본문
```

## 4. 기능 한눈에

| 질문 | 도구 | 읽을 값 |
| --- | --- | --- |
| 누가 듣고 있나? | `ss -ltnp` | 로컬 주소·포트·프로세스 |
| 어떤 네트워크 장치가 있나? | `ip -br addr` | 주소, 인터페이스 |
| 어떤 응답을 받았나? | `curl -w '%{http_code}'` | HTTP 상태, 종료 코드 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　클라이언트와 서버의 주소·포트 → 연결 상태와 HTTP 응답

1. **Skydive에 요청** “이 실습에서 ‘클라이언트와 서버의 주소·포트’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요.
3. **결과 확인** **연결 상태와 HTTP 응답**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 리스너가 존재하면 HTTP 200이 보장되는가?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../preparation.md#skydive)

</details>

서버에 포트 0을 요청해 커널이 빈 포트를 고르게 합니다. 서비스가 시작된 동안 같은 포트에서 정상 경로와 없는 경로를 호출하고, 서비스를 종료한 직후 다시 연결합니다.

```bash
(
    set -euo pipefail
    source foundations/posix-linux/labs/env.sh
    work=$(mktemp -d)
    trap 'posix_http_stop; rm -f -- "$work/config" "$work/http.ready" "$work/http.tmp" "$work/http.log" "$work/body"; rmdir -- "$work"' EXIT
    printf 'linux-lab-ok\n' > "$work/config"
    posix_http_start "$work"
    url="http://127.0.0.1:$POSIX_HTTP_PORT"
    listener=$(ss -H -ltnp "sport = :$POSIX_HTTP_PORT")
    printf '%s\n' "$listener"
    [[ $listener == *"127.0.0.1:$POSIX_HTTP_PORT"* ]]
    printf 'fixture-pid=%s\n' "$POSIX_HTTP_PID"

    code=$(curl -q --noproxy '*' -fsS --max-time 3 -o "$work/body" -w '%{http_code}' "$url/health")
    test "$code" = 200
    cmp "$work/config" "$work/body"
    printf 'health=%s body=%s\n' "$code" "$(cat "$work/body")"
    code=$(curl -q --noproxy '*' -sS --max-time 3 -o /dev/null -w '%{http_code}' "$url/absent")
    test "$code" = 404
    printf 'unknown-path=%s\n' "$code"

    posix_http_stop
    code=0
    curl -q --noproxy '*' -fsS --max-time 3 "$url/health" >/dev/null 2>&1 || code=$?
    test "$code" -eq 7
    printf 'connect-after-stop=curl-exit-%s\n' "$code"
)
```

예상 출력

<!-- lab: expect -->
```text
127.0.0.1:
fixture-pid=
health=200 body=linux-lab-ok
unknown-path=404
connect-after-stop=curl-exit-7
```

같은 서비스의 PID를 `ss`의 `users:` 필드와 비교합니다. 출력에 해당 필드가 없다면 권한과 네임스페이스부터 확인하고 PID는 별도로 표시한 `fixture-pid`를 참고합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 루프백은 게스트 내부 주소 | 별도 호스트나 VM에서 접속 경로가 다름 | 현재 Ubuntu 터미널에서 실행 |
| 포트 번호는 재실행할 때 변함 | 커널이 포트를 동적으로 할당 | 매번 새 준비 파일 값을 사용 |
| `curl` 상태와 HTTP 상태가 별개 | 네트워크 실패는 HTTP 응답까지 도달하지 못함 | 종료 코드와 HTTP 상태를 함께 기록 |

## 7. 문제 해결

| 증상 | 먼저 볼 증거 | 다음 확인 |
| --- | --- | --- |
| HTTP 404 | TCP 연결과 HTTP 응답이 성공적으로 오감 | URL 경로와 핸들러 |
| 연결 거부 | `curl` 종료 7과 리스너 유무 | 바인딩 주소·포트·서버 상태 |
| 다른 곳에서는 되지만 이 터미널에서는 실패 | 실행 환경과 주소가 서로 다름 | 어느 VM·네임스페이스의 루프백인지 확인 |

## 확인 문제

1. 리스너가 존재하면 HTTP 200이 보장되는가?
2. `404`와 연결 거부를 가를 수 있는 증거는 무엇인가?
3. `127.0.0.1`에 바인딩한 서비스는 어느 위치에서 접근하는가?

<details>
<summary>해설</summary>

1. 경로, 애플리케이션 설정과 요청 처리 결과가 추가로 영향을 준다.
2. 404는 HTTP 응답이 관측된다. 연결 거부에서는 HTTP 응답 없이 연결 단계에서 실패한다.
3. 동일한 네트워크 네임스페이스의 루프백에서 접근한다.

</details>
