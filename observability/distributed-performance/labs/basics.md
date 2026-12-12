# 분산 시스템 성능 분석 실습

[과정 목차](../README.md) · [실습 준비](../README.md#실습-준비) · [Docker 실습](stack.md) · [검증 기록](validation.md)

이 예제는 Bash와 Python 3.10 이상으로 실행합니다. 두 조회를 동시에 시작해 모두 끝나면 응답한다고 가정합니다. 시간 단위는 밀리초입니다.

<a id="local-00"></a>

## 재고 조회를 줄이면 주문도 빨라질까요?

```bash
python3 - <<'PY'
for stock, wait in [(40, 80), (10, 80), (40, 10), (10, 10)]:
    payment = wait + 20
    print(stock, payment, 10 + max(stock, payment) + 10)
PY
```

<!-- lab: expect match=exact -->
```text
40 100 120
10 100 120
40 30 60
10 30 50
```

세 열은 재고 조회, 결제 금액 조회, 전체 주문 시간입니다. 가운데의 `max`를 두 값의 합으로 바꾸면 두 호출을 순차로 처리하는 조건입니다. [00강](../lessons/00-orders.md)에서 실제 HTTP 호출로 비교합니다.
