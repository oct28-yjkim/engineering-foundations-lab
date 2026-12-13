# 인덱스가 있는데도 왜 전체 행을 읽을까?

**조건에 맞는 행이 많으면 표를 처음부터 훑는 편이 더 저렴할 수 있습니다.** 인덱스에서 위치를 찾은 뒤 원래 표로 돌아가 데이터를 읽는 비용도 들기 때문입니다.

## 작은 실험

SQLite에서 주문 1,000개를 만듭니다. 고객 번호는 모두 다르고 주문 상태는 모두 같습니다. 두 조건의 차이에 집중하려고 만든 데이터입니다.

```sql
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer INTEGER, status TEXT, memo TEXT);
WITH RECURSIVE seq(n) AS (
    SELECT 1 UNION ALL SELECT n + 1 FROM seq WHERE n < 1000
)
INSERT INTO orders SELECT n, n, 'paid', 'order-' || n FROM seq;
CREATE INDEX by_customer ON orders(customer);
CREATE INDEX by_status ON orders(status);
ANALYZE;
```

`ANALYZE`는 데이터 분포를 요약합니다. 이제 메모를 읽는 두 쿼리의 실행 계획을 살펴봅니다.

```sql
EXPLAIN QUERY PLAN SELECT memo FROM orders WHERE customer = 42;
EXPLAIN QUERY PLAN SELECT memo FROM orders WHERE status = 'paid';
```

## 결과를 읽는 법

| 조건 | 일치하는 행 | 예제에서 확인한 계획 |
| --- | --- | --- |
| 고객 42번 | 1개 | `SEARCH orders USING INDEX by_customer` |
| 결제 완료 | 1,000개 | `SCAN orders` |

`SEARCH`는 일부 행을 찾아가는 방식입니다. 여기서 `SCAN orders`는 표 전체를 읽는다는 뜻입니다. 다른 환경에서는 통계와 SQLite 버전에 따라 계획이 달라질 수 있습니다.

## 면접에서 한 걸음 더

`SCAN`이 보이면 무조건 느린가요?

아닙니다. 먼저 실제로 몇 행을 읽어야 하는지 확인합니다. 표 전체를 읽는지, 필요한 열이 모두 담긴 인덱스만 읽는지도 구분합니다. 마지막으로 같은 조건에서 실행 시간을 비교합니다.

[SQLite 실행 계획 해설](https://www.sqlite.org/eqp.html) · [기술 면접](../README.md)
