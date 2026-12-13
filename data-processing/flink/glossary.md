# Apache Flink 용어 사전

[과정 안내](README.md) · [00강의 주문 두 건](lessons/00-windows.md)

| 용어 | 영문 | 쉬운 말 |
| --- | --- | --- |
| 이벤트 시간 | event time | 주문이 만들어진 시각입니다. |
| 처리 시간 | processing time | 작업자가 처리하는 시각입니다. |
| 고정 창 | tumbling window | 길이가 같고 겹치지 않는 시간 구간입니다. |
| 워터마크 | watermark | 이벤트 시간이 어디까지 진행됐는지 알리는 기준입니다. [늦은 이벤트 실습](../spark/lessons/05-structured-streaming.md)에서 살펴봅니다. |
