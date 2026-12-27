# 개발자 셀프서비스

<!-- reading:start -->

<a id="read"></a>

## 신청 도중 멈춘 뒤 무엇부터 다시 만들어야 할까?

**What should a retry create after an interrupted request?**

**해설 / Reading**　기초 / Basic

서비스 대장은 만들어졌지만 배포 명세를 저장하기 직전에 작업자가 멈췄습니다. 이름이 이미 있다는 이유로 완료 처리하면 배포할 대상이 없습니다.

A worker registered the service but stopped before saving its deployment spec. Treating the existing name as success leaves nothing to deploy.

같은 신청 키로 두 기록을 각각 읽습니다. 대장이 일치하면 명세만 채웁니다. 세 번째 실행에서 추가 쓰기가 0건인지 확인하세요.

Read both records under the same request key. If the catalog entry matches, fill in only the missing spec. The third run should write nothing.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

신청을 다시 보내고 대장과 배포 명세가 각각 몇 번 쓰였는지 검산한다.

Replay the request and count writes to each record.

[과제 자료 / Exercise material](lessons/02-resume.md) · [원리 더 읽기 / Further reading](lessons/01-template.md) · [관련 글 / Related · Kubernetes 운영 심화 / Kubernetes scheduling](../kubernetes/README.md#read)

<!-- reading:end -->

---

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

가상 서점 팀의 신청 한 건을 카탈로그와 배포 설정으로 바꾸고, 재시도 비용과 대기 시간을 계산합니다.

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
