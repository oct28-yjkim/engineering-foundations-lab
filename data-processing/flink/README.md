# Apache Flink · 주문을 어느 분에 셀까요?

<!-- reading:start -->

<a id="read"></a>

## 같은 분의 주문이 서로 다른 창에 들어가는 이유는?

**Why do two orders fall into different windows?**

**해설 / Reading**　입문 / Intro

두 주문 모두 10시 59초에 발생했습니다. 하나는 바로 도착하고 다른 하나는 2초 뒤에 도착했습니다. 도착 시각으로 분을 나누면 두 주문이 갈라집니다.

Two orders occur at 10:00:59. One arrives immediately and the other two seconds later. Processing-time windows split the pair.

발생 시각을 쓰면 같은 구간에 속합니다. 다만 그 구간의 집계를 이미 마쳤다면 늦은 주문을 반영할 규칙도 필요합니다.

Event time puts both in one window. If the window has already closed, the late record needs an explicit policy.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

도착 순서만 바꾸고 이벤트 시각별 합계와 늦게 도착한 건을 분리한다.

Keep event times fixed, change arrival order and check the window totals.

[과제 자료 / Exercise material](lessons/00-windows.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [데이터 처리](../README.md)

두 건을 처리했는데 첫째 분은 비고 둘째 분은 두 배가 됐습니다. [00강에서 주문 시각과 처리 시각 비교하기](lessons/00-windows.md)로 시작하세요. 15분 동안 두 주문에 붙은 시각을 바꿔 읽고, 경계인 60초에 들어온 주문이 어디에 속하는지 확인합니다.

| 방법 | 준비물 | 확인할 내용 |
| --- | --- | --- |
| [기본 실습](lessons/00-windows.md) | Python 3.9 이상 | 분 단위로 묶은 두 건의 분포 |
| [Flink SQL 선택 실습](labs/validation.md#flink-sql) | Docker와 Bash | SQL 결과에 빈 구간이 없는 이유 |

두 방식 모두 AWS 계정과 외부 스트림 없이 실행합니다. [짧은 예제](labs/basics.md) · [용어 사전](glossary.md) · [검증 기록](labs/validation.md)

## 함께 읽기

- [Kafka 소비자 그룹](../../streaming/kafka/lessons/04-consumer-group.md)에서 어디까지 읽었는지 확인합니다.
- [Spark 스트리밍](../spark/lessons/05-structured-streaming.md)에서 늦은 주문과 워터마크를 다룹니다.
