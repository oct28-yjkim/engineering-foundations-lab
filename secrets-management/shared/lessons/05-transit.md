# 05. Transit 딥다이브: 키를 넘겨주지 않고 암호화하기

[← 04 Lease·동적 DB 계정](04-leases-dynamic-db.md) · [코스 홈](../../README.md) · [다음: 06 PKI →](06-pki.md)

[용어 사전](glossary.md) · [Vault Transit 문서](https://developer.hashicorp.com/vault/docs/secrets/transit) · [OpenBao Transit 문서](https://openbao.org/docs/secrets/transit/)

앱에 암호화 키를 저장하지 않고 데이터를 암호화하려면 **Transit**에 키 이름과 원문을 보냅니다. Transit은 지정한 키로 암호화한 결과를 돌려줍니다. 키를 교체한 뒤 기존 암호문을 앱에서 풀지 않고 새 키로 바꾸는 방법을 확인합니다.

이 강의를 마치면:

- "데이터는 앱 DB에, 키는 Vault/OpenBao에"라는 구조를 그림으로 설명합니다.
- 키 버전을 올리고(rotate) 옛 암호문을 새 버전으로 바꾸는(rewrap) 순서를 직접 실행합니다.
- 암호화·서명·HMAC·데이터 키가 각각 어떤 문제를 푸는지 구분합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Transit 엔진 | 금고 안에서만 일하는 번역가 | `transit/`에서 앱이 보낸 데이터를 암호화하거나 복호화합니다. 처리한 데이터는 저장하지 않습니다. |
| 이름 붙은 키 (named key) | 번역가가 쓰는 사전 이름 | 앱은 실제 키 값을 받지 않고 `transit/keys/orders`처럼 이름으로 사용할 키를 지정합니다. |
| 평문 base64 | 봉투에 넣기 좋게 접기 | API로 바이너리 데이터도 보낼 수 있도록 원문을 문자열로 바꾼 형식입니다. base64만으로는 원문을 보호할 수 없습니다. |
| 암호문 `vault:v1:...` | 봉투 겉에 적힌 사전 판 번호 | `v1`은 키 버전. 두 제품 모두 접두어가 `vault:` |
| rotate | 사전 새 판 찍기 | 새 키 버전 추가. 옛 버전도 남아서 옛 암호문은 그대로 풀림 |
| rewrap | 봉투만 새 판으로 바꿔 끼우기 | 평문을 앱에 보여 주지 않고 암호문을 최신 버전으로 다시 암호화 |
| min_decryption_version | "이 판 이전 봉투는 안 받음" | 이보다 낮은 버전의 암호문은 복호화 거절 |
| derived 키 | 고객마다 다른 열쇠를 같은 원본에서 깎기 | 요청마다 `context`를 넣어 키를 파생. 다른 context로는 못 품 |
| convergent 암호화 | 같은 글은 같은 봉투 | 같은 평문 + 같은 context → 같은 암호문. 검색·중복 제거용 |
| sign / verify | 도장 찍기 / 도장 확인 | 비대칭 키로 서명. 위조·변조 확인 |
| HMAC | 지문 | 키가 있어야 만들 수 있는 해시. 값 비교·무결성 확인 |
| datakey | 큰 짐은 직접 잠그고 열쇠만 금고에 | 앱이 로컬에서 쓸 데이터 키를 발급. 키 자체는 Transit 키로 암호화된 형태로 보관 |

핵심은 **앱 DB에는 암호문만, 키는 Transit 안에만** 있다는 점입니다. DB가 유출돼도 Transit 권한이 없으면 풀 수 없습니다.

## 2. 구조: Transit 안에는 무엇이 있나

**그림 5-1. 논리 구조: 앱·Transit·키링의 관계**

```mermaid
flowchart LR
    App["주문 서비스"] -- "평문(base64)" --> T
    T -- "vault:v2:암호문" --> App
    App -- "암호문 저장" --> DB[("주문 DB")]
    subgraph S["Vault / OpenBao"]
        P["ACL 정책<br/>transit/encrypt/orders 허용"]
        T["Transit 엔진"]
        K["키링 orders<br/>v1, v2, v3 ..."]
        B["barrier (저장 암호화)"]
        T --> K
        K --> B
    end
    P -.-> T
```

**그림 5-2. 물리 구조: 평문·암호문·키가 놓이는 곳**

```mermaid
flowchart TB
    subgraph APPH["앱 서버"]
        SVC["주문 서비스<br/>평문은 메모리에만"]
    end
    subgraph DBH["DB 서버"]
        DB[("주문 DB<br/>vault:v2:… 암호문 열")]
    end
    subgraph SRVH["서버 컨테이너"]
        TR["Transit 엔진"]
        KEYS[("키링 orders v1·v2·v3<br/>barrier로 암호화돼 저장")]
    end
    SVC -->|"encrypt · decrypt API"| TR
    TR -->|"키 사용 (밖으로 안 나감)"| KEYS
    SVC -->|"암호문만 저장"| DB
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class SVC,TR proc
    class DB,KEYS store
```

| 구성 | 하는 일 | 확인 방법 |
| --- | --- | --- |
| Transit 마운트 | 암호화 API 제공. 기본 경로 `transit/` | `api GET sys/mounts/transit` |
| 키링(keyring) | 한 이름 아래 여러 버전의 키 묶음 | `api GET transit/keys/<이름>` 의 `keys` |
| 키 설정 | `min_decryption_version`, `deletion_allowed`, `exportable`, `auto_rotate_period` | `transit/keys/<이름>/config` |
| 정책 | 엔드포인트별 허용. encrypt만 주고 decrypt는 안 주는 식으로 나눌 수 있음 | 02 강의의 ACL |
| barrier | 키링 자체는 저장소에 암호화되어 저장 | 01 강의의 seal |

## 3. 동작 흐름: 암호화 → 키 교체 → rewrap

**그림 5-3. 동작 흐름: 암호화 → 키 교체 → rewrap**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱
    participant T as Transit
    participant D as 앱 DB
    A->>T: POST transit/encrypt/orders {plaintext}
    T-->>A: vault:v1:...
    A->>D: 암호문 저장
    Note over T: 운영자가 rotate → 최신 v2
    A->>T: POST transit/encrypt/orders (새 데이터)
    T-->>A: vault:v2:...
    A->>D: 옛 행 읽기 (vault:v1:...)
    A->>T: POST transit/rewrap/orders {ciphertext v1}
    T-->>A: vault:v2:... (평문은 앱에 안 나감)
    A->>D: 암호문 교체
    Note over T: 모든 행이 v2가 되면 min_decryption_version=2
    A->>T: decrypt vault:v1:... → 400 (too old)
```

같은 Transit 키로도 권한을 나눌 수 있습니다.

| 역할 | 줄 권한 | 이유 |
| --- | --- | --- |
| 주문 접수 서비스 | `transit/encrypt/orders` update | 쓰기만 하면 됨 |
| 정산 서비스 | `transit/decrypt/orders` update | 읽어야 함 |
| 배치 rewrap 작업 | `transit/rewrap/orders` update | 평문을 보지 않고 버전만 올림 |
| 운영자 | `transit/keys/orders/rotate`, `.../config` update | 키 수명 관리 |

## 4. 기능 한눈에

| 기능 | API (`api` 함수 기준) | 언제 쓰나 |
| --- | --- | --- |
| 키 만들기 | `POST transit/keys/<k>` `{"type":"aes256-gcm96"}` (기본값) | 새 데이터 종류마다 키 하나 |
| 암호화·복호화 | `POST transit/encrypt/<k>`, `transit/decrypt/<k>` | 카드번호·주민번호 같은 필드 |
| 키 교체 | `POST transit/keys/<k>/rotate` | 정기 교체, 유출 의심 시 |
| 다시 감싸기 | `POST transit/rewrap/<k>` | 옛 암호문을 최신 버전으로 |
| 옛 버전 차단 | `POST transit/keys/<k>/config` `{"min_decryption_version":N}` | rewrap 완료 후 |
| 파생 키 | 키 생성 시 `{"derived":true}` + 요청마다 `context` | 고객·테넌트별 분리 |
| 같은 평문 → 같은 암호문 | `{"derived":true,"convergent_encryption":true}` | 암호화된 값으로 검색 |
| 서명·검증 | `POST transit/sign/<k>`, `transit/verify/<k>` (`ed25519`, `ecdsa-p256`, `rsa-2048` 등) | 문서·토큰 서명 |
| HMAC | `POST transit/hmac/<k>` | 원문을 남기지 않는 비교용 지문 |
| 데이터 키 | `POST transit/datakey/plaintext/<k>` 또는 `.../wrapped/<k>` | 대용량 파일 로컬 암호화 |
| 키 삭제 | `config` 에서 `deletion_allowed:true` 후 `DELETE transit/keys/<k>` | 실수 삭제 방지 장치 해제 후에만 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　암호화 요청에 사용한 키 버전 → 변환 전후의 형식과 정상 복호화 여부

1. **Skydive에 요청** “이 실습에서 ‘암호화 요청에 사용한 키 버전’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. 엔진 켜고 키 만들기’입니다.
3. **결과 확인** **변환 전후의 형식과 정상 복호화 여부**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 키를 rotate한 다음 날 바로 min&#95;decryption&#95;version을 최신 버전으로 올렸습니다. 어떤 일이 생기나요?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 시작합니다. 아래 예상 출력은 OpenBao 2.7.3과 Vault 2.2.2에서 실제로 실행한 값입니다. 암호문은 실행할 때마다 달라집니다.

```bash
export PRODUCT=openbao   # 또는 vault
source secrets-management/shared/labs/env.sh
lab_up
```

예상: `openbao 준비 완료: http://127.0.0.1:8200 (2.7.3)` (Vault는 `vault 준비 완료: ... (2.2.2)`)

### LAB 5-1. 엔진 켜고 키 만들기

```bash
api POST sys/mounts/transit '{"type":"transit"}'
code GET sys/mounts/transit
api POST transit/keys/orders '{}' >/dev/null
api GET transit/keys/orders | jq -c '.data|{type,latest_version,min_decryption_version,deletion_allowed,exportable,supports_encryption,supports_signing}'
```

예상 출력:

<!-- lab: expect -->
```text
200
{"type":"aes256-gcm96","latest_version":1,"min_decryption_version":1,"deletion_allowed":false,"exportable":false,"supports_encryption":true,"supports_signing":false}
```

기본 키는 AES-256-GCM이고 **삭제 불가, 내보내기 불가**로 시작합니다.

### LAB 5-2. 암호화와 복호화

```bash
PT=$(printf '카드번호 4111-1111-1111-1111' | base64 -w0); echo "$PT"
CT=$(api POST transit/encrypt/orders "{\"plaintext\":\"$PT\"}" | jq -r .data.ciphertext); echo "$CT"
api POST transit/decrypt/orders "{\"ciphertext\":\"$CT\"}" | jq -r .data.plaintext | base64 -d; echo
```

예상 출력:

<!-- lab: expect -->
```text
7Lm065Oc67KI7Zi4IDQxMTEtMTExMS0xMTExLTExMTE=
vault:v1:Lk0tMq3rpTZWGjUJVf4577ZmitltxLJI/M4hX9LBlMS3U+1I93GAFAbLe7eNqM646SMd+cDet6G5ELrk
카드번호 4111-1111-1111-1111
```

첫 줄은 base64일 뿐이라 누구나 되돌릴 수 있습니다. 둘째 줄이 진짜 암호문이고 `v1`이 키 버전입니다. macOS 기본 `base64`에는 `-w0`가 없으니 WSL2나 Linux에서 실행합니다.

### LAB 5-3. 키 교체와 rewrap

```bash
api POST transit/keys/orders/rotate | jq '.data.latest_version'
CT2=$(api POST transit/encrypt/orders "{\"plaintext\":\"$PT\"}" | jq -r .data.ciphertext); echo "${CT2:0:12}..."
api POST transit/decrypt/orders "{\"ciphertext\":\"$CT\"}" | jq -r .data.plaintext | base64 -d; echo
RW=$(api POST transit/rewrap/orders "{\"ciphertext\":\"$CT\"}" | jq -r .data.ciphertext); echo "${RW:0:12}..."
```

예상 출력:

<!-- lab: expect -->
```text
2
vault:v2:AXs...
카드번호 4111-1111-1111-1111
vault:v2:4Iu...
```

rotate 뒤 새 암호문은 `v2`, 옛 `v1` 암호문도 여전히 풀립니다. rewrap은 평문을 돌려주지 않고 `v1` 암호문을 `v2`로 바꿔 줍니다.

### LAB 5-4. 옛 버전 차단

```bash
api POST transit/keys/orders/config '{"min_decryption_version":2}' | jq '.data.min_decryption_version'
api POST transit/decrypt/orders "{\"ciphertext\":\"$CT\"}" | jq -c .
code POST transit/decrypt/orders "{\"ciphertext\":\"$CT\"}"
api POST transit/decrypt/orders "{\"ciphertext\":\"$RW\"}" | jq -r .data.plaintext | base64 -d; echo
```

예상 출력:

<!-- lab: expect -->
```text
2
{"errors":["ciphertext or signature version is disallowed by policy (too old)"]}
400
카드번호 4111-1111-1111-1111
```

rewrap하지 않은 `v1` 암호문은 이제 못 풉니다. **모든 행을 rewrap한 다음에** 올려야 하는 이유입니다.

### LAB 5-5. 삭제 보호와 내보내기 금지

```bash
api DELETE transit/keys/orders | jq -c .
api GET transit/export/encryption-key/orders | jq -c .
```

예상 출력:

<!-- lab: expect -->
```text
{"errors":["error deleting policy orders: deletion is not allowed for this key"]}
{"errors":["private key material is not exportable"]}
```

키를 지우면 그 키로 만든 암호문은 영원히 못 풉니다. 그래서 기본값이 삭제 금지입니다.

### LAB 5-6. 파생 키(derived)와 convergent 암호화

```bash
api POST transit/keys/tenant '{"derived":true}' >/dev/null
CA=$(printf 'tenant-a' | base64 -w0); CB=$(printf 'tenant-b' | base64 -w0)
T=$(api POST transit/encrypt/tenant "{\"plaintext\":\"$PT\",\"context\":\"$CA\"}" | jq -r .data.ciphertext)
api POST transit/decrypt/tenant "{\"ciphertext\":\"$T\",\"context\":\"$CB\"}" | jq -c .
api POST transit/decrypt/tenant "{\"ciphertext\":\"$T\"}" | jq -c '.errors[0][0:60]'

api POST transit/keys/conv '{"derived":true,"convergent_encryption":true}' >/dev/null
for i in 1 2; do api POST transit/encrypt/conv  "{\"plaintext\":\"$PT\",\"context\":\"$CA\"}" | jq -r '.data.ciphertext[0:24]'; done
for i in 1 2; do api POST transit/encrypt/orders "{\"plaintext\":\"$PT\"}" | jq -r '.data.ciphertext[0:24]'; done
```

예상 출력:

<!-- lab: expect -->
```text
{"errors":["cipher: message authentication failed"]}
"missing 'context' for key derivation; the key was created us"
vault:v1:2tWOA4Aak0IiQuJ
vault:v1:2tWOA4Aak0IiQuJ
vault:v2:maGRDfWSO3QO3Gg
vault:v2:ZaNnSC/OdzMZOBm
```

tenant-a용으로 암호화한 값은 tenant-b context로 풀리지 않습니다. convergent 키는 같은 입력에 같은 암호문을 내고(검색 가능), 일반 키는 매번 다른 암호문을 냅니다(패턴 노출 없음).

### LAB 5-7. 서명·HMAC·데이터 키

```bash
api POST transit/keys/signer '{"type":"ed25519"}' >/dev/null
M=$(printf '주문 #1001 승인' | base64 -w0)
SIG=$(api POST transit/sign/signer "{\"input\":\"$M\"}" | jq -r .data.signature); echo "${SIG:0:20}..."
api POST transit/verify/signer "{\"input\":\"$M\",\"signature\":\"$SIG\"}" | jq -c .data
M2=$(printf '주문 #1002 승인' | base64 -w0)
api POST transit/verify/signer "{\"input\":\"$M2\",\"signature\":\"$SIG\"}" | jq -c .data

api POST transit/hmac/orders "{\"input\":\"$M\"}" | jq -c .data
api POST transit/datakey/plaintext/orders '{}' | jq -c '.data|{plaintext_len:(.plaintext|length),ciphertext:(.ciphertext[0:12]),key_version}'
api POST transit/datakey/wrapped/orders '{}' | jq -c '.data|keys'
```

예상 출력:

<!-- lab: expect -->
```text
vault:v1:lczw4R8JxVG...
{"valid":true}
{"valid":false}
{"hmac":"vault:v2:guuAulVN/cy/SibYYj9Xm5exvRYgcv2yFZ6Cn48yVOQ="}
{"plaintext_len":44,"ciphertext":"vault:v2:HHN","key_version":2}
["ciphertext","key_version"]
```

- 내용을 한 글자 바꾸면 `valid:false`입니다.
- datakey `plaintext`는 base64로 된 32바이트 AES 키입니다. 앱은 이 키로 파일을 로컬에서 암호화하고 메모리에서 지운 뒤, `ciphertext`(감싼 키)만 파일 옆에 저장합니다. `wrapped`는 평문 키를 아예 돌려주지 않습니다.

### LAB 5-8. 양자내성 서명 키 (ML-DSA)

```bash
api POST transit/keys/pq-sign '{"type":"mldsa-65"}' | jq -c '.errors // .data.type'      # OpenBao 이름
api POST transit/keys/pq-sign2 '{"type":"ml-dsa","parameter_set":"65"}' | jq -c '.errors // .data.type'   # Vault 이름
S=$(api POST transit/sign/pq-sign "{\"input\":\"$M\"}" | jq -r '.data.signature // empty'); echo "서명 길이: ${#S}"
```

예상 출력 (OpenBao 2.7.3):

<!-- lab: expect -->
```text
"mldsa-65"
["unknown key type ml-dsa"]
서명 길이: 4421
```

출력 예시 (Vault 2.2.2 Community):

```text
["unknown key type mldsa-65"]
["key type ml-dsa is only available in enterprise versions of Vault"]
서명 길이: 0
```

ML-DSA 서명은 ed25519(약 100자)보다 40배 이상 깁니다. DB 열·헤더 크기를 함께 계획해야 합니다.

### LAB 5-9. 키 삭제 (정상 절차)

```bash
api POST transit/keys/orders/config '{"deletion_allowed":true}' | jq '.data.deletion_allowed'
code DELETE transit/keys/orders
code GET transit/keys/orders
```

예상: `true`, `204`, `404`.

### 정리

```bash
lab_down
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 키 삭제 = 데이터 삭제 | 그 키로 만든 암호문은 복구 불가 | `deletion_allowed`는 기본 false 유지. 삭제 전 해당 암호문이 남았는지 검색 |
| rotate만으로 옛 암호문이 바뀌지 않음 | DB에 `v1`이 계속 남음. 유출된 옛 키 버전으로 풀릴 수 있음 | rotate → 전체 rewrap 배치 → `min_decryption_version` 올림 순서로 |
| 요청마다 네트워크 왕복 | 행 수가 많은 배치는 느려짐 | `batch_input`으로 묶어 보내기, 큰 파일은 datakey로 로컬 암호화 |
| Transit 장애 = 복호화 불가 | 서버가 sealed거나 내려가면 앱이 데이터를 못 읽음 | HA 구성(08 강의), 앱 쪽 재시도·타임아웃 |
| 평문은 base64일 뿐 | 로그에 남은 base64 평문은 그대로 노출 | 요청 본문을 앱 로그에 남기지 않기. 감사 로그는 HMAC 처리됨(07 강의) |
| convergent는 같은 값이 드러남 | 같은 값을 가진 행이 몇 개인지 보임 | 검색이 꼭 필요한 필드에만, 테넌트별 context로 범위 제한 |
| 기본 키는 내보낼 수 없음 | 다른 시스템으로 키를 옮길 수 없음 | 처음부터 `exportable`이 필요한지 결정. 한번 켜면 끌 수 없음 |
| ML-DSA 서명은 큼 | 4KB 이상 서명이 열·HTTP 헤더 한도를 넘을 수 있음 | 저장 공간·전송 경로를 먼저 확인 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `illegal base64 data` | 평문을 base64로 바꿨는가. 줄바꿈이 섞이지 않게 `base64 -w0` |
| `cipher: message authentication failed` | derived 키에 다른 `context`를 넣었거나, 다른 키 이름으로 복호화 |
| `missing 'context' for key derivation` | derived 키인데 `context`를 빠뜨림 |
| `... disallowed by policy (too old)` | 암호문 버전이 `min_decryption_version`보다 낮음. 낮추거나 rewrap 누락 행 확인 |
| `deletion is not allowed for this key` | `config`에서 `deletion_allowed:true` 먼저 |
| 403 permission denied | 정책에 `transit/encrypt/<키>` 또는 `transit/decrypt/<키>`가 있는가 (경로 끝 키 이름까지) |
| `unknown key type` | 제품마다 키 타입 이름이 다름 (8절 표) |

## 8. Vault와 OpenBao 차이

| 항목 | OpenBao 2.7.3 | Vault 2.2.2 Community | 실측 |
| --- | --- | --- | --- |
| 기본 API·암호문 형식 | `transit/...`, `vault:vN:` | 같음 | LAB 5-1~5-7 결과 동일 |
| 키 정보 필드 | `soft_deleted` 포함 | `key_usages`, `latest_version_type` 포함 | `GET transit/keys/orders` |
| ML-DSA 서명 키 | `mldsa-44`, `mldsa-65`, `mldsa-87` 생성·서명·검증 가능 | `ml-dsa`는 Enterprise 전용 오류 | LAB 5-8 |
| 외부 키(HSM·KMS 보관 키) | KMS 플러그인으로 지원 (2.7 신규) | Enterprise 기능(Managed Keys) | 문서 확인, LAB 미실행 |
| 서버 로그 문구 | "OpenBao's server logs" | "Vault's server logs" | 경고 메시지 |

## 더 보기

- [Vault Transit 엔진](https://developer.hashicorp.com/vault/docs/secrets/transit) · [Transit API](https://developer.hashicorp.com/vault/api-docs/secret/transit)
- [OpenBao Transit 엔진](https://openbao.org/docs/secrets/transit/) · [OpenBao 2.7.0 릴리스 노트 (ML-DSA, External Keys)](https://openbao.org/community/release-notes/2-7-0/)

## 확인 문제

1. 키를 rotate한 다음 날 바로 `min_decryption_version`을 최신 버전으로 올렸습니다. 어떤 일이 생기나요?
2. 주문 접수 서비스가 해킹당했습니다. 이 서비스에 `encrypt`만 줬다면 공격자가 DB의 카드번호를 풀 수 있나요?
3. 회원 이메일을 암호화해 저장하되 "이 이메일로 가입한 회원이 있는가"를 검색해야 합니다. 어떤 키 설정을 쓰고, 무엇을 감수하나요?
4. 2GB 백업 파일을 Transit으로 암호화하려면 어떻게 하나요?

<details><summary>답 보기</summary>

1. 아직 rewrap하지 않은 옛 버전 암호문이 전부 `too old` 400으로 거절되어 읽을 수 없게 됩니다. rewrap 배치를 끝내고 남은 옛 버전 행이 0개인지 확인한 다음 올립니다.
2. 풀 수 없습니다. 복호화에는 `transit/decrypt/orders` 권한이 필요하고, 키 값은 Transit 밖으로 나오지 않습니다. 다만 공격자는 서비스가 살아 있는 동안 새 평문을 가로챌 수는 있습니다.
3. `derived:true, convergent_encryption:true` 키를 쓰고 같은 context로 암호화한 뒤 암호문끼리 비교합니다. 같은 값을 가진 행이 몇 개인지가 드러나는 점을 감수합니다.
4. `transit/datakey/plaintext/<키>`로 데이터 키를 받아 로컬에서 파일을 암호화하고, 평문 키는 버린 뒤 감싼 키(`ciphertext`)만 파일 옆에 저장합니다. 복호화할 때는 감싼 키를 `transit/decrypt`로 풀어 씁니다.

</details>
