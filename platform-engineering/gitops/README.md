# GitOps와 지속적 배포

<!-- reading:start -->

<a id="read"></a>

## 오류가 0건이면 새 버전을 배포해도 될까?

**Do zero reported errors mean it’s safe to deploy?**

**해설 / Reading**　입문 / Intro

서점의 새 결제 화면에서 오류가 0건이었습니다. 손님이 모두 옛 화면으로 갔다면 새 버전의 정상 여부는 여전히 모릅니다. 먼저 새 화면을 통과한 요청만 셉니다.

The new checkout reports zero errors. If every customer used the old screen, the new one is still untested. Start by counting requests that reached the candidate.

이 실습은 요청 50건 이상, 오류율 3% 이하를 요구합니다. 49건이 모두 성공하면 보류합니다. 다음 한 건이 실패해도 50건 중 1건은 2%이므로 두 조건을 통과합니다.

The exercise requires at least 50 requests and at most 3% errors. With 49 successes we wait. Even if the next request fails, one in 50 is 2% and both checks pass.

100건이 전부 상품 조회였다면 결제에 관한 증거는 여전히 없습니다. 배포 결정을 내리기 전에 어떤 경로를 집계했는지 기록하세요.

A hundred product views still tell us nothing about checkout. Record the path being measured before making the rollout decision.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

요청 수와 실패 수를 따로 바꿔 보류·승인·중단을 재현하세요.

Change request and failure counts independently. Reproduce a pause, an approval and an abort.

[과제 자료 / Exercise material](lessons/03-gate.md) · [관련 글 / Related · Go 인프라 프로그래밍 / Infrastructure in Go](../go/README.md#read)

<!-- reading:end -->

---

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

빌드한 이미지가 승인한 이미지인지 대조하고, 두 클러스터에 어디까지 배포할지 결정합니다.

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
