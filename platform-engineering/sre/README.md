# 서비스 신뢰성 엔지니어링

<!-- reading:start -->

<a id="read"></a>

## 오류율이 한 시간 높았어도 지금 호출해야 할까?

**Should a bad hour still wake the on-call engineer?**

**해설 / Reading**　기초 / Basic

한 시간 중 앞 5분에만 오류가 몰렸다면 한 시간 평균은 복구 뒤에도 높을 수 있습니다. 반대로 방금 시작된 장애는 긴 평균에 묻힙니다.

A spike in the first five minutes can keep the hourly average high after recovery. A new outage can disappear in that same average.

긴 구간으로 허용된 오류 예산의 소진을 보고 짧은 구간으로 현재 진행 여부를 확인합니다. 요청이 없을 때는 회복을 입증할 새 관측이 필요합니다.

Use a long window for error-budget consumption and a short one for ongoing impact. With no traffic, get fresh evidence before declaring recovery.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

관측한 복구 시간과 데이터 손실을 목표와 비교해 서비스 재개 여부를 정한다.

Compare recovery time and data loss with the targets before reopening.

[과제 자료 / Exercise material](lessons/03-restore.md) · [원리 더 읽기 / Further reading](lessons/01-burn.md) · [관련 글 / Related · 분산 시스템 성능 분석 / Distributed performance](../../observability/distributed-performance/README.md#read)

<!-- reading:end -->

---

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

새벽에 누구를 깨울지 판단하고, 장애가 멈춘 뒤 실제로 주문을 복구했는지 대조합니다.

| 실행 실습 | 비교할 결과 | 이미 배운 내용 복습 |
| --- | --- | --- |
| [01. 한 시간 오류율이 높아도 지금 당직자를 깨워야 할까요?](lessons/01-burn.md) | 즉시 호출 여부 | [GCP 20. 성공률과 장애 감지 시간](../../managed-cloud/gcp-reliability/lessons/20-slo.md) |
| [02. 평소 처리량 70%가 한 구역 고장을 버틸 수 있을까요?](lessons/02-reserve.md) | 남은 처리 여유 | [AWS 24. 주문 처리가 1분 멈췄는데 왜 5분을 더 기다릴까요?](../../managed-cloud/aws-reliability/lessons/24-backlog.md) |
| [03. 5분 만에 응답이 돌아왔는데 왜 주문 접수를 미룰까요?](lessons/03-restore.md) | 접수 재개 판단 | [GCP 14. Cloud SQL 재시작과 복구 시간](../../managed-cloud/gcp-reliability/lessons/14-recovery.md) |

## 실행 준비

Python 3.9 이상을 준비하세요. [저장소를 내려받고](../../foundations/preparation.md) 최상위 폴더에서 시작하세요. 표준 라이브러리와 가상 입력을 사용합니다. 계정, 클러스터, API 키가 필요 없습니다.

```bash
python3 platform-engineering/sre/labs/sre_lab.py alert 1
```

첫 실행 결과에 `hour=15.08 five_min=1.00 decision=wait`가 보이면 [첫 실습](lessons/01-burn.md)에서 조건을 바꿔 보세요.

[전체 24단계 연습](curriculum.md) · [짧은 준비 예제](labs/basics.md) · [실습 코드](labs/sre_lab.py) · [검증 기록](labs/validation.md) · [설계 결정 기록 양식](../../foundations/templates/design-review.md)
