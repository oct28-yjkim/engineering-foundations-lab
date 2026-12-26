# 06. PKI 딥다이브: 우리만의 인증서 발급소 만들기

[← 05 Transit](05-transit.md) · [코스 홈](../../README.md) · [다음: 07 감사 로그·Agent →](07-audit-agent.md)

[용어 사전](glossary.md) · [Vault PKI 문서](https://developer.hashicorp.com/vault/docs/secrets/pki) · [OpenBao PKI 문서](https://openbao.org/docs/secrets/pki/)

사내 서비스가 TLS로 통신하려면 접속한 서버가 맞는지 확인할 인증서가 필요합니다. **PKI 엔진**으로 몇 시간만 유효한 인증서를 발급하고, 만료 전에 폐기한 인증서가 폐기 목록(CRL)에 올라오는지 확인합니다.

이 강의를 마치면:

- 루트 CA → 중간 CA → 서버 인증서로 이어지는 신뢰 사슬을 그림으로 설명합니다.
- role로 "어떤 도메인에, 최대 몇 시간짜리"를 제한하고 거절되는 요청을 직접 봅니다.
- `openssl verify`로 사슬을 검증하고, 폐기 후 CRL 검사에서 실패하는 것을 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 인증서 | 신분증 | 특정 공개 키가 `api.lab.internal` 같은 도메인에 속한다는 사실을 인증 기관이 서명해 확인한 문서입니다. |
| CA (인증 기관) | 신분증 발급 기관 | 인증서를 발급하고 서명하는 기관입니다. 클라이언트는 이 서명을 검증합니다. |
| 루트 CA | 정부 본청 | 스스로 서명한 최상위 CA. 거의 안 쓰고 깊이 보관 |
| 중간 CA (intermediate) | 구청 | 루트가 서명해 준 CA. 실제 발급은 여기서 |
| CSR | 발급 신청서 | 공개키와 이름을 담아 "서명해 주세요" 하는 요청 |
| issuer | 발급 기관 목록의 한 줄 | 한 PKI 마운트 안의 CA 인증서+키 묶음. 여러 개 둘 수 있음 |
| role | 발급 규정 | "lab.internal 하위 도메인만, 최대 72시간" 같은 규칙 |
| TTL | 유효기간 | 인증서 만료까지 남은 시간 |
| revoke | 신분증 정지 | 만료 전에 무효 처리 |
| CRL | 정지된 신분증 명단 | 만료 전에 폐기된 인증서의 일련번호 목록입니다. 인증 기관이 서명해 배포합니다. |
| tidy | 서류 정리 | 만료된 인증서 기록을 저장소에서 지움 |
| ACME | 자동 발급 창구 | Let's Encrypt와 같은 프로토콜. certbot 같은 도구로 자동 발급·갱신 |

핵심은 **짧게 발급하고 자주 바꾼다**는 점입니다. 인증서가 24시간 뒤 만료되면, 유출돼도 피해 시간이 짧고 폐기 목록에 의존할 일이 줄어듭니다.

## 2. 구조: 신뢰 사슬과 마운트

**그림 6-1. 논리 구조: 루트·중간 CA 신뢰 사슬과 마운트**

```mermaid
flowchart TB
    subgraph M1["마운트 pki/ (루트, max 10년)"]
        R["issuer: Lab Root CA<br/>자체 서명"]
    end
    subgraph M2["마운트 pki_int/ (중간, max 5년)"]
        I["issuer: Lab Intermediate CA"]
        RO["role: web<br/>allowed_domains=<br/>lab.internal<br/>max_ttl=72h"]
        CRL["CRL · 발급 기록"]
    end
    R -- "CSR에 서명" --> I
    RO --> I
    I -- "발급 (1h~72h)" --> L["api.lab.internal 인증서"]
    I --> CRL
    C["클라이언트<br/>루트 CA만 신뢰"] -. "leaf → 중간 → 루트 확인" .-> L
```

**그림 6-2a. 물리 구조: 서버 인증서를 발급할 때**

```mermaid
flowchart TB
    W["api.lab.internal"] -->|"issue 요청"| P["서버 컨테이너<br/>pki · pki_int"]
    P -->|"서명에 사용"| K[("CA 개인 키")]
    P -->|"기록"| C[("발급 내역 · CRL")]
    P -->|"발급 결과"| L[("웹 서버<br/>인증서와 개인 키")]
```

웹 서버는 유효기간이 1~72시간인 인증서와 그 키를 보관합니다. CA 개인 키는 발급 서버의 저장소에 남습니다.

**그림 6-2b. 물리 구조: 클라이언트가 서버를 확인할 때**

```mermaid
flowchart TB
    C["클라이언트 · curl"] -->|"TLS 연결"| W["api.lab.internal<br/>포트 443"]
    W -->|"읽기"| L[("서버 인증서와 개인 키")]
    C -->|"인증서 체인 확인"| R[("신뢰 저장소<br/>Lab Root CA")]
```

클라이언트의 신뢰 저장소에는 Lab Root CA만 넣습니다.

| 구성 | 하는 일 | 확인 방법 |
| --- | --- | --- |
| PKI 마운트 | CA 하나 이상을 담는 엔진. 루트와 중간을 다른 마운트에 둠 | `api GET sys/mounts/pki_int` |
| `max_lease_ttl` (마운트) | 이 마운트가 발급할 수 있는 최대 유효기간 | `sys/mounts/<m>/tune` |
| issuer | CA 인증서와 키. 기본 issuer가 발급에 쓰임 | `api LIST pki_int/issuers` |
| role | 발급 규칙 (도메인, TTL, 키 종류) | `api GET pki_int/roles/web` |
| config/urls | 인증서에 넣을 CA·CRL 주소 | `api GET pki/config/urls` |
| 인증서 저장소 | 발급 기록(일련번호). tidy로 정리 | `api LIST pki_int/certs` |

## 3. 동작 흐름: 발급부터 폐기까지

**그림 6-3. 동작 흐름: 발급부터 폐기까지**

```mermaid
sequenceDiagram
    autonumber
    participant S as 서비스(api)
    participant P as pki_int
    participant C as 클라이언트
    S->>P: POST pki_int/issue/web {common_name, ttl}
    P->>P: role 검사 (도메인, max_ttl)
    P->>P: 키 생성 · 중간 CA로 서명 · 일련번호 기록
    P-->>S: certificate + private_key + ca_chain
    S->>C: TLS 핸드셰이크 (leaf + 중간 인증서)
    C->>C: 루트까지 서명 확인 · 만료 확인
    Note over S,P: 키 유출 의심
    S->>P: POST pki_int/revoke {serial_number}
    P->>P: CRL 재생성
    C->>P: GET pki_int/crl
    C->>C: 일련번호가 CRL에 있음 → 거절
```

`issue`는 **개인키를 서버가 만들어서 돌려줍니다.** 개인키를 밖에서 만들고 싶으면 `sign/<role>`에 CSR을 보냅니다.

## 4. 기능 한눈에

| 기능 | API | 메모 |
| --- | --- | --- |
| 루트 CA 생성 | `POST pki/root/generate/internal` | `internal`은 키를 안 돌려줌, `exported`는 돌려줌 |
| 중간 CA CSR | `POST pki_int/intermediate/generate/internal` | |
| CSR 서명 | `POST pki/root/sign-intermediate` | 루트 마운트에서 |
| 서명된 인증서 넣기 | `POST pki_int/intermediate/set-signed` | |
| role | `POST pki_int/roles/<r>` | `allowed_domains`, `allow_subdomains`, `max_ttl`, `key_type` |
| 발급 | `POST pki_int/issue/<r>` | 키+인증서 |
| CSR로 발급 | `POST pki_int/sign/<r>` | 키는 내가 보관 |
| 폐기 | `POST pki_int/revoke` | 일련번호 |
| CRL·CA 받기 | `GET pki_int/crl/pem`, `GET pki/ca/pem` | 토큰 없이 읽을 수 있음 |
| 정리 | `POST pki_int/tidy` | 만료 + `safety_buffer` 지난 기록 삭제 |
| ACME | `POST pki_int/config/acme {"enabled":true}` | `pki_int/acme/directory` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　발급 대상과 역할의 허용 범위 → 인증서의 대상 이름과 유효 기간

1. **Skydive에 요청** “이 실습에서 ‘발급 대상과 역할의 허용 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. 루트 CA’입니다.
3. **결과 확인** **인증서의 대상 이름과 유효 기간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** 루트 CA로 서버 인증서를 직접 발급하지 않고 중간 CA를 두는 이유는?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

예상 출력은 OpenBao 2.7.3, Vault 2.2.2에서 실측했습니다. 일련번호·날짜는 실행마다 다릅니다. `openssl`이 필요합니다 (`sudo apt install -y openssl` 또는 `sudo dnf install -y openssl`).

```bash
export PRODUCT=openbao   # 또는 vault
source secrets-management/shared/labs/env.sh
lab_up
mkdir -p /tmp/pki-lab && cd /tmp/pki-lab
```

`cd` 이후에도 `api` 함수는 그대로 쓸 수 있습니다.

### LAB 6-1. 루트 CA

```bash
api POST sys/mounts/pki '{"type":"pki","config":{"max_lease_ttl":"87600h"}}'
api POST pki/root/generate/internal '{"common_name":"Lab Root CA","ttl":"87600h","issuer_name":"root-2026"}' \
  | jq -r .data.certificate > root.pem
openssl x509 -in root.pem -noout -subject -issuer -dates
api POST pki/config/urls "{\"issuing_certificates\":\"http://$LAB_NAME:8200/v1/pki/ca\",\"crl_distribution_points\":\"http://$LAB_NAME:8200/v1/pki/crl\"}" | jq -c '.data.crl_distribution_points'
```

예상 출력:

<!-- lab: expect -->
```text
subject=CN = Lab Root CA
issuer=CN = Lab Root CA
notBefore=Dec  6 08:32:16 2026 GMT
notAfter=Dec  3 08:32:46 2036 GMT
["http://seclab-openbao:8200/v1/pki/crl"]
```

subject와 issuer가 같으면 자체 서명(루트)입니다.

### LAB 6-2. 중간 CA

```bash
api POST sys/mounts/pki_int '{"type":"pki","config":{"max_lease_ttl":"43800h"}}'
api POST pki_int/intermediate/generate/internal '{"common_name":"Lab Intermediate CA"}' | jq -r .data.csr > int.csr
head -1 int.csr
api POST pki/root/sign-intermediate "$(jq -n --rawfile csr int.csr '{csr:$csr,ttl:"43800h"}')" \
  | jq -r .data.certificate > int.pem
openssl x509 -in int.pem -noout -subject -issuer
api POST pki_int/intermediate/set-signed "$(jq -n --rawfile c int.pem '{certificate:$c}')" | jq -c '.data.imported_issuers|length'
```

예상 출력:

<!-- lab: expect -->
```text
-----BEGIN CERTIFICATE REQUEST-----
subject=CN = Lab Intermediate CA
issuer=CN = Lab Root CA
1
```

중간 CA의 개인키는 `pki_int` 안에서 만들어져 밖으로 나오지 않았습니다. 루트는 CSR에 서명만 했습니다.

### LAB 6-3. role 만들고 발급하기

```bash
api POST pki_int/roles/web '{"allowed_domains":"lab.internal","allow_subdomains":true,"max_ttl":"72h","ttl":"24h"}' \
  | jq -c '.data|{allowed_domains,allow_subdomains,max_ttl,ttl,key_type}'
api POST pki_int/issue/web '{"common_name":"api.lab.internal","ttl":"1h"}' > leaf.json
jq -c '.data|{serial_number,expiration,private_key_type,ca_chain_len:(.ca_chain|length)}' leaf.json
jq -r .data.certificate leaf.json > leaf.pem
openssl x509 -in leaf.pem -noout -subject -issuer -dates -ext subjectAltName
```

예상 출력:

<!-- lab: expect -->
```text
{"allowed_domains":["lab.internal"],"allow_subdomains":true,"max_ttl":259200,"ttl":86400,"key_type":"rsa"}
{"serial_number":"18:5b:47:9a:0a:c2:f1:c8:e4:4f:0b:82:63:b1:7f:db:27:c4:26:6c","expiration":1796549566,"private_key_type":"rsa","ca_chain_len":1}
subject=CN = api.lab.internal
issuer=CN = Lab Intermediate CA
notBefore=Dec  6 08:32:17 2026 GMT
notAfter=Dec  6 09:32:46 2026 GMT
X509v3 Subject Alternative Name:
    DNS:api.lab.internal
```

`max_ttl` 259200초 = 72시간. 응답에 `private_key`도 들어 있으니 `leaf.json`은 실습 후 지웁니다.

### LAB 6-4. 신뢰 사슬 검증

<!-- lab: expect-fail -->
```bash
openssl verify -CAfile root.pem -untrusted int.pem leaf.pem
openssl verify -CAfile root.pem leaf.pem
```

예상 출력:

<!-- lab: expect -->
```text
leaf.pem: OK
CN = api.lab.internal
error 20 at 0 depth lookup: unable to get local issuer certificate
error leaf.pem: verification failed
```

클라이언트가 루트만 믿더라도, 서버가 중간 인증서를 함께 보내야 검증이 됩니다. 두 번째 명령이 "서버가 중간 인증서를 안 보낸" 상황입니다.

### LAB 6-5. role이 막는 요청

```bash
api POST pki_int/issue/web '{"common_name":"evil.example.com"}' | jq -c .
api POST pki_int/issue/web '{"common_name":"api.lab.internal","ttl":"100h"}' | jq -c '.warnings'
```

예상 출력 (OpenBao):

<!-- lab: expect -->
```text
{"errors":["common name evil.example.com not allowed by this role"]}
["TTL \"100h0m0s\" is longer than permitted maxTTL \"72h0m0s\", so maxTTL is being used"]
```

허용 도메인 밖은 거절, 너무 긴 TTL은 **거절이 아니라 72시간으로 깎아서** 발급합니다. Vault는 같은 경고가 두 번 들어 있습니다.

### LAB 6-6. 폐기와 CRL

```bash
SER=$(jq -r .data.serial_number leaf.json); echo "$SER"
api POST pki_int/revoke "{\"serial_number\":\"$SER\"}" | jq -c '.data|{state,revocation_time_rfc3339}'
curl -s --noproxy '*' "$ADDR/v1/pki_int/crl/pem" > crl.pem
openssl crl -in crl.pem -noout -text | grep -E "Issuer|Serial Number|Revocation Date" | head -3
openssl verify -crl_check -CRLfile crl.pem -CAfile root.pem -untrusted int.pem leaf.pem
api LIST pki_int/certs/revoked | jq -c .data.keys
```

예상 출력:

<!-- lab: expect -->
```text
18:5b:47:9a:0a:c2:f1:c8:e4:4f:0b:82:63:b1:7f:db:27:c4:26:6c
{"state":"revoked","revocation_time_rfc3339":"2026-12-06T08:32:47.189326976Z"}
        Issuer: CN = Lab Intermediate CA
    Serial Number: 185B479A0AC2F1C8E44F0B8263B17FDB27C4266C
        Revocation Date: Dec  6 08:32:47 2026 GMT
CN = api.lab.internal
error 23 at 0 depth lookup: certificate revoked
error leaf.pem: verification failed
["18:5b:47:9a:0a:c2:f1:c8:e4:4f:0b:82:63:b1:7f:db:27:c4:26:6c"]
```

같은 인증서인데 CRL을 확인하는 클라이언트는 이제 거절합니다. CRL을 **확인하지 않는** 클라이언트는 만료 때까지 계속 받아들입니다. 그래서 짧은 TTL이 중요합니다.

### LAB 6-7. 짧은 인증서와 tidy

```bash
api POST pki_int/issue/web '{"common_name":"short.lab.internal","ttl":"5s"}' | jq -r .data.serial_number
api LIST pki_int/certs | jq '.data.keys|length'
sleep 8
api POST pki_int/tidy '{"tidy_cert_store":true,"tidy_revoked_certs":true,"safety_buffer":"1s"}' | jq -c .warnings
sleep 3
api GET pki_int/tidy-status | jq -c '.data|{state,cert_store_deleted_count,revoked_cert_deleted_count}'
api LIST pki_int/certs | jq '.data.keys|length'
```

예상 출력:

<!-- lab: expect -->
```text
2c:c9:c7:37:98:3f:b5:fe:5b:cf:5d:82:f8:91:ae:3e:58:79:86:cb
3
["Tidy operation successfully started. Any information from the operation will be printed to OpenBao's server logs."]
{"state":"Finished","cert_store_deleted_count":1,"revoked_cert_deleted_count":0}
2
```

5초짜리 인증서 기록 1개가 지워졌습니다. 폐기한 1시간짜리는 아직 만료 전이라 남아 있습니다. 운영에서는 `safety_buffer`를 기본 72시간처럼 넉넉히 두고 `auto-tidy`로 주기 실행합니다.

### LAB 6-8. ACME 켜 보기

```bash
api POST pki_int/config/cluster "{\"path\":\"http://$LAB_NAME:8200/v1/pki_int\",\"aia_path\":\"http://$LAB_NAME:8200/v1/pki_int\"}" >/dev/null
api POST sys/mounts/pki_int/tune '{"allowed_response_headers":["Last-Modified","Location","Replay-Nonce","Link"],"passthrough_request_headers":["If-Modified-Since"]}'
api POST pki_int/config/acme '{"enabled":true}' | jq -c '.data|{enabled}'
curl -s --noproxy '*' "$ADDR/v1/pki_int/acme/directory" | jq -c keys
```

예상 출력:

<!-- lab: expect -->
```text
{"enabled":true}
["keyChange","meta","newAccount","newNonce","newOrder","revokeCert"]
```

이 주소(`.../v1/pki_int/acme/directory`)를 certbot·cert-manager에 넣으면 사람이 손대지 않고 발급·갱신합니다. 실제 발급은 도메인 소유 확인(HTTP-01 등)을 위해 ACME 서버가 그 도메인에 접속할 수 있어야 해서 이 LAB에서는 디렉터리 확인까지만 합니다.

### 정리

```bash
cd - >/dev/null; rm -rf /tmp/pki-lab
lab_down
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 인증서 TTL은 CA 만료를 넘지 못함 | 중간 CA가 1년 남았으면 그 이상 발급 불가, 경고 또는 거절 | 중간 CA를 만료 훨씬 전에 새 issuer로 교체 |
| 발급 기록이 저장소에 쌓임 | 짧은 TTL로 대량 발급하면 저장소·Raft 스냅샷이 커짐 | auto-tidy, 또는 role에 `no_store:true`(이 경우 일련번호로 폐기 불가) |
| CRL은 클라이언트가 확인해야 효과 | 많은 클라이언트가 CRL을 안 봄 | 짧은 TTL(시간~일 단위)이 1차 방어 |
| CRL이 커지면 느려짐 | 폐기가 많으면 CRL 다운로드·재생성이 무거워짐 | tidy로 만료된 폐기 기록 제거, 필요하면 OCSP |
| `issue`는 개인키가 응답에 실림 | 응답 로그에 남으면 유출 | 개인키를 직접 만들려면 `sign` + CSR. 앱 쪽에서 응답 로깅 금지 |
| 루트 키를 서버 안에서 만들면 내보낼 수 없음 | 서버를 잃으면 루트도 잃음 | 루트는 오프라인 생성 후 import, 또는 스냅샷 백업(08 강의) |
| ACME는 외부 접근 필요 | ACME 서버와 대상 서버가 서로 닿아야 함 | 내부망 전용 도메인은 DNS-01 또는 API 직접 발급 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `common name ... not allowed by this role` | role의 `allowed_domains`, `allow_subdomains`, `allow_bare_domains` |
| 요청한 TTL보다 짧게 나옴 | 응답 `warnings`. role `max_ttl`, 마운트 `max_lease_ttl`, CA 남은 기간 |
| `unable to get local issuer certificate` | 중간 인증서(`ca_chain`)를 함께 보내는가, 클라이언트가 루트를 신뢰하는가 |
| 폐기했는데 접속됨 | 클라이언트가 CRL/OCSP를 확인하는가, 캐시된 CRL의 다음 갱신 시각 |
| `no default issuer currently configured` | `set-signed`를 했는가 (`api GET pki_int/config/issuers`) |
| ACME directory 404 | `config/acme` enabled, `config/cluster` path 설정 |

## 8. Vault와 OpenBao 차이

| 항목 | OpenBao 2.7.3 | Vault 2.2.2 Community | 실측 |
| --- | --- | --- | --- |
| 기본 PKI API (루트·중간·role·issue·revoke·CRL·tidy·ACME) | 같음 | 같음 | LAB 6-1~6-8 결과 동일 |
| TTL 초과 경고 | 1번 | 같은 경고가 2번 | LAB 6-5 |
| ML-DSA CA 키 | `key_type=mldsa` + `key_bits` 44/65/87 → 각각 ML-DSA-44/65/87 인증서 | `key_type=ml-dsa`로 생성됨. `key_bits` 값과 관계없이 ML-DSA-44로 생성됨 | 인증서 OID 2.16.840.1.101.3.4.3.17/18/19 확인 |
| 외부 KMS·HSM에 CA 키 보관 | KMS 플러그인 (2.7 신규) | Managed Keys (Enterprise) | 문서 확인, LAB 미실행 |
| 고급 기능 | 오픈소스에 포함 | CIEPS·공인 CA 연동 등은 Enterprise | 릴리스 노트 |

ML-DSA 인증서는 OpenSSL 3.5 이상에서만 검증됩니다. Ubuntu 24.04 기본 OpenSSL 3.0은 키 알고리즘을 OID 숫자로만 보여 줍니다.

## 더 보기

- [Vault PKI 엔진](https://developer.hashicorp.com/vault/docs/secrets/pki) · [PKI 설정 가이드(루트·중간)](https://developer.hashicorp.com/vault/docs/secrets/pki/setup)
- [OpenBao PKI 엔진](https://openbao.org/docs/secrets/pki/) · [OpenBao PKI 사용 고려사항(TTL·CRL·tidy)](https://openbao.org/docs/secrets/pki/considerations/)

## 확인 문제

1. 루트 CA로 서버 인증서를 직접 발급하지 않고 중간 CA를 두는 이유는?
2. 인증서 TTL을 24시간으로 두면 CRL이 필요 없을까요?
3. role의 `max_ttl`이 72h인데 앱이 `ttl=100h`를 요청했습니다. 결과는?
4. 하루 10만 건씩 1시간짜리 인증서를 발급합니다. 몇 주 뒤 무엇이 문제가 되고 어떻게 막나요?

<details><summary>답 보기</summary>

1. 발급 키가 유출되면 그 CA를 폐기하고 새로 만들어야 합니다. 중간 CA라면 루트로 새 중간 CA만 서명하면 되지만, 루트가 유출되면 모든 클라이언트의 신뢰 설정을 바꿔야 합니다. 루트는 거의 쓰지 않아야 안전합니다.
2. 필요성이 크게 줄지만 0은 아닙니다. 유출 직후 24시간 동안은 CRL/OCSP를 확인하는 클라이언트만 막을 수 있습니다. 대신 대부분의 운영은 "짧은 TTL + 필요 시 폐기"로 갑니다.
3. 거절되지 않고 72시간짜리로 발급되며 응답 `warnings`에 이유가 적힙니다.
4. 발급 기록이 저장소에 계속 쌓여 저장소와 스냅샷이 커지고 느려집니다. auto-tidy로 만료 기록을 정리하거나, 폐기할 일이 없는 용도라면 role에 `no_store:true`를 씁니다.

</details>
