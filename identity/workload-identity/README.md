# 워크로드 신원과 접근 회수

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

자동 배포, 서비스 계정, 퇴사자의 세션이 각기 다른 지점에서 거부되는 이유를 확인합니다.

## 먼저 손으로 풀어 보기

테스트와 운영 작업은 같은 저장소에서 실행됩니다. 운영 환경에만 역할 발급을 허용한다는 규칙을 이미 검증된 가상 클레임에 적용합니다. 환경 이름 하나가 바뀌면 결과는 어떻게 될까요?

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
