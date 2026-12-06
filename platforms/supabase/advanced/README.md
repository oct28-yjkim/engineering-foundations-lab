# Supabase 심화 트랙

[← 기본 트랙(학습 순서)](../learning-path.md) · [코스 개요](../README.md)

기본 트랙 [00~08](../learning-path.md)에서 구성 요소별 동작을 직접 확인한 뒤 읽는 심화 강의입니다. 원래의 SU01~SU14 모듈(28주 과정)을 그대로 옮겼고, 서술 방식은 가설·독립 정답(oracle)·실패 주입·소스 추적 중심입니다. LAB 명령은 기본 트랙의 로컬 스택([labs/local-lab.md](../labs/local-lab.md))이나 Supabase CLI 로컬 프로젝트에서 실행합니다.

| 심화 | 주제 | 먼저 끝낼 기본 강의 |
| --- | --- | --- |
| [01](01-platform-postgres.md) | 신뢰 경계와 PostgreSQL 기반 (SU01–02) | [00](../lessons/00-overview-first-request.md), [01](../lessons/01-postgres-roles.md) |
| [02](02-auth-jwt.md) | 인증 정보의 수명과 SSR 경계 (SU03–04) | [02](../lessons/02-auth-jwt.md) |
| [03](03-rls-api.md) | 반례로 증명하는 테넌트 격리와 Data API (SU05–06) | [03](../lessons/03-rls.md), [04](../lessons/04-data-api.md) |
| [04](04-realtime.md) | 실시간 알림과 복구 가능한 업무 상태 (SU07–08) | [05](../lessons/05-realtime.md) |
| [05](05-storage-functions.md) | 객체 저장과 함수 실행의 커밋 경계 (SU09–10) | [06](../lessons/06-storage.md), [07](../lessons/07-edge-functions.md) |
| [06](06-operations-migrations.md) | 변경 배포와 상태 복구 (SU11–12) | [08](../lessons/08-operations.md) |
| [07](07-research-capstone.md) | 최소 재현에서 설계 판단까지 (SU13–14) | 00~08 전체 |

전체 모듈 계획은 [curriculum.md](../curriculum.md), 평가 기준은 [assessment.md](../assessment.md), 서비스별 소스 지도는 [source-reading.md](../source-reading.md)에 있습니다. 18개 권한 기준 사례는 [authorization-oracle.json](../labs/authorization-oracle.json)입니다.
