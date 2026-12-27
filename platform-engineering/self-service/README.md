# 개발자 셀프서비스

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

가상 서점 팀의 신청 한 건을 카탈로그와 배포 설정으로 바꾸고, 재시도 비용과 대기 시간을 계산합니다.

## 먼저 손으로 풀어 보기

서점 팀은 검색 API 하나를 신청하려고 합니다. 팀 이름과 서비스 이름은 이미 정해졌습니다. 크기만 small이나 medium으로 고르면 누가 어떤 값에 책임을 지는지 추적할 수 있을까요?

| 실행 실습 | 비교할 결과 | 이미 배운 내용 복습 |
| --- | --- | --- |
| [01. 서비스 신청서에 노드 종류까지 물어봐야 할까요?](lessons/01-template.md) | 카탈로그와 배포 입력 | [04. 모듈과 lifecycle 딥다이브](../../provisioning/terraform/lessons/04-modules-lifecycle.md) |
| [02. 카탈로그에만 등록된 서비스를 다시 신청하면 두 개가 생길까요?](lessons/02-resume.md) | 누락된 쓰기 | [인프라 재현·복구 · 8주](../../capstones/reproducible-infrastructure.md) |
| [03. 첫 배포 시간이 30분에서 10분으로 줄었는데 왜 불만이 늘었을까요?](lessons/03-onboarding.md) | 완료율과 중앙값 | [03. 세상에 없던 260ms가 평균 p99에 나타난 이유](../../observability/distributed-performance/lessons/03-histograms.md) |

## 실행 준비

Python 3.9 이상을 준비하세요. [저장소를 내려받고](../../foundations/preparation.md) 최상위 폴더에서 시작하세요. 표준 라이브러리와 가상 입력을 사용합니다. 계정, 클러스터, API 키가 필요 없습니다.

```bash
python3 platform-engineering/self-service/labs/self_service_lab.py template small
```

첫 실행 결과에 `name=books-catalog replicas=1`가 보이면 [첫 실습](lessons/01-template.md)에서 조건을 바꿔 보세요.

[전체 20단계 연습](curriculum.md) · [짧은 준비 예제](labs/basics.md) · [실습 코드](labs/self_service_lab.py) · [검증 기록](labs/validation.md) · [설계 결정 기록 양식](../../foundations/templates/design-review.md)
