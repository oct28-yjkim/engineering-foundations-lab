# 멀티 클러스터 배포 실전 프로젝트

[실전 프로젝트](README.md) · [GitOps와 지속적 배포](../platform-engineering/gitops/README.md) · [Kubernetes 운영 심화](../platform-engineering/kubernetes/README.md)

**동쪽 후보가 실패할 때 서쪽 버전을 지킬 수 있을까요?** 동쪽은 후보의 실험 장소이고 서쪽은 안정 버전을 유지합니다. 여유 자리가 없는 경우, 오류가 많은 경우, 통과하는 경우를 차례대로 비교합니다.

## 먼저 로컬에서 확인하기

저장소 루트에서 Python 3.9 이상으로 실행합니다. [통합 코드](bookstore.py)가 각 과정의 함수를 불러 가상 입력을 처리합니다. 실제 클러스터나 외부 서비스는 연결하지 않습니다.

```bash
python3 -B capstones/bookstore.py fleet
```

```text
slots=1 errors=1 decision=capacity west=v1
slots=2 errors=5 decision=abort west=v1
slots=2 errors=1 decision=advance west=v2
```

복제본 네 개를 여섯 개로 늘리려면 두 자리가 필요합니다. 자리가 있을 때만 후보 요청 100건을 봅니다. 후보 오류가 5%이면 확대를 중단합니다. 1%일 때만 서쪽도 v2로 바뀝니다.

## 8주 동안 확장하기

| 기간 | 직접 해 볼 일 |
| --- | --- |
| 1~2주 | 각 입력과 예상 결과를 손으로 적고 같은 입력으로 위 기록을 재현합니다. |
| 3~4주 | 표본을 49건으로 낮추면 pause여야 합니다. 다음에는 서쪽의 상태 보고가 누락된 경우를 추가해 확대를 보류합니다. 안정 버전을 복원한 뒤 주문 42의 금액도 검산하세요. |
| 5~6주 | 현재 검사가 다루지 않는 입력을 [통합 검사](bookstore.py)의 `check()`에 추가합니다. 실패를 재현하고 수정 전후 기록을 남깁니다. |
| 7~8주 | 클러스터별 목표와 실제 개정, 카나리 표본 및 중단 사유, 확대 전후 주문 성공 기록을 모아 [설계 결정 기록](../foundations/templates/design-review.md)을 작성합니다. |

## 발표 전에

`python3 -B capstones/bookstore.py check`로 초기 상태에서 여덟 가지 조건을 점검할 수 있습니다. 모델로 검증한 결과와 운영 환경에서 확인할 가정을 구분하세요.

**설계 질문**　롤백 직후 동기화가 재실행되면 어느 버전을 기준으로 삼을까요?
