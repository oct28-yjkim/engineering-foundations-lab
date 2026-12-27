# GitOps와 지속적 배포

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

빌드한 이미지가 승인한 이미지인지 대조하고, 두 클러스터에 어디까지 배포할지 결정합니다.

## 먼저 손으로 풀어 보기

서점 API의 첫 빌드가 테스트를 통과했습니다. 배포 직전에 한 번 더 빌드해 같은 v2 태그로 올렸습니다. 승인자는 어느 내용을 검사한 셈일까요?

| 실행 실습 | 비교할 결과 | 이미 배운 내용 복습 |
| --- | --- | --- |
| [01. 같은 v2 태그를 달았는데 왜 운영 배포가 멈췄을까요?](lessons/01-promotion.md) | 배포 허용 여부 | [AWS 18. CodeBuild · CodePipeline · ECS 배포](../../managed-cloud/aws/lessons/18-codepipeline.md) |
| [02. 두 클러스터에 동기화했는데 한 곳만 바뀌는 이유는?](lessons/02-fleet.md) | 변경할 클러스터 | [05. 테스트·조건·drift 딥다이브](../../provisioning/terraform/lessons/05-testing-drift.md) |
| [03. 신규 버전 오류가 0건이어도 왜 배포를 보류할까요?](lessons/03-gate.md) | 진행·보류·중단 | [GCP 17. Cloud Run 카나리와 트래픽 복원](../../managed-cloud/gcp-reliability/lessons/17-canary.md) |

## 실행 준비

Python 3.9 이상을 준비하세요. [저장소를 내려받고](../../foundations/preparation.md) 최상위 폴더에서 시작하세요. 표준 라이브러리와 가상 입력을 사용합니다. 계정, 클러스터, API 키가 필요 없습니다.

```bash
python3 platform-engineering/gitops/labs/gitops_lab.py image 1
```

첫 실행 결과에 `tag=v2 decision=allow`가 보이면 [첫 실습](lessons/01-promotion.md)에서 조건을 바꿔 보세요.

[전체 24단계 연습](curriculum.md) · [짧은 준비 예제](labs/basics.md) · [실습 코드](labs/gitops_lab.py) · [검증 기록](labs/validation.md) · [설계 결정 기록 양식](../../foundations/templates/design-review.md)
