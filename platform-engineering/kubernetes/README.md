# Kubernetes 운영 심화

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

requests와 배치 제약으로 파드가 멈춘 위치를 찾고, 증설과 노드 교체 순서를 결정합니다.

## 먼저 손으로 풀어 보기

서점 검색 파드는 동쪽 구역에서 실행해야 합니다. 동쪽 노드 a에는 600m와 1,024MiB, 서쪽 노드 b에는 1,200m와 512MiB가 남았습니다. 새 파드는 메모리 768MiB를 요청합니다. 둘을 더한 표와 노드별 표 중 어디에서 배치 가능성을 읽을까요?

| 실행 실습 | 비교할 결과 | 이미 배운 내용 복습 |
| --- | --- | --- |
| [01. CPU가 1,800m 남았는데 800m 파드는 왜 대기할까요?](lessons/01-placement.md) | 배치 후보 | [03. 관리형 Kubernetes](../../managed-cloud/shared/lessons/03-kubernetes.md) |
| [02. 복제본을 여섯 개로 늘렸는데 왜 다섯 개만 실행될까요?](lessons/02-scaling.md) | 추가 배치 가능 수 | [02. vLLM 지표로 오토스케일](../../ai-inference/cloud-gpu-serving/lessons/02-autoscaling.md) |
| [03. 한 번은 퇴거됐는데 두 번째 파드는 왜 기다릴까요?](lessons/03-drain.md) | 대체 파드 준비 | [GCP 10. GKE 노드 교체와 파드 분산](../../managed-cloud/gcp-reliability/lessons/10-node-upgrade.md) |

## 실행 준비

Python 3.9 이상을 준비하세요. [저장소를 내려받고](../../foundations/preparation.md) 최상위 폴더에서 시작하세요. 표준 라이브러리와 가상 입력을 사용합니다. 계정, 클러스터, API 키가 필요 없습니다.

```bash
python3 platform-engineering/kubernetes/labs/kubernetes_lab.py fit 800
```

첫 실행 결과에 `a=cpu b=memory+zone`가 보이면 [첫 실습](lessons/01-placement.md)에서 조건을 바꿔 보세요.

[전체 30단계 연습](curriculum.md) · [짧은 준비 예제](labs/basics.md) · [실습 코드](labs/kubernetes_lab.py) · [검증 기록](labs/validation.md) · [설계 결정 기록 양식](../../foundations/templates/design-review.md)
