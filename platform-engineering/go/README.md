# Go 인프라 프로그래밍

<!-- reading:start -->

<a id="read"></a>

## 취소한 작업은 언제까지 대기열에 남을까?

**What happens to queued work after cancellation?**

**해설 / Reading**　기초 / Basic

작업자 둘이 세 구역을 배포합니다. 처음 두 작업을 보낸 뒤 요청을 취소하면 대기 중인 세 번째 작업과 이미 시작한 작업은 서로 다른 상태입니다.

Two workers deploy to three regions. If cancellation arrives after two jobs start, the third is still queued while the others are active.

취소 신호만 보낸 뒤 함수를 끝내면 진행 중인 작업이 남을 수 있습니다. 대기 작업의 시작 여부와 실행 중인 작업의 종료를 따로 확인하세요.

Returning as soon as cancellation is signaled can leave work running. Check whether queued work started and whether active workers exited.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

작업 시작 전과 실행 도중 취소를 비교하고 끝나지 않은 작업 수를 센다.

Compare cancellation before dispatch and during work. Count outstanding workers.

[과제 자료 / Exercise material](lessons/02-pool.md) · [원리 더 읽기 / Further reading](lessons/01-plan.md) · [관련 글 / Related · 개발자 셀프서비스 / Developer self-service](../self-service/README.md#read)

<!-- reading:end -->

---

[플랫폼 엔지니어 학습 순서](../../platform-engineering/README.md) · [전체 학습 지도](../../STUDY_GUIDE.md)

주문 서비스의 목표 상태를 Go로 읽고 작업을 나눠 실행합니다. 응답이 사라진 뒤에도 리소스 수를 맞춥니다.

| 실행 실습 | 비교할 결과 | 이미 배운 내용 복습 |
| --- | --- | --- |
| [01. 서버를 두 대에서 세 대로 바꿀 때 CLI는 무엇을 보여 줄까요?](lessons/01-plan.md) | 추가·제거 개수 | [03. state와 plan 딥다이브](../../provisioning/terraform/lessons/03-state-plan.md) |
| [02. 취소한 배포 요청이 작업 대기열에 남아 있을까요?](lessons/02-pool.md) | 완료 건수와 오류 | [03. 프로세스·파이프·시그널](../../foundations/posix-linux/lessons/03-processes.md) |
| [03. 쓰기는 성공했는데 응답이 사라지면 다시 만들어야 할까요?](lessons/03-reconcile.md) | 필요한 경우에만 쓰기 | [GCP 15. 재시도와 주문 중복 방지](../../managed-cloud/gcp-reliability/lessons/15-retry.md) |

## 실행 준비

Go 1.22 이상을 준비하세요. [저장소를 내려받고](../../foundations/preparation.md) 최상위 폴더에서 시작하세요. 표준 라이브러리와 메모리 저장소를 사용합니다. 실제 Kubernetes API에 연결하지 않습니다.

```bash
go -C platform-engineering/go/labs run . -mode plan -target 3
```

첫 실행 결과에 `add=1 remove=0`가 보이면 [첫 실습](lessons/01-plan.md)에서 조건을 바꿔 보세요.

[전체 24단계 연습](curriculum.md) · [짧은 준비 예제](labs/basics.md) · [실습 코드](labs/main.go) · [검증 기록](labs/validation.md) · [설계 결정 기록 양식](../../foundations/templates/design-review.md)
