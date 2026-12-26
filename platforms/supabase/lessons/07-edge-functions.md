# 07. Edge Functions 딥다이브 — 요청마다 뜨는 격리된 작업실

[← 06 Storage](06-storage.md) · [학습 순서](../learning-path.md) · [다음: 08 운영 →](08-operations.md)

[용어 사전](../glossary.md#edge-functions) · [공식 문서: Edge Functions](https://supabase.com/docs/guides/functions) · [Architecture](https://supabase.com/docs/guides/functions/architecture) · [Limits](https://supabase.com/docs/guides/functions/limits) · [Edge Runtime](https://github.com/supabase/edge-runtime)

두 사용자가 같은 함수를 호출해도 각자 자기 메모만 보여야 합니다. Edge Runtime에서 요청을 받은 함수가 사용자 JWT를 Data API에 그대로 전달하면 DB가 그 사용자의 RLS 정책을 적용합니다. 요청이 어떤 함수를 거쳐 DB에 도착하는지 따라가 봅니다.

이 강의를 마치면:

- 메인 서비스·사용자 워커 구조와 JWT 검사 위치를 설명합니다.
- 같은 함수가 호출자의 토큰(사용자·anon·service_role)에 따라 다른 데이터를 보는 것을 확인합니다.
- 워커의 전역 변수가 "잠깐 남는 메모리"일 뿐 저장소가 아님을 재현합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Edge Runtime | 작업실 건물 | TypeScript 함수를 실행하는 Deno 호환 서버입니다. 이 실습은 `supabase/edge-runtime:v1.79.2`(Deno 2.1 호환)를 씁니다. |
| 메인 서비스(main service) | 접수 데스크 | 요청 경로에서 함수 이름을 찾아 해당 워커에 요청을 넘깁니다. 실습에서는 `functions/main/index.ts`가 이 일을 합니다. |
| 사용자 워커(user worker) | 개인 작업실 | 함수 하나를 다른 함수와 분리해 실행하는 환경(V8 isolate)입니다. 메모리와 실행 시간에 제한이 있습니다. |
| 콜드 스타트(cold start) | 작업실 불 켜기 | 워커가 없을 때 새로 만들고 코드를 불러오는 시간 |
| `VERIFY_JWT` | 접수 데스크의 신분 확인 | 켜져 있으면 메인 서비스가 Authorization JWT의 서명·만료를 먼저 검사 |
| 환경 변수(secrets) | 작업실 금고 | `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` 등. 호스팅은 `supabase secrets set` |
| 사용자 JWT 전달 | 위임장 들고 가기 | 함수가 받은 Authorization을 Data API 호출에 그대로 실어 RLS를 살림 |

## 2. 구조

**그림 7-1. 물리 구조: functions 컨테이너 안의 메인 서비스와 워커**

```mermaid
flowchart TB
    CLIENT["클라이언트"]
    subgraph NET["Docker 네트워크"]
        GW["gateway (Envoy)<br/>/functions/v1 (키 검사 없이 통과)"]
        subgraph FC["functions 컨테이너 (Edge Runtime, :9000)"]
            MAIN["메인 서비스<br/>/home/deno/functions/main"]
            W1["사용자 워커 hello<br/>(V8 isolate, 150MB)"]
            W2["사용자 워커 whoami"]
            W3["사용자 워커 counter"]
        end
        CODE[("바인드 마운트(읽기 전용)<br/>labs/functions → /home/deno/functions")]
        REST["rest (PostgREST)"]
    end
    CLIENT -->|"POST /functions/v1/whoami"| GW
    GW -->|"/whoami"| MAIN
    MAIN -->|"워커 생성·요청 전달"| W1
    MAIN -->|"워커 생성·요청 전달"| W2
    MAIN -->|"워커 생성·요청 전달"| W3
    W2 -->|"http://gateway:8000/rest/v1 (사용자 JWT)"| GW
    GW -->|"/notes"| REST
    FC -->|"코드 읽기"| CODE
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class GW,MAIN,W1,W2,W3,REST proc
    class CODE store
    class CLIENT ext
```

**그림 7-2. 논리 구조: 함수가 쓰는 자격 증명과 그 결과**

```mermaid
flowchart LR
    REQ["들어온 요청<br/>Authorization: Bearer X"] -->|"그대로 전달"| CALL["함수 안 fetch<br/>/rest/v1/notes"]
    ENVK["환경 변수<br/>SUPABASE_<br/>SERVICE_ROLE_KEY"] -.->|"코드가 골라 쓰면"| ADMIN["관리자 호출<br/>RLS 우회"]
    CALL -->|"X = 사용자 토큰"| R1["그 사용자의 행만"]
    CALL -->|"X = anon 키"| R2["0행 (정책상)"]
    ADMIN -->|"모든 행"| R3["전체"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class ENVK,ADMIN ctrl
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 메인 서비스([main/index.ts](../labs/functions/main/index.ts)) | 경로 첫 칸 = 함수 이름. `VERIFY_JWT=true`면 HS256 서명·만료 검사. `EdgeRuntime.userWorkers.create()`로 워커 생성 |
| 사용자 워커 | `functions/<이름>/index.ts`의 `Deno.serve` 핸들러 실행. 메모리 150MB·유휴 시간 후 종료(이 LAB 설정) |
| 함수 코드 | [hello](../labs/functions/hello/index.ts)(최소 예), [whoami](../labs/functions/whoami/index.ts)(JWT 전달), [counter](../labs/functions/counter/index.ts)(전역 변수) |

## 3. 동작 흐름

**그림 7-3. 동작 흐름: whoami 호출**

```mermaid
sequenceDiagram
    autonumber
    participant C as alice
    participant M as 메인 서비스
    participant W as 워커 whoami
    participant G as 게이트웨이
    participant R as PostgREST
    C->>M: GET /whoami (Bearer alice JWT)
    M->>M: HS256 서명·exp 검사
    alt 서명 불일치·만료·헤더 없음
        M-->>C: 401 Invalid JWT
    else 통과
        M->>W: 워커가 없으면 생성(콜드 스타트), 요청 전달
        W->>G: GET /rest/v1/notes (apikey=anon, Authorization=alice JWT)
        G->>R: GET /notes
        R-->>W: alice의 행만 (RLS)
        W-->>M: {role, sub, notes}
        M-->>C: 200
    end
```

함수 자체는 DB 권한이 없습니다. 권한은 함수가 어떤 토큰으로 Data API를 부르느냐로 정해집니다. 그래서 "받은 사용자 토큰을 전달"이 기본이고, `service_role` 키는 정말 관리 작업이 필요할 때만 씁니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 방법 |
| --- | --- |
| 함수 호출 | `POST /functions/v1/이름` (Authorization 필요, `VERIFY_JWT=true`일 때) |
| 새 함수 | `functions/이름/index.ts`에 `Deno.serve(handler)`. 호스팅은 `supabase functions new` → `deploy` |
| 공개 함수(웹훅 등) | 호스팅: `--no-verify-jwt`로 배포 후 함수 안에서 서명 검사 |
| 사용자 기준 DB 접근 | 받은 Authorization을 Data API 호출에 전달(supabase-js `createClient(url, anon, {global:{headers:{Authorization}}})`) |
| 관리 작업 | `SUPABASE_SERVICE_ROLE_KEY`로 호출(RLS 우회) |
| 로그 | 이 LAB: `sblogs functions`, 호스팅: 대시보드 Functions 로그 |
| 비밀 설정 | 이 LAB: compose 환경 변수, 호스팅: `supabase secrets set KEY=값` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　함수로 보낸 요청과 호출 주체 → 응답 상태와 해당 요청의 처리 기록

1. **Skydive에 요청** “이 실습에서 ‘함수로 보낸 요청과 호출 주체’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. 가장 작은 함수’입니다.
3. **결과 확인** **응답 상태와 해당 요청의 처리 기록**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 7-3에서 같은 whoami 함수가 alice와 bob에게 다른 결과를 준 이유는?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source platforms/supabase/labs/env.sh
lab_up >/dev/null
sb_ensure_notes
ALICE=$(sb_user alice@example.com alice-pw-1)
BOB=$(sb_user bob@example.com bob-pw-1)
sbq -c "delete from public.notes"
TOKEN=$ALICE sbapi POST /rest/v1/notes -H 'Content-Type: application/json' -d '{"title":"alice 메모"}' -o /dev/null
TOKEN=$BOB sbapi POST /rest/v1/notes -H 'Content-Type: application/json' -d '{"title":"bob 메모"}' -o /dev/null
```

### LAB 7-1. 가장 작은 함수

```bash
cat platforms/supabase/labs/functions/hello/index.ts | grep -v '^//'
sbapi POST /functions/v1/hello -H 'Content-Type: application/json' -d '{"name":"supabase"}'; echo
```

<!-- lab: expect -->
```text
Deno.serve(async (req: Request) => {
  const body = req.method === "POST" ? await req.json().catch(() => ({})) : {};
  return Response.json({ message: `hello ${body.name ?? "world"}`, runtime: "edge-runtime", deno: Deno.version.deno });
});
{"message":"hello supabase","runtime":"edge-runtime","deno":"supabase-edge-runtime-1.79.2 (compatible with Deno v2.1.4)"}
```

`sbapi`는 Authorization에 anon 키를 넣으므로 `VERIFY_JWT` 검사를 통과합니다.

### LAB 7-2. JWT 검사는 메인 서비스가 한다

```bash
curl --noproxy '*' -s "$SB_URL/functions/v1/hello" -w ' %{http_code}\n'
curl --noproxy '*' -s "$SB_URL/functions/v1/hello" -H 'Authorization: Bearer not.a.jwt' -w ' %{http_code}\n'
OTHER=$(SB_JWT_SECRET="someone-elses-secret-with-32-chars-long!!" sb_jwt service_role)
curl --noproxy '*' -s "$SB_URL/functions/v1/hello" -H "Authorization: Bearer $OTHER" -w ' %{http_code}\n'
EXPIRED=$(sb_jwt anon -10)
curl --noproxy '*' -s "$SB_URL/functions/v1/hello" -H "Authorization: Bearer $EXPIRED" -w ' %{http_code}\n'
```

<!-- lab: expect -->
```text
{"msg":"Invalid JWT: Authorization 헤더 없음"} 401
{"msg":"Invalid JWT: 서명 불일치"} 401
{"msg":"Invalid JWT: 서명 불일치"} 401
{"msg":"Invalid JWT: 만료"} 401
```

게이트웨이는 `/functions/v1`에 키 검사를 하지 않고, 메인 서비스([main/index.ts](../labs/functions/main/index.ts)의 `verify`)가 서명과 만료를 봅니다. 거절된 요청은 사용자 워커를 띄우지도 않습니다.

### LAB 7-3. 같은 함수, 다른 토큰, 다른 데이터

```bash
cat platforms/supabase/labs/functions/whoami/index.ts | grep -E 'authorization|fetch'
echo "alice  : $(TOKEN=$ALICE sbapi GET /functions/v1/whoami | jq -c '{role, notes: [.notes[].title]}')"
echo "bob    : $(TOKEN=$BOB sbapi GET /functions/v1/whoami | jq -c '{role, notes: [.notes[].title]}')"
echo "anon   : $(sbapi GET /functions/v1/whoami | jq -c '{role, notes: [.notes[].title]}')"
echo "service: $(APIKEY=$SB_SERVICE_KEY sbapi GET /functions/v1/whoami | jq -c '{role, notes: [.notes[].title]}')"
```

<!-- lab: expect -->
```text
  const auth = req.headers.get("authorization") ?? `Bearer ${ANON}`;
  const r = await fetch(`${URL_}/rest/v1/notes?select=id,title&order=id`, {
    headers: { apikey: ANON, authorization: auth },
alice  : {"role":"authenticated","notes":["alice 메모"]}
bob    : {"role":"authenticated","notes":["bob 메모"]}
anon   : {"role":"anon","notes":[]}
service: {"role":"service_role","notes":["alice 메모","bob 메모"]}
```

함수 코드는 한 줄도 바뀌지 않았지만, 넘겨받은 Authorization에 따라 RLS가 결과를 정했습니다. `service_role` 토큰으로 부르면 모든 행이 보이므로, 함수가 클라이언트에게서 받은 토큰 대신 환경 변수의 service_role 키를 쓰는 순간 그 함수는 "누구에게나 전체 데이터를 주는 API"가 될 수 있습니다.

### LAB 7-4. 워커 전역 변수는 저장소가 아니다

```bash
for i in 1 2 3; do sbapi GET /functions/v1/counter | jq -c '{calls}'; done
docker compose -f platforms/supabase/labs/compose.yaml restart functions >/dev/null 2>&1 && lab_up >/dev/null
sbapi GET /functions/v1/counter | jq -c '{calls}'
```

<!-- lab: expect -->
```text
{"calls":1}
{"calls":2}
{"calls":3}
{"calls":1}
```

워커가 살아 있는 동안은 전역 변수 `calls`가 1, 2, 3으로 늘지만, 런타임이 재시작되면(호스팅에서는 유휴 종료·배포·다른 지역 인스턴스로 갈 때도) 1로 돌아갑니다. 세션·카운터·캐시처럼 남아야 하는 값은 DB에 둡니다.

### LAB 7-5. 콜드 스타트와 웜 호출 시간

<!-- lab: skip reason="실행 시간은 호스트 성능에 따라 매번 달라 비교하지 않음" -->
```bash
docker compose -f platforms/supabase/labs/compose.yaml restart functions >/dev/null 2>&1 && lab_up >/dev/null
for i in 1 2 3; do sbapi GET /functions/v1/hello -o /dev/null -w "call $i: %{time_total}s\n"; done
```

출력 예시(Ubuntu 24.04 클라우드 컨테이너):

```text
call 1: 0.088s
call 2: 0.006s
call 3: 0.005s
```

첫 호출은 워커를 만들고 TypeScript를 컴파일하는 시간이 더해집니다. 외부 모듈(npm·jsr)을 쓰는 함수는 내려받기까지 더해져 더 깁니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 워커 메모리·실행 시간 한도(이 LAB 150MB·60초, 호스팅은 [Limits](https://supabase.com/docs/guides/functions/limits): 메모리 256MB, 워커당 CPU 시간 2초, 실행 시간 Free 150초·Pro 이상 400초, 응답 없이 150초면 504) | 짧은 요청 처리용 설계 | 무거운 작업은 큐·백그라운드 작업(`EdgeRuntime.waitUntil`)이나 별도 워커 서버로 |
| 전역 변수·로컬 파일은 영속되지 않음 | 워커는 언제든 종료·교체 | 상태는 DB·Storage에 |
| 콜드 스타트 | 워커 생성·모듈 로드 | 의존성 최소화, 무거운 초기화는 지연 로딩 |
| `service_role` 키를 쓰면 RLS 우회 | 키 자체가 `BYPASSRLS` 역할 | 기본은 사용자 토큰 전달. 관리 키는 검증된 관리 경로에서만 |
| `VERIFY_JWT`는 서명·만료만 검사(세션·권한은 모름) | [02 강의](02-auth-jwt.md)와 같은 한계 | 권한 판단은 Data API·RLS로, 또는 함수 안에서 `auth/v1/user`로 세션 확인 |
| 메인 서비스 코드 변경은 런타임 재시작 필요(이 LAB) | 메인 서비스는 시작할 때 한 번 로드 | `docker compose restart functions` |
| 외부 모듈 다운로드는 네트워크 필요 | `npm:`·`jsr:` 지정자는 첫 실행 때 받음 | 이 LAB 함수는 외부 모듈 없이 작성. 사내망이면 미러·번들 |
| 호스팅은 여러 지역에서 실행 | 가까운 지역 워커가 처리 | DB와 먼 지역이면 왕복 지연. 함수 지역 지정 가능 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 401 `Invalid JWT` | Authorization 없음·서명 불일치·만료 | `jwt_claims "$TOKEN"`, 메인 서비스 `verify` 결과 메시지 |
| 500 `함수 실행 실패` / `worker boot error` | 함수 폴더·`index.ts` 없음, 문법 오류 | `sblogs functions 30` |
| 함수 안 Data API가 `[]` | anon 키로 호출(사용자 토큰 미전달) | 함수 코드의 Authorization 헤더 |
| 첫 호출만 느림 | 콜드 스타트 | LAB 7-5처럼 연속 호출 비교 |
| 메인 서비스 수정이 반영 안 됨 | 재시작 필요 | `docker compose -f platforms/supabase/labs/compose.yaml restart functions` |

## 확인 문제

1. LAB 7-3에서 같은 `whoami` 함수가 alice와 bob에게 다른 결과를 준 이유는?
2. 함수가 `SUPABASE_SERVICE_ROLE_KEY`로 Data API를 부르도록 바꾸면 어떤 위험이 생기나요?
3. 방문자 수를 함수 전역 변수로 세면 안 되는 이유는?

<details><summary>답 보기</summary>

1. 함수가 받은 Authorization(각자의 JWT)을 그대로 Data API 호출에 실었고, PostgREST가 그 토큰의 `sub`로 RLS를 적용했기 때문입니다.
2. 호출한 사람이 누구든 RLS를 우회해 모든 행을 읽고 쓸 수 있게 됩니다. 함수가 호출자 권한을 따로 확인하지 않으면 공개된 관리자 API가 됩니다.
3. 워커는 재시작·유휴 종료·인스턴스 교체로 언제든 사라지고(LAB 7-4), 인스턴스가 여러 개면 값이 나뉩니다. 세는 값은 DB에 저장해야 합니다.

</details>

---

[← 06 Storage](06-storage.md) · [학습 순서](../learning-path.md) · [다음: 08 운영 →](08-operations.md)
