# 플랫폼 엔지니어링

[전체 학습 지도](../STUDY_GUIDE.md) · [운영 실습 보고서](../foundations/templates/incident-report.md) · [설계 면접](../job-interview/system-design/README.md)

가상 서점 개발자가 새 API를 신청했습니다. 첫 배포에 성공했지만 주문 오류가 생기고, 배포를 다시 시도하자 비용 기록도 두 번 도착했습니다. **어느 변경을 멈추고, 어떤 기록을 보고 다시 시작할까요?**

## 시간이 30분이라면

1. [서비스 신청을 다시 처리](self-service/lessons/02-resume.md)합니다. 세 번 실행했을 때 실제로 몇 번 기록할지 예상합니다.
2. [후보 버전을 점검](gitops/lessons/03-gate.md)합니다. 요청이 없는 경우와 오류가 없는 경우를 구별합니다.
3. [동쪽과 서쪽에 순서대로 배포](../capstones/multi-cluster-gitops.md)합니다. 동쪽의 실패가 서쪽까지 번지지 않았다는 증거를 남깁니다.

## 직무별로 골라 보기

- **플랫폼 엔지니어** · [Kubernetes](kubernetes/README.md) → [GitOps](gitops/README.md) → [셀프서비스](self-service/README.md) → [Go 조정 루프](go/README.md)
- **SRE** · [오류 예산](sre/lessons/01-burn.md) → [구역 상실](sre/lessons/02-reserve.md) → [복구 판정](sre/lessons/03-restore.md) → [장애 회고](../foundations/templates/incident-review.md)
- **AI 인프라 엔지니어** · [자동화 주체의 권한](../identity/workload-identity/README.md) → [예비 모델 선택](../ai-inference/ai-platform/lessons/01-fallback.md) → [과금 대조](../ai-inference/ai-platform/lessons/02-ledger.md)

## 이미 공부했다면 어디부터 시작할까요?

기초에 익숙하면 표의 오른쪽에서 바로 시작하세요. 일곱 과정은 각각 코드 실습 3편과 풀이가 있는 상황별 연습으로 구성됩니다. 면접 문제는 기존 System Design 과정에서 이어집니다.

| 분야와 전체 연습 | 기존 자료에서 다룬 범위 | 여기서 새로 확인할 것 |
| --- | --- | --- |
| [Kubernetes 운영 심화 30단계](kubernetes/curriculum.md) | [EKS와 관리형 노드](../managed-cloud/aws/lessons/03-eks.md) | [배치 제약과 교체 여유](kubernetes/lessons/01-placement.md) |
| [GitOps와 지속적 배포 24단계](gitops/curriculum.md) | [ECS 배포](../managed-cloud/aws/lessons/18-codepipeline.md)와 [카나리 오류율](../managed-cloud/gcp-reliability/lessons/17-canary.md) | [승격할 산출물과 확대 조건](gitops/lessons/01-promotion.md) |
| [개발자 셀프서비스 20단계](self-service/curriculum.md) | [Terraform 중단 복구](../capstones/reproducible-infrastructure.md) | [중단된 서비스 신청의 재개](self-service/lessons/02-resume.md) |
| [서비스 신뢰성 엔지니어링 24단계](sre/curriculum.md) | [성공률 측정](../observability/distributed-performance/lessons/01-slo.md)과 [경보](../managed-cloud/gcp-reliability/lessons/20-slo.md) | [두 구간의 소진 속도와 복구 목표](sre/lessons/01-burn.md) |
| [Go 인프라 프로그래밍 24단계](go/curriculum.md) | [프로세스](../foundations/posix-linux/lessons/03-processes.md)와 [재시도](../managed-cloud/gcp-reliability/lessons/15-retry.md) | [취소 전파와 상태 재조회](go/lessons/03-reconcile.md) |
| [워크로드 신원과 접근 회수 20단계](../identity/workload-identity/curriculum.md) | [계정 동기화](../identity/okta/lessons/06-provisioning-scim.md)와 [IAM](../managed-cloud/aws/lessons/08-multi-account-iam.md) | [발급·작업·기존 세션의 판정](../identity/workload-identity/lessons/01-claims.md) |
| [공용 AI 플랫폼 운영 20단계](../ai-inference/ai-platform/curriculum.md) | [LiteLLM 예산](../ai-inference/litellm/lessons/04-virtual-keys-budgets.md)과 [MCP 등록](../ai-agents/mcp-gateway-registry/backend-onboarding.md) | [팀별 시도와 청구의 차이](../ai-inference/ai-platform/lessons/02-ledger.md) |
| [플랫폼 시스템 설계 20문제](../job-interview/system-design/README.md) | [주문 알림 재시도](../job-interview/system-design/posts/01-notifications.md) | [규모 계산과 실패 시 설계 대안](../job-interview/system-design/posts/02-runners.md) |

## 세 가지 통합 프로젝트

- [개발자 플랫폼](../capstones/developer-platform.md) · 서비스 신청을 세 번 처리해도 배포 대상이 하나일까요?
- [멀티 클러스터 배포](../capstones/multi-cluster-gitops.md) · 동쪽 후보가 실패할 때 서쪽 버전을 지킬 수 있을까요?
- [공용 AI 게이트웨이](../capstones/enterprise-ai-gateway.md) · 권한을 회수한 뒤 새 호출과 이전 청구를 어떻게 나눌까요?

## 실행 범위

[저장소를 내려받고](../foundations/preparation.md) 최상위 폴더에서 실행하세요. Go는 1.22 이상, 나머지는 Python 3.9 이상에서 표준 라이브러리를 씁니다. 아래 검사는 클라우드 계정과 외부 API를 사용하지 않습니다.

```bash
python3 -B capstones/bookstore.py check
go -C platform-engineering/go/labs test ./...
```

첫 명령은 통합 조건 여덟 개를 확인합니다. 두 번째는 Go의 변경 계획, 작업 취소와 재시도를 검사합니다. 실제 클러스터의 동기화, 공급자의 권한 전파, 모델 요금은 이 연습으로 측정할 수 없습니다. 실제 서비스를 사용하는 기존 과정은 해당 문서의 비용과 준비 사항부터 읽으세요.
