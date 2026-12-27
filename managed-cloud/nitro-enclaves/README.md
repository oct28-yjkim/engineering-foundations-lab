# AWS Nitro Enclaves · 서점 주문을 누가 읽을 수 있을까요?

<!-- reading:start -->

<a id="read"></a>

## 보호된 메모가 읽히는 경계는 어디일까?

**Where can a protected note become readable?**

**해설 / Reading**　기초 / Basic

보호된 실행 공간 안에서만 메모를 열어도 응답에 원문을 담아 돌려주면 바깥에서도 보입니다. 입력을 연 위치만으로 보호 범위가 정해지지 않습니다.

A note can be opened inside an enclave and still leave in the response. Where it was opened tells only part of the story.

밖으로 필요한 값이 승인 여부뿐이라면 응답과 로그에 어떤 값이 남는지도 확인하세요. 로컬 모형은 실제 장비의 격리를 입증하지 않습니다.

If callers only need a decision, inspect the response and logs for extra data. A local model cannot establish hardware isolation.

<a id="practice"></a>

**선택 과제 / Optional exercise**　심화 / Advanced

버전 전환 기록을 보고 구버전 허용과 차단의 순서를 설명한다.

Explain the order of version rollout and withdrawal using the release record.

[과제 자료 / Exercise material](lessons/12-release.md) · [원리 더 읽기 / Further reading](lessons/01-boundary.md)

<!-- reading:end -->

---

[매니지드 클라우드 운영](../README.md) · [실습 환경](environment.md) · [용어 사전](glossary.md) · [최종 과제](assessment.md) · [검증 기록](labs/validation.md)

**고객이 묻는 것은 반품 기한인데 왜 서버에 결제액과 메모까지 보일까요?** 가상 서점 주문 B-102 한 건을 따라갑니다. 서버 관리자가 원문을 볼 수 없게 처리하고, 모델에는 주문 번호·규정·기한만 전달하는 설계를 연습합니다.

