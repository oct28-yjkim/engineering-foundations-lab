# 00. 요청 한 번의 여행 — DNS · TCP · TLS · HTTP

[학습 순서](../learning-path.md) · [다음: Kubernetes·Gateway API 기초 →](01-kubernetes-gateway-api.md)

[curl 종료 코드](https://curl.se/libcurl/c/libcurl-errors.html) · [curl -w 변수](https://everything.curl.dev/usingcurl/verbose/writeout.html) · [RFC 9110 HTTP](https://www.rfc-editor.org/rfc/rfc9110)

**한 줄 요약:** `curl https://shop.local/version` 한 줄은 **이름 찾기 → 연결 → 암호화 → HTTP 요청** 4단계를 거칩니다. 어느 단계에서 멈췄는지 알면 원인의 절반을 찾은 것입니다.

이 강의를 마치면:

- 요청 실패를 DNS·TCP·TLS·HTTP 중 어느 단계 실패인지 curl 종료 코드와 HTTP 상태로 구분합니다.
- SNI(TLS 단계의 이름)와 Host(HTTP 단계의 이름)가 다른 값이라는 것을 직접 확인합니다.
- 로컬 HTTP/HTTPS 서버로 각 실패를 하나씩 재현합니다. 이후 Envoy·Istio 강의의 모든 LAB이 이 구분을 씁니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| DNS | 전화번호부 | 이름(`shop.local`)을 IP 주소로 바꿈. `/etc/hosts`나 `--resolve`로 건너뛸 수 있음 |
| TCP 연결 | 전화 걸어 상대가 받음 | IP:포트로 3-way handshake. 아무도 안 듣는 포트면 즉시 거절 |
| TLS | 통화 내용 암호화 + 신분증 확인 | 서버 인증서가 믿는 CA가 서명했고 이름이 맞는지 검사 |
| SNI | 건물 안내 데스크에 말하는 "몇 호 가요" | TLS 시작 때 보내는 서버 이름. 서버가 어떤 인증서를 낼지 고름 |
| Host / :authority | 편지 봉투의 받는 사람 | HTTP 요청 안의 이름. 프록시가 어떤 라우트를 쓸지 고름 |
| HTTP 상태 코드 | 상대의 대답 | 200 성공, 404 없음, 503 일시 불가, 504 시간 초과 |
| curl 종료 코드 | 통화 시도의 결과 | 0이면 HTTP 대답을 받았다는 뜻(404여도 0). 6·7·28·35·60은 대답 전에 실패 |

## 2. 구조

**그림 0-1. 논리 구조: 요청이 거치는 단계**

```mermaid
flowchart LR
    C["curl"] -->|1 이름 조회| D[("DNS / hosts / --resolve")]
    C -->|2 TCP SYN| S["서버 IP:포트"]
    C -->|3 TLS ClientHello + SNI| S
    S -->|인증서| C
    C -->|4 HTTP 요청 + Host| S
    S -->|상태 코드 + 본문| C
```

| 단계 | 실패하면 curl은 | HTTP 상태 | 서버 앱 로그 |
| --- | --- | --- | --- |
| 1 DNS | exit 6 `Could not resolve host` | 없음(000) | 없음 |
| 2 TCP | exit 7 `Couldn't connect`, 응답 없는 주소는 exit 28 | 없음 | 없음 |
| 3 TLS | exit 60 인증서 검증 실패, exit 35 handshake 실패 | 없음 | 없음(앱까지 안 감) |
| 4 HTTP | exit 0 (`-f`를 쓰면 4xx·5xx에서 exit 22) | 있음 | 있음 |
| 응답 대기 | exit 28 `Operation timed out` | 없음 | 요청은 도착했을 수 있음 |

핵심: **HTTP 상태 코드가 찍혔다면 1~3단계는 통과한 것**입니다. 반대로 상태 코드가 없다면 앱 로그를 봐도 소용없습니다.

## 3. 동작 흐름

**그림 0-2. 동작 흐름: DNS → TCP → TLS → HTTP 순서**

```mermaid
sequenceDiagram
    autonumber
    participant C as curl
    participant R as 이름 해석
    participant S as 서버
    C->>R: shop.local 의 IP?
    R-->>C: 127.0.0.1
    C->>S: TCP SYN :18443
    S-->>C: SYN-ACK
    C->>S: TLS ClientHello (SNI=shop.local)
    S-->>C: 인증서 (CN/SAN=shop.local, 발급자 lab-ca)
    Note over C: CA 서명 확인 + 이름 확인
    C->>S: GET /version  (Host: shop.local)
    S-->>C: 200 OK
```

- 4~5단계(TCP)까지 성공해도 6~7단계(인증서)가 실패하면 HTTP 요청은 아예 보내지 않습니다.
- 인증서 이름 검사는 **접속에 쓴 URL의 이름**으로 합니다. IP로 접속하면 인증서에 IP가 없으니 실패합니다. 그래서 `--resolve 이름:포트:IP`로 DNS만 바꾸고 이름은 그대로 둡니다.

## 4. 기능 한눈에

| 하고 싶은 것 | curl 옵션 |
| --- | --- |
| DNS 없이 특정 IP로 보내기(이름 유지) | `--resolve shop.local:18443:127.0.0.1` |
| HTTP Host만 바꾸기 | `-H 'Host: other.local'` |
| 실습 CA 믿기 | `--cacert ca.crt` (검증을 끄는 `-k`는 쓰지 않음) |
| 단계별 시간 보기 | `-w 'dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} total=%{time_total}'` |
| 4xx·5xx를 실패로 취급 | `-f` |
| 연결/전체 시간 제한 | `--connect-timeout 1`, `--max-time 1` |
| 인증서 내용 보기 | `openssl s_client -connect 127.0.0.1:18443 -servername shop.local` |

## 5. LAB

리포 루트에서 시작합니다. Ubuntu·Amazon Linux·WSL2 모두 같습니다. 회사·클라우드 환경처럼 `HTTPS_PROXY`가 설정된 셸에서는 로컬 요청이 프록시로 새지 않게 첫 줄을 꼭 실행합니다.

```bash
export NO_PROXY=localhost,127.0.0.1,shop.local no_proxy=localhost,127.0.0.1,shop.local
mkdir -p ~/netlab && cp service-network/envoy/labs/backend.py ~/netlab/ && cd ~/netlab
python3 backend.py --name v1 --port 18081 > v1.log 2>&1 &
```

### LAB 0-1. 실습 CA와 서버 인증서 만들기

```bash
mkdir -p tls && cd tls
openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt -days 30 -subj "/CN=lab-ca"
openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj "/CN=shop.local"
printf 'subjectAltName=DNS:shop.local\n' > san.ext
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
  -out server.crt -days 30 -extfile san.ext
openssl req -x509 -newkey rsa:2048 -nodes -keyout other-ca.key -out other-ca.crt -days 30 -subj "/CN=other-ca"
chmod 644 *.key    # 다음 강의에서 Envoy 컨테이너가 읽을 수 있게
cd ..
openssl x509 -in tls/server.crt -noout -subject -issuer -ext subjectAltName
```

예상 출력:

```text
subject=CN = shop.local
issuer=CN = lab-ca
X509v3 Subject Alternative Name:
    DNS:shop.local
```

### LAB 0-2. HTTPS 서버 띄우기

```bash
cat > tls_server.py <<'EOF'
import http.server, ssl, sys
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 18443), http.server.SimpleHTTPRequestHandler)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(sys.argv[1], sys.argv[2])
srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
srv.serve_forever()
EOF
python3 tls_server.py tls/server.crt tls/server.key > tls.log 2>&1 &
sleep 1
```

### LAB 0-3. 단계별 실패를 하나씩 만들기

결과를 한 줄로 보는 함수를 만듭니다.

```bash
r(){ out=$(curl -sS -o /dev/null -w '%{http_code} tcp=%{time_connect} tls=%{time_appconnect} total=%{time_total}' "$@" 2>&1); echo "exit=$? $out"; }

r http://no-such-host.invalid/                                        # 1 DNS
r http://127.0.0.1:18099/                                             # 2 TCP: 닫힌 포트
r --resolve shop.local:18443:127.0.0.1 https://shop.local:18443/      # 3 TLS: CA 미지정
r --cacert tls/other-ca.crt --resolve shop.local:18443:127.0.0.1 https://shop.local:18443/  # 3 TLS: 다른 CA
r --cacert tls/ca.crt https://127.0.0.1:18443/                        # 3 TLS: 이름 불일치
r --cacert tls/ca.crt --resolve shop.local:18443:127.0.0.1 https://shop.local:18443/        # 정상 HTTPS
r http://127.0.0.1:18081/missing                                      # 4 HTTP 404
r -f http://127.0.0.1:18081/missing                                   # 4 HTTP 404 + -f
r --max-time 1 http://127.0.0.1:18081/delay/2000                      # 응답 대기 시간 초과
```

실측 출력(2026-12-06, Ubuntu 24.04, curl 8.5.0, 긴 안내문은 첫 줄만):

```text
exit=6 curl: (6) Could not resolve host: no-such-host.invalid
000 tcp=0.000000 tls=0.000000 total=0.001371
exit=7 curl: (7) Failed to connect to 127.0.0.1 port 18099 after 0 ms: Couldn't connect to server
000 tcp=0.000000 tls=0.000000 total=0.000115
exit=60 curl: (60) SSL certificate problem: unable to get local issuer certificate
exit=60 curl: (60) SSL certificate problem: unable to get local issuer certificate
exit=60 curl: (60) SSL: no alternative certificate subject name matches target host name '127.0.0.1'
exit=0 200 tcp=0.000138 tls=0.006984 total=0.008763
exit=0 404 tcp=0.000163 tls=0.000000 total=0.001051
exit=22 curl: (22) The requested URL returned error: 404
404 tcp=0.000137 tls=0.000000 total=0.001033
exit=28 curl: (28) Operation timed out after 1001 milliseconds with 0 bytes received
000 tcp=0.000108 tls=0.000000 total=1.001264
```

읽는 법:

- DNS 실패는 `tcp=0`, 닫힌 포트는 `tcp=0`이지만 에러 문구가 다릅니다.
- TLS 실패 3개는 모두 exit 60이지만 **문구로 CA 문제와 이름 문제를 구분**합니다.
- 404는 exit 0입니다. 스크립트에서 404를 실패로 잡으려면 `-f`가 필요합니다.
- 마지막 timeout은 `tcp`가 찍혔습니다. 연결은 됐고 **응답을 기다리다** 끊었습니다. 백엔드 로그(`tail -2 v1.log`)를 보면 `/delay/2000` 요청이 도착해 있습니다.

### LAB 0-4. SNI와 Host는 서로 다른 이름

```bash
curl -sS --cacert tls/ca.crt --resolve shop.local:18443:127.0.0.1 \
  -H 'Host: wrong.local' -o /dev/null -w '%{http_code}\n' https://shop.local:18443/
openssl s_client -connect 127.0.0.1:18443 -servername shop.local -CAfile tls/ca.crt </dev/null 2>/dev/null \
  | grep -E 'subject=|issuer=|Verify return code'
```

예상 출력:

```text
200
subject=CN = shop.local
issuer=CN = lab-ca
Verify return code: 0 (ok)
```

TLS는 URL의 이름(SNI=`shop.local`)으로 성공했고, HTTP Host만 `wrong.local`로 바뀌었습니다. 이 단순 서버는 Host를 보지 않으니 200입니다. [Envoy 01](../envoy/lessons/01-static-proxy.md)에서는 같은 요청이 **Envoy의 route 불일치 404**가 됩니다.

### 정리

```bash
pkill -f tls_server.py; pkill -f 'backend.py --name v1'
```

`tls/` 폴더는 Envoy 05 강의에서 다시 씁니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| `-k`로 검증을 끄면 | TLS 실패 원인(CA·이름)이 숨겨짐 | 항상 `--cacert`로 실습 CA 지정 |
| `HTTPS_PROXY`가 설정된 셸 | 로컬 요청이 프록시로 가서 403·35 같은 엉뚱한 결과 | `NO_PROXY`에 localhost·127.0.0.1·실습 이름 추가 |
| `-H Host`로는 SNI가 안 바뀜 | TLS는 URL 이름으로 검사 | 이름 유지 + `--resolve`로 IP만 변경 |
| 연결 timeout과 응답 timeout | 둘 다 exit 28 | `-w`의 `tcp` 값이 0이면 연결 단계, 값이 있으면 응답 대기 |
| HTTP 상태만 보는 모니터링 | 1~3단계 실패는 상태 코드가 없음 | curl 종료 코드나 프록시의 response flag도 함께 기록 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| exit 6 | 이름 오타, `/etc/hosts`, `--resolve` 형식(`이름:포트:IP`) |
| exit 7 | 서버 프로세스가 떴는가 `ss -ltnp | grep 포트`, 주소가 127.0.0.1인지 0.0.0.0인지 |
| exit 35 | 서버가 TLS가 아닌데 https로 접속, 프록시 경유 여부 |
| exit 60 `local issuer` | `--cacert`가 서버 인증서를 서명한 CA인가 |
| exit 60 `subject name` | 인증서 SAN에 접속 이름이 있는가 (`openssl x509 -noout -ext subjectAltName`) |
| exit 28 | `--max-time` 값, 서버 처리 시간, `tcp` 값으로 연결/응답 구분 |

## 확인 문제

1. `curl` 결과가 exit 0, 상태 503이라면 DNS나 TLS를 의심해야 할까요?
2. `https://10.0.0.5/` 로 접속하니 exit 60 `no alternative certificate subject name`이 납니다. 인증서를 새로 만들지 않고 해결하는 방법은?
3. 응답 시간 초과(exit 28)에서 앱 로그에 요청이 남아 있다면 무엇을 알 수 있나요?

<details><summary>답 보기</summary>

1. 아닙니다. 상태 코드를 받았으므로 DNS·TCP·TLS는 성공했습니다. HTTP 단계(앱이나 프록시)를 봅니다.
2. 인증서에 있는 이름으로 접속하고 IP만 지정합니다: `curl --cacert ca.crt --resolve shop.local:443:10.0.0.5 https://shop.local/`.
3. 연결과 요청 전송은 성공했고, 응답이 늦었습니다. 클라이언트가 포기한 뒤에도 서버는 일을 끝낼 수 있습니다(쓰기 요청이면 중복 처리 위험).

</details>

---

[학습 순서](../learning-path.md) · [다음: Kubernetes·Gateway API 기초 →](01-kubernetes-gateway-api.md)
