# Apache Flink · 주문을 어느 분에 셀까요?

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
