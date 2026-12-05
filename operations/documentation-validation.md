# 순차 학습 문서 점검 — 2026-12-05

[전체 학습 지도](../STUDY_GUIDE.md) · [기본 LAB 규격](../foundations/lab-contract.md)

## 변경 범위

- 21개 제품·도구, 수학/ML/DL/LLM/ML systems/GPU 관측 6개, GPT 연결 2개를 합친 **29개 학습 경로**를 추가했습니다.
- 각 경로는 역할 설명 → 환경/선수 → 기능별 설명 → 실습 링크 → 기대 결과 → 제공 수준 → 평가/다음 과정 순서입니다.
- **145개 강의**에 이전/다음 및 학습 경로 링크를 넣었습니다. README·커리큘럼·LAB·운영 문서에서도 해당 경로로 돌아갈 수 있습니다.
- Terraform workspace, Sentry 실제 SDK 메모리 transport, Supabase RLS SQL의 입문 절차를 보강했습니다.
- Kubeflow WSL 설치의 과거 작업 branch checkout을 `main`으로 고쳤습니다.

## 문서 검토와 자동 확인

전체 코스의 README·커리큘럼·강의 구성·LAB 제공물·검증 기록을 대조하여 순서와 제공 범위를 정리했습니다. 기존 모든 명령을 다시 실행하거나 모든 제품의 최신 기능/공식 링크를 전수 재검증한 작업은 아닙니다. 신규 절차의 근거는 각 문서에 연결했습니다.

저장소의 추적 문서와 새 Markdown **441개**, 상대 파일 링크 **4,516개**를 검사하여 누락 경로 0개를 확인했습니다. 학습 경로 29개의 표 구조와 강의 145개의 순서 링크도 통과했습니다. 신규 실습의 PowerShell 코드 블록 9개 구문 검사, Sentry JavaScript 구문 검사, `git diff --check`를 통과했습니다. 외부 URL의 상시 가용성과 GitHub의 모든 제목 fragment를 검사한 것은 아닙니다.

## 새 실습의 실제 실행

| 대상 | 실행한 것 | 관측 결과 | 범위 밖 |
| --- | --- | --- | --- |
| Terraform 1.16.5 / Windows | 새 git archive 사본, init·validate·기존 test, default/dev/prod plan·적용·재계획 | state lineage/ID가 다름; 올바른 입력 exit 0; dev에서 입력 누락 exit 2; 복구 및 default 복귀 exit 0 | cloud provider·remote backend/lock·Linux 실행 |
| Sentry Node SDK 11.23.0 | Node 실제 SDK, 메모리 transport, 정상→hook 누락→회복 | 이벤트 2개, scope/ID 검산; exit 0→1→0; scrubbed true→false→true | Sentry 서버·실제 DSN·grouping·tracing·외부 수집 |
| Supabase RLS | SQL의 role/grant/policy/transaction 경계와 예상 결과 검토 | 실행 절차·독립 기대값 제공 | **Supabase/PostgreSQL 실제 실행 미검증**, Auth/JWT/HTTP는 후속 구현 과제 |

Sentry는 전용 ignored 폴더에 pnpm으로 정확 버전을 설치해 실행했습니다. 문서의 npm 설치 경로 자체를 이 환경에서 실행한 것은 아닙니다. SDK 의존성 설치와 실습 실행을 구분하며, 두 capture 이벤트의 서버 ingestion은 `false`로 출력합니다.

이번 작업에서 GPU·Kubernetes·클라우드·나머지 제품 서비스를 새로 기동하지 않았습니다. 각 제품의 이전 validation 기록과 이번 결과를 합쳐 실제 수행 범위를 판단합니다. 링크 검사 통과를 제품 실습 완료로 기록하지 않습니다.
