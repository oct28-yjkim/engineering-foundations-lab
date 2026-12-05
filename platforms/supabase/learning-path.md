# Supabase — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

Supabase는 PostgreSQL을 중심으로 Auth·데이터 API·Realtime·Storage·Functions를 연결한 플랫폼입니다. API key는 프로젝트 접근 경로를, 사용자 JWT는 사용자 신원을, RLS는 각 행에 대한 허용 범위를 결정합니다. 먼저 두 사용자가 같은 테이블을 조회해 서로 다른 행을 보는 이유를 확인합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](labs/local-lab.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/rls-walkthrough.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. 새 local 프로젝트에서 RLS SQL을 실행해 A/B/세션 없음의 결과와 거부된 쓰기 후 원본 보존을 확인합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | Postgres·API: 요청이 거치는 역할과 데이터 경계를 그린다 | [설명 1](lessons/01-platform-postgres.md) |local stack 시작 후 RLS walkthrough의 schema·fixture 생성 — [실습으로 이동](labs/rls-walkthrough.md) | 두 행의 원본과 role별 결과 | 수동 절차 |
| 02 | Auth·JWT: 로그인·갱신·철회는 서로 다른 시점이다 | [설명 2](lessons/02-auth-jwt.md) |RLS SQL 다음 실제 Auth/HTTP 단계 수행 — [실습으로 이동](labs/rls-walkthrough.md) | 발급된 사용자 ID와 API 반환 행 대응 | 수동 절차 + 직접 구현 |
| 03 | RLS·API: grant와 row policy를 함께 적용한다 | [설명 3](lessons/03-rls-api.md) |A/B/무세션 SELECT·허용 UPDATE·금지 UPDATE 비교 — [실습으로 이동](labs/rls-walkthrough.md) | 허용 행, 0행/오류 차이, 변경되지 않은 타인 행 | 수동 절차 |
| 04 | Realtime: HTTP 조회 권한만으로 구독 권한을 증명하지 않는다 | [설명 4](lessons/04-realtime.md) |같은 A/B 원장을 채널·reconnect 실험으로 확장 — [실습으로 이동](lessons/04-realtime.md) | 전달 이벤트와 권한 철회 후 결과 | 직접 구현 |
| 05 | Storage·Functions: metadata·bytes·외부 부작용을 나눈다 | [설명 5](lessons/05-storage-functions.md) |같은 사용자 원장으로 객체 다운로드·함수 retry 구현 — [실습으로 이동](lessons/05-storage-functions.md) | signed URL 수명, 중복 부작용 여부 | 직접 구현 |
| 06 | migration·복구: DB dump와 전체 플랫폼 복원은 다르다 | [설명 6](lessons/06-operations-migrations.md) |별도 복구 대상에 DB·객체·Auth·함수의 복구 목록 적용 — [실습으로 이동](lessons/06-operations-migrations.md) | 구성요소별 정답과 복구 시점 | 직접 구현 + 별도 환경 |
| 07 | 소스·연구: 하나의 tenant 업무 흐름을 끝까지 검증한다 | [설명 7](lessons/07-research-capstone.md) |18개 reference case를 실제 SQL/HTTP 테스트로 확장 — [실습으로 이동](lessons/07-research-capstone.md) | 기대/실제 결과, 우회 경로와 회귀 | 직접 구현 |

## 4. 어디까지 제공되는가

CLI local 준비와 작은 RLS SQL walkthrough, 18개 권한 기대값을 제공합니다. 작은 예제는 owner별 격리이며 tenant admin/membership 전체 정책의 완성본이 아닙니다. Realtime·Storage·Functions 앱과 hosted 운영 환경은 확장 과제입니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
