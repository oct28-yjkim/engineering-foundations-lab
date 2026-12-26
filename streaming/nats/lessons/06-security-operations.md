# 06. 보안·운영 딥다이브 — 계정 격리, 서브젝트 권한, 한도와 모니터링

[← 05 클러스터·Raft·복구](05-raft-recovery.md) · [학습 순서](../learning-path.md) · [다음: 07 KV·Object Store →](07-source-research.md)

[용어 사전](../glossary.md) · [공식 문서: Securing NATS](https://docs.nats.io/running-a-nats-service/configuration/securing_nats) · [Accounts](https://docs.nats.io/running-a-nats-service/configuration/securing_nats/accounts) · [Monitoring](https://docs.nats.io/running-a-nats-service/nats_admin/monitoring)

NATS에 로그인해도 원하는 메시지를 받지 못할 수 있습니다. 접속한 사용자가 어느 계정에 속하는지, 그 계정에서 어떤 이름의 메시지를 보내고 받을 수 있는지 순서대로 확인합니다.

이 강의를 마치면:

- 설정 파일로 계정 두 개와 사용자 네 명을 만들고 인증 실패·권한 위반을 직접 일으킵니다.
- 같은 서브젝트 이름이라도 계정이 다르면 서로 보이지 않고, export/import로만 건너간다는 것을 확인합니다.
- JetStream 관리 권한과 발행 권한이 다른 서브젝트라는 것, 계정 JetStream 한도가 어떻게 막는지 봅니다.
- `/varz`·`/connz`·`/accountz`·`/jsz`·`/healthz`로 운영 지표를 읽습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 인증(authentication) | 신분증 확인 | 서버에 접속하는 프로그램이 누구인지 확인하는 절차 |
| 계정(account) | 건물의 층 | 메시지 이름을 구분하는 독립된 공간. 계정이 다르면 같은 `orders.new`라도 별개의 메시지 경로입니다. |
| 권한(permissions) | 층 안의 출입 카드 | 사용자가 어떤 이름으로 메시지를 보내거나 받을 수 있는지 지정하는 규칙 |
| export / import | 층 사이 공용 창구 | 한 계정이 서브젝트를 내보내고(export) 다른 계정이 들여와야(import) 계정 경계를 넘음. stream(일방 메시지)·service(요청·응답) 두 종류 |
| `$G` | 공용 로비 | 계정을 설정하지 않았을 때 모두 속하는 전역 계정 |
| 시스템 계정(`$SYS`) | 관리실 | 서버 내부 이벤트·관리 요청용 계정 |
| 운영자 모드(operator/JWT) | 중앙 출입 관리 시스템 | `nsc` 도구로 운영자→계정→사용자 JWT를 서명해 발급. 서버 설정을 바꾸지 않고 계정·사용자를 추가 |
| 계정 JetStream 한도 | 층별 창고 크기 | 계정이 쓸 수 있는 메모리·디스크·스트림 수·소비자(consumer) 수 |
| 모니터링 엔드포인트 | 관리실 계기판 | 8222 포트의 `/varz`·`/connz`·`/subsz`·`/routez`·`/accountz`·`/jsz`·`/healthz` |
| 권한 위반(permissions violation) | 출입 거부 | 허용 안 된 서브젝트에 발행·구독하면 서버가 `-ERR`을 보냄. 연결은 유지 |

## 2. 구조

**그림 6-1. 물리 구조: 한 서버 프로세스 안의 계정 경계**

```mermaid
flowchart TB
    subgraph HOST["내 컴퓨터 127.0.0.1"]
        subgraph PROC["nats-server (설정 파일 secure.conf)"]
            AUTH["인증 처리<br/>CONNECT의 user·password 검사"]
            subgraph SHOP["계정 SHOP"]
                SL1[("sublist SHOP")]
                JS1[("JetStream SHOP<br/>디스크 한도 1MB · 스트림 1개")]
            end
            subgraph BILL["계정 BILLING"]
                SL2[("sublist BILLING")]
            end
            MON["모니터링 :8222"]
        end
        C1["order-svc 연결"]
        C2["billing 연결"]
        OPS["운영자 curl"]
    end
    C1 -->|"CONNECT user=order-svc"| AUTH
    C2 -->|"CONNECT user=billing"| AUTH
    AUTH -->|"SHOP에 배정"| SL1
    AUTH -->|"BILLING에 배정"| SL2
    SL1 -.->|"export orders.paid → import"| SL2
    SL1 -->|"스트림 서브젝트"| JS1
    OPS -->|"HTTP GET"| MON
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class AUTH ctrl
    class MON proc
    class SL1,SL2,JS1 store
    class C1,C2,OPS ext
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 인증 처리 | `CONNECT`의 인증 정보를 검사하고 사용자를 계정에 배정. 실패하면 `-ERR 'Authorization Violation'` 후 연결 종료 |
| 계정별 sublist | 계정마다 서브젝트 트리가 따로. 다른 계정의 구독은 아예 보이지 않음 |
| 권한 검사 | 사용자의 `publish`·`subscribe` allow/deny 목록을 메시지마다 검사(결과는 캐시) |
| export/import | 계정 사이의 유일한 통로. 내보내는 쪽과 받는 쪽이 둘 다 선언해야 열림 |
| 계정 JetStream | 계정마다 스트림 공간·한도가 따로. 디스크 경로도 `jetstream/<계정>/` |

**그림 6-2. 논리 구조: 계정·사용자·권한의 관계**

```mermaid
flowchart LR
    OP["서버 설정<br/>(운영자 모드면 운영자 JWT)"] -->|"1:N 정의"| ACC["계정 SHOP · BILLING"]
    ACC -->|"1:N 소속"| USR["사용자<br/>shop-admin · order-svc · reader"]
    USR -->|"publish allow·deny"| PERM["서브젝트 권한"]
    USR -->|"subscribe allow·deny"| PERM
    ACC -->|"export orders.paid"| EXP["공개 서브젝트"]
    EXP -->|"import"| ACC2["계정 BILLING"]
    ACC -->|"jetstream 한도"| JSL["max_file · max_streams<br/>max_consumers"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class PERM,JSL ctrl
```

**핵심 규칙:** 격리의 1차 경계는 **계정**이고, 권한은 계정 **안에서** 사용자를 좁히는 장치입니다. 고객사(테넌트)를 나눌 때 같은 계정에 두고 권한으로만 막으면 와일드카드 하나의 실수로 다른 고객 데이터가 보입니다. 테넌트는 계정으로 나누고, 공유가 필요한 서브젝트만 export/import로 엽니다.

## 3. 동작 흐름

**그림 6-3. 동작 흐름: 접속·인증·권한 검사**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트 (reader)
    participant S as nats-server
    S-->>C: INFO {"auth_required":true}
    C->>S: CONNECT {"user":"reader","pass":"..."}
    alt 비밀번호 틀림
        S-->>C: -ERR 'Authorization Violation' 후 연결 종료
    else 인증 성공
        S->>S: 계정 SHOP에 배정, 권한 목록 적재
        C->>S: SUB orders.> 1
        Note over S: subscribe allow에 orders.> 있음 → 등록
        C->>S: PUB orders.new "fake"
        S-->>C: -ERR 'Permissions Violation for Publish to "orders.new"'
        Note over C,S: 연결은 유지, 메시지만 버림
    end
```

1. 인증이 필요한 서버는 `INFO`에 `auth_required: true`를 보냅니다.
2. 인증에 실패하면 서버는 오류를 보내고 연결을 끊습니다. 클라이언트 라이브러리는 이것을 접속 실패로 보고합니다.
3. 인증에 성공하면 사용자가 속한 계정이 정해지고, 이후 모든 서브젝트는 그 계정의 sublist에서만 찾습니다.
4. 권한 밖의 발행·구독은 메시지 단위로 거부되고 `-ERR`이 비동기로 옵니다. **발행 함수는 예외 없이 돌아오므로** 오류 콜백을 등록하지 않으면 거부된 줄 모릅니다.

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 설정 · 명령 |
| --- | --- | --- |
| 사용자·비밀번호 | 가장 단순한 인증 | `accounts.X.users: [{user, password}]` (운영은 평문 대신 bcrypt 해시) |
| NKey | 개인 키로 서명, 서버에는 공개 키만 | `users: [{nkey: U...}]` |
| JWT(운영자 모드) | 서버 재시작 없이 계정·사용자 발급·폐기 | `operator`, `resolver`, `nsc` 도구 |
| TLS | 전송 암호화, 인증서로 인증 | `tls { cert_file, key_file, verify }` |
| 발행·구독 권한 | 서브젝트 allow·deny | `permissions: {publish: {allow, deny}, subscribe: {...}}` |
| 응답 권한 | 받은 요청에만 응답 허용 | `permissions: {allow_responses: true}` |
| export/import | 계정 간 공유 | `exports: [{stream: s}]`·`[{service: s}]`, `imports: [...]` |
| 계정 JetStream 한도 | 저장소·스트림·소비자 수 | `jetstream: {max_mem, max_file, max_streams, max_consumers}` |
| 서버 지표 | 연결·메시지·느린 구독자·메모리 | `mon /varz` |
| 연결 목록 | 연결별 계정·사용자·구독·대기 바이트 | `mon /connz`, `?subs=1`, `?sort=pending_bytes` |
| 계정 목록 | 설정된 계정 | `mon /accountz` |
| JetStream 지표 | 계정·스트림별 사용량 | `mon '/jsz?accounts=true&streams=true'` |
| 헬스 체크 | 준비 상태 | `mon /healthz` (정상 `{"status":"ok"}`, 아니면 HTTP 503) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　주체별 허용 대상 → 허용된 발행과 거절된 요청

1. **Skydive에 요청** “이 실습에서 ‘주체별 허용 대상’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 6-1. 계정 두 개와 사용자 네 명’입니다.
3. **결과 확인** **허용된 발행과 거절된 요청**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 같은 계정 안에서 권한으로 고객사를 나누는 것과 계정으로 나누는 것은 어떻게 다른가요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

이 강의는 인증이 켜진 설정 파일로 서버를 띄웁니다. 비밀번호는 학습용 예시입니다.

### LAB 6-1. 계정 두 개와 사용자 네 명

```bash
source streaming/nats/labs/env.sh
lab_up > /dev/null
cluster_down; nats_down; mkdir -p "$NATS_RUN"
cat > "$NATS_RUN/secure.conf" <<EOF
listen: 127.0.0.1:4222
http: 127.0.0.1:8222
jetstream { store_dir: "$NATS_RUN/single" }
accounts {
  SHOP: {
    jetstream: { max_mem: 0, max_file: 1M, max_streams: 1, max_consumers: 4 }
    users: [
      { user: shop-admin, password: admin-pw }
      { user: order-svc, password: order-pw,
        permissions: { publish: ["orders.>"], subscribe: ["_INBOX.>"] } }
      { user: reader, password: reader-pw,
        permissions: { publish: { deny: ["orders.>"] }, subscribe: ["orders.>"] } }
    ]
    exports: [ { stream: "orders.paid" } ]
  }
  BILLING: {
    users: [ { user: billing, password: billing-pw } ]
    imports: [ { stream: { account: SHOP, subject: "orders.paid" } } ]
  }
}
EOF
nats_up "$NATS_RUN/secure.conf"
mon /accountz '.accounts | sort | join(" ")'
```

예상 출력:

<!-- lab: expect -->
```text
$G $SYS BILLING SHOP
```

`$G`(전역)와 `$SYS`(시스템)는 서버가 기본으로 만드는 계정입니다.

### LAB 6-2. 인증 실패와 권한 위반

<!-- lab: allow-fail -->
```bash
nt pub orders.new x
nt --user order-svc --password wrong pub orders.new x
nt --user order-svc --password order-pw pub orders.new ok
nt --user order-svc --password order-pw pub billing.invoice x
nt --user reader --password reader-pw pub orders.new fake
```

예상 출력:

<!-- lab: expect -->
```text
비동기 오류: nats: 'Authorization Violation'
오류: Error: nats: 'Authorization Violation'
비동기 오류: nats: 'Authorization Violation'
오류: Error: nats: 'Authorization Violation'
보냄 1건 → orders.new
비동기 오류: nats: permissions violation for publish to "billing.invoice"
비동기 오류: nats: permissions violation for publish to "orders.new"
```

인증 실패는 연결 자체가 거부되고, 권한 위반은 연결된 상태에서 그 메시지만 거부됩니다. 서버가 보낸 오류는 **비동기 오류 콜백**으로 옵니다.

### LAB 6-3. 계정 격리와 export/import

같은 계정의 reader와 다른 계정의 billing이 같은 패턴 `orders.>`를 구독합니다.

```bash
bgrun rd nt --user reader --password reader-pw sub 'orders.>' --timeout 3 --tag 'SHOP/reader'
bgrun bl nt --user billing --password billing-pw sub 'orders.>' --timeout 3 --tag 'BILLING/billing'
nt --user order-svc --password order-pw pub orders.new o-1
nt --user order-svc --password order-pw pub orders.paid o-1
nt --user billing --password billing-pw pub orders.new from-billing
bgwait rd; bgwait bl
```

예상 출력:

<!-- lab: expect -->
```text
보냄 1건 → orders.new
보냄 1건 → orders.paid
보냄 1건 → orders.new
[SHOP/reader] orders.new: o-1
[SHOP/reader] orders.paid: o-1
[SHOP/reader] 받음 2건
[BILLING/billing] orders.paid: o-1
[BILLING/billing] orders.new: from-billing
[BILLING/billing] 받음 2건
```

| 확인할 점 | 이유 |
| --- | --- |
| billing은 SHOP의 메시지 중 `orders.paid`만 받음 | SHOP이 export하고 BILLING이 import한 서브젝트만 계정 경계를 넘음 |
| billing이 보낸 `orders.new`는 billing 자신만 받음 | BILLING 계정 안의 `orders.new`는 SHOP의 `orders.new`와 이름만 같은 다른 서브젝트. reader에게 가지 않음 |
| reader는 두 건 다 받음 | 같은 계정 SHOP이고 구독 권한 `orders.>` |

### LAB 6-4. JetStream 관리 권한과 계정 한도

<!-- lab: allow-fail -->
```bash
export NATS_USER=shop-admin NATS_PASSWORD=admin-pw
nt account
nt stream add ORDERS --subjects 'orders.>' | head -1
nt stream add AUDIT --subjects 'audit.>'
unset NATS_USER NATS_PASSWORD
nt --user order-svc --password order-pw js pub orders.new o-2
nt --user order-svc --password order-pw stream info ORDERS
nt --user billing --password billing-pw account
```

예상 출력:

<!-- lab: expect -->
```text
JetStream 계정: streams=0 consumers=0 memory=0 storage=0
  한도: max_memory=0 max_storage=1000000 max_streams=1 max_consumers=4
stream ORDERS: subjects=orders.> storage=file retention=limits replicas=1
오류: maximum number of streams reached (code=400, err_code=10027)
PubAck stream=ORDERS seq=1
비동기 오류: nats: permissions violation for publish to "$js.api.stream.info.orders"
오류: $JS.API.STREAM.INFO.ORDERS 시간 초과(3s)
오류: JetStream not enabled for account (code=503, err_code=10039)
```

| 결과 | 뜻 |
| --- | --- |
| `max_streams=1`에 막힘 | 계정 한도는 서버 전체가 아니라 **계정마다** 적용 |
| order-svc의 JetStream 발행은 성공 | 발행 서브젝트 `orders.new`와 PubAck를 받을 `_INBOX.>`가 허용돼 있음 |
| order-svc의 `stream info`는 거부 | 관리 요청은 `$JS.API.STREAM.INFO.ORDERS`로 발행하는 것이고 그 권한이 없음(오류 문구는 nats-py가 소문자로 바꿔 출력). 응답이 오지 않으니 요청은 시간 초과로 끝남 |
| BILLING은 JetStream 없음 | 설정에 `jetstream` 블록이 없는 계정은 JetStream을 못 씀 |

서비스 계정에는 업무 서브젝트 발행만, 운영 계정에만 `$JS.API.>`를 주는 식으로 **데이터 권한과 관리 권한을 나눕니다.**

### LAB 6-5. 운영 지표 읽기

연결 두 개를 띄워 두고 모니터링 엔드포인트를 읽습니다.

```bash
bgrun c1 nt --user reader --password reader-pw --conn-name dashboard sub 'orders.>' --timeout 2
bgrun c2 nt --user billing --password billing-pw --conn-name invoicer sub 'orders.paid' --timeout 2
mon /varz '{connections, slow_consumers, max_payload, auth_required}'
mon '/connz?sort=cid&auth=true' '.connections[] | {name, account, authorized_user, subscriptions}'
mon '/jsz?accounts=true&streams=true' '.account_details[] | {name, streams: [.stream_detail[].name]}'
mon /healthz
bgwait c1 > /dev/null; bgwait c2 > /dev/null
```

예상 출력:

<!-- lab: expect -->
```text
{"connections":2,"slow_consumers":0,"max_payload":1048576,"auth_required":true}
{"name":"dashboard","account":"SHOP","authorized_user":"reader","subscriptions":1}
{"name":"invoicer","account":"BILLING","authorized_user":"billing","subscriptions":1}
{"name":"SHOP","streams":["ORDERS"]}
{"status":"ok"}
```

| 엔드포인트 | 운영에서 보는 값 |
| --- | --- |
| `/varz` | `connections`(현재)·`total_connections`(누적)·`slow_consumers`·`in_msgs`/`out_msgs`·`mem`·`cpu` |
| `/connz` | 연결별 계정·사용자(`auth=true`일 때)·구독 수·`pending_bytes`(서버 쓰기 버퍼)·`rtt`. 느린 구독자 후보 찾기 |
| `/jsz` | 계정·스트림별 메시지·바이트·소비자. 디스크 사용 추이 |
| `/healthz` | 로드 밸런서·쿠버네티스 준비 상태 검사 |

Prometheus로 수집할 때는 이 엔드포인트를 읽어 지표로 바꾸는 공식 `prometheus-nats-exporter`를 씁니다.

### LAB 6-6. 처리량 감 잡기

인증 없는 서버로 돌아가 128바이트 메시지 5만 건을 보내는 시간을 잽니다. 결과는 컴퓨터마다 다르므로 비교하지 않습니다.

```bash
nats_reset
time nt pub bench.x - --size 128 --count 50000
mon /varz '.in_msgs'
```

출력 예시:

```text
보냄 50000건 → bench.x

real	0m0.712s
user	0m0.540s
sys	0m0.060s
50000
```

이 숫자는 **파이썬 클라이언트 하나가 보내는 속도**이지 서버 한계가 아닙니다. 용량을 잴 때는 발행자·구독자 수, 메시지 크기, JetStream 여부(PubAck 대기), 복제본 수를 고정하고 지연 시간 분포(p50·p99)와 오류·`slow_consumers`를 함께 기록합니다. 공식 도구는 `nats bench`입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 권한 위반은 비동기 오류 | 발행 함수는 서버 응답을 기다리지 않음 | 오류 콜백 등록, 서버 로그 감시 |
| 계정 사이는 export/import만 | 계정은 완전 분리 | 공유 서브젝트를 명시적으로 선언. 테넌트는 계정으로 분리 |
| 설정 파일 사용자 추가는 재적재 필요 | 서버가 설정을 읽어야 반영 | `nats-server --signal reload`, 사용자가 자주 바뀌면 운영자(JWT) 모드 |
| 평문 비밀번호 설정 | 파일 유출 시 노출 | bcrypt 해시(`nats server passwd`), NKey·JWT 권장 |
| 127.0.0.1 밖으로 열면 TLS 필요 | 비밀번호와 데이터가 평문 전송 | `tls {}` 블록, 클라이언트 인증서 검증 |
| 모니터링 포트에는 인증이 없음 | HTTP 엔드포인트는 읽기 전용이지만 연결·계정 정보가 보임 | 내부망에만 바인딩, 앞단 프록시로 보호 |
| `$JS.API.>` 권한은 스트림 삭제까지 포함 | 관리 API 전체 | 서비스 사용자에게는 업무 서브젝트만, 필요하면 `$JS.API.STREAM.INFO.*`처럼 좁게 |
| JetStream 한도는 계정 단위 | 계정마다 저장 공간을 나눔 | 계정별 `max_file`을 디스크 용량에 맞춰 합산 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `Authorization Violation` | 사용자·비밀번호 오류, 계정 미설정 | 서버 로그, 설정 `users` |
| 발행했는데 아무도 못 받음 + 비동기 오류 | 발행 권한 없음 | 오류 콜백 메시지 `permissions violation for publish to` |
| 다른 서비스가 보낸 메시지가 안 보임 | 서로 다른 계정 | `mon '/connz?sort=cid&auth=true'` 출력의 `account` 칸 |
| `JetStream not enabled for account` | 계정 설정에 `jetstream` 없음 | `mon '/jsz?accounts=true'` |
| `maximum number of streams reached` | 계정 `max_streams` 도달 | `nt account`의 한도 |
| 요청·응답이 안 됨(권한 있는 계정) | 응답자가 `_INBOX.>` 발행 권한 없음 | 응답자 권한에 `allow_responses: true` |

## 확인 문제

1. 같은 계정 안에서 권한으로 고객사를 나누는 것과 계정으로 나누는 것은 어떻게 다른가요?
2. LAB 6-4에서 order-svc는 JetStream 발행은 되는데 `stream info`는 안 됐습니다. 왜인가요?
3. BILLING 계정이 SHOP의 `orders.paid`를 받으려면 양쪽에 무엇이 필요한가요?
4. 권한 위반으로 메시지가 버려졌는데 애플리케이션 로그에는 아무것도 없었습니다. 무엇을 놓쳤나요?

<details>
<summary>답 보기</summary>

1. 같은 계정은 서브젝트 공간을 공유하므로 권한 설정의 와일드카드 실수 하나로 다른 고객 데이터가 보일 수 있습니다. 계정은 서브젝트 공간 자체가 분리되어 export/import로 연 것만 건너갑니다.
2. JetStream 발행은 업무 서브젝트(`orders.new`) 발행이라 허용됐고, `stream info`는 `$JS.API.STREAM.INFO.ORDERS` 서브젝트로 보내는 요청이라 그 발행 권한이 없어 거부됐습니다.
3. SHOP에 `exports: [{stream: "orders.paid"}]`, BILLING에 `imports: [{stream: {account: SHOP, subject: "orders.paid"}}]`가 모두 있어야 합니다.
4. 권한 위반은 서버가 비동기 `-ERR`로 알리므로 클라이언트 오류 콜백을 등록하고 로그로 남겨야 합니다. 발행 함수는 예외를 던지지 않습니다.

</details>
