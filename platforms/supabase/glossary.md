# Supabase 용어 사전 — 쉬운 말로

[전체 지도](../../STUDY_GUIDE.md) › [앱 백엔드 플랫폼](../README.md) › [Supabase](README.md) › 용어 사전

강의를 읽다 막히는 용어를 여기서 찾습니다. "쉬운 말" 칸은 감을 잡기 위한 풀이이고, 정확한 동작은 오른쪽 강의의 LAB으로 확인합니다. 표기는 [용어 표준](../../foundations/terminology.md)을 따릅니다.

## 전체 구조

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 프로젝트 | project | Postgres DB 하나와 그 앞의 서비스 묶음. URL 하나와 API 키 두 개를 받음 | [00](lessons/00-overview-first-request.md) |
| 게이트웨이 | API gateway | `:8000` 한 곳에서 요청을 받아 경로별로 서비스에 나눠 주는 프록시. 이 LAB은 Envoy | [00](lessons/00-overview-first-request.md) |
| API 키 | API key | 프로젝트에 붙는 출입증. 옛 방식은 `role` 클레임만 든 JWT(anon·service_role) | [00](lessons/00-overview-first-request.md), [02](lessons/02-auth-jwt.md) |
| JWT | JSON Web Token | `헤더.내용.서명` 세 덩어리 문자열. 서명이 맞으면 내용을 믿음 | [00](lessons/00-overview-first-request.md) |
| JWT 비밀 | JWT secret | HS256 서명 키. Auth가 서명하고 나머지 서비스가 같은 키로 검증 | [02](lessons/02-auth-jwt.md) |
| 자체 호스팅 | self-hosting | Supabase 구성 요소를 Docker 등으로 직접 띄우는 방식 | [00](lessons/00-overview-first-request.md) |

## 역할

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 역할 | role | Postgres의 사용자이자 그룹. 로그인 가능 여부·`BYPASSRLS` 같은 속성을 가짐 | [01](lessons/01-postgres-roles.md) |
| 멤버십 | membership | 역할 A가 역할 B로 `SET ROLE` 할 수 있는 관계 | [01](lessons/01-postgres-roles.md) |
| `authenticator` | authenticator | PostgREST가 로그인하는 역할. 자기 권한은 없고 API 역할로 바꿔 입기만 함 | [01](lessons/01-postgres-roles.md) |
| `anon` | anon | 로그인하지 않은 요청이 실행되는 역할 | [01](lessons/01-postgres-roles.md) |
| `authenticated` | authenticated | 로그인한 사용자 요청이 실행되는 역할. 사용자는 JWT의 `sub`로 구분 | [01](lessons/01-postgres-roles.md) |
| `service_role` | service_role | 서버 전용 역할. `BYPASSRLS`라 모든 정책을 건너뜀 | [01](lessons/01-postgres-roles.md) |
| 스키마 | schema | 테이블·함수를 묶는 이름 공간(`public`, `auth`, `storage`, `realtime`) | [01](lessons/01-postgres-roles.md) |
| 기본 권한 | default privileges | 앞으로 만들 객체에 자동으로 붙는 GRANT. Supabase는 `public`의 새 테이블을 세 API 역할에 엶 | [01](lessons/01-postgres-roles.md) |
| `BYPASSRLS` | BYPASSRLS | RLS 정책을 적용받지 않는 역할 속성(`postgres`, `service_role`) | [01](lessons/01-postgres-roles.md) |

## 인증

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Auth(GoTrue) | Auth | 가입·로그인·토큰 발급 서버. `auth` 스키마를 관리 | [02](lessons/02-auth-jwt.md) |
| 액세스 토큰 | access token | 사용자 JWT. 기본 1시간. 서비스들은 서명·만료만 검사 | [02](lessons/02-auth-jwt.md) |
| 리프레시 토큰 | refresh token | 액세스 토큰을 다시 받는 일회용 쿠폰. 쓰면 새것으로 바뀜(rotation) | [02](lessons/02-auth-jwt.md) |
| 세션 | session | 로그인 한 번 = `auth.sessions` 한 행. 액세스 토큰의 `session_id`가 가리킴 | [02](lessons/02-auth-jwt.md) |
| 클레임 | claim | JWT 내용의 각 항목(`sub`, `role`, `aud`, `exp`, `aal`, `is_anonymous` …) | [02](lessons/02-auth-jwt.md) |
| `app_metadata` / `user_metadata` | app/user metadata | 서버만 쓰는 칸 / 사용자가 직접 고칠 수 있는 칸. 권한 판단은 앞쪽만 | [02](lessons/02-auth-jwt.md) |
| 익명 로그인 | anonymous sign-in | 이메일 없이 만드는 사용자. 역할은 `authenticated`, `is_anonymous=true` | [02](lessons/02-auth-jwt.md) |

## 행 수준 보안

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 행 수준 보안(RLS) | Row Level Security | 테이블에 붙인 정책으로, 같은 SQL도 실행한 역할·사용자에 따라 보이는 행이 달라지게 함 | [03](lessons/03-rls.md) |
| 정책 | policy | `create policy … for 명령 to 역할 using (…) with check (…)` | [03](lessons/03-rls.md) |
| `USING` | USING | 기존 행 조건. 막히면 그 행이 안 보임(0행, 오류 없음) | [03](lessons/03-rls.md) |
| `WITH CHECK` | WITH CHECK | 새로 쓰는 행 조건. 어기면 42501 오류 | [03](lessons/03-rls.md) |
| 허용 정책 / 제한 정책 | permissive / restrictive | OR로 합쳐지는 기본 정책 / AND로 더해지는 추가 잠금 | [03](lessons/03-rls.md) |
| 테넌트 | tenant | 데이터를 나누는 단위(팀·회사). Realtime에서는 Realtime 서버의 입주 프로젝트 | [03](lessons/03-rls.md), [05](lessons/05-realtime.md) |
| `security definer` 함수 | security definer | 함수 주인 권한으로 실행. 정책 안에서 다른 테이블을 RLS 없이 조회할 때 씀 | [03](lessons/03-rls.md), [04](lessons/04-data-api.md) |
| 열 권한 | column privilege | 열 단위 GRANT. 정책이 못 막는 "어떤 열"을 막음 | [03](lessons/03-rls.md) |