[01강부터 읽기](lessons/01-boundary.md) · [EKS에서 시작하기](lessons/07-eks-node.md) · [미승인 이미지가 거절되는 과정](lessons/06-attestation.md#result)

## 어디에서 시작할까요?

| 궁금한 점 | 추천 순서 | 직접 확인할 결과 |
| --- | --- | --- |
| 용어와 작동 순서가 낯설어요 | 01 → 02 → 03 → 04 | 파일을 만드는 시점과 실행하는 시점, 메시지를 다 읽는 시점 |
| 부모가 KMS 응답을 읽을 수 있나요? | 05 → 06 → 12 | 승인된 실행만 결과를 열도록 설정하고 변경 전후에 거절할 요청 구분 |
| EKS에서 파드가 통째로 보호되나요? | [AWS EKS 기초](../aws/lessons/03-eks.md) → 07 → 08 → 09 | 장치 요청과 파드 전체의 격리를 구분하고 옆 파드 요청 거절 |
| AI 상담에 연결하고 싶어요 | [Bedrock 37강](../bedrock/lessons/37-tools.md) → 10 → 11 | 가상 주문에서 메모와 금액을 빼고 원래 도구 요청에 연결 |

## 12강 학습 순서

| 순서 | 오늘 풀 질문 | 도달 목표 | 바로 보기 |
| --- | --- | --- | --- |
| 01 | [관리자가 고객 메모를 볼 수 있는 순간은 언제일까요?](lessons/01-boundary.md) | 부모가 받는 두 메시지에서 원문을 찾습니다. | [결과](lessons/01-boundary.md#result) |
| 02 | [메모리가 남는데 세 번째 엔클레이브가 왜 안 뜰까요?](lessons/02-resources.md) | 예약한 CPU와 메모리로 실행 개수를 계산합니다. | [결과](lessons/02-resources.md#result) |
| 03 | [이미지 파일을 만들면 프로그램도 실행될까요?](lessons/03-image.md) | 빌드, 시작, 종료 후 남는 것을 구별합니다. | [결과](lessons/03-image.md#result) |
| 04 | [인터넷이 없는 곳에 주문을 어떻게 보낼까요?](lessons/04-vsock.md) | 흩어진 바이트를 요청 한 건으로 읽습니다. | [결과](lessons/04-vsock.md#result) |
| 05 | [부모가 중계하는데 데이터 키는 누가 열까요?](lessons/05-key.md) | KMS 응답의 두 필드를 판독합니다. | [결과](lessons/05-key.md#result) |
| 06 | [같은 역할로 실행한 새 버전을 왜 거절할까요?](lessons/06-attestation.md) | 실행 증명과 이미지 승인 조건을 대조합니다. | [결과](lessons/06-attestation.md#result) |
| 07 | [EKS 파드는 어느 노드에 배치될까요?](lessons/07-eks-node.md) | 장치 수와 이미 배정한 수를 구분합니다. | [결과](lessons/07-eks-node.md#result) |
| 08 | [옆 파드도 주문을 물어볼 수 있을까요?](lessons/08-eks-caller.md) | 통신 가능 여부와 주문 조회 권한을 구분합니다. | [결과](lessons/08-eks-caller.md#result) |
| 09 | [판정 함수와 파드 전체 중 어디를 격리할까요?](lessons/09-sandboxes.md) | 실행 단위와 노드 신뢰 조건으로 방식을 고릅니다. | [결과](lessons/09-sandboxes.md#result) |
| 10 | [구판의 7일이 정답처럼 보이는 이유는 뭘까요?](lessons/10-order.md) | 주문 판본을 검사하고 세 필드만 돌려줍니다. | [결과](lessons/10-order.md#result) |
| 11 | [Bedrock에는 어떤 응답을 보내야 할까요?](lessons/11-bedrock.md) | 도구 이름과 요청 ID를 확인해 답을 연결합니다. | [결과](lessons/11-bedrock.md#result) |
| 12 | [새 버전 배포 후 이전 버전은 언제 닫을까요?](lessons/12-release.md) | 교체와 철회를 연습하고 중단 사유를 구별합니다. | [결과](lessons/12-release.md#result) |

## 첫 실습

저장소를 내려받기 전이라면 [복사해서 실행하는 입문 문제 12개](labs/basics.md)에서 조건을 하나씩 바꿔 보세요.

저장소 최상위에서 실행합니다. Python 3.10 이상과 표준 라이브러리를 사용합니다. 설치가 어려우면 각 강의의 결과를 펼쳐서 입력별 차이를 비교할 수 있습니다.

```bash
python3 -B managed-cloud/nitro-enclaves/labs/shop.py 01
```

첫 줄의 `exposure=none`은 부모가 받은 두 메시지에 고객 메모와 결제액이 없다는 뜻입니다. 둘째 줄에서 부모가 먼저 원문을 읽으면 모델로 보낼 값을 나중에 줄여도 노출이 남습니다.

**기본 과정은 무료 로컬 실습입니다.** 실제 소켓으로 데이터를 조립하고 주문 처리 코드를 실행합니다. 하드웨어 격리와 KMS 정책은 가상 입력으로 연습합니다. 실제 EC2·EKS에서 확인할 항목은 [별도 실습 안내](environment.md#ec2)에 모았습니다. AWS 자원에는 요금이 발생할 수 있습니다.

## 마친 뒤 설명할 수 있어야 하는 것

1. [제휴사가 기한만 보내 주는 경우](lessons/01-boundary.md)와 중계 서버가 원문을 처리해야 하는 경우에 어떤 선택이 달라지는지 설명합니다.
2. 승인 이미지를 썼더라도 왜 다른 상담원의 주문을 거절해야 하는지 보여 줍니다.
3. [배포 인수 기록](assessment.md)에 정상 결과와 실패 결과, 아직 AWS에서 확인하지 못한 내용을 나누어 적습니다.

[AWS Nitro Enclaves 공식 안내](https://docs.aws.amazon.com/enclaves/latest/user/nitro-enclave.html) · [AWS 공식 EKS 예제](https://docs.aws.amazon.com/enclaves/latest/user/kubernetes.html)
