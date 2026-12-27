# 서비스 신뢰성 엔지니어링

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

새벽에 누구를 깨울지 판단하고, 장애가 멈춘 뒤 실제로 주문을 복구했는지 대조합니다.

## 먼저 손으로 풀어 보기

30일 기준 요청 성공률 목표가 99.9%입니다. 앞선 55분에 11,000건 중 180건이 실패했습니다. 마지막 5분은 1,000건입니다. 최근에도 문제가 진행 중인지 두 구간으로 판단해 봅니다.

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
