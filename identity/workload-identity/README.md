# 워크로드 신원과 접근 회수

<!-- reading:start -->

<a id="read"></a>

## 배포 권한을 회수해도 왜 기존 작업이 계속될까?

**Why can an existing job keep running after access is revoked?**

**해설 / Reading**　기초 / Basic

배포 작업은 4분에 자격 증명을 받았습니다. 5분에 발급을 막아도 기존 세션을 7분부터 차단하는 모형에서는 6분의 사용이 허용됩니다.

A job gets credentials at minute four. In this model, issuance stops at five and existing sessions are blocked at seven. A request at six still succeeds.

즉시 회수를 주장하려면 새 발급 거부와 기존 세션 사용 거부를 각각 보여 줘야 합니다. 이 숫자는 정책 실험의 입력입니다.

To demonstrate immediate revocation, test both new issuance and continued use. These times are inputs to the exercise.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

새 세션 발급 중단과 기존 세션 차단 사이에 가능한 작업을 표시한다.

Mark which actions are possible between the two cutoffs.

[과제 자료 / Exercise material](lessons/03-revocation.md) · [원리 더 읽기 / Further reading](lessons/01-claims.md)

<!-- reading:end -->

---

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

자동 배포, 서비스 계정, 퇴사자의 세션이 각기 다른 지점에서 거부되는 이유를 확인합니다.

| 실행 실습 | 비교할 결과 | 이미 배운 내용 복습 |
| --- | --- | --- |
| [01. 같은 저장소에서 시작한 배포인데 왜 역할을 받지 못할까요?](lessons/01-claims.md) | 역할 발급 판단 | [02. OAuth 2.0과 OIDC](../../identity/okta/lessons/02-oauth-oidc.md) |
| [02. 클라우드 역할을 받은 배포 작업이 왜 다른 팀의 앱을 바꾸지 못할까요?](lessons/02-scope.md) | 조회와 변경 판정 | [AWS 03. EKS](../../managed-cloud/aws/lessons/03-eks.md) |
| [03. 그룹에서 빼고도 기존 세션이 잠시 동작하면 무엇을 확인할까요?](lessons/03-revocation.md) | 마지막 허용 시점 | [06. SCIM](../../identity/okta/lessons/06-provisioning-scim.md) |

## 실행 준비

Python 3.9 이상을 준비하세요. [저장소를 내려받고](../../foundations/preparation.md) 최상위 폴더에서 시작하세요. 표준 라이브러리와 가상 입력을 사용합니다. 계정, 클러스터, API 키가 필요 없습니다.

```bash
python3 identity/workload-identity/labs/workload_identity_lab.py subject staging
```

첫 실행 결과에 `issue=False`가 보이면 [첫 실습](lessons/01-claims.md)에서 조건을 바꿔 보세요.

[전체 20단계 연습](curriculum.md) · [짧은 준비 예제](labs/basics.md) · [실습 코드](labs/workload_identity_lab.py) · [검증 기록](labs/validation.md) · [설계 결정 기록 양식](../../foundations/templates/design-review.md)
