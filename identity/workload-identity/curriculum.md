# 워크로드 신원과 접근 회수 20단계 연습

[과정 안내](README.md) · [직무별 학습 순서](../../platform-engineering/README.md)

먼저 세 강의에서 코드를 실행하세요. 이후 17문제는 가상 서점의 운영 기록을 읽고 푸는 연습입니다. 판단을 바꿀 조건 하나와 확인할 기록을 적고 풀이를 펼쳐 보세요. 수치는 모두 연습용 가정입니다.

## 실행 실습

1. [같은 저장소에서 시작한 배포인데 왜 역할을 받지 못할까요?](lessons/01-claims.md)
2. [클라우드 역할을 받은 배포 작업이 왜 다른 팀의 앱을 바꾸지 못할까요?](lessons/02-scope.md)
3. [그룹에서 빼고도 기존 세션이 잠시 동작하면 무엇을 확인할까요?](lessons/03-revocation.md)

## 사람의 로그인과 자동 배포

함께 읽기 · [SAML](../../identity/okta/lessons/03-saml.md) · [계정 동기화](../../identity/okta/lessons/06-provisioning-scim.md) · [멀티 계정](../../managed-cloud/aws/lessons/22-control-tower-landing-zone.md) · [GitHub OIDC](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)

### 04. Google Workspace 연동

기존 직원은 로그인되고 신규 직원만 그룹이 비어 있습니다. 인증만 다시 시험할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>로그인 성공 시각, 그룹 동기화 시각, 대상 계정의 할당 여부를 분리해 봅니다.</p>
</details>

### 05. SAML과 SCIM

로그인은 성공했지만 대상 앱에 계정이 없습니다. 어떤 기록을 찾나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>인증 응답과 사용자 프로비저닝 기록을 따로 찾습니다. 대상 앱의 계정 생성 정책도 확인합니다.</p>
</details>

### 06. IAM Identity Center

개발 계정에서 쓰던 역할이 운영에 보이지 않습니다. 어떤 세 가지를 대조하나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>사용자 또는 그룹, 대상 계정, 할당된 권한 세트를 대조합니다. 공통 로그인과 계정별 권한을 구분합니다.</p>
</details>

### 07. OIDC 환경

저장소의 주체 형식이 바뀌었습니다. 모든 주체를 허용해도 될까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>승인한 대상의 새 식별 형식을 확인하고 이전·신규의 허용 및 거부 사례를 검증합니다. 전환 후 예전 허용 조건을 정리합니다.</p>
</details>

### 08. 승인과 실행

PR 승인자가 바뀐 뒤 빌드가 다시 시작됐습니다. 승인 대상은 여전히 같나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>승인 커밋과 실제 산출물, 실행 환경, 대상 계정의 연결을 대조합니다. 새 변경에는 새 승인이 필요하도록 설계합니다.</p>
</details>

## 클러스터와 클라우드 사이

함께 읽기 · [EKS Pod Identity](https://docs.aws.amazon.com/eks/latest/userguide/pod-identities.html) · [서비스 계정](https://kubernetes.io/docs/concepts/security/service-accounts/) · [RBAC 운영 원칙](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) · [AWS 정책](../../managed-cloud/aws/lessons/08-multi-account-iam.md)

### 09. IRSA와 Pod Identity

두 클러스터에 같은 서비스 계정 이름이 있습니다. 다른 환경에도 같은 접근이 생기나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>IRSA의 발급자와 주체 조건, Pod Identity의 클러스터·네임스페이스·계정 연결을 각각 확인합니다.</p>
</details>

### 10. 기본 서비스 계정

Kubernetes API를 호출하지 않는 앱에 토큰이 필요할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>의존성을 확인하고 불필요한 자동 마운트를 끈 시험 환경에서 기능과 예상 거부를 함께 확인합니다.</p>
</details>

### 11. RBAC

로그 조회 담당자가 설정 변경도 가능했습니다. 어느 범위를 비교하나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>실제 주체와 그룹에 연결된 모든 역할을 모아 리소스·하위 리소스·동작·네임스페이스를 비교합니다.</p>
</details>

### 12. Pod Security

새 기준을 일괄 적용하기 전 열 개 앱 중 세 개가 경고를 냅니다. 다음 순서는?

<details>
<summary>풀이와 확인 기준</summary>
<p>세 앱의 사유와 소유자를 확인하고 시험 환경에서 수정한 뒤 정상 배포와 위반 차단을 검증합니다.</p>
</details>

### 13. 정책 배포

Kyverno 또는 Gatekeeper로 공통 정책을 적용합니다. 통과 사례만 있으면 충분할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>정상, 위반, 승인 예외, 만료된 예외를 짝지어 검사하고 결과에 적용된 정책 버전을 남깁니다.</p>
</details>

### 14. SPIFFE

개발과 운영에서 경로가 같은 워크로드가 있습니다. 경로만 비교할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>신뢰 도메인과 전체 워크로드 식별자, 신뢰하는 발급 체계를 구분합니다.</p>
</details>

## 회수와 감사

함께 읽기 · [비밀 임대](../../secrets-management/shared/lessons/04-leases-dynamic-db.md) · [감사 기록](../../managed-cloud/aws/lessons/13-cloudtrail-investigation.md) · [세션 회수](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_revoke-sessions.html)

### 15. External Secrets

원본 비밀은 갱신됐지만 앱이 이전 값을 사용합니다. 어떤 시각을 수집하나요?

<details>
<summary>풀이와 확인 기준</summary>
<p>원본 변경, 동기화, 앱이 새 값을 읽은 시각을 구분합니다. 원문 없이 버전과 성공 여부를 기록합니다.</p>
</details>

### 16. 교체 순서

새 자격 증명이 4분 뒤 동작합니다. 기존 값을 1분 뒤 회수하면 공백은?

<details>
<summary>풀이와 확인 기준</summary>
<p>가정한 두 시각 사이 3분입니다. 새 값 성공을 확인한 뒤 기존 값 거부까지 확인합니다.</p>
</details>

### 17. 회수 증거

퇴사자가 두 계정과 봇 하나를 관리했습니다. 회수 목록에 무엇을 남길까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>개인 역할과 세션의 거부, 봇 관리권 이전, 공용 서비스가 새 담당자로 정상 동작한 증거를 구분합니다.</p>
</details>

### 18. 감사 로그

같은 이름의 자동화 작업 두 건 중 하나가 운영 설정을 바꿨습니다. 연결 키는?

<details>
<summary>풀이와 확인 기준</summary>
<p>변경 시각만으로 추정하지 않고 세션 식별자, 역할, 실행 ID, 대상 리소스와 승인 개정을 대조합니다.</p>
</details>

### 19. 비상 접근

한 시간 예외가 끝난 뒤 조회가 계속됩니다. 무엇을 재검사할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>예외 만료, 이미 발급된 세션, 다른 역할 부여를 구분합니다. 독립된 정상 계정과 비교합니다.</p>
</details>

### 20. 정기 검토

30개 역할 중 6개에 소유자가 없습니다. 즉시 삭제할까요?

<details>
<summary>풀이와 확인 기준</summary>
<p>활용 기록과 의존성을 확인하고 담당자를 지정합니다. 단계별 회수, 실패 감시, 복구 절차까지 남깁니다.</p>
</details>

[운영 판단을 기록하기](../../foundations/templates/design-review.md) · [전체 학습 지도](../../STUDY_GUIDE.md)
