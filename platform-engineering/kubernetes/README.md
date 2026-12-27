# Kubernetes 운영 심화

<!-- reading:start -->

<a id="read"></a>

## 총 CPU가 남는데도 파드를 못 올리는 이유는?

**Why can a pod wait when the cluster has spare CPU?**

**해설 / Reading**　기초 / Basic

세 노드에 각각 600밀리코어가 남았습니다. 합계는 1,800이지만 800밀리코어를 요청한 파드 하나가 들어갈 곳은 없습니다.

Three nodes each have 600 millicores free. The cluster has 1,800 in total, but no single node fits an 800-millicore pod.

여기서 여유는 실제 사용률이 아니라 할당 가능한 양에서 예약된 요청량을 뺀 값입니다. 한 노드에 자리가 나도 배치 조건을 확인해야 합니다.

Headroom here means allocatable CPU minus existing requests. Even when one node has room, placement constraints still apply.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

노드별 빈자리와 목표 복제본을 따로 계산하고 배치 실패 이유를 찾는다.

Compare per-node headroom with the replica target and explain any shortfall.

[과제 자료 / Exercise material](lessons/02-scaling.md) · [원리 더 읽기 / Further reading](lessons/01-placement.md) · [관련 글 / Related · GitOps와 지속적 배포 / GitOps delivery](../gitops/README.md#read)

<!-- reading:end -->

---

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

requests와 배치 제약으로 파드가 멈춘 위치를 찾고, 증설과 노드 교체 순서를 결정합니다.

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
