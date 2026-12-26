# 06. Storage 딥다이브 — 메타데이터는 DB에, 바이트는 디스크에

[← 05 Realtime](05-realtime.md) · [학습 순서](../learning-path.md) · [다음: 07 Edge Functions →](07-edge-functions.md)

[용어 사전](../glossary.md#storage) · [공식 문서: Storage](https://supabase.com/docs/guides/storage) · [Access Control](https://supabase.com/docs/guides/storage/security/access-control) · [Storage Schema](https://supabase.com/docs/guides/storage/schema/design)

업로드한 파일의 이름과 소유자는 Postgres의 `storage.objects`에, 파일 내용은 디스크나 S3에 저장됩니다. 같은 파일을 두 곳에서 찾고, 03강의 **RLS 정책**을 적용해 비공개 버킷에서 각자 자기 폴더만 읽을 수 있게 만듭니다.

이 강의를 마치면:

- 비공개 버킷을 만들고 "자기 폴더만" 정책으로 업로드·다운로드를 허용합니다.
- 다른 사용자의 객체 요청이 어떻게 거절되는지, 서명 URL은 왜 토큰 없이 통하는지 확인합니다.
- 같은 객체를 DB 행과 디스크 파일 두 곳에서 찾고, 둘을 따로 백업해야 하는 이유를 설명합니다.
- 버킷의 크기·형식 제한을 걸고 위반을 재현합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 버킷(bucket) | 창고 한 동 | 파일을 묶어 관리하는 단위입니다. `storage.buckets`에 공개 여부와 파일 크기·형식 제한을 저장합니다. |
| 객체(object) | 창고 안 상자 | 파일 하나. 이름은 `폴더/폴더/파일` 경로 문자열(`storage.objects.name`) |
| 폴더 | 상자에 붙인 라벨의 앞부분 | 실제 디렉터리가 아니라 이름의 `/` 앞부분. `storage.foldername(name)`이 배열로 나눠 줌 |
| 메타데이터 | 상자 송장 | 파일 크기, MIME 형식, ETag, 소유자처럼 파일을 설명하는 정보입니다. DB에 저장합니다. |
| 백엔드(backend) | 실제 선반 | 바이트를 두는 곳. 이 LAB은 파일 시스템(`STORAGE_BACKEND=file`), 운영은 보통 S3 호환 |
| 서명 URL(signed URL) | 기한 있는 수령증 | 경로와 만료가 서명된 URL. 가진 사람은 로그인 없이 받음 |
| 공개 버킷 | 누구나 들어오는 전시실 | `/object/public/버킷/경로`에서 인증 없이 파일을 내려받을 수 있습니다. 목록 조회와 업로드에는 여전히 정책이 필요합니다. |
| 버전(version) | 상자 교체 번호 | 같은 이름으로 덮어쓰면 디스크에 새 버전 파일이 생기고 DB 행이 새 버전을 가리킴 |

## 2. 구조

**그림 6-1. 물리 구조: storage 컨테이너, DB 테이블, 파일 볼륨**

```mermaid
flowchart TB
    CLIENT["클라이언트"]
    subgraph NET["Docker 네트워크"]
        GW["gateway (Envoy)<br/>/storage/v1 (키 검사 없이 통과)"]
        subgraph STC["storage 컨테이너 (Node.js, :5000)"]
            API["Storage API<br/>JWT 검증"]
        end
        subgraph DBC["db 컨테이너"]
            BK[("storage.buckets")]
            OB[("storage.objects<br/>RLS 정책")]
        end
        VOL[("볼륨 storage-data<br/>/var/lib/storage/stub/stub/버킷/경로/버전")]
    end
    CLIENT -->|"POST /storage/v1/object/…"| GW
    GW -->|"HTTP"| API
    API -->|"요청자 역할로 SQL<br/>(supabase_storage_admin 접속 후 SET ROLE)"| OB
    API -->|"버킷 설정 조회"| BK
    API -->|"바이트 쓰기·읽기"| VOL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class GW,API proc
    class BK,OB,VOL store
    class CLIENT ext
```

경로 앞의 `stub/stub`은 `TENANT_ID`와 `GLOBAL_S3_BUCKET` 값입니다. S3 백엔드로 바꾸면 같은 구조가 S3 키로 바뀝니다.

**그림 6-2. 논리 구조: 버킷·객체·정책**

```mermaid
flowchart LR
    B["버킷 docs<br/>public=false · file_size_limit · allowed_mime_types"] -->|"1:N"| O["객체<br/>name=UUID/report.txt<br/>owner_id · metadata · version"]
    O -->|"경로 첫 칸"| F["storage.foldername(name)[1]<br/>= 사용자 UUID"]
    P["정책 own folder<br/>bucket_id='docs' AND 첫 칸 = auth.uid()"] -.->|"걸림"| O
    O -->|"version으로 가리킴"| BYTES[("디스크의 바이트 파일")]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class O,BYTES store
    class P ctrl
```

| 요청 | Storage가 DB에 하는 일 | 필요한 정책 |
| --- | --- | --- |
| 업로드 `POST /object/b/p` | `storage.objects` INSERT | INSERT(`with check`) |
| 덮어쓰기 `x-upsert: true` | INSERT … ON CONFLICT UPDATE | INSERT + SELECT + UPDATE |
| 다운로드 `GET /object/b/p` | SELECT | SELECT |
| 목록 `POST /object/list/b` | SELECT | SELECT |
| 삭제 `DELETE /object/b` | DELETE 후 바이트 삭제 | SELECT + DELETE |
| 서명 URL 발급 `POST /object/sign/b/p` | SELECT(발급하는 사람 기준) | SELECT |

## 3. 동작 흐름

**그림 6-3. 동작 흐름: 비공개 버킷에 업로드**

```mermaid
sequenceDiagram
    autonumber
    participant C as alice
    participant S as Storage API
    participant D as Postgres
    participant F as 파일 백엔드
    C->>S: POST /object/docs/{uid}/report.txt (Bearer JWT)
    S->>S: JWT 검증, 버킷 크기·형식 제한 확인
    S->>D: BEGIN · SET ROLE authenticated · claims
    S->>D: INSERT INTO storage.objects (bucket_id, name, owner_id …)
    alt 정책 통과
        S->>F: 바이트 쓰기 (…/report.txt/{version})
        S->>D: 메타데이터(크기·ETag) 갱신, COMMIT
        S-->>C: 200 {Key, Id}
    else 정책 위반
        D-->>S: new row violates row-level security policy
        S-->>C: 403 Unauthorized
    end
```

DB 행과 파일 쓰기는 같은 트랜잭션이 아닙니다. Storage가 순서를 맞춰 주지만, 백업·복구나 직접 SQL로 한쪽만 건드리면 둘이 어긋납니다. 그래서 최근 버전은 `storage.objects`를 SQL로 직접 지우는 것을 트리거(`storage.protect_delete`)로 막습니다(LAB 6-6).

## 4. 기능 한눈에

| 하고 싶은 것 | 요청(게이트웨이 `/storage/v1` 기준) |
| --- | --- |
| 버킷 만들기 | `POST /bucket {"id","name","public","file_size_limit","allowed_mime_types"}` (service_role) |
| 업로드 | `POST /object/버킷/경로` (본문 = 바이트, `Content-Type`) |
| 덮어쓰기 | 위 요청 + `x-upsert: true` |
| 다운로드 | `GET /object/버킷/경로` (Authorization 필요), 공개 버킷은 `GET /object/public/버킷/경로` |
| 목록 | `POST /object/list/버킷 {"prefix":"폴더/"}` |
| 서명 URL | `POST /object/sign/버킷/경로 {"expiresIn":60}` → `GET` 반환된 URL |
| 이동·복사·삭제 | `POST /object/move`, `POST /object/copy`, `DELETE /object/버킷 {"prefixes":[…]}` |
| S3 호환 접근 | `/storage/v1/s3` (S3 액세스 키 설정 시, 이 LAB에서는 끔) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　버킷과 객체 접근 설정 → 메타데이터와 실제 파일의 접근 결과

1. **Skydive에 요청** “이 실습에서 ‘버킷과 객체 접근 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. 비공개 버킷 만들기(서버 키)’입니다.
3. **결과 확인** **메타데이터와 실제 파일의 접근 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 비공개 버킷의 파일을 로그인하지 않은 친구에게 10분 동안만 보여 주려면?

실행기 계획 · 출력 대조 9 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source platforms/supabase/labs/env.sh
lab_up >/dev/null
ALICE=$(sb_user alice@example.com alice-pw-1); UA=$(sb_uid "$ALICE")
BOB=$(sb_user bob@example.com bob-pw-1)
printf 'quarterly report v1\n' > /tmp/sb-report.txt
```

### LAB 6-1. 비공개 버킷 만들기(서버 키)

```bash
APIKEY=$SB_SERVICE_KEY sbapi DELETE /storage/v1/bucket/docs/empty -o /dev/null
APIKEY=$SB_SERVICE_KEY sbapi DELETE /storage/v1/bucket/docs -o /dev/null
APIKEY=$SB_SERVICE_KEY sbapi POST /storage/v1/bucket -H 'Content-Type: application/json' \
  -d '{"id":"docs","name":"docs","public":false,"file_size_limit":1024,"allowed_mime_types":["text/plain","application/pdf"]}'; echo
TOKEN=$ALICE sbapi POST /storage/v1/bucket -H 'Content-Type: application/json' -d '{"id":"mine","name":"mine"}'; echo
sbq -c "select id, public, file_size_limit, allowed_mime_types from storage.buckets"
```

<!-- lab: expect -->
```text
{"name":"docs"}
{"statusCode":"403","error":"Unauthorized","message":"new row violates row-level security policy","code":"AccessDenied"}
  id  | public | file_size_limit |      allowed_mime_types
------+--------+-----------------+------------------------------
 docs | f      |            1024 | {text/plain,application/pdf}
(1 row)
```

일반 사용자는 `storage.buckets`에 INSERT 정책이 없어 버킷을 만들 수 없습니다. 버킷은 보통 마이그레이션이나 서버 키로 만듭니다.

### LAB 6-2. 정책이 없으면 업로드도 막힌다

```bash
TOKEN=$ALICE sbapi POST "/storage/v1/object/docs/$UA/report.txt" -H 'Content-Type: text/plain' \
  --data-binary @/tmp/sb-report.txt; echo
```

<!-- lab: expect -->
```text
{"statusCode":"403","error":"Unauthorized","message":"new row violates row-level security policy","code":"AccessDenied"}
```

`storage.objects`는 RLS가 켜진 테이블이고 아직 정책이 없습니다. 03 강의의 INSERT 거절과 같은 메시지입니다.

### LAB 6-3. "자기 폴더만" 정책

```bash
sbq <<'SQL'
drop policy if exists "own folder" on storage.objects;
create policy "own folder" on storage.objects for all to authenticated
  using (bucket_id = 'docs' and (storage.foldername(name))[1] = (select auth.uid())::text)
  with check (bucket_id = 'docs' and (storage.foldername(name))[1] = (select auth.uid())::text);
SQL
TOKEN=$ALICE sbapi POST "/storage/v1/object/docs/$UA/report.txt" -H 'Content-Type: text/plain' \
  --data-binary @/tmp/sb-report.txt | jq -c '{Key}'
TOKEN=$ALICE sbapi POST "/storage/v1/object/docs/someone-else/report.txt" -H 'Content-Type: text/plain' \
  --data-binary @/tmp/sb-report.txt | jq -c '{statusCode, message}'
TOKEN=$ALICE sbapi GET "/storage/v1/object/docs/$UA/report.txt"
```

<!-- lab: expect -->
```text
{"Key":"docs/c22d4b00-0eac-4aa8-a23a-42b3a995d472/report.txt"}
{"statusCode":"403","message":"new row violates row-level security policy"}
quarterly report v1
```

경로 첫 칸이 자기 UUID일 때만 쓰고 읽을 수 있습니다. 경로 규칙이 곧 권한 규칙이므로, 앱은 업로드 경로를 항상 `<사용자 UUID>/…`로 만들어야 합니다.

### LAB 6-4. 남의 파일, 토큰 없는 요청, 서명 URL

```bash
TOKEN=$BOB sbapi GET "/storage/v1/object/docs/$UA/report.txt" -w ' %{http_code}\n'
curl --noproxy '*' -s "$SB_URL/storage/v1/object/docs/$UA/report.txt" -w ' %{http_code}\n'
SIGNED=$(TOKEN=$ALICE sbapi POST "/storage/v1/object/sign/docs/$UA/report.txt" -H 'Content-Type: application/json' \
  -d '{"expiresIn":60}' | jq -r .signedURL)
echo "${SIGNED%%\?*}?token=…"
curl --noproxy '*' -s "$SB_URL/storage/v1$SIGNED"
```

<!-- lab: expect -->
```text
{"statusCode":"404","error":"not_found","message":"Object not found","code":"NoSuchKey"} 400
{"statusCode":"404","error":"Bucket not found","message":"Bucket not found","code":"NoSuchBucket"} 400
/object/sign/docs/c22d4b00-0eac-4aa8-a23a-42b3a995d472/report.txt?token=…
quarterly report v1
```

bob에게는 "없는 객체"(HTTP 400, 본문 `statusCode 404`)로 보입니다. 권한이 없는 것과 없는 것을 구분해 알려 주지 않아 경로 추측을 어렵게 합니다. 토큰 없는 요청은 게이트웨이를 그대로 지나(Storage 경로는 키 검사 없음) Storage가 anon으로 처리하고, anon에게는 비공개 버킷 자체가 보이지 않아 `Bucket not found`입니다. 서명 URL은 발급할 때 alice의 권한으로 확인했고, 받는 사람은 로그인 없이 60초 동안 내려받습니다.

### LAB 6-5. 한 객체의 두 조각: DB 행과 디스크 파일

```bash
sbq -c "select name, owner_id = '$UA' as owner_is_alice, metadata ->> 'size' as size, metadata ->> 'mimetype' as mime
  from storage.objects where bucket_id = 'docs'"
docker compose -f platforms/supabase/labs/compose.yaml exec -T storage sh -c 'find /var/lib/storage -type f | wc -l; find /var/lib/storage -type f -exec cat {} \;'
```

<!-- lab: expect -->
```text
                      name                       | owner_is_alice | size |    mime
-------------------------------------------------+----------------+------+------------
 c22d4b00-0eac-4aa8-a23a-42b3a995d472/report.txt | t              | 20   | text/plain
(1 row)

1
quarterly report v1
```

같은 이름으로 덮어쓰면 디스크에는 새 버전 이름의 파일이 생기고, DB 행이 새 버전을 가리킨 뒤 옛 버전 파일은 지워집니다.

```bash
printf 'quarterly report v2 (revised)\n' > /tmp/sb-report.txt
TOKEN=$ALICE sbapi POST "/storage/v1/object/docs/$UA/report.txt" -H 'Content-Type: text/plain' -H 'x-upsert: true' \
  --data-binary @/tmp/sb-report.txt -o /dev/null -w '%{http_code}\n'
TOKEN=$ALICE sbapi GET "/storage/v1/object/docs/$UA/report.txt"
sleep 1
docker compose -f platforms/supabase/labs/compose.yaml exec -T storage sh -c 'find /var/lib/storage -type f | wc -l'
```

<!-- lab: expect -->
```text
200
quarterly report v2 (revised)
1
```

### LAB 6-6. SQL로 객체 행을 지우면?

```bash
sbq -c "delete from storage.objects where bucket_id = 'docs'" 2>&1 | head -2
```

<!-- lab: expect -->
```text
ERROR:  Direct deletion from storage tables is not allowed. Use the Storage API instead.
HINT:  This prevents accidental data loss from orphaned objects.
```

직접 지우면 디스크 바이트만 남는 고아(orphan) 파일이 생기므로 트리거가 막습니다. 삭제는 API로 합니다. API는 DB 행과 바이트를 함께 지웁니다.

```bash
TOKEN=$ALICE sbapi DELETE /storage/v1/object/docs -H 'Content-Type: application/json' \
  -d "{\"prefixes\":[\"$UA/report.txt\"]}" | jq -c 'map(.name | split("/") | .[1])'
sbq -At -c "select count(*) || ' rows' from storage.objects where bucket_id = 'docs'"
sleep 1
docker compose -f platforms/supabase/labs/compose.yaml exec -T storage sh -c 'find /var/lib/storage -type f | wc -l'
```

<!-- lab: expect -->
```text
["report.txt"]
0 rows
0
```

### LAB 6-7. 버킷 제한: 크기와 형식

```bash
head -c 2048 /dev/zero | tr '\0' 'x' > /tmp/sb-big.txt
TOKEN=$ALICE sbapi POST "/storage/v1/object/docs/$UA/big.txt" -H 'Content-Type: text/plain' \
  --data-binary @/tmp/sb-big.txt | jq -c '{statusCode, error}'
TOKEN=$ALICE sbapi POST "/storage/v1/object/docs/$UA/run.sh" -H 'Content-Type: application/x-sh' \
  --data-binary @/tmp/sb-report.txt | jq -c '{statusCode, error}'
```

<!-- lab: expect -->
```text
{"statusCode":"413","error":"Payload too large"}
{"statusCode":"415","error":"invalid_mime_type"}
```

버킷의 `file_size_limit`(1KB)과 `allowed_mime_types`를 Storage가 정책 검사 전에 확인합니다. 형식 검사는 클라이언트가 보낸 `Content-Type` 기준이므로, 내용 검사가 필요하면 별도로 합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 메타데이터(DB)와 바이트(파일·S3)가 따로 있음 | 큰 바이너리를 DB에 넣지 않기 위해 | 백업·복구를 둘 다, 같은 시점 기준으로. DB만 복구하면 "행은 있는데 파일 없음" |
| `storage.objects` 직접 DELETE 금지 | 고아 바이트 방지 트리거(`storage.protect_delete`) | 삭제는 API(`DELETE /object/…`) 또는 서버 SDK |
| 권한은 `storage.objects` RLS, 정책 없으면 전부 거부 | 03 강의와 같은 RLS | 경로 규칙(`<uid>/…`)과 정책을 함께 설계. 덮어쓰기는 SELECT·UPDATE 정책도 필요 |
| 서명 URL은 만료 전까지 누구나 사용, 개별 취소 불가 | URL 자체가 서명된 권한 | 만료를 짧게(초~분). 유출 시 객체 이동·삭제로 무효화 |
| 공개 버킷은 경로만 알면 누구나 다운로드 | 공개 URL 경로는 정책을 보지 않음 | 개인 정보는 비공개 버킷 + 서명 URL |
| 파일 크기 한도: 이 LAB 서버 50MB(`FILE_SIZE_LIMIT`), 버킷별 추가 제한 | 서버·버킷 설정 | 큰 파일은 재개 가능한 업로드(TUS, `/upload/resumable`) |
| MIME 검사는 `Content-Type` 헤더 기준 | 서버가 내용을 열어 보지 않음 | 필요하면 업로드 후 함수에서 내용 검사 |
| 이미지 변환은 이 LAB에서 꺼 둠 | imgproxy 컨테이너를 뺐음 | 공식 구성에서 `ENABLE_IMAGE_TRANSFORMATION=true` + imgproxy |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 업로드 403 `new row violates row-level security policy` | INSERT 정책 없음·경로 규칙 불일치 | `select policyname, cmd, qual, with_check from pg_policies where tablename='objects'` |
| 덮어쓰기(`x-upsert`)만 403 | UPDATE·SELECT 정책 부족 | 위와 같음 |
| 다운로드 400 `Object not found` | 경로 오타, 또는 SELECT 정책이 막음 | service_role로 같은 경로 GET, `storage.objects`에서 `name` 확인 |
| 413 `Payload too large` | 버킷·서버 크기 제한 | `select file_size_limit from storage.buckets`, `FILE_SIZE_LIMIT` |
| 415 `invalid_mime_type` | 버킷 허용 형식 밖 | `allowed_mime_types` |
| 다운로드 시 파일 없음(행은 있음) | DB만 복구했거나 백엔드 경로 변경 | `metadata`의 버전, 백엔드 경로 `…/버킷/이름/버전` |

## 확인 문제

1. 비공개 버킷의 파일을 로그인하지 않은 친구에게 10분 동안만 보여 주려면?
2. DB 백업만 복원했더니 일부 파일이 다운로드되지 않습니다. 왜 그런가요?
3. "자기 폴더만" 정책에서 앱이 업로드 경로를 `reports/<uid>/a.pdf`로 바꾸면 무슨 일이 생기나요?

<details><summary>답 보기</summary>

1. 내 토큰으로 `POST /object/sign/…`에 `expiresIn: 600`을 주어 서명 URL을 받아 전달합니다. 받는 사람은 토큰 없이 10분 동안 내려받을 수 있습니다.
2. 객체의 메타데이터는 DB에, 바이트는 파일 백엔드에 따로 있어서, DB만 복원하면 백업 이후에 바뀐 버전의 바이트가 없거나 백엔드와 시점이 어긋납니다.
3. `storage.foldername(name)[1]`이 `reports`가 되어 `auth.uid()`와 같지 않으므로 업로드가 403으로 거절됩니다. 경로 규칙과 정책은 함께 바꿔야 합니다.

</details>

---

[← 05 Realtime](05-realtime.md) · [학습 순서](../learning-path.md) · [다음: 07 Edge Functions →](07-edge-functions.md)
