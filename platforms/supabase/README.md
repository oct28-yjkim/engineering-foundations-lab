# Supabase: 요청 하나가 Postgres 권한까지 가는 길

[전체 지도](../../STUDY_GUIDE.md) › [앱 백엔드 플랫폼](../README.md) › Supabase

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.**

Supabase를 "빠른 CRUD 도구"가 아니라 **PostgreSQL 하나 위에 게이트웨이·Auth·Data API·Realtime·Storage·Edge Functions가 붙은 시스템**으로 배웁니다. 기본 트랙은 구성 요소마다 한 강의씩, 무엇이 있고(구조) 어떻게 움직이고(흐름) 어디서 막히는지(제약)를 다루고, 모든 LAB은 이 리포지토리의 로컬 스택에서 직접 실행해 확인한 출력과 함께 제공합니다.

## 읽는 순서

**기본 트랙**: 구성 요소별 딥다이브 9강. 로컬 스택([labs/compose.yaml](labs/compose.yaml), 컨테이너 7개)에서 복사해 실행하는 bash LAB이 들어 있습니다. [학습 순서](learning-path.md) · [용어 사전](glossary.md)

| 강의 | 구성 요소 | 마치면 답할 수 있는 질문 |
| --- | --- | --- |
| [00](lessons/00-overview-first-request.md) | 전체 구조 + 첫 요청 | 요청 하나가 게이트웨이에서 Postgres까지 어떤 경로로 가나? |
| [01](lessons/01-postgres-roles.md) | Postgres 역할·스키마 | 왜 새 테이블은 anon에게 열려 있고, 무엇이 그것을 막나? |
| [02](lessons/02-auth-jwt.md) | Auth·JWT | 로그아웃한 사용자의 토큰이 왜 아직 통하나? |
| [03](lessons/03-rls.md) | 행 수준 보안(RLS) | 남의 행 수정이 왜 오류가 아니라 200과 빈 배열인가? |
| [04](lessons/04-data-api.md) | Data API(PostgREST) | URL이 어떤 SQL·트랜잭션이 되고, 어떤 함수가 RLS를 우회하나? |
| [05](lessons/05-realtime.md) | Realtime | 같은 INSERT를 누구는 받고 누구는 못 받는 이유는? 끊긴 동안의 변경은? |
| [06](lessons/06-storage.md) | Storage | 파일 권한은 어디서 정하고, 백업은 왜 두 군데서 떠야 하나? |
| [07](lessons/07-edge-functions.md) | Edge Functions | 같은 함수가 호출자마다 다른 데이터를 보는 이유는? |
| [08](lessons/08-operations.md) | 운영: 마이그레이션·연결·백업·관측·키 교체 | 배포·연결·복구가 격리를 어떻게 무너뜨릴 수 있나? |

**심화 트랙**: 원래의 SU01~SU14 모듈(28주). 독립 정답(oracle)·실패 주입·소스 추적 중심 과제. [심화 트랙 안내](advanced/README.md)

참고: [28주 커리큘럼](curriculum.md) · [운영 관측·트러블슈팅](operations.md) · [서비스별 소스 읽기](source-reading.md) · [평가](assessment.md) · [LAB 환경 안내](labs/local-lab.md)

## 빠른 시작

모든 명령은 리포지토리 루트에서 실행합니다. Docker Compose v2, `curl`, `jq`, `python3`, Node.js 22 이상이 필요합니다.

```bash
source platforms/supabase/labs/env.sh
lab_up        # 컨테이너 7개 기동, 준비될 때까지 대기(첫 실행은 이미지 약 5GB 내려받기)
lab_check     # 두 사용자 가입 → Data API → RLS 격리 확인
lab_down      # 컨테이너·볼륨 삭제
```

게이트웨이는 `http://127.0.0.1:8000`, DB는 `127.0.0.1:54322`(`sbq`로 psql)입니다. 셸 함수 목록은 [labs/env.sh](labs/env.sh) 맨 위 주석에 있습니다.

## 로컬 스택의 범위

| 들어 있음 | 버전(이미지 태그) |
| --- | --- |
| Postgres(Supabase 이미지) | `supabase/postgres:17.12.0.006` |
| Auth(GoTrue) | `supabase/gotrue:v2.199.0` |
| Data API(PostgREST) | `postgrest/postgrest:v14.18` |
| Realtime | `supabase/realtime:v2.177.1` |
| Storage API(파일 백엔드) | `supabase/storage-api:v1.98.7` |
| Edge Runtime | `supabase/edge-runtime:v1.79.2` |
| 게이트웨이(Envoy) | `envoyproxy/envoy:v1.39.6` |

공식 [self-hosted 구성](https://supabase.com/docs/guides/self-hosting/docker)에서 Studio(관리 화면)·postgres-meta·Supavisor(풀러)·imgproxy·로그 분석을 뺐고, 키는 옛 방식(HS256 JWT) 두 개만 씁니다. 호스팅 Supabase의 새 API 키(`sb_publishable_…`·`sb_secret_…`), 비대칭 JWT 서명, PITR, 풀러는 강의 본문에서 차이만 설명합니다. 이미지 버전은 2026-12-06에 공식 self-hosted 구성과 대조했고, Postgres 이미지만 더 새 태그를 씁니다.

## 반드시 구별할 것

- API 키(프로젝트 출입증), 사용자 액세스 토큰(누구인지), DB 역할(무엇을 할 수 있는지)은 서로 다른 층입니다. 앞의 둘은 결국 `anon`·`authenticated`·`service_role` 셋 중 하나로 바뀝니다.
- 관리자 SQL 편집기·psql(`postgres`, `BYPASSRLS`)에서 보이는 결과는 사용자가 보는 결과가 아닙니다.
- 로그아웃은 refresh token과 세션을 끝낼 뿐, 이미 발급된 액세스 토큰은 만료까지 Data API에서 통합니다.
- RLS가 막은 SELECT·UPDATE·DELETE는 오류가 아니라 0행입니다. 성공 여부는 돌아온 행 수로 판단합니다.
- Realtime 알림은 저장되지 않습니다. 끊겼다 돌아오면 Data API로 다시 읽습니다.
- Storage는 메타데이터(DB)와 바이트(파일·S3)가 따로 있어 백업도 둘 다 필요합니다.

## 안전 규칙

LAB의 비밀번호·JWT 비밀은 [labs/env.sh](labs/env.sh)에 적힌 로컬 전용 값이고 127.0.0.1에만 노출됩니다. 운영 프로젝트에 재사용하지 않습니다. `service_role` 키, refresh token, DB 비밀번호는 Git·스크린샷·로그에 남기지 않습니다. 호스팅 프로젝트를 쓰는 실습은 없으므로 비용이 들지 않습니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [09. 같은 API로 산 주문이 다른 주소에서 늦게 보이는 이유](lessons/09-routing-and-visibility.md)

[실습 준비와 실행](../../databases/shared/db-practice/README.md) · [비교 과제](../../databases/shared/db-practice/workbook.md) · [실측 기록](../../databases/shared/db-practice/validation.md)
