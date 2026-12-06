# Supabase RLS — 두 사용자가 서로 다른 행을 보는 이유

[← 환경 준비](local-lab.md) · [학습 순서](../learning-path.md) · [다음: Auth·JWT →](../lessons/02-auth-jwt.md)

## 1. 설명: grant와 policy가 하는 일

`GRANT SELECT`는 테이블을 조회할 권한이고 RLS의 SELECT policy는 그중 보이는 행을 정합니다. UPDATE는 허용한 행과 변경 후 조건을 함께 확인해야 합니다. 테이블 owner·superuser로만 조회하면 일반 사용자 RLS를 검증하지 못하므로 이번 실습에서는 role과 claims를 명시합니다. [공식 RLS 설명](https://supabase.com/docs/guides/database/postgres/row-level-security).

업무 규칙은 단순합니다. A는 1번 행, B는 2번 행만 읽고 자기 행의 title만 수정합니다. 세션 없는 사용자는 아무 행도 보지 못합니다. owner_id와 id 변경 권한은 주지 않습니다. 이것은 [18개 tenant 권한 case](authorization-oracle.json)로 확장하기 전의 작은 입문 예제입니다.

## 2. 준비와 예상

두 가지 환경 중 하나에서 실행합니다.

| 환경 | 준비 | 들어 있는 것 |
| --- | --- | --- |
| 이 저장소의 연습 DB(기본) | `source platforms/supabase/labs/env.sh` 후 `lab_up` | [compose.yaml](compose.yaml)의 `supabase/postgres:17.12.0.006` 하나 + 전체 스택과 같은 `auth.uid()` 정의([auth-functions.sql](auth-functions.sql)). Auth 서버·API는 없음 |
| Supabase CLI local | [local-lab의 2절](local-lab.md) | Auth·PostgREST·Realtime·Storage까지 전체 스택 |

`supabase/postgres` 이미지만 띄우면 `auth.uid()`가 옛 정의(`request.jwt.claim.sub`만 읽음)로 남아 있어 아래 SQL의 A·B 조회가 모두 **0행**이 됩니다. 전체 스택에서는 Auth 서버(GoTrue)가 시작할 때 `request.jwt.claims` JSON의 `sub`도 읽는 정의로 바꿉니다. `lab_up`은 그 정의를 GoTrue와 같은 역할(`supabase_auth_admin`)로 적용합니다. hosted 업무 프로젝트에서는 실행하지 않습니다.

[rls-walkthrough.sql](rls-walkthrough.sql)을 먼저 읽습니다. 전체가 `BEGIN…ROLLBACK` 안에 있고 기존 테이블을 삭제/교체하지 않습니다. 같은 이름의 테이블이 있으면 CREATE가 실패하므로 중단하고 대상 프로젝트를 확인합니다.

| 실행 구역 | 예상 결과 |
| --- | --- |
| A 조회 | id=1, title=alpha 한 행 |
| A 자기 행 수정 | id=1, title=alpha-updated 한 행 |
| A가 B 행 수정 | RETURNING 0행, B의 원본은 그대로 |
| B 조회 | id=2, title=beta 한 행 |
| anon 조회 | 0행 |
| 관리자 최종 조회 | 1/alpha-updated, 2/beta 두 행 |

## 3. 실행하고 내부 경계를 설명

**파일 전체를 한 세션에서 한 번에 실행**합니다. 설명은 위 표의 구역 순서로 읽습니다. 저장소 루트에서:

```bash
source platforms/supabase/labs/env.sh
lab_up
sbq < platforms/supabase/labs/rls-walkthrough.sql
```

예상 출력:

<!-- lab: expect -->
```text
준비 완료: 17.12, 127.0.0.1:54322
...
{"sub":"00000000-0000-0000-0000-000000000001","role":"authenticated"}
...
  1 | alpha
(1 row)
...
  1 | alpha-updated
(1 row)
...
(0 rows)
...
{"sub":"00000000-0000-0000-0000-000000000002","role":"authenticated"}
...
  2 | beta
(1 row)
...
(0 rows)
...
  1 | alpha-updated
  2 | beta
(2 rows)
```

Supabase CLI local에서는 Studio의 SQL Editor에 파일 전체를 붙여 한 요청으로 실행하거나(편집기가 실행 사이 같은 세션을 유지한다고 가정하지 않음), `supabase status`의 DB 항목과 대조한 psql로 실행합니다. 비밀번호는 프롬프트로 입력합니다.

```text
psql -X -W -h 127.0.0.1 -p 54322 -U postgres -d postgres -v ON_ERROR_STOP=1 -f platforms/supabase/labs/rls-walkthrough.sql
```

54322는 CLI 기본 포트 예시입니다. `ON_ERROR_STOP`으로 예상 밖 오류 때 중단하고, 연결 종료로 미완료 transaction도 rollback됩니다. 실습을 마치면 연습 DB는 `lab_down`으로 지웁니다.

확인할 내부 흐름은 `role=authenticated → auth.uid()가 claims의 sub 읽기 → owner_id와 비교 → 허용 행 반환`입니다. 여기서 직접 설정한 claims는 테스트 입력입니다. 이 SQL은 JWT 서명 검증이나 실제 로그인 성공을 증명하지 않습니다.

## 4. 실패와 회복을 따라가기

첫 실행을 마친 뒤 새 실행용 사본에서 A의 sub를 B 값으로 바꿔 실행합니다. 예상이 A 행인데 B 행이 보인다면 policy가 무시된 것이 아니라 테스트 identity가 바뀐 것입니다. 원래 A 값으로 복원하고 전체 SQL을 다시 실행해 표의 정답으로 돌아오는지 확인합니다.

또 다른 사본에서는 A 조회 직전에 `RESET ROLE`을 넣어 관리자로 읽었을 때 두 행이 보이는 반례를 만듭니다. 수정된 쿼리의 목적은 privileged observer와 일반 사용자 결과를 구분하는 것입니다. 다시 `SET LOCAL ROLE authenticated`를 적용해 A 한 행으로 회복합니다. 실제 앱의 문제를 해결하려고 RLS를 끄는 방식으로 사용하지 않습니다.

## 5. 실제 Auth와 HTTP로 확장하는 순서

SQL 관문을 끝낸 다음 [Auth 강의](../lessons/02-auth-jwt.md)와 [RLS/API 강의](../lessons/03-rls-api.md)를 읽고 아래를 수행합니다.

1. local Studio의 Auth에서 합성 사용자 A/B를 만들고 각각 로그인 가능한 이메일/비밀번호를 설정합니다. 실제 개인 계정은 사용하지 않습니다.
2. 새 전용 테이블에 위 schema·grants·policy를 적용하고 fixture의 두 owner_id를 **실제 Auth UUID**로 바꿔 저장합니다. 이 확장에서는 확인한 SQL을 commit하여 API 요청 사이 데이터를 유지합니다. 기본 rollback 파일을 실행했다고 테이블이 남아 있다고 가정하지 않습니다.
3. 별도 SDK client로 A/B의 `signInWithPassword`를 수행한 뒤 각 client의 `from('efl_rls_walkthrough').select('id,title')` 결과를 비교합니다. 프로젝트의 publishable/anon key와 사용자 세션을 사용하며 secret/service_role key로 이 검사를 하지 않습니다.
4. A의 `update({title:'forbidden'}).eq('id',2).select()`는 0행이어야 합니다. B client로 다시 조회해 title=beta가 유지되는지 확인합니다. HTTP status만으로 통과를 판정하지 않습니다.
5. signed-out client의 0행, A의 허용 update를 확인합니다. 반환 JWT/password는 출력하지 않고 사용자 ID·case·행 ID·판정만 기록합니다.

이 단계는 앱 작성 과제입니다. SDK 설치·로그인은 [공식 password 인증](https://supabase.com/docs/guides/auth/passwords), API 호출은 [JavaScript 조회](https://supabase.com/docs/reference/javascript/select)를 따라 사용한 정확 버전을 고정합니다. 이후 18개 tenant case, Realtime, Storage, Functions 순서로 넓힙니다.

## 6. 완료와 지원 범위

기본 SQL은 owner 기반 RLS·column grant·허용/거부·원본 보존을 다룹니다. claims를 임의 설정할 수 있는 privileged SQL 실습과 실제 Auth/HTTP 인가를 별도 관문으로 기록합니다. tenant admin, membership 즉시 회수, signed URL, Realtime 권한은 다음 강의의 추가 구현입니다.