## Data API

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Data API(PostgREST) | Data API | HTTP 요청을 SQL로 바꿔 실행하는 서버. 요청 하나 = 트랜잭션 하나 | [04](lessons/04-data-api.md) |
| 노출 스키마 | exposed schema | API로 여는 스키마(`PGRST_DB_SCHEMAS`). 이 LAB은 `public` | [04](lessons/04-data-api.md) |
| 스키마 캐시 | schema cache | PostgREST가 메모리에 둔 테이블·관계·함수 목록. DDL 뒤 `NOTIFY pgrst`로 갱신 | [04](lessons/04-data-api.md) |
| 임베딩 | embedding | 외래 키를 따라 JOIN한 결과를 중첩 JSON으로 받는 것(`select=name,categories(name)`) | [04](lessons/04-data-api.md) |
| RPC | remote procedure call | `POST /rpc/함수`로 Postgres 함수를 부르는 것 | [04](lessons/04-data-api.md) |
| 최대 행 수 | max rows | 한 응답의 행 상한(`PGRST_DB_MAX_ROWS=1000`). 넘으면 오류 없이 잘림 | [04](lessons/04-data-api.md) |

## Realtime

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 채널 | channel | WebSocket 위의 이름 붙은 대화방(`realtime:<이름>`) | [05](lessons/05-realtime.md) |
| Postgres Changes | Postgres Changes | 발행에 넣은 테이블의 변경을 구독자에게 RLS로 걸러 전달 | [05](lessons/05-realtime.md) |
| Broadcast | Broadcast | 채널에 보낸 임의 메시지를 같은 채널 구독자에게 전달 | [05](lessons/05-realtime.md) |
| Presence | Presence | 채널에 지금 누가 있는지 공유하는 상태 | [05](lessons/05-realtime.md) |
| WAL | Write-Ahead Log | Postgres의 변경 기록 일지 | [05](lessons/05-realtime.md) |
| 논리 복제 슬롯 | logical replication slot | WAL을 어디까지 읽었는지 기억하는 책갈피. 안 읽으면 WAL이 쌓임 | [05](lessons/05-realtime.md), [08](lessons/08-operations.md) |
| 발행 | publication | 변경을 내보낼 테이블 목록(`supabase_realtime`) | [05](lessons/05-realtime.md) |
| 비공개 채널 | private channel | join할 때 `realtime.messages`의 RLS 정책으로 권한을 확인하는 채널 | [05](lessons/05-realtime.md) |
| replica identity | replica identity | UPDATE·DELETE 때 WAL에 남길 이전 행 정보(기본 = 기본 키만, full = 전체) | [05](lessons/05-realtime.md) |

## Storage

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 버킷 | bucket | 객체를 담는 최상위 묶음. 공개 여부·크기·형식 제한을 가짐 | [06](lessons/06-storage.md) |
| 객체 | object | 파일 하나. 이름은 `폴더/파일` 경로 문자열, 정보는 `storage.objects` | [06](lessons/06-storage.md) |
| 메타데이터 | metadata | 객체의 크기·형식·소유자 정보. DB에 저장 | [06](lessons/06-storage.md) |
| 백엔드 | backend | 바이트를 두는 곳(파일 시스템 또는 S3 호환) | [06](lessons/06-storage.md) |
| 서명 URL | signed URL | 경로와 만료가 서명된 URL. 가진 사람은 로그인 없이 받음 | [06](lessons/06-storage.md) |

## Edge Functions

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Edge Runtime | Edge Runtime | Supabase의 Deno 호환 함수 실행 서버 | [07](lessons/07-edge-functions.md) |
| 메인 서비스 | main service | 런타임이 처음 띄우는 라우터 스크립트. JWT 검사 후 워커에 요청을 넘김 | [07](lessons/07-edge-functions.md) |
| 사용자 워커 | user worker | 함수 하나를 실행하는 격리된 V8 isolate. 메모리·시간 한도가 있음 | [07](lessons/07-edge-functions.md) |
| 콜드 스타트 | cold start | 워커가 없을 때 새로 만들고 코드를 불러오는 시간 | [07](lessons/07-edge-functions.md) |

## 운영

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 마이그레이션 | migration | 스키마를 바꾸는 버전 붙은 SQL 파일. 순서대로 한 번만 적용 | [08](lessons/08-operations.md) |
| 커넥션 풀 | connection pool | 미리 열어 둔 DB 연결을 요청끼리 돌려 쓰는 것 | [04](lessons/04-data-api.md), [08](lessons/08-operations.md) |
| 풀러 | pooler | 클라이언트 연결 여러 개를 DB 연결 몇 개로 묶는 중간 서버(Supavisor) | [08](lessons/08-operations.md) |
| 논리 백업 | logical backup | `pg_dump`로 뜬 SQL·아카이브. 테이블 단위 복구 가능 | [08](lessons/08-operations.md) |
| 시점 복구(PITR) | point-in-time recovery | 기본 백업 + WAL로 원하는 시각까지 되감는 복구 | [08](lessons/08-operations.md) |
| 키 교체 | key rotation | JWT 비밀·API 키를 새것으로 바꾸고 옛것을 폐기하는 절차 | [08](lessons/08-operations.md) |
