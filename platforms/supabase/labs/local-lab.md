# Supabase LAB 환경 — 로컬 핵심 스택 7개 컨테이너

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 접속한 로컬 서비스 → 인증 상태와 실제로 반환된 행

1. **Skydive에 요청** “이 문서에서 ‘접속한 로컬 서비스’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **인증 상태와 실제로 반환된 행**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 학습 순서](../learning-path.md) · [코스 개요](../README.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 기본 트랙 00~08의 모든 LAB을 실행할 Supabase 핵심 스택(게이트웨이·Auth·Data API·Realtime·Storage·Edge Functions·Postgres)을 한 명령으로 띄우고 지움 |
| 관련 강의 | [00 전체 구조](../lessons/00-overview-first-request.md)(구성 요소와 요청 경로), [08 운영](../lessons/08-operations.md)(백업 대상) |
| 구조 | [00 강의 그림 0-1](../lessons/00-overview-first-request.md#2-구조) 물리 구조 |
| 제약 | 공식 self-hosted 구성의 축소판(Studio·Supavisor·imgproxy·로그 분석 없음), 옛 방식 HS256 키만, 로컬 전용 비밀값, 비용 없음. 첫 실행 이미지 약 5GB, 메모리 약 2GB |

## 1. 띄우기·확인·지우기

리포지토리 루트에서 실행합니다.

```bash
source platforms/supabase/labs/env.sh
lab_up
lab_check
```

<!-- lab: expect -->
```text
준비 완료: 게이트웨이 http://127.0.0.1:8000, DB 127.0.0.1:54322 (17.12)
OK: Auth 가입·JWT·게이트웨이 키 확인·PostgREST·RLS 정상
```

```bash
lab_down
```

`lab_down`은 컨테이너와 볼륨(DB 데이터·Storage 파일)을 모두 지웁니다. 다음 `lab_up`은 빈 DB에서 다시 시작합니다.

## 2. 파일 구성

| 파일 | 내용 |
| --- | --- |
| [compose.yaml](compose.yaml) | 컨테이너 7개와 볼륨 2개. 이미지 태그 고정 |
| [env.sh](env.sh) | 로컬 비밀값, API 키 생성(`sb_jwt`), `lab_up`·`lab_down`·`lab_check`, 셸 함수 |
| [init/00-roles.sql](init/00-roles.sql) | DB 초기화 때 서비스 역할 비밀번호·JWT 만료·`_realtime` 스키마 설정 |
| [gateway/envoy.template.yaml](gateway/envoy.template.yaml) | 게이트웨이 경로 분기와 `apikey` 확인. 컨테이너 시작 때 키를 채워 넣음 |
| [functions/main/index.ts](functions/main/index.ts) 외 | Edge Functions 메인 서비스(`main`)와 예제 함수 `hello`·`whoami`·`counter` |
| [rt.mjs](rt.mjs) | Realtime WebSocket 클라이언트(Node 22 내장 WebSocket, 외부 패키지 없음) |
| [authorization-oracle.json](authorization-oracle.json) | 심화 트랙의 18개 권한 기준 사례(기대 결과) |
| [lab.yaml](lab.yaml) | LAB 메타데이터([LAB 표준](../../../foundations/lab-standard.md)) |

## 3. 셸 함수

| 함수 | 하는 일 |
| --- | --- |
| `sbq` / `sbqa` | DB 컨테이너 안 psql(`postgres` / 슈퍼유저 `supabase_admin`) |
| `sbapi METHOD 경로 [curl 인자]` | 게이트웨이로 요청. `apikey`는 `APIKEY`(기본 anon), Authorization은 `TOKEN`(없으면 `APIKEY`) |
| `sb_user 이메일 비밀번호` | 가입(이미 있으면 로그인)하고 액세스 토큰 출력 |
| `sb_signup` / `sb_login` | 가입 / 로그인만 |
| `sb_uid TOKEN`, `jwt_claims TOKEN` | 토큰의 사용자 UUID / 클레임 JSON |
| `sb_jwt ROLE [초]` | 로컬 JWT 비밀로 서명한 JWT(API 키 만들기, 만료 토큰 실험) |
| `sbrt listen …` / `sbrt send …` | Realtime 채널 구독·Broadcast 전송([rt.mjs](rt.mjs) 맨 위 사용법) |
| `sb_rt_wait` | Postgres Changes 복제 슬롯이 활성화될 때까지 대기 |
| `sb_ensure_notes` | 00 강의의 `notes` 테이블이 없으면 만듦 |
| `sblogs 서비스 [줄 수]` | 컨테이너 로그 |

## 4. 다른 환경과의 차이

| 환경 | 준비 | 이 LAB과 다른 점 |
| --- | --- | --- |
| 이 리포지토리의 로컬 스택(기본) | `lab_up` | 핵심 서비스만, 옛 방식 키, 메일 서버 없이 가입 즉시 확인 |
| Supabase CLI 로컬 개발 | [CLI 설치](https://supabase.com/docs/guides/local-development/cli/getting-started) 후 `supabase init` → `supabase start` | Studio·Supavisor·메일 테스트 서버(Inbucket/Mailpit)까지 포함, 새 키 체계. 강의의 `sbapi`는 URL·키만 바꾸면 그대로 씀 |
| 공식 self-hosted | [Self-Hosting with Docker](https://supabase.com/docs/guides/self-hosting/docker) | 같은 이미지 계열 + Studio·풀러·로그 분석, 운영 비밀 관리가 사용자 몫 |
| 호스팅 Supabase | 대시보드에서 프로젝트 생성 | 관리형 게이트웨이·풀러·백업·PITR, 요금제별 한도. 이 코스 LAB은 호스팅을 쓰지 않음 |

Supabase CLI로 강의를 따라 하려면 `supabase status`가 알려 주는 API URL과 키로 바꿉니다.

```bash
export SB_URL=http://127.0.0.1:54321          # supabase status의 API URL
export SB_ANON_KEY=…  SB_SERVICE_KEY=…         # supabase status의 키
```

DB 접속(`sbq`)은 컨테이너 이름이 달라 그대로는 안 되므로 `psql postgresql://postgres:postgres@127.0.0.1:54322/postgres`를 씁니다.

## 5. 문제 해결

| 증상 | 원인 | 확인 |
| --- | --- | --- |
| `FAIL: compose up 실패` | 이미지 내려받기 실패, 포트 8000·54322 사용 중 | `docker compose -f platforms/supabase/labs/compose.yaml ps -a`, `ss -ltnp` |
| `auth`가 계속 재시작 | DB 초기화 스크립트 실패로 Auth 마이그레이션 오류 | `sblogs auth 5`, `lab_down` 후 다시 `lab_up` |
| `realtime`이 healthy가 안 됨 | 테넌트 생성 전, DB 접속 실패 | `sblogs realtime 30` |
| 게이트웨이 설정을 고쳤는데 반영 안 됨 | 컨테이너가 재생성되지 않음 | `docker compose -f platforms/supabase/labs/compose.yaml up -d --force-recreate gateway` |
| `sbrt`가 `WebSocket is not defined` | Node 22 미만 | `node -v` |
