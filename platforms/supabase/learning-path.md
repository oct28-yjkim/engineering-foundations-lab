# Supabase — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 같은 주소에서 내 메모만 보이는 이유는?

**How can the same URL show only my notes?**

**해설 / Reading**　입문 / Intro

두 사용자가 같은 메모 목록을 요청합니다. 데이터베이스의 행 수준 보안 정책이 소유자와 현재 사용자를 비교하면 각자 다른 행을 봅니다.

Two users request the same list. A row-level security policy can compare each owner with the current user and return different rows.

화면에서 다른 메모를 숨기는 것만으로는 응답에 무엇이 들었는지 알 수 없습니다. 각 사용자에게 돌아간 행 번호를 대조해 보세요.

Hiding notes in the interface tells you little about the response. Compare the row IDs returned to each user.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

서로 다른 두 계정으로 같은 쿼리를 실행해 정책 적용 전후의 행을 대조한다.

Run the same query as two users before and after applying the policy.

[과제 자료 / Exercise material](lessons/03-rls.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-request.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

Supabase는 게이트웨이, Auth, Data API, Realtime, Storage, Edge Functions가 PostgreSQL 하나를 둘러싼 시스템입니다. 그래서 이 코스는 **구성 요소마다 한 강의씩 깊게 파는 기본 트랙(00~08)** 과, 그 위에서 반례·실패 주입·소스 추적을 하는 **심화 트랙(SU01~SU14)** 으로 나뉩니다.

기본 트랙의 모든 강의는 [강의 표준](../../foundations/lesson-standard.md)의 여덟 칸을 같은 순서로 씁니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어 · 비유 · 실제 뜻 표 |
| 2 | 구조 | 물리 구조 그림(어디서 실행·저장되나)과 논리 구조 그림(무엇이 무엇과 관계있나) |
| 3 | 동작 흐름 | 요청 하나가 처리되는 순서(시퀀스 그림) |
| 4 | 기능 한눈에 | 주요 기능과 대표 요청·SQL |
| 5 | LAB | 복사해 실행하는 bash 블록과 실제 실행으로 확인한 예상 출력 |
| 6 | 제약사항과 주의점 | 제약 · 이유 · 대처 |
| 7 | 문제 해결 | 증상 · 원인 · 확인 명령 |
| - | 확인 문제 | 접어 둔 답과 함께 |

막히는 용어는 [용어 사전](glossary.md)에서 찾습니다.

## 2. 준비

| 항목 | 내용 |
| --- | --- |
| 실행 환경 | Docker Compose v2가 되는 Ubuntu·Amazon Linux·macOS. Windows는 WSL2 Ubuntu |
| 도구 | `bash`, `curl`, `jq`, `python3`, Node.js 22 이상(Realtime 클라이언트가 내장 WebSocket 사용) |
| 자원 | 디스크 약 6GB(이미지 약 5GB), 여유 메모리 약 2GB |
| 환경 | [labs/compose.yaml](labs/compose.yaml)의 컨테이너 7개. 자세한 구성과 제약은 [LAB 환경 안내](labs/local-lab.md) |
| 비용 | 없음(로컬 Docker만 사용) |

```bash
source platforms/supabase/labs/env.sh
lab_up
```

강의는 앞 강의의 테이블에 기대지 않도록, 각 LAB 첫 블록에서 필요한 사용자·테이블을 다시 만듭니다. 그래도 00부터 순서대로 읽는 것을 권합니다.

## 3. 기본 트랙

| 강의 | 핵심 질문 | 대표 LAB |
| --- | --- | --- |
| [00 전체 구조](lessons/00-overview-first-request.md) | 요청 하나가 어떤 컨테이너를 거쳐 Postgres까지 가나? | 가입 → 첫 노트 쓰기 → 다른 사용자는 0행, 게이트웨이 로그 |
| [01 Postgres 역할·스키마](lessons/01-postgres-roles.md) | 새 테이블은 왜 anon에게 열려 있나? | 기본 권한 확인, RLS 켜기 전후 anon 조회 |
| [02 Auth·JWT](lessons/02-auth-jwt.md) | 토큰은 무엇을 증명하고 무엇을 못 하나? | 갱신·로그아웃 뒤에도 통하는 액세스 토큰, 위조 토큰 거절 |
| [03 RLS](lessons/03-rls.md) | `USING`과 `WITH CHECK`는 각각 무엇을 막나? | 팀 단위 정책, 200 `[]`와 403의 차이, 열 권한 |
| [04 Data API](lessons/04-data-api.md) | URL은 어떤 SQL이 되나? | DB 로그로 본 실제 SQL, 1,000행 제한, definer RPC 노출 |
| [05 Realtime](lessons/05-realtime.md) | 변경 알림은 누구에게, 언제 가나? | RLS로 걸러지는 Postgres Changes, 비공개 채널 |
| [06 Storage](lessons/06-storage.md) | 파일 권한과 백업은 어디서 정하나? | 자기 폴더 정책, 서명 URL, DB 행과 디스크 파일 |
| [07 Edge Functions](lessons/07-edge-functions.md) | 함수는 어떤 권한으로 데이터를 읽나? | 토큰마다 다른 결과, 워커 전역 변수의 수명 |
| [08 운영](lessons/08-operations.md) | 배포·연결·백업·키 교체를 어떻게 하나? | 마이그레이션 기록, 연결 예산, `pg_dump` 복구 |

## 4. 심화 트랙

기본 트랙을 마친 뒤 [심화 트랙](advanced/README.md)으로 갑니다. 18개 권한 기준 사례([authorization-oracle.json](labs/authorization-oracle.json))를 실제 테스트로 바꾸고, 장애 두 가지를 주입해 복구를 검산하고, 서비스별 소스를 추적합니다. 모듈·시간 계획은 [curriculum.md](curriculum.md), 평가 기준은 [assessment.md](assessment.md)입니다.

## 5. 마치고 다음으로

- 같은 Postgres 권한 모델을 더 깊게: [PostgreSQL](../../databases/postgresql/README.md)
- 게이트웨이(Envoy) 라우팅: [서비스 네트워크 — Envoy](../../service-network/envoy/README.md)
- 오류·트레이스 관측을 붙이는 통합 과제: [보안·관측 앱 캡스톤](../../capstones/secure-observable-app.md)

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [09. 같은 API로 산 주문이 다른 주소에서 늦게 보이는 이유](lessons/09-routing-and-visibility.md)

[실습 준비와 실행](../../databases/shared/db-practice/README.md) · [비교 과제](../../databases/shared/db-practice/workbook.md) · [실측 기록](../../databases/shared/db-practice/validation.md)
