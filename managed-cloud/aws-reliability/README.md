# AWS 운영 심화 · 주문 한 건으로 살펴보는 장애와 복구

<!-- reading:start -->

<a id="read"></a>

## 주문이 저장됐는데 배송 요청만 사라지는 이유는?

**How can a saved order lose its shipping request?**

**해설 / Reading**　기초 / Basic

주문 저장이 끝난 직후 프로그램이 멈추면 배송 요청을 보낼 기회를 잃습니다. 주문과 발송할 사건을 같은 거래로 저장하면 재시작 뒤 보낼 목록이 남습니다.

A crash after the order commit can lose the shipping request. A transactional outbox records both the order and the pending event in one transaction.

전송 직후 멈추면 같은 사건이 두 번 갈 수도 있습니다. 배송 쪽에서 같은 사건 번호를 다시 받는 경우도 확인하세요.

A crash after sending can still cause redelivery. Check how the shipping service handles the same event ID twice.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

결제가 거절된 뒤 주문과 재고 기록이 모두 맞는지 검산한다.

Reconcile inventory with the order after a declined payment.

[과제 자료 / Exercise material](lessons/30-saga.md) · [원리 더 읽기 / Further reading](lessons/26-outbox.md) · [관련 글 / Related · GCP 운영 심화 / GCP reliability](../gcp-reliability/README.md#read)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [매니지드 클라우드 운영](../README.md) · [AWS 00~22강](../aws/README.md)

주문 접수는 성공했는데 배송팀에 주문이 도착하지 않았습니다. 어떤 날은 같은 주문이 두 번 들어옵니다. 원인을 어디서부터 찾아야 할까요?

고객이 보는 증상에서 출발해 캐시 조회 수, 대기 시간, 파일 버전과 이벤트 번호를 대조합니다. **기본 실습은 로컬에서 0원**입니다. AWS 계정이나 Docker 없이 시작할 수 있습니다. 앞 과정의 유료 자원을 유지할 필요도 없습니다.

## 어떤 질문부터 볼까요?

| 강의 | 질문 | 직접 확인할 값 |
| --- | --- | --- |
| 23 | [캐시 적중률은 99%인데 DB 조회는 왜 100번과 1번일까요?](lessons/23-cache.md) | SQLite 조회 횟수와 캐시 적중률 |
| 24 | [주문 처리가 1분 멈췄는데 왜 5분을 더 기다릴까요?](lessons/24-backlog.md) | 적체가 사라질 때까지의 시간 |
| 25 | [어제 올린 매출 파일을 다시 읽었는데 왜 오늘 금액이 나올까요?](lessons/25-s3-versions.md) | 알림과 읽은 파일의 버전, 매출 합계 |
| 26 | [주문은 저장됐는데 왜 배송팀은 모를까요?](lessons/26-outbox.md) | 미발송·전달·배송 처리 건수 |
| 27 | [주문 접수는 80밀리초인데 배송 준비까지 왜 5초가 걸릴까요?](lessons/27-async-traces.md) | 접수·대기·작업 시간 |
| 28 | [한 가게에 주문이 몰리면 옆 가게의 배송도 늦어질까요?](lessons/28-fair-queues.md) | 판매자별 대기 p95와 전체 처리량 |
| 29 | [마지막 한 권을 왜 두 명에게 팔았을까요?](lessons/29-stock.md) | DynamoDB 조건부 쓰기와 예약 건수 |
| 30 | [결제가 거절됐는데 재고가 왜 돌아오지 않을까요?](lessons/30-saga.md) | Step Functions Saga와 중복 보상 |
| 31 | [이벤트에 필드 하나를 더했는데 왜 두 권이 배송될까요?](lessons/31-contract.md) | 이벤트 스키마와 소비자 계약 테스트 |
| 32 | [배포 전에 큐의 대기 시간이 짧다는 걸 알 수 있을까요?](lessons/32-cdk.md) | CDK 합성과 Lambda·SQS 시간 설정 |

- **먼저 세 편만** 읽는다면 [23강](lessons/23-cache.md) → [24강](lessons/24-backlog.md) → [26강](lessons/26-outbox.md)을 권합니다. 한꺼번에 요청이 몰릴 때, 처리할 일이 밀릴 때, 저장된 일이 전달되지 않을 때를 구분합니다.
- **운영 기록을 해석**하려면 [25강](lessons/25-s3-versions.md) → [27강](lessons/27-async-traces.md) → [28강](lessons/28-fair-queues.md)에서 어느 버전, 어느 요청, 어느 가게의 숫자인지 확인하세요.
- **AWS Samples로 주문 한 건 따라가기** · [예약 충돌](lessons/29-stock.md) → [결제 거절](lessons/30-saga.md) → [부분 취소](lessons/31-contract.md) → [배포 전 검사](lessons/32-cdk.md) 순으로 진행합니다.

## 실습 준비

[실습 파일을 내려받고](../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 저장소 최상위 폴더에서 실행하세요. Python 3.9 이상과 SQLite 3.24 이상이 필요합니다. Windows에서는 `python3`을 `py -3`으로 바꿔도 됩니다.

```bash
python3 -c "import sys, sqlite3; print(sys.version.split()[0], sqlite3.sqlite_version)"
python3 managed-cloud/aws-reliability/labs/cache_lab.py
```

세 줄의 적중률은 모두 99%인데 맨 끝의 SELECT는 100, 1, 4입니다. [23강](lessons/23-cache.md)에서 첫 묶음의 크기를 바꿔 보세요.

## 실험이 끝나면

23·26·29·30강의 기본 실습에서는 메모리 SQLite에 SQL을 실행합니다. 나머지는 파이썬에서 파일 내용과 사건 기록, 시각과 처리 순서를 재현합니다. 프로세스가 끝나면 실습 데이터도 사라집니다. [선택 실습](labs/validation.md#dynamo-local)에서는 DynamoDB Local과 CDK 합성도 확인합니다.

[짧은 예제](labs/basics.md) · [용어 사전](glossary.md) · [검증 기록](labs/validation.md) · [데이터 파이프라인 프로젝트](../../capstones/data-pipeline-pg-kafka-ch.md)
