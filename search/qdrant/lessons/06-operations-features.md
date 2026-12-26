# 06. 운영 기능 딥다이브 — strict mode·별칭·스냅샷·API 키

[← 05 Query API](05-query-api.md) · [학습 순서](../learning-path.md) · [다음: 07 분산 →](07-distributed.md)

[용어 사전](../glossary.md) · [공식 문서: Administration(strict mode)](https://qdrant.tech/documentation/ops-configuration/administration/) · [Collections(별칭)](https://qdrant.tech/documentation/manage-data/collections/#collection-aliases) · [Snapshots](https://qdrant.tech/documentation/snapshots/) · [Security](https://qdrant.tech/documentation/security/)

새 컬렉션을 만들 때마다 앱의 검색 주소까지 바꿔야 할까요? 앱이 **별칭**을 쓰면 별칭이 가리키는 컬렉션만 바꿔도 됩니다. 전환과 복구를 연습하고, 요청의 크기를 제한하는 설정과 접근 권한을 구분합니다.

이 강의를 마치면:

- strict mode 제한을 걸고 거부 메시지를 읽은 뒤, 제한을 끄지 않고 요청이나 인덱스를 고쳐 통과시킵니다.
- 별칭 두 개 작업을 한 요청에 넣어 원자적으로 전환하고 되돌립니다.
- 스냅샷을 만들어 **새 이름**으로 복원하고 ID·페이로드·검색 결과를 원본과 비교합니다.
- 인증 컨테이너에서 키 없음·읽기 전용 키·관리자 키·JWT의 허용과 거부를 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| strict mode | 놀이기구 탑승 제한 | 컬렉션 설정 `strict_mode_config`. 켜면 한도를 넘는 요청을 400으로 거부 |
| `max_query_limit` | 한 번에 꺼낼 수 있는 수 | 쿼리 `limit` 상한 |
| `unindexed_filtering_retrieve` | 인덱스 없는 조건 금지 | `false`면 페이로드 인덱스가 없는 필드로 필터하는 읽기를 거부 |
| 별칭(alias) | 문패 | 앱이 실제 컬렉션 이름 대신 쓰는 이름. 앱을 수정하지 않고도 연결된 컬렉션을 바꿀 수 있습니다. |
| 원자적 전환 | 문패를 한 번에 갈아 끼우기 | 별칭 삭제·생성을 한 요청에 넣으면 중간 상태 없이 바뀜 |
| 스냅샷(snapshot) | 상자 통째로 사진 찍기 | 컬렉션(샤드)의 데이터·설정을 `.snapshot` 파일 하나로 |
| 복원(recover) | 사진으로 상자 다시 만들기 | `PUT /collections/새이름/snapshots/recover` + 파일 위치 |
| API 키 | 출입증 | 요청 헤더 `api-key`. 관리자 키는 전부, 읽기 전용 키는 읽기만 |
| JWT RBAC | 방마다 다른 출입증 | 관리자 키로 서명한 토큰에 컬렉션별 권한(`r`·`rw`)을 적음. `Authorization: Bearer` |

## 2. 구조

### 2-1. 물리 구조

**그림 6-1. 물리 구조: 운영 LAB에서 쓰는 두 컨테이너와 스냅샷 위치**

```mermaid
flowchart TB
    CLI["호스트 터미널"]
    subgraph HOST["호스트 (Docker)"]
        subgraph Q1["컨테이너 qdrant (인증 없음)"]
            P1["qdrant :6333"]
            ST[("/qdrant/storage<br/>원본 · 복원본 컬렉션")]
            SN[("/qdrant/snapshots/C/<br/>C-…-날짜.snapshot")]
        end
        subgraph Q2["컨테이너 efl-qdrant-secure (인증 켬)"]
            P2["qdrant :6333<br/>API 키 · 읽기 전용 키 · JWT"]
        end
    end
    CLI -->|"HTTP 127.0.0.1:16333"| P1
    CLI -->|"HTTP 127.0.0.1:16336 + api-key"| P2
    P1 -->|"① 스냅샷 생성"| SN
    P1 -->|"② 같은 컨테이너 안 URL로 읽어 복원"| ST
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class P1,P2 proc
    class ST,SN store
    class CLI ext
```

| 구성 요소 | 하는 일 |
| --- | --- |
| `/qdrant/snapshots/<컬렉션>/` | 스냅샷 파일 저장 위치. 이 LAB은 별도 named volume이지만 **같은 호스트**라 호스트 장애 대비 백업이 아님 |
| 복원 URL `http://127.0.0.1:6333/...` | 복원하는 Qdrant **컨테이너 자신**의 주소. 호스트의 16333이 아님 |
| `efl-qdrant-secure` | `secure_up`이 띄우는 인증 전용 컨테이너(127.0.0.1:16336). 이 LAB의 고정 키는 학습용 |

### 2-2. 논리 구조

**그림 6-2. 논리 구조: 네 가지 장치가 막는 위치**

```mermaid
flowchart LR
    CL["클라이언트"] -->|"api-key 또는 JWT"| AUTH["인증·권한<br/>누가 · 어느 컬렉션 · 읽기/쓰기"]
    AUTH -->|"이름으로 요청"| AL["별칭 read_alias"]
    AL -->|"가리킴"| C1["컬렉션 v1"]
    AL -.->|"전환하면"| C2["컬렉션 v2"]
    C1 -->|"요청 검사"| SM["strict mode<br/>limit · 인덱스 없는 필터 · hnsw_ef"]
    C1 -.->|"스냅샷"| SNAP[("snapshot 파일")]
    SNAP -.->|"복원"| C3["컬렉션 restore"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class SNAP store
    class AUTH,SM ctrl
```

| 장치 | 막는 것 | 막지 못하는 것 |
| --- | --- | --- |
| strict mode | 비싼 요청 모양 | 권한 없는 사용자, 잘못된 필터 논리 |
| 별칭 | 클라이언트 설정 변경 없이 컬렉션 교체 | 데이터 복사, 새 임베딩 생성, 진행 중 요청 |
| 스냅샷 | 컬렉션 손상·실수 삭제 후 복원 | 스냅샷 이후의 쓰기, 별칭 설정, 다른 호스트로의 자동 보관 |
| API 키·JWT | 인증 안 된 접근, 컬렉션별 쓰기 | 키 유출, 평문 HTTP 도청(TLS 별도) |

## 3. 동작 흐름

### 3-1. 별칭으로 새 컬렉션 전환

**그림 6-3. 동작 흐름: 새 컬렉션 준비부터 전환·되돌리기까지**

```mermaid
sequenceDiagram
    autonumber
    participant OP as 운영자
    participant Q as Qdrant
    participant APP as 앱(별칭 read만 앎)
    OP->>Q: 컬렉션 v2 생성 · 데이터 적재
    OP->>Q: v2 검증(개수 · 정답 쿼리)
    APP->>Q: query read (아직 v1)
    OP->>Q: POST /collections/aliases [delete read, create read→v2]
    Q->>Q: 두 작업을 한 번에 적용
    APP->>Q: query read (이제 v2)
    alt 문제 발견
        OP->>Q: [delete read, create read→v1]
        APP->>Q: query read (다시 v1)
    end
    Note over OP,Q: v1은 확인 전까지 지우지 않음
```

### 3-2. 스냅샷과 복원

**그림 6-4. 동작 흐름: 스냅샷 만들고 새 이름으로 복원**

```mermaid
sequenceDiagram
    autonumber
    participant OP as 운영자
    participant Q as Qdrant
    participant F as /qdrant/snapshots
    OP->>Q: POST /collections/src/snapshots
    Q->>F: 세그먼트·WAL·설정을 묶어 .snapshot 파일
    Q-->>OP: name · size · checksum
    OP->>Q: PUT /collections/restore/snapshots/recover {location, checksum}
    Q->>F: location URL로 파일 읽기
    Q->>Q: checksum 확인 후 새 컬렉션 restore 생성
    Q-->>OP: true
    OP->>Q: restore의 개수 · ID · 쿼리를 src와 비교
```

## 4. 기능 한눈에

| 하고 싶은 것 | 요청 |
| --- | --- |
| strict mode 켜기 | `PATCH /collections/C` `{"strict_mode_config":{"enabled":true,"max_query_limit":100}}` |
| 인덱스 없는 필터 금지 | `"unindexed_filtering_retrieve":false` (쓰기 쪽은 `unindexed_filtering_update`) |
| 검색 폭·배치 크기 상한 | `"search_max_hnsw_ef":256`, `"upsert_max_batchsize":1000` |
| 별칭 목록 | `GET /aliases`, `GET /collections/C/aliases` |
| 별칭 만들기·전환 | `POST /collections/aliases` `{"actions":[{"delete_alias":...},{"create_alias":...}]}` |
| 스냅샷 만들기·목록·받기 | `POST`·`GET /collections/C/snapshots`, `GET .../snapshots/{name}` |
| 스냅샷 복원 | `PUT /collections/새이름/snapshots/recover` `{"location":"http://…","checksum":"…"}` |
| 파일 올려 복원 | `POST /collections/새이름/snapshots/upload` (multipart) |
| 전체 스냅샷(모든 컬렉션 + 별칭) | `POST /snapshots` |
| API 키 | 노드 설정 `service.api_key`, `service.read_only_api_key` (환경 변수 `QDRANT__SERVICE__API_KEY`) |
| JWT 권한 | `service.jwt_rbac: true` + 토큰 `{"access":[{"collection":"x","access":"r"}],"exp":…}` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　복구 기준 시점과 대상 컬렉션 → 복원된 포인트 수와 대표 질의 결과

1. **Skydive에 요청** “이 실습에서 ‘복구 기준 시점과 대상 컬렉션’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. strict mode — 거부를 읽고, 끄지 말고 고친다’입니다.
3. **결과 확인** **복원된 포인트 수와 대표 질의 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** strict mode에서 Index required but not found가 났습니다. 제한을 끄는 것보다 나은 대처는?

실행기 계획 · 출력 대조 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

서버가 떠 있는 터미널에서 진행합니다(처음이면 `source search/qdrant/labs/env.sh && lab_up`). LAB 6-4는 인증용 컨테이너를 하나 더 띄웠다가 지웁니다.

### LAB 6-1. strict mode — 거부를 읽고, 끄지 말고 고친다

```bash
C=$(qd_new); qd_fixture "$C"
qd PATCH "/collections/$C" '{"strict_mode_config":{"enabled":true,"max_query_limit":3,
  "unindexed_filtering_retrieve":false,"search_max_hnsw_ef":64}}' | jq -c .result
echo '--- 1) limit 5'
qd_code POST "/collections/$C/points/query" '{"query":[1,0,0,0],"using":"dense","limit":5}'
echo '--- 2) hnsw_ef 128'
qd_code POST "/collections/$C/points/query" '{"query":[1,0,0,0],"using":"dense","limit":3,"params":{"hnsw_ef":128}}'
echo '--- 3) 인덱스 없는 tenant 필터'
qd_code POST "/collections/$C/points/query" '{"query":[1,0,0,0],"using":"dense","limit":3,
  "filter":{"must":[{"key":"tenant","match":{"value":"alpha"}}]}}'
```

예상 출력:

<!-- lab: expect -->
```text
completed
true
--- 1) limit 5
HTTP 400 Bad request: Limit exceeded 5 > 3 for "limit". Help: Reduce the "limit" parameter to or below 3.
--- 2) hnsw_ef 128
HTTP 400 Bad request: Limit exceeded 128 > 64 for "hnsw_ef". Help: Reduce the "hnsw_ef" parameter to or below 64.
--- 3) 인덱스 없는 tenant 필터
HTTP 400 Bad request: Index required but not found for "tenant" of one of the following types: [keyword]. Help: Create an index for this key or use a different filter.
```

세 요청 모두 400이고, 메시지에 어떤 칸이 몇을 넘었는지와 `Help:`로 고치는 방법이 적혀 있습니다. 같은 요청을 다시 보내도 결과는 같으니 재시도하지 않습니다.

이제 제한을 끄지 않고 **요청과 컬렉션을 고칩니다.** `limit`은 3으로 줄이고, tenant에 keyword 인덱스를 만듭니다.

```bash
qd POST "/collections/$C/points/query" '{"query":[1,0,0,0],"using":"dense","limit":3}' | jq -c '[.result.points[].id]'
qd PUT "/collections/$C/index?wait=true" '{"field_name":"tenant","field_schema":"keyword"}' | jq -r .result.status
qd POST "/collections/$C/points/query" '{"query":[1,0,0,0],"using":"dense","limit":3,
  "filter":{"must":[{"key":"tenant","match":{"value":"alpha"}}]}}' | jq -c '[.result.points[].id]'
qd GET "/collections/$C" | jq -c '.result.config.strict_mode_config'
```

예상 출력:

<!-- lab: expect -->
```text
[1,2,3]
completed
[1,2,4]
{"enabled":true,"max_query_limit":3,"unindexed_filtering_retrieve":false,"search_max_hnsw_ef":64}
```

필터 결과 1,2,4는 00강 LAB 0-3과 같습니다. strict mode는 그대로 켜져 있습니다. 운영에서 거부가 나면 제한을 끄는 대신 "인덱스를 만들 필드인가, 클라이언트가 너무 큰 요청을 보내는가"를 먼저 봅니다.

### LAB 6-2. 별칭 원자적 전환과 되돌리기

v1(포인트 6개)과 v2(포인트 1개, ID 11)를 만들고 별칭 `read`가 가리키는 대상을 바꿉니다.

```bash
V1=$(qd_new v1); V2=$(qd_new v2); AL=$(qd_new read)
qd_fixture "$V1" > /dev/null
qd PUT "/collections/$V2" '{"vectors":{"dense":{"size":4,"distance":"Cosine"}}}' > /dev/null
qd PUT "/collections/$V2/points?wait=true" '{"points":[{"id":11,"vector":{"dense":[1,0,0,0]},"payload":{"rev":"v2"}}]}' > /dev/null
alias_to() {  # alias_to 컬렉션 : 기존 별칭 삭제 + 새로 생성을 한 요청에
  qd POST /collections/aliases "{\"actions\":[{\"delete_alias\":{\"alias_name\":\"$AL\"}},
    {\"create_alias\":{\"collection_name\":\"$1\",\"alias_name\":\"$AL\"}}]}" | jq -c .result
}
ask() { qd POST "/collections/$AL/points/query" '{"query":[1,0,0,0],"using":"dense","limit":3}' | jq -c '[.result.points[].id]'; }
qd POST /collections/aliases "{\"actions\":[{\"create_alias\":{\"collection_name\":\"$V1\",\"alias_name\":\"$AL\"}}]}" | jq -c .result
echo "v1을 가리킬 때: $(ask)"
alias_to "$V2"; echo "v2로 전환 후: $(ask)"
alias_to "$V1"; echo "되돌린 뒤:    $(ask)"
qd GET "/collections/$V1/aliases" | jq -r '.result.aliases[].alias_name' | sed 's/_[0-9a-f]*_read$/_<RUN>_read/; s/^efl_qdrant_[0-9a-f]*_read$/efl_qdrant_<RUN>_read/'
```

예상 출력:

<!-- lab: expect -->
```text
true
v1을 가리킬 때: [1,2,3]
true
v2로 전환 후: [11]
true
되돌린 뒤:    [1,2,3]
efl_qdrant_<RUN>_read
```

- 결과가 {1,2,3} → {11} → {1,2,3}으로 바뀝니다. 앱은 별칭 이름만 쓰므로 설정을 바꿀 필요가 없습니다.
- 첫 전환 요청의 `delete_alias`는 별칭이 아직 v1을 가리키는 상태에서 실행됩니다. 삭제와 생성이 **한 요청** 안에 있어서 별칭이 없는 순간이 생기지 않습니다. 두 요청으로 나누면 그 사이에 들어온 쿼리가 404를 받습니다.
- v1은 지우지 않았습니다. 되돌리기는 v1이 남아 있어야 가능합니다.

### LAB 6-3. 스냅샷 만들고 새 이름으로 복원

LAB 6-2의 v1(포인트 6개)을 스냅샷으로 뜨고 **새 이름**으로 복원합니다. 원본을 덮어쓰지 않습니다.

```bash
SNAP=$(qd POST "/collections/$V1/snapshots?wait=true" | jq -c .result)
SNAP_NAME=$(jq -r .name <<< "$SNAP")
jq -r '"크기 > 0: \(.size > 0)  checksum 길이: \(.checksum | length)  이름이 컬렉션으로 시작: \(.name | startswith("efl_qdrant_"))"' <<< "$SNAP"
qdx "ls /qdrant/snapshots/$V1/ | grep -c '\.snapshot\$'"
R=$(qd_new restore)
qd PUT "/collections/$R/snapshots/recover?wait=true" \
  "$(jq -nc --arg u "http://127.0.0.1:6333/collections/$V1/snapshots/$SNAP_NAME" --arg c "$(jq -r .checksum <<< "$SNAP")" \
    '{location: $u, checksum: $c}')" | jq -c .result
for col in "$V1" "$R"; do
  printf '%-8s count=%s top3=%s rating(1)=%s\n' "$([ "$col" = "$V1" ] && echo 원본 || echo 복원본)" \
    "$(qd POST "/collections/$col/points/count" '{"exact":true}' | jq .result.count)" \
    "$(qd POST "/collections/$col/points/query" '{"query":[1,0,0,0],"using":"dense","limit":3}' | jq -c '[.result.points[].id]')" \
    "$(qd POST "/collections/$col/points" '{"ids":[1],"with_payload":true}' | jq .result[0].payload.rating)"
done
echo "복원본의 별칭 수: $(qd GET "/collections/$R/aliases" | jq '.result.aliases | length')"
```

예상 출력:

<!-- lab: expect -->
```text
크기 > 0: true  checksum 길이: 64  이름이 컬렉션으로 시작: true
1
true
원본   count=6 top3=[1,2,3] rating(1)=5
복원본 count=6 top3=[1,2,3] rating(1)=5
복원본의 별칭 수: 0
```

읽는 법:

- 스냅샷 응답에는 이름·크기·SHA-256 checksum(64자)이 있습니다. 복원 요청에 checksum을 넘기면 파일이 손상됐을 때 복원을 거부합니다.
- 복원본은 개수·검색 순서·페이로드가 원본과 같습니다. 개수만 비교하지 말고 ID와 값까지 봅니다.
- 복원본의 별칭은 0개입니다. 별칭은 컬렉션 스냅샷에 들어가지 않으므로 복원 뒤 다시 걸어야 합니다(전체 스냅샷 `POST /snapshots`에는 들어감).
- 이 복원은 같은 서버 안에서 한 것입니다. 호스트가 사라지는 장애에 대비하려면 스냅샷 파일을 다른 곳(S3 등)으로 옮겨야 합니다. Qdrant 노드 설정 `storage.snapshots_config`로 S3에 직접 저장할 수도 있습니다.

### LAB 6-4. API 키와 JWT 권한

인증을 켠 컨테이너를 따로 띄웁니다. 관리자 키·읽기 전용 키·JWT RBAC를 모두 켭니다.

```bash
secure_up
ADMIN="api-key: $QDS_ADMIN_KEY"; READ="api-key: $QDS_READ_KEY"
qds "$ADMIN" PUT /collections/alpha '{"vectors":{"size":2,"distance":"Dot"}}'
qds "$ADMIN" PUT /collections/beta '{"vectors":{"size":2,"distance":"Dot"}}'
echo '--- 키 없음'
qds '' GET /collections
echo '--- 틀린 키'
qds 'api-key: wrong' GET /collections
echo '--- 읽기 전용 키: 읽기 / 쓰기'
qds "$READ" GET /collections/alpha | cut -c1-30
qds "$READ" PUT /collections/alpha/points '{"points":[{"id":1,"vector":[1,0]}]}'
echo '--- 관리자 키: 쓰기'
qds "$ADMIN" PUT '/collections/alpha/points?wait=true' '{"points":[{"id":1,"vector":[1,0]}]}'
echo '--- 상태 확인은 키 없이도 열림'
qds '' GET /readyz
```

예상 출력:

<!-- lab: expect -->
```text
인증 컨테이너 준비: http://127.0.0.1:16336
HTTP 200 true
HTTP 200 true
--- 키 없음
HTTP 401 Must provide an API key or an Authorization bearer token
--- 틀린 키
HTTP 401 Invalid API key or JWT
--- 읽기 전용 키: 읽기 / 쓰기
HTTP 200 {"status":"green","op
HTTP 403 "Forbidden: Global manage access is required"
--- 관리자 키: 쓰기
HTTP 200 {"operation_id":1,"status":"completed"}
--- 상태 확인은 키 없이도 열림
HTTP 200 all shards are ready
```

| 요청자 | 읽기 | 쓰기 | 응답 |
| --- | --- | --- | --- |
| 키 없음 | ✗ | ✗ | 401 `Must provide an API key` |
| 틀린 키 | ✗ | ✗ | 401 `Invalid API key or JWT` |
| 읽기 전용 키 | ✓ | ✗ | 쓰기는 403 `Global manage access is required` |
| 관리자 키 | ✓ | ✓ | 200 |

401은 "누구인지 모름", 403은 "누구인지는 알지만 권한 없음"입니다. `/readyz`·`/livez`·`/` 같은 상태 확인은 쿠버네티스 프로브용으로 키 없이 열려 있습니다.

이번에는 **alpha 읽기만** 허용하는 JWT를 만들어 컬렉션 단위 권한을 봅니다.

```bash
TOK=$(qd_jwt '[{"collection":"alpha","access":"r"}]')
JWT="Authorization: Bearer $TOK"
echo "alpha 읽기 : $(qds "$JWT" POST /collections/alpha/points/query '{"query":[1,0]}')"
echo "beta 읽기  : $(qds "$JWT" GET /collections/beta)"
echo "alpha 쓰기 : $(qds "$JWT" PUT /collections/alpha/points '{"points":[{"id":2,"vector":[0,1]}]}')"
echo "목록       : $(qds "$JWT" GET /collections)"
secure_down
```

예상 출력:

<!-- lab: expect -->
```text
alpha 읽기 : HTTP 200 {"points":[{"id":1,"version":1,"score":1.0}]}
beta 읽기  : HTTP 403 "Forbidden: Access to collection beta is required"
alpha 쓰기 : HTTP 403 "Forbidden: Write access to collection alpha is required"
목록       : HTTP 200 {"collections":[{"name":"alpha"}]}
인증 컨테이너 삭제
```

- 토큰은 관리자 키로 HS256 서명한 JWT입니다(`qd_jwt`가 표준 라이브러리로 만듦, 10분 뒤 만료). 서버는 서명만 확인하고 토큰 안의 `access`대로 허용합니다.
- 컬렉션 목록에도 alpha만 보입니다. 다른 고객의 컬렉션 이름조차 드러나지 않습니다.
- 02강의 tenant **필터**와 달리 클라이언트가 조건을 빼도 beta를 볼 수 없습니다. 이것이 필터와 권한의 차이입니다.
- 이 LAB은 평문 HTTP입니다. 키와 토큰은 네트워크에서 그대로 보이므로 운영에서는 TLS(`service.enable_tls`)를 함께 켭니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| strict mode는 권한 장치가 아님 | 요청 모양만 검사 | 권한은 API 키·JWT |
| strict mode 기본값은 배포마다 다름 | Qdrant Cloud는 기본 켬, OSS 기본 끔 | `GET /collections/C`의 `strict_mode_config`로 확인 |
| 별칭 전환은 데이터 이동이 아님 | 이름만 바꿈 | 새 컬렉션을 미리 채우고 검증한 뒤 전환. 이전 컬렉션은 확인 후 삭제 |
| 별칭 삭제·생성을 나누면 빈 순간이 생김 | 요청 사이에 별칭이 없음 | 한 `actions` 배열에 같이 |
| 컬렉션 스냅샷에는 별칭이 없음 | 별칭은 노드 전체 설정 | 전체 스냅샷(`POST /snapshots`)이나 별칭 목록을 따로 백업 |
| 스냅샷 이후 쓰기는 복원본에 없음 | 시점 사진 | 복구 목표 시점(RPO)에 맞는 주기, 그 사이 쓰기를 다시 넣을 원천(원장 DB·Kafka) 유지 |
| 스냅샷 복원은 같은(또는 호환) 버전 | 저장 형식이 버전에 묶임 | [업그레이드 문서](https://qdrant.tech/documentation/upgrades/)의 지원 경로 확인. 마이너 버전을 건너뛰지 않음 |
| 같은 호스트의 스냅샷은 백업이 아님 | 호스트·디스크 장애에 함께 사라짐 | S3 등 다른 위치로 복사(`snapshots_config`) |
| 분산 컬렉션 스냅샷은 노드마다 | 각 노드는 자기 샤드만 담음 | 모든 노드에서 만들거나 샤드 스냅샷 API 사용 |
| API 키는 평문 HTTP에서 노출 | TLS가 기본 꺼짐 | `service.enable_tls`, 키는 비밀 관리(Vault 등) |
| 피어 포트 6335는 인증 없음 | 노드 간 통신 | 외부에 공개하지 않음, 네트워크로 격리 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `Limit exceeded N > M for "..."` | strict mode 한도 | `qd GET /collections/C \| jq .result.config.strict_mode_config` |
| `Index required but not found for "필드"` | 인덱스 없는 필터 금지 | 해당 필드에 페이로드 인덱스 |
| 별칭으로 쿼리하면 404 | 별칭 없음·전환 중 분리된 요청 | `qd GET /aliases` |
| 복원 실패 `checksum mismatch` | 파일 손상·다른 파일 | 스냅샷 목록의 checksum과 비교 |
| 복원 URL에 연결 실패 | 호스트 포트(16333)를 썼음 | 컨테이너 안에서 보이는 주소(`127.0.0.1:6333`) 사용 |
| 401 | 키 없음·틀림·JWT 만료 | 헤더 이름(`api-key`), 토큰 `exp` |
| 403 | 권한 부족(읽기 전용 키로 쓰기, JWT 범위 밖) | 응답 메시지의 `... access is required` |

## 확인 문제

1. strict mode에서 `Index required but not found`가 났습니다. 제한을 끄는 것보다 나은 대처는?

<details><summary>답</summary>

그 필드가 자주 쓰는 필터라면 페이로드 인덱스를 만들고, 아니라면 클라이언트 필터를 인덱스된 필드로 바꿉니다. 제한은 인덱스 없는 필터가 전체 스캔을 일으키는 것을 막는 장치입니다.

</details>

2. 별칭 전환에서 `delete_alias`와 `create_alias`를 한 요청에 넣는 이유는?

<details><summary>답</summary>

한 요청 안의 작업은 함께 적용되어 별칭이 없는 순간이 생기지 않습니다. 나누면 그 사이 쿼리가 404를 받습니다.

</details>

3. 스냅샷으로 복원한 컬렉션에 별칭이 없는 이유와 대처는?

<details><summary>답</summary>

별칭은 컬렉션이 아니라 노드 전체 설정이라 컬렉션 스냅샷에 들어가지 않습니다. 복원 후 다시 만들거나 전체 스냅샷을 씁니다.

</details>

4. tenant 필터와 JWT 컬렉션 권한의 차이를 LAB 결과로 설명하세요.

<details><summary>답</summary>

필터는 클라이언트가 보내는 조건이라 빼면 다른 tenant가 보입니다. JWT는 서버가 토큰의 `access`대로 검사해서, alpha 읽기 토큰으로는 beta 조회가 403이고 목록에도 alpha만 보입니다.

</details>
